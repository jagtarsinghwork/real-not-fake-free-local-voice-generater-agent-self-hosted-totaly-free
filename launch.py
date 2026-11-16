"""Double-click launcher: start the local API and open its UI once ready."""
import subprocess
import time
import urllib.request
import json
import webbrowser
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
URL = 'http://127.0.0.1:8000'

def healthy():
    try:
        with urllib.request.urlopen(URL + '/health', timeout=2) as response:
            return json.load(response).get('voice') == 'Inaya'
    except Exception:
        return False

def main():
    if healthy():
        webbrowser.open(URL)
        print('HAV-VOICE-GENERATER-TESTER-FOR-R&D is already running. Open ' + URL)
        return
    print('Starting HAV-VOICE-GENERATER-TESTER-FOR-R&D. Loading Inaya can take a minute…', flush=True)
    process = subprocess.Popen([sys.executable, '-m', 'uvicorn', 'app.api:app', '--host', '127.0.0.1', '--port', '8000', '--workers', '1', '--no-proxy-headers'], cwd=ROOT)
    try:
        for _ in range(120):
            if process.poll() is not None:
                raise RuntimeError('Service could not start. See the error above.')
            if healthy():
                webbrowser.open(URL)
                print('Ready: ' + URL + '\nKeep this window open. Press Control-C to stop.', flush=True)
                process.wait()
                return
            time.sleep(1)
        raise RuntimeError('Model startup timed out. Please try again.')
    except KeyboardInterrupt:
        pass
    except Exception as exc:
        print(exc)
        input('Press Enter to close.')
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()

if __name__ == '__main__':
    main()
