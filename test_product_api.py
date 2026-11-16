import json,tempfile,time,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4
import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient
from app import api,library
from app.delivery import bounded_chunks
from app.naming import audio_filename

class FakeService:
 def __init__(self):
  self.ready=True;self.process=SimpleNamespace(is_alive=lambda:True,pid=1);self.busy=False;self.jobs={};self.job_tasks=set();self.progress={'percent':0,'stage':'Ready'};self.stats={};self.calls=0
 def close(self):pass
 def generate(self,request):
  hit=library.cached(request)
  if hit:return {'result':hit}
  self.calls+=1;path=library.DB.parent/audio_filename(request['text'],request['format']);sf.write(path,np.ones(2400)*.1,24000)
  result=dict(path=str(path),seconds=.01,duration=.1,voice=request['voice'],tone=request['tone'],input_tokens=4,audio_chunks=1,token_kind='text')
  self.progress={'percent':100,'stage':'Ready'}
  return {'result':library.save_audio(request,result)}
class ProductTests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=library.DB;library.DB=Path(self.tmp.name)/'test.sqlite3'
 def tearDown(self):library.DB=self.old;self.tmp.cleanup()
 def entry(self,product,answer):
  return dict(product=product,question='हमारे उत्पाद की कीमत क्या है?',aliases=['price kitna hai'],answer_hi=answer)
 def test_embeddings_and_contexts(self):
  library.upsert_faq(self.entry('a','कीमत सौ रुपये है।'));library.upsert_faq(self.entry('b','कीमत दो सौ रुपये है।'))
  self.assertEqual(library.search('price kitna hai','a')['answer_hi'],'कीमत सौ रुपये है।')
  self.assertEqual(library.search('price kitna hai','b')['answer_hi'],'कीमत दो सौ रुपये है।')
  self.assertTrue(library.search('What is the price of your product?','a')['matched'])
  self.assertFalse(library.search('आज मौसम कैसा है?','a')['matched'])
  self.assertFalse(library.search('price kitna hai','missing')['matched'])
 def test_auth_scope_cache_and_answer_updates(self):
  with patch.object(api,'Service',FakeService),patch.object(api,'API_KEY','test-admin-secret'),TestClient(api.app) as c:
   admin={'Authorization':'Bearer test-admin-secret'}
   self.assertEqual(c.get('/kb').status_code,401)
   a=c.post('/kb',headers=admin,json=self.entry('a','कीमत सौ रुपये है।'));self.assertEqual(a.status_code,200,a.text)
   c.post('/kb',headers=admin,json=self.entry('b','कीमत दो सौ रुपये है।'))
   ka=c.post('/admin/keys',headers=admin,json={'product':'a','label':'A'}).json()
   kb=c.post('/admin/keys',headers=admin,json={'product':'b','label':'B'}).json()
   ha={'Authorization':'Bearer '+ka['key']};hb={'Authorization':'Bearer '+kb['key']}
   self.assertEqual(c.get('/kb',headers=ha).status_code,403)
   self.assertEqual(c.post('/kb/extract?filename=private.md',headers=ha,content=b'test').status_code,403)
   self.assertEqual(c.post('/qa/ask',headers=ha,json={'product':'b','question':'price kitna hai','job_id':str(uuid4())}).status_code,403)
   def ask():
    response=c.post('/qa/ask',headers=ha,json={'question':'price kitna hai','job_id':str(uuid4())});self.assertEqual(response.status_code,200,response.text)
    d=response.json();self.assertTrue(d['matched']);job=d['job']
    for _ in range(100):
     job=c.get('/tts/jobs/'+job['id'],headers=ha).json()
     if job['status']!='processing':break
     time.sleep(.01)
    self.assertEqual(job['status'],'completed',job)
    self.assertEqual(c.get(job['audio_url'],headers=ha).status_code,200)
    self.assertEqual(c.get(job['audio_url'],headers=hb).status_code,404)
    return job
   first=ask();self.assertFalse(first['cache_hit']);self.assertEqual(api.app.state.service.calls,1)
   second=ask();self.assertTrue(second['cache_hit']);self.assertEqual(api.app.state.service.calls,1)
   c.post('/kb',headers=admin,json={**self.entry('a','नई कीमत तीन सौ रुपये है।'),'id':a.json()['id']})
   third=ask();self.assertFalse(third['cache_hit']);self.assertEqual(api.app.state.service.calls,2)
   unknown=c.post('/qa/ask',headers=ha,json={'question':'आज मौसम कैसा है?','job_id':str(uuid4())}).json()
   self.assertTrue(unknown['needs_clarification']);self.assertIn('job',unknown)
   c.delete('/admin/keys/'+ka['id'],headers=admin);self.assertEqual(c.get('/health',headers=ha).status_code,401)
 def test_equivalent_defaults_share_cache_key(self):
  implicit=api.Request(text='नमस्ते').model_dump()
  explicit=api.Request(text='नमस्ते',speed=1,pitch=0).model_dump()
  self.assertEqual(library.cache_key(implicit),library.cache_key(explicit))
  self.assertNotEqual(library.cache_key(explicit),library.cache_key({**explicit,'tone':'warm'}))
 def test_reimport_updates_same_question(self):
  first=library.upsert_faq(self.entry('a','पहला उत्तर।'))
  second=library.upsert_faq(self.entry('a','दूसरा उत्तर।'))
  self.assertEqual(first,second);self.assertEqual(len(library.faqs('a')),1)
 def test_names_chunks_and_limits(self):
  text=('नमस्ते यह आपके लिए एक परीक्षण है। '*30)[:700]
  chunks=bounded_chunks(text)
  self.assertEqual(' '.join(chunks),' '.join(text.split()));self.assertTrue(all(len(c)<=220 for c in chunks))
  name=audio_filename('../../'+text,'wav');self.assertNotIn('/',name);self.assertLess(len(name.encode()),256);self.assertIn('नमस्ते',name)
  with patch.object(api,'resolve'):
   api.Request(text=text,voice='komal')
  with self.assertRaises(ValueError):api.Request(text='अ'*701,voice='komal')
if __name__=='__main__':unittest.main()
