import io
import json
import time
from pathlib import Path
import httpx
import soundfile as sf

with httpx.Client(base_url='http://127.0.0.1:8000',timeout=190) as c:
    for _ in range(60):
        try:
            r=c.get('/health')
            if r.status_code==200: break
        except httpx.ConnectError: pass
        time.sleep(1)
    else: raise RuntimeError('Service did not start')
    pid=r.json()['worker_pid']
    assert c.get('/').status_code==200
    assert c.get('/ui.js').status_code==200
    options=c.get('/tts/options').json()
    assert len(options['voices'])==9 and len(options['tones'])==6
    for control in ({'voice':'fake'},{'tone':'fake'},{'speed':5},{'pitch':9},{'pause_ms':999}):
        assert c.post('/tts/generate',json={'text':'नमस्ते',**control}).status_code==422
    rows=[]
    for voice in options['voices']:
        payload={'text':'नमस्ते जी, आपका दिन शुभ हो। मैं आपकी मदद के लिए तैयार हूँ।','voice':voice,'tone':'sweet','speed':.96,'pitch':.4,'format':'ogg' if voice=='hf_beta' else 'wav'}
        if options['voices'][voice]['language'].startswith('en'): payload['text']='Hello, I am here to help. Have a lovely day.'
        r=c.post('/tts/generate',json=payload);r.raise_for_status()
        audio,rate=sf.read(io.BytesIO(r.content))
        assert rate==24000 and len(audio)>0
        assert r.headers['X-Voice']==voice and r.headers['X-Tone']=='sweet'
        assert c.get('/health').json()['worker_pid']==pid
        rows.append({'voice':voice,'format':payload['format'],'seconds':float(r.headers['X-Inference-Seconds']),'audio_seconds':len(audio)/rate,'bytes':len(r.content)})
        print(rows[-1],flush=True)
    Path('outputs/voice_api_verification.json').write_text(json.dumps({'worker_pid':pid,'passed':True,'results':rows},indent=2))
