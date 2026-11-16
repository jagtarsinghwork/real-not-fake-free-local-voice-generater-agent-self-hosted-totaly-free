#!/usr/bin/env python3
"""Project-local bootstrap, not a setuptools package. Run with Python 3.11."""
import argparse,hashlib,json,platform,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent

def model_files(profile):
    manifest=json.loads((ROOT/'model_manifest.json').read_text());rev=manifest['revision']
    for row in manifest['files']:
        name=row['path']
        if name in ('config.yaml','model.safetensors','tokenizer.model','voices/inaya.safetensors','speak.py','LICENSE.md') or name.startswith('normalizer/'):
            yield ROOT/'indus-pocket-tts'/name,f'https://huggingface.co/Indus-Labs/indus-pocket-tts/resolve/{rev}/{name}',row['sha256']
    sem=json.loads((ROOT/'semantic_model_manifest.json').read_text())
    for row in sem['files']:
        rel=Path(row['path']).relative_to('models/semantic').as_posix()
        yield ROOT/row['path'],f'https://huggingface.co/{sem["source"]}/resolve/{sem["revision"]}/{rel}',row['sha256']
    if profile=='full':
        from download_kokoro import FILES
        for name,sha in FILES.items():
            yield ROOT/'models/kokoro'/name,f'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/{name}?download=1',sha
        clone=json.loads((ROOT/'experiments/voice_clone/model_manifest.json').read_text())
        for row in clone['files']:
            yield ROOT/'models/chatterbox'/row['file'],f'https://huggingface.co/{clone["repository"]}/resolve/{clone["revision"]}/{row["file"]}',row['sha256']

def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(args):
    print('+ '+' '.join(map(str,args)),flush=True);subprocess.run(list(map(str,args)),cwd=ROOT,check=True)
def fetch(target,url,expected,verify=False):
    if target.exists():
        if digest(target)!=expected:raise RuntimeError(f'Checksum mismatch: {target}. Existing file was NOT overwritten; move it aside before retrying.')
        print('Verified '+str(target.relative_to(ROOT)));return
    if verify:raise RuntimeError(f'Missing: {target.relative_to(ROOT)}')
    target.parent.mkdir(parents=True,exist_ok=True);part=target.with_suffix(target.suffix+'.partial')
    run(['curl','--fail','--location','--retry','3','--connect-timeout','30','--max-time','3600',url,'--output',part])
    if digest(part)!=expected:raise RuntimeError(f'Download checksum mismatch: {part}')
    part.replace(target)
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',choices=['core','full'],default='full',help='core: Indus + semantic search; full adds Kokoro + Chatterbox (default)')
    parser.add_argument('--cuda',action='store_true',help='Use CUDA 12.4 Torch wheels for the separate Linux clone environment')
    parser.add_argument('--plan',action='store_true',help='Show plan without changes or downloads')
    parser.add_argument('--verify-only',action='store_true',help='Check pinned model hashes without changes or network')
    parser.add_argument('--download-only',action='store_true',help='Only fetch/verify pinned model files')
    parser.add_argument('--skip-frontend',action='store_true')
    args=parser.parse_args();files=list(model_files(args.profile))
    if args.plan:
        print(json.dumps({'profile':args.profile,'platform':platform.system(),'cuda':args.cuda,'model_files':len(files),'destinations':[str(p.relative_to(ROOT)) for p,_,_ in files],'environments':['.venv']+(['.venv-clone'] if args.profile=='full' else []),'frontend':not args.skip_frontend,'excluded':'Priyamvada/Piper and all personal recordings; no system packages or drivers are installed'},indent=2));return
    if args.verify_only:
        for item in files:fetch(*item,verify=True)
        print('All selected model hashes verified.');return
    if sys.version_info[:2]!=(3,11):raise RuntimeError('Run this bootstrap using Python 3.11 (python3.11 setup.py).')
    if platform.system() not in ('Darwin','Linux'):raise RuntimeError('Supported bootstrap hosts: macOS and Linux. Windows: use Ubuntu/WSL separately.')
    if args.cuda and platform.system()!='Linux':raise RuntimeError('--cuda is only supported on Linux')
    required=['curl'] if args.download_only else ['curl','git','ffmpeg']+([] if args.skip_frontend else ['node','npm'])
    missing=[name for name in required if not shutil.which(name)]
    if missing:raise RuntimeError('Install these system prerequisites first: '+', '.join(missing)+'. Bootstrap does not use sudo.')
    if not args.download_only:
        if not args.skip_frontend:
            version=subprocess.check_output(['node','--version'],text=True).strip().lstrip('v');major,minor=map(int,version.split('.')[:2])
            if major<20 or (major==20 and minor<19) or major==21 or (major==22 and minor<12):raise RuntimeError('Use Node 20.19+ or Node 22.12+ (Node 22/24 LTS recommended).')
        mainpy=ROOT/'.venv/bin/python'
        if not mainpy.exists():
            run([sys.executable,'-m','venv',ROOT/'.venv'])
        if subprocess.run([mainpy,'-c','import torch'],capture_output=True).returncode:
            torch=['torch==2.6.0']+(['--index-url','https://download.pytorch.org/whl/cpu'] if platform.system()=='Linux' else [])
            run([mainpy,'-m','pip','install',*torch])
        run([mainpy,'-m','pip','install','-r','requirements-base.txt'])
        if args.profile=='full':
            run([mainpy,'-m','pip','install','kokoro-onnx==0.6.1'])
            clonepy=ROOT/'.venv-clone/bin/python'
            if not clonepy.exists():run([sys.executable,'-m','venv',ROOT/'.venv-clone'])
            index='https://download.pytorch.org/whl/cu124' if args.cuda else 'https://download.pytorch.org/whl/cpu'
            run([clonepy,'-m','pip','install','torch==2.6.0','torchaudio==2.6.0',*(['--index-url',index] if platform.system()=='Linux' else [])])
            run([clonepy,'-m','pip','install','-r','experiments/voice_clone/requirements-lock.txt'])
            run([clonepy,'-m','pip','check'])
        run([mainpy,'-m','pip','check'])
    for item in files:fetch(*item)
    for folder in ('recordings','data','outputs'): (ROOT/folder).mkdir(exist_ok=True)
    if args.profile=='full':
        for source,target in [('KOKORO-MODEL-LICENSE.txt','LICENSE-model.txt'),('KOKORO-RUNTIME-LICENSE.txt','LICENSE-runtime.txt')]:
            shutil.copyfile(ROOT/'third_party/licenses'/source,ROOT/'models/kokoro'/target)
    if not args.download_only and not args.skip_frontend:
        run(['npm','ci','--prefix','frontend']);run(['npm','run','build','--prefix','frontend'])
    print('Setup complete. No personal recordings were downloaded. Start: .venv/bin/python launch.py')
if __name__=='__main__':
    try:main()
    except (RuntimeError,subprocess.CalledProcessError) as exc:print('SETUP ERROR:',exc,file=sys.stderr);sys.exit(1)
