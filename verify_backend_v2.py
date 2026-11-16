import io,json,time,uuid
from pathlib import Path
import httpx,soundfile as sf
BASE='http://127.0.0.1:8000'
report={};product='verification_'+uuid.uuid4().hex[:10]
with httpx.Client(base_url=BASE,timeout=30) as c:
 for _ in range(60):
  try:
   if c.get('/health').status_code==200:break
  except httpx.ConnectError:pass
  time.sleep(1)
 assert 'type="module"' in c.get('/').text
 assert c.get('/legacy').status_code==200
 assert c.get('/tts/options').json()['voices']['komal']['note'].find('700')>=0
 faq_id=None;key_id=None
 try:
  r=c.post('/kb',json={'product':product,'question':'हमारे उत्पाद की कीमत क्या है?','aliases':['price kitna hai'],'answer_hi':'यह केवल स्थानीय परीक्षण का उत्तर है।'});r.raise_for_status();faq_id=r.json()['id']
  r=c.post('/admin/keys',json={'product':product,'label':'temporary verification key'});r.raise_for_status();k=r.json();key_id=k['id'];headers={'Authorization':'Bearer '+k['key']}
  def poll(job,headers=None):
   start=time.monotonic();last=None
   while time.monotonic()-start<1250:
    r=c.get('/tts/jobs/'+job['id'],headers=headers);r.raise_for_status();job=r.json()
    stage=job['progress']['stage']
    if stage!=last:print(stage,flush=True);last=stage
    if job['status']=='failed':raise RuntimeError(job['error'])
    if job['status']=='completed':return job
    time.sleep(2)
   raise RuntimeError('Timeout')
  for i,q in enumerate(['price kitna hai','What is the price of your product?']):
   r=c.post('/qa/ask',headers=headers,json={'question':q,'job_id':str(uuid.uuid4())});r.raise_for_status();d=r.json();assert d['matched'],d
   job=poll(d['job'],headers);audio=c.get(job['audio_url'],headers=headers);audio.raise_for_status()
   assert sf.read(io.BytesIO(audio.content))[1]==24000
   report['qa_'+str(i)]={'cache_hit':job['cache_hit'],'match_type':d['match_type'],'filename':job['filename']}
   assert job['cache_hit']==bool(i)
  r=c.post('/qa/ask',headers=headers,json={'question':'आज मौसम कैसा है?','job_id':str(uuid.uuid4())});r.raise_for_status();assert not r.json()['matched']
  # Max-length Komal request is chunked within the installed model's output limit.
  paragraph='नमस्ते। आज हम अपने स्थानीय आवाज़ वाले प्रोजेक्ट का परीक्षण कर रहे हैं। आप आराम से अपनी बात लिख सकते हैं। हमारा उद्देश्य है कि हर शब्द साफ़ सुनाई दे और आवाज़ में जल्दबाज़ी न लगे। छोटे वाक्य और सही विराम चिह्न बोलने के तरीके में मदद कर सकते हैं। '
  text=(paragraph*4)[:700]
  for _ in range(300):
   if not c.get('/health').json()['busy']:break
   time.sleep(2)
  ident=str(uuid.uuid4());payload={'text':text,'voice':'komal','format':'wav'}
  r=c.put('/tts/jobs/'+ident,json=payload);r.raise_for_status();job=poll(r.json())
  r=c.get(job['audio_url']);r.raise_for_status();a,rate=sf.read(io.BytesIO(r.content));assert rate==24000 and len(a)>0
  assert int(r.headers['X-Audio-Chunks'])>=4
  assert 'नमस्ते' in job['filename'];assert len(job['filename'].encode())<256
  report['long_komal']={'characters':len(text),'audio_seconds':len(a)/rate,'chunks':int(r.headers['X-Audio-Chunks']),'generation_seconds':r.headers['X-Inference-Seconds'],'filename':job['filename']}
  r=c.put('/tts/jobs/'+str(uuid.uuid4()),json=payload);r.raise_for_status();assert r.json()['cache_hit'] is True
  report['passed']=True
 finally:
  if faq_id:c.delete('/kb/'+faq_id)
  if key_id:c.delete('/admin/keys/'+key_id)
Path('outputs/backend_v2_verification.json').write_text(json.dumps(report,ensure_ascii=False,indent=2));print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
