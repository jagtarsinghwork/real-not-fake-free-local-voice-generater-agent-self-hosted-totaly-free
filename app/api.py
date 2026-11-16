import asyncio
import logging
import time
import multiprocessing as mp
from contextlib import asynccontextmanager
from typing import Literal
from uuid import UUID, uuid4
from fastapi import FastAPI, HTTPException, Request as HTTPRequest
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import secrets
from . import library
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, field_validator, model_validator
import re
import json, subprocess, select, os, signal
from .references import catalog, resolve, DEFAULT
from .delivery import DELIVERIES
from .voice_options import VOICES, TONES, commercial_restricted, available_voices, is_clone
from .config import INT8, MAX_TEXT, TIMEOUT, ROOT


def worker(connection):
    logging.basicConfig(level=logging.INFO)
    try:
        from .tts_engine import TTSEngine
        engine = TTSEngine(INT8)
        connection.send({'ready': True, 'load_seconds': engine.load_seconds})
        while True:
            request = connection.recv()
            if request is None:
                break
            try:
                connection.send({'result': engine.generate(**request, progress=lambda percent, stage, **metrics: connection.send({'progress': {'percent': percent, 'stage': stage, **metrics}}))})
            except Exception:
                logging.exception('Inference failed')
                connection.send({'error': 'Audio generation failed; see server log'})
    except Exception:
        logging.exception('Worker failed')
    finally:
        connection.close()


class Service:
    def __init__(self):
        context = mp.get_context('spawn')
        self.connection, child = context.Pipe()
        self.process = context.Process(target=worker, args=(child,), daemon=True)
        self.process.start()
        child.close()
        self.clone_process = None
        self.ready = False
        self.busy = False
        self.jobs = {}
        self.job_tasks = set()
        self.progress = {'percent': 0, 'stage': 'Ready'}
        try:
            self.stats = self.receive()
        except BaseException:
            self.close()
            raise
        self.ready = bool(self.stats.get('ready'))
        if not self.ready:
            raise RuntimeError('Model startup failed')

    def receive(self):
        deadline = time.monotonic() + TIMEOUT
        while True:
            remaining = max(0, deadline - time.monotonic())
            if not self.connection.poll(remaining):
                self.close()
                raise TimeoutError('Inference worker exceeded deadline; restart server')
            message = self.connection.recv()
            if 'progress' in message:
                self.progress = message['progress']
                continue
            return message

    def generate(self, request):
        hit=library.cached(request)
        if hit:return {'result':hit}
        response=self._generate(request)
        if 'result' in response:response['result']=library.save_audio(request,response['result'])
        return response

    def _generate(self, request):
        if is_clone(request['voice']):
            return self.generate_clone(request)
        request = {k:v for k,v in request.items() if k not in ('reference_id','reference_start','expression','cfg_weight','temperature')}
        self.connection.send(request)
        response = self.receive()
        if 'error' in response:
            self.progress = {**self.progress, 'stage': 'Generation failed'}
        return response

    def generate_clone(self, request):
        log_path = ROOT / 'outputs/clone_worker.log'
        with log_path.open('a') as logs:
            proc = subprocess.Popen([str(ROOT/'.venv-clone/bin/python'), '-m', 'app.clone_runner'], cwd=ROOT,
                stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=logs, text=True, bufsize=1, start_new_session=True)
            self.clone_process = proc
            try:
                proc.stdin.write(json.dumps(request)+'\n'); proc.stdin.close()
                deadline=time.monotonic()+float(os.getenv('TTS_CLONE_TIMEOUT','1200'))
                while time.monotonic()<deadline:
                    if not select.select([proc.stdout],[],[],1)[0]: continue
                    line=proc.stdout.readline()
                    if not line: break
                    message=json.loads(line)
                    if 'progress' in message: self.progress=message['progress']
                    else: return message
                return {'error':'Custom voice stopped or timed out. Try a shorter passage; the service is ready to retry.'}
            finally:
                if proc.poll() is None:
                    try: os.killpg(proc.pid,signal.SIGTERM)
                    except ProcessLookupError: pass
                try: proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    os.killpg(proc.pid,signal.SIGKILL); proc.wait()
                proc.stdout.close()
                self.clone_process=None

    def close(self):
        self.ready = False
        if self.clone_process and self.clone_process.poll() is None:
            try: os.killpg(self.clone_process.pid,signal.SIGTERM)
            except ProcessLookupError: pass
        if self.process.is_alive():
            self.process.terminate()
        self.process.join(timeout=5)
        if self.process.is_alive():
            self.process.kill()
            self.process.join(timeout=5)
        self.connection.close()


