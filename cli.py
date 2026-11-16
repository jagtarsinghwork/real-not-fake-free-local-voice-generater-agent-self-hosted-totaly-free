import argparse
import json
import logging
from app.tts_engine import TTSEngine
from app.voice_options import VOICES, TONES

def main():
    parser = argparse.ArgumentParser(description='Local Inaya Hindi/Hinglish speech')
    parser.add_argument('--text', required=True)
    parser.add_argument('--output')
    parser.add_argument('--format', choices=['wav', 'ogg'], default='wav')
    parser.add_argument('--int8', action='store_true')
    parser.add_argument('--voice', choices=list(VOICES), default='inaya')
    parser.add_argument('--tone', choices=list(TONES), default='natural')
    parser.add_argument('--speed', type=float)
    parser.add_argument('--pitch', type=float)
    parser.add_argument('--pause-ms', type=int, default=0)
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO)
    try:
        print(json.dumps(TTSEngine(args.int8).generate(args.text, args.format, args.output, voice=args.voice, tone=args.tone, speed=args.speed, pitch=args.pitch, pause_ms=args.pause_ms), ensure_ascii=False))
    except Exception as exc:
        parser.exit(1, f'TTS failed: {exc}\n')

if __name__ == '__main__':
    main()
