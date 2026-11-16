"""Integration check against a running localhost API; retains generated audio."""
import concurrent.futures
import io
import json
import time
import httpx
import soundfile as sf

BASE = 'http://127.0.0.1:8000'

def main():
    with httpx.Client(base_url=BASE, timeout=190) as client:
        health = client.get('/health')
        health.raise_for_status()
        pid = health.json()['worker_pid']
        for payload in ({'text': ''}, {'text': '   '}, {'text': 'अ' * 1001}, {'text': 'नमस्ते', 'format': 'mp3'}):
            assert client.post('/tts/generate', json=payload).status_code == 422
        def generate():
            return client.post('/tts/generate', json={'text': 'नमस्ते जी, आपका आवेदन अभी जांच में है।'})
        with concurrent.futures.ThreadPoolExecutor() as pool:
            pending = pool.submit(generate)
            deadline = time.monotonic() + 30
            while time.monotonic() < deadline:
                status = client.get('/health')
                status.raise_for_status()
                if status.json()['busy']:
                    assert client.post('/tts/generate', json={'text': 'नमस्ते'}).status_code == 429
                    break
                time.sleep(.05)
            else:
                raise AssertionError('Did not observe active inference')
            response = pending.result()
        response.raise_for_status()
        audio, rate = sf.read(io.BytesIO(response.content))
        assert rate == 24000 and len(audio) > 0
        response2 = client.post('/tts/generate', json={'text': 'जी धन्यवाद।', 'format': 'ogg'})
        response2.raise_for_status()
        assert response2.content[:4] == b'OggS'
        assert client.get('/health').json()['worker_pid'] == pid
        print(json.dumps({'health': health.json(), 'wav_bytes': len(response.content), 'ogg_bytes': len(response2.content), 'same_worker': True, 'validation': 'passed', 'concurrency': 'passed'}))

if __name__ == '__main__':
    main()