@asynccontextmanager
async def lifespan(app):
    service = await asyncio.to_thread(Service)
    app.state.service = service
    try:
        yield
    finally:
        await asyncio.to_thread(service.close)
        if service.job_tasks:
            await asyncio.gather(*service.job_tasks, return_exceptions=True)

API_KEY=os.getenv('TTS_API_KEY','')
if os.getenv('TTS_PUBLIC','0')=='1' and len(API_KEY)<32:
    raise RuntimeError('Public mode requires TTS_API_KEY with at least 32 characters')
app = FastAPI(title='HAV-VOICE-GENERATER-TESTER-FOR-R&D', lifespan=lifespan)
@app.middleware('http')
async def authenticate(request: HTTPRequest, call_next):
    protected = request.url.path.startswith(('/tts','/qa','/kb','/library','/health','/docs','/openapi','/redoc','/admin'))
    request.state.product_scope=None
    if request.method != 'OPTIONS' and protected:
        authorization=request.headers.get('authorization','')
        token=authorization.removeprefix('Bearer ')
        if API_KEY and secrets.compare_digest(authorization,'Bearer '+API_KEY):pass
        elif not API_KEY and not authorization:
            # Unauthenticated administration is local development only. Never trust proxy-forwarded client IP.
            if request.headers.get('cf-connecting-ip') or request.headers.get('x-forwarded-for'):
                return JSONResponse({'detail':'Configure an admin key before exposing a tunnel'},status_code=403)
        else:
            scope=await asyncio.to_thread(library.key_scope,token)
            if scope is None:return JSONResponse({'detail':'Valid API key required'},status_code=401)
            request.state.product_scope=scope
            allowed=request.url.path=='/qa/ask' or (request.method=='GET' and (request.url.path=='/health' or request.url.path.startswith('/tts/jobs/')))
            if not allowed:return JSONResponse({'detail':'This key is limited to product Q&A'},status_code=403)
    return await call_next(request)
app.add_middleware(CORSMiddleware,
    allow_origins=[s.strip() for s in os.getenv('TTS_ALLOWED_ORIGINS','http://localhost:5173,http://127.0.0.1:5173').split(',') if s.strip()],
    allow_methods=['GET','POST','PUT','DELETE','OPTIONS'], allow_headers=['Authorization','Content-Type'],
    expose_headers=['Content-Disposition','X-Inference-Seconds','X-Audio-Duration','X-Voice','X-Tone','X-Input-Tokens','X-Audio-Chunks','X-Token-Kind'])

