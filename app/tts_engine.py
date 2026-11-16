import logging
import re
import math
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path
from .config import MODEL_DIR, OUTPUT_DIR, MAX_TEXT, THREADS, ROOT
from .voice_options import VOICES, TONES, commercial_restricted, available_voices
from .delivery import sentence_parts, gap_schedule
from .naming import audio_filename

log = logging.getLogger(__name__)

class TTSEngine:
    def __init__(self, int8=False):
        os.environ['HF_HUB_OFFLINE'] = '1'
        sys.path.insert(0, str(MODEL_DIR))
        from speak import load, synthesize
        start = time.perf_counter()
        self.model, self.voice = load(int8=int8, threads=THREADS)
        self.synthesize = synthesize
        self.kokoro = None
        self.piper = None
        self.load_seconds = time.perf_counter() - start
        OUTPUT_DIR.mkdir(exist_ok=True)
        log.info('Model loaded in %.3fs; int8=%s', self.load_seconds, int8)

    def _speak(self, text, path, voice, activity):
        if voice == 'inaya':
            from speak import normalize, stream
            from pocket_tts.data.audio import stream_audio_chunks
            normalized = normalize(text)
            activity(token_delta=int(self.model.flow_lm.conditioner.tokenizer(normalized).shape[1]))
            def monitored():
                for chunk in stream(self.model, self.voice, normalized, normalize_text=False):
                    activity(chunk_delta=1)
                    yield chunk
            stream_audio_chunks(str(path), monitored(), 24000)
        elif voice == 'priyamvada':
            import soundfile as sf
            import numpy as np
            from scipy.signal import resample_poly
            import onnxruntime as ort
            ort.disable_telemetry_events()
            from piper import PiperVoice
            from speak import normalize
            if self.piper is None:
                self.piper = PiperVoice.load(str(ROOT / 'models/piper/priyamvada.onnx'), use_cuda=False)
            normalized = normalize(text)
            pieces = []
            for chunk in self.piper.synthesize(normalized):
                pieces.append(chunk.audio_float_array)
                activity(token_delta=len(chunk.phoneme_ids), chunk_delta=1)
            if not pieces:
                raise RuntimeError('Piper produced no audio')
            audio = np.concatenate(pieces)
            if chunk.sample_rate != 24000:
                divisor = math.gcd(chunk.sample_rate, 24000)
                audio = resample_poly(audio, 24000 // divisor, chunk.sample_rate // divisor)
            sf.write(path, audio, 24000, subtype='PCM_16')
        else:
            import soundfile as sf
            if self.kokoro is None:
                import onnxruntime as ort
                ort.disable_telemetry_events()
                from kokoro_onnx import Kokoro
                options = ort.SessionOptions()
                options.intra_op_num_threads = THREADS
                options.inter_op_num_threads = 1
                session = ort.InferenceSession(str(ROOT / 'models/kokoro/kokoro-v1.0.onnx'), sess_options=options, providers=['CPUExecutionProvider'])
                self.kokoro = Kokoro.from_session(session, str(ROOT / 'models/kokoro/voices-v1.0.bin'))
            from speak import normalize
            import asyncio
            import numpy as np
            language = VOICES[voice]['language']
            normalized = normalize(text) if language == 'hi' else text.strip()
            phonemes = self.kokoro.tokenizer.phonemize(normalized, lang=language)
            activity(token_delta=len(self.kokoro.tokenizer.tokenize(phonemes, limit=None)))
            async def collect():
                chunks = []
                async for audio, rate in self.kokoro.create_stream(phonemes, voice=voice, speed=1.0, lang=language, is_phonemes=True):
                    chunks.append(audio)
                    activity(chunk_delta=1)
                if not chunks:
                    raise RuntimeError('Kokoro produced no audio chunks')
                return np.concatenate(chunks), rate
            audio, rate = asyncio.run(collect())
            sf.write(path, audio, rate, subtype='PCM_16')

    def generate(self, text, format='wav', output=None, voice='inaya', tone='natural', speed=None, pitch=None, pause_ms=0, progress=None, pause_mode="fixed", room="dry", seed=42):
        metrics = {'input_tokens': 0, 'audio_chunks': 0, 'token_kind': 'text' if voice == 'inaya' else 'phoneme'}
        phase = [0, 'Starting']
        def report(percent, stage):
            phase[:] = [percent, stage]
            if progress:
                progress(percent, stage, **metrics)
        def activity(token_delta=0, chunk_delta=0):
            metrics['input_tokens'] += token_delta
            metrics['audio_chunks'] += chunk_delta
            report(*phase)
        report(5, 'Preparing voice')
        import soundfile as sf
        import numpy as np
        if not isinstance(text, str) or not text.strip() or len(text) > MAX_TEXT:
            raise ValueError(f'Text must contain 1–{MAX_TEXT} characters and not be blank')
        if commercial_restricted(voice):raise ValueError('Priyamvada is disabled in commercial mode')
        if voice not in VOICES or tone not in TONES:
            raise ValueError('Unknown voice or tone')
        if VOICES[voice]['language'].startswith('en') and re.search(r'[\u0900-\u097f]', text):
            raise ValueError('Choose a Hindi voice for Hindi text')
        preset = TONES[tone]
        speed = preset['speed'] if speed is None else float(speed)
        pitch = preset['pitch'] if pitch is None else float(pitch)
        if not math.isfinite(speed) or not .8 <= speed <= 1.2 or not math.isfinite(pitch) or not -2 <= pitch <= 2:
            raise ValueError('Speed must be 0.8–1.2 and pitch -2–2 semitones')
        if not isinstance(pause_ms, int) or not 0 <= pause_ms <= 400:
            raise ValueError('Pause must be 0–400 milliseconds')
        if pause_mode not in ('fixed','adaptive') or room not in ('dry','subtle'):
            raise ValueError('Unknown pause or room setting')
        if not isinstance(seed,int) or not 0 <= seed <= 2147483647: raise ValueError('Invalid variation seed')
        if format not in ('wav', 'ogg'):
            raise ValueError('Format must be wav or ogg')
        processing = tone != 'natural' or speed != 1.0 or pitch != 0.0 or room != 'dry'
        if (format == 'ogg' or processing) and not shutil.which('ffmpeg'):
            raise ValueError('Audio effects and OGG output require FFmpeg')
        target = Path(output).resolve() if output else OUTPUT_DIR / audio_filename(text,format)
        if target.suffix.lower() != '.' + format:
            raise ValueError('Output extension must match format')
        target.parent.mkdir(parents=True, exist_ok=True)
        if '[' in text or ']' in text:
            from .speech_tags import render
            return render(self, text, target, dict(voice=voice,tone=tone,speed=speed,pitch=pitch,pause_ms=pause_ms,pause_mode=pause_mode,room=room,seed=seed), progress)
        # Exclusive reservation prevents overwriting existing audio.
        with target.open('xb'):
            pass
        temporary = target.parent / f'.{uuid.uuid4().hex}.wav'
        processed = target.parent / f'.{uuid.uuid4().hex}.wav'
        piece = target.parent / f'.{uuid.uuid4().hex}.wav'
        start = time.perf_counter()
        try:
            report(10, 'Generating speech')
            applied_gaps = []
            if pause_ms or pause_mode == 'adaptive':
                parts = sentence_parts(text)
                applied_gaps = gap_schedule(parts,seed) if pause_mode == 'adaptive' else [pause_ms]*max(0,len(parts)-1)
                if len(parts) > 32:
                    raise ValueError('Use at most 32 sentences with extra pauses')
                chunks = []
                for index, part in enumerate(parts):
                    self._speak(part, piece, voice, activity)
                    chunk, rate = sf.read(piece)
                    if chunks:
                        chunks.append(np.zeros(int(rate * applied_gaps[index-1] / 1000)))
                    chunks.append(chunk)
                    report(10 + round(65 * (index + 1) / len(parts)), 'Generating speech')
                sf.write(temporary, np.concatenate(chunks), rate, subtype='PCM_16')
            else:
                self._speak(text.strip(), temporary, voice, activity)
            report(80, 'Applying tone and audio settings' if processing else 'Checking audio')
            if processing:
                factor = 2 ** (pitch / 12)
                filters = []
                if pitch:
                    filters += [f'asetrate={24000 * factor:.6f}', 'aresample=24000']
                if speed != factor:
                    filters.append(f'atempo={speed / factor:.6f}')
                filters += preset['filters']
                if room == 'subtle': filters.append('aecho=0.9:1:23|41:0.035|0.02')
                filters.append('alimiter=limit=0.95:level=false:latency=true')
                subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(temporary), '-af', ','.join(filters), '-ar', '24000', '-ac', '1', str(processed)], check=True, timeout=30)
                processed.replace(temporary)
            report(90, 'Checking audio')
            samples, rate = sf.read(temporary)
            if samples.size == 0 or not np.isfinite(samples).all() or not np.any(samples):
                raise RuntimeError('Model produced empty or invalid audio')
            duration = len(samples) / rate
            report(95, 'Saving audio')
            if format == 'ogg':
                subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', str(temporary), '-c:a', 'libopus', str(target)], check=True, timeout=30)
            else:
                temporary.replace(target)
            elapsed = time.perf_counter() - start
            result = dict(path=str(target), seconds=elapsed, duration=duration, sample_rate=rate, rtf=elapsed/duration, voice=voice, tone=tone, speed=speed, pitch=pitch, pause_ms=pause_ms)
            result.update(metrics)
            result.update(pause_mode=pause_mode,applied_gaps_ms=applied_gaps,room=room,seed=seed)
            report(100, 'Audio ready')
            log.info('Generated audio: %s', result)
            return result
        except BaseException:
            target.unlink(missing_ok=True)
            raise
        finally:
            temporary.unlink(missing_ok=True)
            processed.unlink(missing_ok=True)
            piece.unlink(missing_ok=True)
