"""Explicit DSP controls, not model emotion or vocalization prompts."""
import re
from dataclasses import dataclass

@dataclass
class Segment:
    text: str = ''
    pause_ms: int = 0
    settings: dict = None

PRESETS = {
    'slowly': {'speed': .85}, 'quickly': {'speed': 1.15},
    'softly': {'volume_db': -6.0}, 'normal volume': {'volume_db': 0.0},
    'echoing': {'room': 'subtle'}, 'dry': {'room': 'dry'},
}

def parse(text):
    state = {}; segments = []; cursor = 0; silence = 0
    for match in re.finditer(r'\[([^\[\]]*)\]', text):
        before = text[cursor:match.start()]
        if '[' in before or ']' in before: raise ValueError('Malformed speech tag')
        if before.strip(): segments.append(Segment(text=before.strip(), settings=dict(state)))
        tag = match.group(1).strip().lower()
        if tag == 'reset': state = {}
        elif tag in PRESETS: state.update(PRESETS[tag])
        elif tag == 'pause' or re.fullmatch(r'pause:\d+ms', tag):
            ms = 300 if tag == 'pause' else int(tag[6:-2])
            if not 0 <= ms <= 2000: raise ValueError('Tag pause must be 0–2000 ms')
            silence += ms
            segments.append(Segment(pause_ms=ms, settings={}))
        elif ':' in tag:
            name, value = tag.split(':', 1)
            bounds = {'speed': (.8, 1.2), 'pitch': (-2, 2), 'volume': (-18, 0)}
            if name not in bounds: raise ValueError(f'Unsupported speech tag: [{tag}]')
            if not re.fullmatch(r'[+-]?\d+(?:\.\d+)?', value): raise ValueError(f'Invalid numeric tag: [{tag}]')
            number = float(value); low, high = bounds[name]
            if not low <= number <= high: raise ValueError(f'{name} tag must be {low}–{high}')
            state['volume_db' if name == 'volume' else name] = number
        else: raise ValueError(f'Unsupported speech tag: [{tag}]. Coughs, emotions and character voices are not supported by this engine.')
        cursor = match.end()
    tail = text[cursor:]
    if '[' in tail or ']' in tail: raise ValueError('Malformed speech tag')
    if tail.strip(): segments.append(Segment(text=tail.strip(), settings=dict(state)))
    if not any(s.text for s in segments): raise ValueError('Include spoken text, not only tags')
    if len(segments) > 32 or silence > 10000: raise ValueError('Use at most 32 segments and 10 seconds of explicit pauses')
    return segments


def render(engine, text, target, options, progress=None):
    import tempfile, subprocess, shutil, time
    import numpy as np
    import soundfile as sf
    from pathlib import Path
    segments = parse(text)
    if not shutil.which('ffmpeg'): raise ValueError('Speech tags require FFmpeg')
    target = Path(target); target.parent.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter(); chunks = []; tokens = 0; audio_chunks = 0
    with target.open('xb'): pass
    try:
        with tempfile.TemporaryDirectory(prefix='.tags-', dir=target.parent) as directory:
            for i, segment in enumerate(segments):
                if progress: progress(10 + int(65*i/len(segments)), 'Rendering tagged speech', input_tokens=tokens, audio_chunks=audio_chunks, token_kind='text')
                if not segment.text:
                    chunks.append(np.zeros(round(24000*segment.pause_ms/1000))); continue
                settings = dict(segment.settings); gain = settings.pop('volume_db', 0)
                args = {**options, **settings, 'format': 'wav', 'output': Path(directory)/f'{i}.wav'}
                result = engine.generate(segment.text, **args)
                samples, rate = sf.read(result['path'])
                if rate != 24000 or samples.ndim != 1: raise RuntimeError('Tagged speech requires mono 24 kHz audio')
                samples *= 10 ** (gain/20)
                chunks.append(samples); tokens += result['input_tokens']; audio_chunks += result['audio_chunks']
            audio = np.concatenate(chunks)
            if not np.isfinite(audio).all() or not np.any(audio): raise RuntimeError('Invalid tagged audio')
            wav = Path(directory)/'combined.wav'; sf.write(wav, audio, 24000, subtype='PCM_16')
            if target.suffix == '.ogg':
                subprocess.run(['ffmpeg','-nostdin','-v','error','-y','-i',str(wav),'-c:a','libopus',str(target)],check=True,timeout=30)
            else: wav.replace(target)
        elapsed = time.perf_counter()-started; duration = len(audio)/24000
        if progress: progress(100,'Audio ready',input_tokens=tokens,audio_chunks=audio_chunks,token_kind='text')
        return dict(path=str(target),seconds=elapsed,duration=duration,sample_rate=24000,rtf=elapsed/duration,
                    **options,input_tokens=tokens,audio_chunks=audio_chunks,token_kind='text',
                    speech_tags=True,applied_gaps_ms=[s.pause_ms for s in segments if not s.text])
    except BaseException:
        target.unlink(missing_ok=True); raise