class Request(BaseModel):
    text: str = Field(min_length=1, max_length=MAX_TEXT)
    format: Literal['wav', 'ogg'] = 'wav'
    voice: str = 'inaya'
    tone: Literal['natural', 'sweet', 'warm', 'calm', 'bright', 'clear'] = 'natural'
    speed: float | None = Field(default=None, ge=.8, le=1.2, allow_inf_nan=False)
    pitch: float | None = Field(default=None, ge=-2, le=2, allow_inf_nan=False)
    pause_ms: int = Field(default=0, ge=0, le=400)
    reference_id: str = Field(default=DEFAULT, max_length=64)
    reference_start: float = Field(default=0, ge=0, le=3600, allow_inf_nan=False)
    expression: float = Field(default=.4, ge=0, le=1, allow_inf_nan=False)
    cfg_weight: float = Field(default=.5, ge=.2, le=.8, allow_inf_nan=False)
    temperature: float = Field(default=.8, ge=.5, le=1, allow_inf_nan=False)
    seed: int = Field(default=42, ge=0, le=2147483647)
    pause_mode: Literal['fixed','adaptive'] = 'fixed'
    room: Literal['dry','subtle'] = 'dry'


    @model_validator(mode='after')
    def validate_voice_language(self):
        if is_clone(self.voice):
            if VOICES[self.voice].get('reference_id'):
                self.reference_id = VOICES[self.voice]['reference_id']
            if len(self.text) > 700: raise ValueError('Custom voice supports up to 700 characters per take')
            resolve(self.reference_id)
        if commercial_restricted(self.voice):raise ValueError('Priyamvada is disabled in commercial mode: voice rights are not cleared')
        if self.voice not in VOICES:
            raise ValueError('Unknown voice')
        if VOICES[self.voice]['language'].startswith('en') and re.search(r'[\u0900-\u097f]', self.text):
            raise ValueError('Choose a Hindi voice for Hindi text; this voice supports English')
        return self

    @field_validator('text')
    @classmethod
    def nonblank(cls, value):
        from .speech_tags import parse
        parse(value)
        if not value.strip():
            raise ValueError('Text cannot be blank')
        return value

@app.get('/health')
async def health():
    service = app.state.service
    if not service.ready or not service.process.is_alive():
        raise HTTPException(503, 'Worker unavailable; restart server')
    return dict(status='ok', voice='Inaya', device='cpu', int8=INT8, worker_pid=service.process.pid, busy=service.busy, progress=service.progress, **service.stats)

@app.post('/tts/generate')
async def generate(request: Request):
    service = app.state.service
    if not service.ready or not service.process.is_alive():
        raise HTTPException(503, 'Worker unavailable; restart server')
    if service.busy:
        raise HTTPException(429, 'Inference busy; retry later')
    service.progress = {'percent': 0, 'stage': 'Starting', 'input_tokens': 0, 'audio_chunks': 0, 'token_kind': 'text' if (request.voice == 'inaya' or is_clone(request.voice)) else 'phoneme'}
    service.busy = True
    task = asyncio.create_task(asyncio.to_thread(service.generate, request.model_dump()))
    # Keep serialization even when the HTTP client disconnects/cancels.
    task.add_done_callback(lambda _: setattr(service, 'busy', False))
    try:
        response = await asyncio.shield(task)
    except TimeoutError as exc:
        raise HTTPException(504, str(exc)) from exc
    except (EOFError, OSError) as exc:
        service.ready = False
        raise HTTPException(503, 'Worker failed; restart server') from exc
    if 'error' in response:
        raise HTTPException(500, response['error'])
    result = response['result']
    return FileResponse(result['path'], media_type='audio/wav' if request.format == 'wav' else 'audio/ogg', filename=result['path'].split('/')[-1], headers={'X-Inference-Seconds': str(result['seconds']), 'X-Audio-Duration': str(result['duration']), 'X-Voice': result['voice'], 'X-Tone': result['tone'], 'X-Input-Tokens': str(result['input_tokens']), 'X-Audio-Chunks': str(result['audio_chunks']), 'X-Token-Kind': result['token_kind']})


@app.get('/', include_in_schema=False)
async def home():
    built=ROOT/'frontend/dist/index.html'
    return FileResponse(built if built.exists() else ROOT/'app/static/index.html',media_type='text/html',headers={'Cache-Control':'no-cache'})


@app.get('/tts/options')
async def options():
    return {'voices': available_voices(), 'deliveries': DELIVERIES, 'tones': {k: {f: v for f, v in item.items() if f != 'filters'} for k, item in TONES.items()}}


