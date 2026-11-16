"""Durable FAQ, audio labels and exact synthesis cache."""
import sqlite3,json,hashlib,unicodedata,re,time,uuid
from pathlib import Path
from .config import ROOT
from .references import resolve
from .voice_options import TONES, VOICES, is_clone
DB=ROOT/'data/library.sqlite3'
CACHE_VERSION='tts-v5-speech-tags-2026-11'
def connect():
 DB.parent.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(DB,timeout=30);c.row_factory=sqlite3.Row
 c.executescript('''CREATE TABLE IF NOT EXISTS audio(id TEXT PRIMARY KEY, cache_key TEXT UNIQUE, text TEXT NOT NULL, result TEXT NOT NULL, settings TEXT NOT NULL, created REAL NOT NULL);
 CREATE TABLE IF NOT EXISTS faq(id TEXT PRIMARY KEY, product TEXT NOT NULL, question TEXT NOT NULL, aliases TEXT NOT NULL, answer TEXT NOT NULL, vector BLOB, model_revision TEXT, updated REAL NOT NULL);''')
 return c

def normalized(text):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',text).strip().casefold()).rstrip(' ?।.!')
def cache_key(request):
 data=dict(request)
 preset=TONES[data['tone']]
 for field in ('speed','pitch'):
  data[field]=preset[field] if data.get(field) is None else float(data[field])
 if VOICES.get(data['voice'], {}).get('reference_id'):
  data['reference_id']=VOICES[data['voice']]['reference_id']
 if not is_clone(data['voice']):
  for field in ('reference_id','reference_start','expression','cfg_weight','temperature'):data.pop(field,None)
 data['text']=unicodedata.normalize('NFC',data['text']).strip();data['cache_version']=CACHE_VERSION
 if is_clone(data['voice']):
  path=resolve(data['reference_id']);h=hashlib.sha256()
  with path.open('rb') as f:
   for part in iter(lambda:f.read(1024*1024),b''):h.update(part)
  data['reference_sha256']=h.hexdigest()
 return hashlib.sha256(json.dumps(data,sort_keys=True,ensure_ascii=False).encode()).hexdigest()
def cached(request):
 key=cache_key(request)
 with connect() as c:row=c.execute('SELECT id,result FROM audio WHERE cache_key=?',(key,)).fetchone()
 if row:
  result=json.loads(row['result'])
  if Path(result['path']).is_file():return {**result,'cache_hit':True,'audio_id':row['id']}
 return None

def save_audio(request,result):
 key=cache_key(request);audio_id=uuid.uuid4().hex
 with connect() as c:
  existing=c.execute('SELECT id FROM audio WHERE cache_key=?',(key,)).fetchone()
  if existing:audio_id=existing['id']
  result={**result,'audio_id':audio_id,'cache_hit':False}
  c.execute('INSERT OR REPLACE INTO audio VALUES(?,?,?,?,?,?)',(audio_id,key,request['text'],json.dumps(result),json.dumps(request),time.time()))
 return result

def history(limit=100):
 with connect() as c:rows=c.execute('SELECT * FROM audio ORDER BY created DESC LIMIT ?',(limit,)).fetchall()
 return [{'id':r['id'],'label':r['text'][:120],'text':r['text'],'created':r['created'],'settings':json.loads(r['settings']),'audio_url':'/library/audio/'+r['id']} for r in rows]
def audio_record(audio_id):
 with connect() as c:row=c.execute('SELECT result FROM audio WHERE id=?',(audio_id,)).fetchone()
 return json.loads(row['result']) if row else None

def faqs(product):
 with connect() as c:rows=c.execute('SELECT * FROM faq WHERE product=? ORDER BY updated DESC',(product,)).fetchall()
 return [{'id':r['id'],'product':r['product'],'question':r['question'],'aliases':json.loads(r['aliases']),'answer_hi':r['answer']} for r in rows]
def upsert_faq(entry):
 from .semantic import embedder,MODEL_REV
 import numpy as np
 texts=[entry['question'],*entry['aliases']]
 vectors=embedder.encode(texts)
 key=entry.get('id')
 if not key:
  with connect() as c:
   existing=c.execute('SELECT id,question FROM faq WHERE product=?',(entry['product'],)).fetchall()
  key=next((r['id'] for r in existing if normalized(r['question'])==normalized(entry['question'])),None) or uuid.uuid4().hex
 # Store separate alternatives so Hindi/English/Hinglish aliases retain their signal.
 with connect() as c:c.execute('INSERT OR REPLACE INTO faq VALUES(?,?,?,?,?,?,?,?)',(key,entry['product'],entry['question'],json.dumps(entry['aliases']),entry['answer_hi'],vectors.astype(np.float32).tobytes(),MODEL_REV,time.time()))
 return key

def search(question,product,threshold=.88,margin=.035):
 from .semantic import embedder,MODEL_REV
 import numpy as np
 with connect() as c:rows=c.execute('SELECT * FROM faq WHERE product=?',(product,)).fetchall()
 if not rows:return {'matched':False,'reason':'empty_knowledge_base'}
 exact=[]
 for row in rows:
  if normalized(question) in [normalized(t) for t in [row['question'],*json.loads(row['aliases'])]]:exact.append(row)
 if len(exact)==1:
  r=exact[0];return {'matched':True,'id':r['id'],'answer_hi':r['answer'],'question':r['question'],'score':1.,'match_type':'exact'}
 if len(exact)>1:return {'matched':False,'reason':'ambiguous','score':1.}
 q=embedder.encode([question],query=True)[0];rank=[]
 for r in rows:
  if r['model_revision']!=MODEL_REV:continue
  vectors=np.frombuffer(r['vector'],dtype=np.float32).reshape(-1,384)
  rank.append((float((vectors@q).max()),r))
 rank.sort(key=lambda p:p[0],reverse=True)
 if not rank:return {'matched':False,'reason':'index_needs_refresh'}
 score,r=rank[0];gap=score-rank[1][0] if len(rank)>1 else 1.
 if score<threshold or gap<margin:return {'matched':False,'reason':'low_confidence' if score<threshold else 'ambiguous','score':score}
 return {'matched':True,'id':r['id'],'answer_hi':r['answer'],'question':r['question'],'score':score,'match_type':'semantic'}

def keys_table(c):
 c.execute('CREATE TABLE IF NOT EXISTS api_keys(id TEXT PRIMARY KEY,label TEXT NOT NULL,product TEXT NOT NULL,digest TEXT UNIQUE NOT NULL,created REAL NOT NULL)')
def issue_key(label,product):
 import secrets
 token='ivs_'+secrets.token_urlsafe(32);key_id=uuid.uuid4().hex
 with connect() as c:
  keys_table(c);c.execute('INSERT INTO api_keys VALUES(?,?,?,?,?)',(key_id,label,product,hashlib.sha256(token.encode()).hexdigest(),time.time()))
 return {'id':key_id,'label':label,'product':product,'key':token}
def key_scope(token):
 with connect() as c:
  keys_table(c);r=c.execute('SELECT product FROM api_keys WHERE digest=?',(hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
 return r['product'] if r else None
def list_keys():
 with connect() as c:
  keys_table(c);return [dict(r) for r in c.execute('SELECT id,label,product,created FROM api_keys ORDER BY created DESC')]
def revoke_key(key_id):
 with connect() as c:keys_table(c);c.execute('DELETE FROM api_keys WHERE id=?',(key_id,))
