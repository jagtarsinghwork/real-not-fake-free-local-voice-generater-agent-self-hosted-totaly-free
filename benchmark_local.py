import argparse
import json
import platform
import time
import psutil
from app.tts_engine import TTSEngine
from app.config import OUTPUT_DIR

TEXTS = {
 'hindi_female': 'नमस्ते जी, मैं आपकी एआई असिस्टेंट हूँ। बताइए, आज मैं आपकी क्या मदद कर सकती हूँ?',
 'customer_support': 'जी नमस्ते, आपका मैसेज मिल गया है। मैंने आपकी डिटेल्स चेक कर ली हैं। अभी आपका काम प्रोसेस में है। जैसे ही कोई अपडेट आएगा, मैं आपको बता दूँगी।',
 'hinglish_female': 'नमस्ते जी, आपका application अभी under review है। हमारी team आपकी details verify कर रही है। जैसे ही status update होगा, हम आपको inform कर देंगे।',
}

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--int8', action='store_true')
    args = parser.parse_args()
    mode = 'int8' if args.int8 else 'standard'
    start = time.perf_counter()
    engine = TTSEngine(args.int8)
    init = time.perf_counter()-start
    rows = []
    prompts = [('first', 'नमस्ते जी, आप कैसे हैं?')]
    for i in range(3):
        prompts += [(f'short_warm_{i+1}', 'नमस्ते जी, आप कैसे हैं?'), (f'long_warm_{i+1}', TEXTS['customer_support'])]
    if not args.int8:
        prompts += list(TEXTS.items())
    for label, text in prompts:
        output = OUTPUT_DIR / (f'{label}.wav' if label in TEXTS else f'{mode}_{label}.wav')
        result = engine.generate(text, output=output)
        result.update(label=label, rss_mib=psutil.Process().memory_info().rss/1024**2)
        rows.append(result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
    data = dict(mode=mode, initialization_seconds=init, model_load_seconds=engine.load_seconds, platform=platform.platform(), rows=rows)
    (OUTPUT_DIR / f'benchmark_{mode}.json').write_text(json.dumps(data, indent=2), encoding='utf-8')

if __name__ == '__main__':
    main()