@app.get('/ui.js', include_in_schema=False)
async def ui_script():
    return FileResponse(ROOT / 'app' / 'static' / 'ui.js', media_type='text/javascript', headers={'Cache-Control': 'no-cache'})


async def run_job(service, job_id, request):
    job = service.jobs[job_id]
    try:
        response = await asyncio.to_thread(service.generate, request.model_dump())
        if 'error' in response:
            job.update(status='failed', error=response['error'])
        else:
            job.update(status='completed', result=response['result'])
    except TimeoutError:
        job.update(status='failed', error='This text exceeded the generation time limit. Restart the service, then use Inaya or a shorter passage.')
    except Exception:
        logging.exception('Background generation failed')
        job.update(status='failed', error='The voice worker stopped. Restart the local service and try again.')
    finally:
        job['progress'] = dict(service.progress)
        service.busy = False


def job_info(service, job_id):
    job = service.jobs.get(str(job_id))
    if job is None:
        raise HTTPException(404, 'This request is no longer tracked. The server may have restarted; generate a new take.')
    result = {'id': str(job_id), 'status': job['status'], 'progress': service.progress if job['status'] == 'processing' else job['progress']}
    if job['status'] == 'completed':
        result['cache_hit']=job['result'].get('cache_hit',False)
        result['audio_id']=job['result'].get('audio_id')
        result['filename']=__import__('pathlib').Path(job['result']['path']).name
        result['audio_url'] = f'/tts/jobs/{job_id}/audio'
    if 'error' in job:
        result['error'] = job['error']
    return result


@app.put('/tts/jobs/{job_id}', status_code=202)
async def submit_job(job_id: UUID, request: Request):
    service = app.state.service
    key = str(job_id)
    fingerprint = request.model_dump_json()
    if key in service.jobs:
        if service.jobs[key]['fingerprint'] != fingerprint:
            raise HTTPException(409, 'Request ID already belongs to different settings')
        return job_info(service, key)
    if not service.ready or not service.process.is_alive():
        raise HTTPException(503, 'Worker unavailable; restart the service')
    if len(service.jobs) >= 128:
        oldest=next((k for k,v in service.jobs.items() if v['status'] != 'processing'),None)
        if oldest is not None:del service.jobs[oldest]
    hit = await asyncio.to_thread(library.cached, request.model_dump())
    if hit:
        service.jobs[key]={'status':'completed','fingerprint':fingerprint,'format':request.format,'result':hit,
            'progress':{'percent':100,'stage':'Saved audio reused','input_tokens':hit.get('input_tokens',0),'audio_chunks':hit.get('audio_chunks',0),'token_kind':hit.get('token_kind','text')}}
        return job_info(service,key)
    if service.busy:
        raise HTTPException(429, 'Another request is processing')
    # Bound tracking metadata only. Existing generated audio is never deleted.
    if len(service.jobs) >= 128:
        oldest = next((k for k,v in service.jobs.items() if v['status'] != 'processing'), None)
        if oldest is not None:
            del service.jobs[oldest]
    service.progress = {'percent': 0, 'stage': 'Starting', 'input_tokens': 0, 'audio_chunks': 0, 'token_kind': 'text' if (request.voice == 'inaya' or is_clone(request.voice)) else 'phoneme'}
    service.busy = True
    service.jobs[key] = {'status': 'processing', 'fingerprint': fingerprint, 'format': request.format}
    task = asyncio.create_task(run_job(service, key, request))
    service.job_tasks.add(task)
    task.add_done_callback(service.job_tasks.discard)
    return job_info(service, key)


@app.get('/tts/jobs/{job_id}')
async def get_job(job_id: UUID, http_request: HTTPRequest):
    check_job_scope(http_request,job_id)
    return job_info(app.state.service, job_id)


