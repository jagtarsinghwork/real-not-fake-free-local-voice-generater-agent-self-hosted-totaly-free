"""One isolated Chatterbox job. JSONL progress on stdout; logs on stderr."""
import contextlib,json,os,sys,tempfile,subprocess
from pathlib import Path
from .config import ROOT, OUTPUT_DIR
os.environ.setdefault('PYTORCH_MPS_HIGH_WATERMARK_RATIO','0.5')
os.environ.setdefault('PYTORCH_MPS_LOW_WATERMARK_RATIO','0.4')
os.environ.update(HF_HOME=str(ROOT/'models/hf-cache'), HF_HUB_OFFLINE='1', PKUSEG_HOME=str(ROOT/'models/pkuseg'), NUMBA_CACHE_DIR=str(ROOT/'models/numba-cache'), PYTORCH_ENABLE_MPS_FALLBACK='1')

def emit(value):
    print(json.dumps(value), flush=True)

def main():
    request=json.loads(sys.stdin.readline())
    from .references import resolve
    reference=resolve(request.pop('reference_id'))
    start=request.pop('reference_start')
    expression=request.pop('expression')
    cfg_weight=request.pop('cfg_weight')
    temperature=request.pop('temperature')
    from .tts_engine import TTSEngine
    import soundfile as sf
    import numpy as np
    from .delivery import bounded_chunks
    import torch
    from chatterbox.mtl_tts import ChatterboxMultilingualTTS, punc_norm
    from chatterbox.models.tokenizers.tokenizer import ChineseCangjieConverter
    ChineseCangjieConverter._init_segmenter=lambda self:None
    ChineseCangjieConverter._load_cangjie_mapping=lambda self,model_dir=None:None
    torch.set_num_threads(2)
    torch.manual_seed(request['seed'])
    model=None
    device=os.getenv('TTS_CLONE_DEVICE','auto')
    if device == 'auto': device='cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu'
    if device not in ('cuda','mps','cpu'): raise ValueError('Invalid TTS_CLONE_DEVICE')
    class CloneEngine(TTSEngine):
        def __init__(self): pass
        def _speak(self,text,path,voice,activity):
            nonlocal model
            if model is None:
                progress(15,'Loading Chatterbox voice model',input_tokens=0,audio_chunks=0,token_kind='text')
                model=ChatterboxMultilingualTTS.from_local(ROOT/'models/chatterbox',device=device,t3_model='v3')
                model.prepare_conditionals(str(clip),exaggeration=expression)
            progress(25,'Generating with selected reference',input_tokens=0,audio_chunks=0,token_kind='text')
            activity(token_delta=len(model.tokenizer.encode(punc_norm(text),language_id='hi')))
            pieces=[]
            parts=bounded_chunks(text,limit=max(40,min(220,int(os.getenv('TTS_CLONE_CHUNK_CHARS','100')))))
            for index,part in enumerate(parts):
                progress(25+round(45*index/len(parts)),'Generating segment '+str(index+1)+' / '+str(len(parts)),input_tokens=len(model.tokenizer.encode(punc_norm(text),language_id='hi')),audio_chunks=len(pieces),token_kind='text')
                with torch.inference_mode():
                    audio=model.generate(part,language_id='hi',audio_prompt_path=None,exaggeration=expression,cfg_weight=cfg_weight,temperature=temperature)
                pieces.append(audio.detach().cpu().numpy().squeeze())
                activity(chunk_delta=1)
                del audio
                if device=='mps': torch.mps.empty_cache()
                elif device=='cuda': torch.cuda.empty_cache()
            sf.write(path,np.concatenate(pieces),model.sr,subtype='PCM_16')
    highest = [0]
    def progress(percent,stage,**metrics):
        # Stage estimates only; this engine does not expose live output-token counts.
        highest[0]=max(highest[0],percent)
        percent=highest[0]
        metrics['token_kind']='text'
        with contextlib.redirect_stdout(protocol): emit({'progress':dict(percent=percent,stage=stage,**metrics)})
    protocol=sys.stdout
    OUTPUT_DIR.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.clone-',dir=OUTPUT_DIR) as tmp:
        clip=Path(tmp)/'reference.wav'
        subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-ss',str(start),'-i',str(reference),'-t','10','-ar','24000','-ac','1',str(clip)],check=True,timeout=30)
        info=sf.info(clip)
        if info.duration<3: raise ValueError('Choose a recording/start position with at least 3 seconds of speech remaining')
        with contextlib.redirect_stdout(sys.stderr):
            result=CloneEngine().generate(**request,progress=progress)
        result['token_kind']='text'
        result['device']=device
        if device=='cuda': result['peak_cuda_allocated_bytes']=torch.cuda.max_memory_allocated()
        emit({'result':result})

if __name__=='__main__':
    try: main()
    except Exception as exc:
        import traceback
        traceback.print_exc(file=sys.stderr)
        emit({'error':str(exc) if isinstance(exc,ValueError) else 'GPU memory exhausted. Set TTS_CLONE_DEVICE=cpu and restart, or benchmark a smaller workload.' if 'out of memory' in str(exc).lower() else 'Custom voice generation failed; try a shorter text or another recording'})
        sys.exit(1)
