import io,json,time,uuid
from pathlib import Path
import httpx,soundfile as sf
with httpx.Client(base_url='http://127.0.0.1:8000',timeout=20) as c:
 for _ in range(60):
  try:
   if c.get('/health').status_code==200:break
  except httpx.ConnectError:pass
  time.sleep(1)
 else:raise RuntimeError('Not ready')
 assert 'clone-controls' in c.get('/').text
 assert 'komal' in c.get('/tts/options').json()['voices']
 refs=c.get('/tts/references').json()['references']; assert len(refs)>300
 assert c.get('/tts/references/recommended-01/audio').status_code==200
 assert c.get('/tts/references/unknown/audio').status_code==404
 for bad in ({'reference_id':'../bad'},{'text':'अ'*701},{'reference_start':-1},{'expression':2}):
  assert c.put('/tts/jobs/'+str(uuid.uuid4()),json={'text':'नमस्ते','voice':'komal',**bad}).status_code==422
 for _ in range(300):
  if not c.get('/health').json()['busy']:break
  time.sleep(2)
 else:raise RuntimeError('Service remains busy; user generation was not interrupted')
 key=str(uuid.uuid4());payload={'text':'नमस्ते। आप कैसे हैं?','voice':'komal','reference_id':'recommended-01','expression':.4,'tone':'sweet','format':'ogg','pause_mode':'adaptive','room':'subtle','cfg_weight':.35,'temperature':.75,'seed':73}
 r=c.put('/tts/jobs/'+key,json=payload);r.raise_for_status()
 assert c.put('/tts/jobs/'+key,json=payload).status_code==202
 stages=[];start=time.monotonic()
 while time.monotonic()-start<650:
  j=c.get('/tts/jobs/'+key).json()
  if not stages or stages[-1]!=j['progress']['stage']:
   stages.append(j['progress']['stage']);print(j['progress'],flush=True)
  if j['status']!='processing':break
  time.sleep(2)
 assert j['status']=='completed',j
 r=c.get(j['audio_url']);r.raise_for_status();a,rate=sf.read(io.BytesIO(r.content));assert rate==24000 and len(a)>0
 assert int(r.headers['X-Input-Tokens'])>0 and r.headers['X-Token-Kind']=='text'
 Path('outputs/recording_audit/komal_ui_test.ogg').write_bytes(r.content)
 report={'passed':True,'references':len(refs),'stages':stages,'seconds':r.headers['X-Inference-Seconds'],'audio_seconds':len(a)/rate,'job_id':key}
 Path('outputs/recording_audit/komal_ui_test.json').write_text(json.dumps(report,indent=2));print(report,flush=True)
 # Existing engine still works after isolated custom worker exits.
 r=c.post('/tts/generate',json={'text':'नमस्ते।','voice':'inaya'});r.raise_for_status()
 assert sf.read(io.BytesIO(r.content))[1]==24000
 print('Inaya regression passed',flush=True)