@app.get('/tts/jobs/{job_id}/audio')
async def get_job_audio(job_id: UUID, http_request: HTTPRequest):
    check_job_scope(http_request,job_id)
    service = app.state.service
    info = job_info(service, job_id)
    if info['status'] != 'completed':
        raise HTTPException(409, 'Audio is not ready')
    job = service.jobs[str(job_id)]
    result = job['result']
    return FileResponse(result['path'], media_type='audio/wav' if job['format'] == 'wav' else 'audio/ogg', filename=result['path'].split('/')[-1], headers={
        'X-Inference-Seconds': str(result['seconds']), 'X-Audio-Duration': str(result['duration']),
        'X-Voice': result['voice'], 'X-Tone': result['tone'], 'X-Input-Tokens': str(result['input_tokens']),
        'X-Audio-Chunks': str(result['audio_chunks']), 'X-Token-Kind': result['token_kind'],
    })


@app.get('/tts/references')
async def references():
    return {'references':[{k:v for k,v in row.items() if k!='path'} for row in catalog()]}

@app.get('/tts/references/{reference_id}/audio')
async def reference_audio(reference_id: str):
    try: path=resolve(reference_id)
    except ValueError as exc: raise HTTPException(404,str(exc)) from exc
    return FileResponse(path)


@app.get('/legacy', include_in_schema=False)
async def legacy_ui():
    return FileResponse(ROOT/'app/static/index.html',headers={'Cache-Control':'no-cache'})

@app.get('/assets/{name}', include_in_schema=False)
async def frontend_asset(name: str):
    from pathlib import Path
    if name!=Path(name).name:raise HTTPException(404)
    path=ROOT/'frontend/dist/assets'/name
    if not path.is_file():raise HTTPException(404)
    return FileResponse(path)

@app.get('/library')
async def audio_library():return await asyncio.to_thread(library.history)

@app.get('/library/audio/{audio_id}')
async def library_audio(audio_id: str):
    from pathlib import Path
    result=await asyncio.to_thread(library.audio_record,audio_id)
    if not result or not Path(result['path']).is_file():raise HTTPException(404,'Audio missing')
    return FileResponse(result['path'],filename=Path(result['path']).name)

class FAQEntry(BaseModel):
    id: str | None = Field(default=None,pattern=r'^[a-f0-9]{32}$')
    product: str = Field(default='default',pattern=r'^[a-zA-Z0-9_-]{1,64}$')
    question: str = Field(min_length=1,max_length=500)
    aliases: list[str] = Field(default_factory=list,max_length=20)
    answer_hi: str = Field(min_length=1,max_length=700)
    @model_validator(mode='after')
    def content(self):
        if not self.question.strip() or not self.answer_hi.strip():raise ValueError('Question and answer cannot be blank')
        if not re.search(r'[\u0900-\u097f]',self.answer_hi):raise ValueError('Provide the approved answer in Hindi Devanagari')
        if any(not a.strip() or len(a)>500 for a in self.aliases):raise ValueError('Each alias must have 1–500 characters')
        return self

class FAQImport(BaseModel):
    entries: list[FAQEntry] = Field(min_length=1,max_length=100)

@app.get('/kb')
async def get_faq(product: str='default'):return await asyncio.to_thread(library.faqs,product)

@app.post('/kb')
async def put_faq(entry: FAQEntry):
    return {'id':await asyncio.to_thread(library.upsert_faq,entry.model_dump())}

@app.post('/kb/import')
async def import_faq(payload: FAQImport):
    ids=[]
    for entry in payload.entries:ids.append(await asyncio.to_thread(library.upsert_faq,entry.model_dump()))
    return {'ids':ids,'count':len(ids)}

@app.delete('/kb/{entry_id}')
async def delete_faq(entry_id: str):
    def delete():
        with library.connect() as c:c.execute('DELETE FROM faq WHERE id=?',(entry_id,))
    await asyncio.to_thread(delete)
    return {'deleted':entry_id}

class ReplySpeech(Request):
    text: str = Field(default='प्रश्न',min_length=1,max_length=MAX_TEXT)

