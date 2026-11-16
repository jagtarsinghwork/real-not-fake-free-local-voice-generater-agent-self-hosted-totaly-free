"""Offline Hindi reference-cloning test using the user-authorized Komal recording."""
import os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
os.environ['HF_HOME']=str(ROOT/'models/hf-cache')
os.environ['HF_HUB_OFFLINE']='1'
os.environ['PKUSEG_HOME']=str(ROOT/'models/pkuseg')
os.environ['NUMBA_CACHE_DIR']=str(ROOT/'models/numba-cache')
os.environ['PYTORCH_ENABLE_MPS_FALLBACK']='1'
import time,json,resource
import numpy as np
import soundfile as sf
import torch
from chatterbox.mtl_tts import ChatterboxMultilingualTTS
from chatterbox.models.tokenizers.tokenizer import ChineseCangjieConverter
# This experiment accepts Hindi only. Avoid unrelated Chinese automatic downloads.
ChineseCangjieConverter._init_segmenter = lambda self: None
ChineseCangjieConverter._load_cangjie_mapping = lambda self, model_dir=None: None
out=ROOT/'outputs/recording_audit';out.mkdir(exist_ok=True,parents=True)
torch.set_num_threads(2)
torch.manual_seed(42)
device='mps' if torch.backends.mps.is_available() else 'cpu'
start=time.perf_counter()
model=ChatterboxMultilingualTTS.from_local(ROOT/'models/chatterbox',device=device,t3_model='v3')
loaded=time.perf_counter()
text='नमस्ते। आज आपका दिन कैसा रहा?'
with torch.inference_mode():
 audio=model.generate(text,language_id='hi',audio_prompt_path=str(out/'reference_candidates/candidate_01.wav'),exaggeration=0.4,cfg_weight=0.5)
x=audio.detach().cpu().numpy().squeeze()
assert x.size>0 and np.isfinite(x).all() and np.max(np.abs(x))>0
sf.write(out/'komal_hindi_preview.wav',x,model.sr,subtype='PCM_16')
stats={'device':device,'load_seconds':loaded-start,'generate_seconds':time.perf_counter()-loaded,'audio_seconds':len(x)/model.sr,'sample_rate':model.sr,'peak_process_memory_gib':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024**3,'reference':'candidate_01.wav; user reports Komal authorized voice use','text':text}
(out/'komal_test.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2))
print(json.dumps(stats,ensure_ascii=False,indent=2),flush=True)
