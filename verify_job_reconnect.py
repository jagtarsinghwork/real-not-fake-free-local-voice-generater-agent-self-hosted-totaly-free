"""Verify reconnect/idempotency against the running local API."""
import hashlib
import time
import uuid
import httpx

base='http://127.0.0.1:8000'
with httpx.Client(base_url=base,timeout=10) as c:
    for _ in range(40):
        try:
            if c.get('/health').status_code==200: break
        except httpx.ConnectError: pass
        time.sleep(1)
    else: raise RuntimeError('Server unavailable')
    key=str(uuid.uuid4())
    payload={'text':'नमस्ते जी, मैं आपकी मदद के लिए यहाँ हूँ। कृपया अपना सवाल बताइए।','voice':'inaya'}
    r=c.put(f'/tts/jobs/{key}',json=payload);assert r.status_code==202,r.text
    # Repeating the same submission must reuse the original job.
    r=c.put(f'/tts/jobs/{key}',json=payload);assert r.status_code==202 and r.json()['id']==key
    assert c.put(f'/tts/jobs/{key}',json={'text':'अलग टेक्स्ट'}).status_code==409
# Simulate closing the original connection/tab while inference continues.
with httpx.Client(base_url=base,timeout=10) as c:
    for _ in range(60):
        r=c.get(f'/tts/jobs/{key}');r.raise_for_status();state=r.json()
        if state['status']=='completed':break
        assert state['status']!='failed',state
        time.sleep(.2)
    else:raise RuntimeError('Generation did not complete')
    audio=c.get(state['audio_url']);audio.raise_for_status();assert audio.content[:4]==b'RIFF'
    repeated=c.get(state['audio_url']);repeated.raise_for_status()
    assert hashlib.sha256(audio.content).digest()==hashlib.sha256(repeated.content).digest()
    assert state['progress']['percent']==100
    assert c.get('/health').json()['busy'] is False
    assert 'Reconnect to my take' in c.get('/').text
    print('PASS: disconnected client recovery, idempotent submission, mismatched-ID rejection, repeated audio retrieval, 100% completion; bytes:',len(audio.content))