class AskRequest(BaseModel):
    question: str = Field(min_length=1,max_length=500)
    product: str = Field(default='default',pattern=r'^[a-zA-Z0-9_-]{1,64}$')
    speech: ReplySpeech = Field(default_factory=ReplySpeech)
    job_id: UUID = Field(default_factory=uuid4)

@app.post('/qa/ask')
async def ask_question(request: AskRequest, http_request: HTTPRequest):
    scope=http_request.state.product_scope
    if scope:
        if 'product' in request.model_fields_set and request.product != scope:raise HTTPException(403,'Key belongs to another product')
        request.product=scope
    existing=app.state.service.jobs.get(str(request.job_id))
    if existing and existing.get('product') != request.product:raise HTTPException(409,'Job ID belongs to another context')
    match=await asyncio.to_thread(library.search,request.question,request.product,
        float(os.getenv('TTS_MATCH_THRESHOLD','.88')),float(os.getenv('TTS_MATCH_MARGIN','.035')))
    if not match['matched']:
        match['answer_hi']='माफ़ कीजिए, इस सवाल का पक्का जवाब मेरी जानकारी में नहीं है। कृपया सवाल थोड़ा स्पष्ट करें।'
    # Speak only approved facts or this fixed clarification; never invent product answers.
    speech=Request(**{**request.speech.model_dump(),'text':match['answer_hi']})
    job=await submit_job(request.job_id,speech)
    app.state.service.jobs[str(request.job_id)]['product']=request.product
    return {**match,'needs_clarification':not match['matched'],'job':job}


def check_job_scope(request,job_id):
    scope=request.state.product_scope
    if scope and app.state.service.jobs.get(str(job_id),{}).get('product') != scope:
        raise HTTPException(404,'Job not found in this product')

class KeyRequest(BaseModel):
    label: str = Field(min_length=1,max_length=80)
    product: str = Field(pattern=r'^[a-zA-Z0-9_-]{1,64}$')

@app.get('/admin/keys')
async def api_keys():return await asyncio.to_thread(library.list_keys)

@app.post('/admin/keys')
async def create_key(request: KeyRequest):return await asyncio.to_thread(library.issue_key,request.label,request.product)

@app.delete('/admin/keys/{key_id}')
async def delete_key(key_id: str):
    await asyncio.to_thread(library.revoke_key,key_id)
    return {'revoked':key_id}

@app.post('/kb/extract')
async def extract_document(request: HTTPRequest, filename: str):
    from .document_import import MAX_BYTES
    from pathlib import Path
    import sys
    if len(filename)>240 or Path(filename).suffix.lower() not in ('.pdf','.md','.markdown','.txt'):
        raise HTTPException(422,'Use a PDF, MD or TXT filename (maximum 240 characters)')
    data=bytearray()
    async for chunk in request.stream():
        data.extend(chunk)
        if len(data)>MAX_BYTES:raise HTTPException(413,'Maximum document size is 5 MB')
    def extract():
        try:
            completed=subprocess.run([sys.executable,'-m','app.document_import',Path(filename).name],input=bytes(data),capture_output=True,timeout=30,cwd=ROOT)
            result=json.loads(completed.stdout)
        except (subprocess.TimeoutExpired,ValueError):raise HTTPException(422,'Document extraction failed or exceeded resource limits')
        if 'error' in result:raise HTTPException(422,result['error'])
        return result
    return await asyncio.to_thread(extract)

@app.get('/about.html', include_in_schema=False)
@app.get('/robots.txt', include_in_schema=False)
@app.get('/legal/{page}.html', include_in_schema=False)
def public_information(request: HTTPRequest, page: str = ''):
    allowed={'terms','privacy','acceptable-use','attribution'}
    if request.url.path.startswith('/legal/') and page not in allowed:
        raise HTTPException(404,'Not found')
    relative='legal/'+page+'.html' if page else request.url.path.lstrip('/')
    path=ROOT/'frontend/dist'/relative
    if not path.is_file():raise HTTPException(404,'Build the frontend first')
    return FileResponse(path)
