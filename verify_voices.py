"""Actual synthesis checks; outputs retained for listening comparisons."""
import json
import argparse
import numpy as np
import soundfile as sf
from app.tts_engine import TTSEngine
from app.voice_options import TONES
from app.config import OUTPUT_DIR

def main():
    p=argparse.ArgumentParser();p.add_argument('--kokoro',action='store_true');args=p.parse_args()
    engine=TTSEngine()
    text='नमस्ते जी, मैं आपकी मदद के लिए यहाँ हूँ। आराम से बताइए, आपको किस चीज़ में मदद चाहिए?'
    cases = ([dict(voice=v,tone=t) for v in ('hf_alpha','hf_beta') for t in ('natural','sweet')] if args.kokoro else [dict(tone=t) for t in TONES] + [dict(tone='natural',speed=.8,pitch=-2,pause_ms=300),dict(tone='bright',speed=1.2,pitch=2,format='ogg')])
    rows=[]
    for case in cases:
        result=engine.generate(text,**case)
        data,rate=sf.read(result['path'])
        assert rate==24000 and len(data)>1000 and np.isfinite(data).all() and np.max(np.abs(data))>0
        result['peak']=float(np.max(np.abs(data)));rows.append(result)
        print(json.dumps(result),flush=True)
    (OUTPUT_DIR / ('voice_tests_kokoro.json' if args.kokoro else 'voice_tests_indus.json')).write_text(json.dumps(rows,indent=2))

if __name__=='__main__': main()
