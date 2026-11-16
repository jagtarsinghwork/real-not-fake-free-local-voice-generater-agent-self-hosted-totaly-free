"""Download the entire pinned official repository using HTTPS, no inference services."""
import concurrent.futures
import json
import subprocess
from pathlib import Path

REVISION = '39899d3c1dcda47a7ef167cd222419feb86abeb9'
ROOT = Path(__file__).resolve().parent / 'indus-pocket-tts'

def main():
    metadata = json.loads(subprocess.check_output(['curl', '-fsSL', '--max-time', '60', 'https://huggingface.co/api/models/Indus-Labs/indus-pocket-tts']))
    if metadata['sha'] != REVISION:
        raise RuntimeError('Upstream revision changed; review before downloading')
    ROOT.mkdir(exist_ok=True)
    def fetch(item):
        name = item['rfilename']
        target = ROOT / name
        if target.exists():
            print(f'{name}: already downloaded', flush=True)
            return
        target.parent.mkdir(parents=True, exist_ok=True)
        temporary = target.with_name(target.name + '.download')
        subprocess.run(['curl', '-fL', '--retry', '3', '--connect-timeout', '30', '--max-time', '1800', '-sS', f'https://huggingface.co/Indus-Labs/indus-pocket-tts/resolve/{REVISION}/{name}', '-o', str(temporary)], check=True)
        temporary.replace(target)
        print(f'{name}: {target.stat().st_size} bytes', flush=True)
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        list(pool.map(fetch, metadata['siblings']))
    (ROOT / 'download_revision.json').write_text(json.dumps(metadata, indent=2))

if __name__ == '__main__':
    main()
