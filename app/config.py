from pathlib import Path
import os
ROOT = Path(__file__).resolve().parent.parent
MODEL_DIR = ROOT / 'indus-pocket-tts'
OUTPUT_DIR = ROOT / 'outputs'
MAX_TEXT = 1000
TIMEOUT = float(os.getenv('TTS_TIMEOUT', '180'))
INT8 = os.getenv('TTS_INT8', '0') == '1'
THREADS = int(os.getenv('TTS_THREADS', '1'))
