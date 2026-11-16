"""Real speakers and conservative post-processing presets; no emotion-model claims."""
VOICES = {
    'komal': {'label': 'Komal / Custom reference', 'engine': 'Chatterbox', 'language': 'hi', 'note': 'Hindi reference cloning · slower · up to 700 characters per take'},
    'inaya': {'label': 'Inaya', 'engine': 'Indus', 'language': 'hi', 'note': 'Fast default · Hindi / Hinglish'},
    'hf_alpha': {'label': 'Alpha', 'engine': 'Kokoro', 'language': 'hi', 'note': 'Slower alternative · Hindi · experimental'},
    'hf_beta': {'label': 'Beta', 'engine': 'Kokoro', 'language': 'hi', 'note': 'Slower alternative · Hindi · experimental'},
    'priyamvada': {'label': 'Priyamvada', 'engine': 'Piper', 'language': 'hi', 'note': 'Hindi · Noncommercial evaluation only (dataset CC BY-NC-SA 4.0)'},
    'af_heart': {'label': 'Heart', 'engine': 'Kokoro', 'language': 'en-us', 'note': 'Female American English · use English text'},
    'af_bella': {'label': 'Bella', 'engine': 'Kokoro', 'language': 'en-us', 'note': 'Female American English · use English text'},
    'af_nicole': {'label': 'Nicole', 'engine': 'Kokoro', 'language': 'en-us', 'note': 'Female American English · use English text'},
    'bf_emma': {'label': 'Emma', 'engine': 'Kokoro', 'language': 'en-gb', 'note': 'Female British English · use English text'},
}
# Named local reference voices share the Chatterbox inference pipeline.
import hashlib
for _name in ('Meera', 'Tara', 'Kavya', 'Naina', 'Riya'):
    VOICES[_name.lower()] = {
        'label': _name, 'engine': 'Chatterbox', 'language': 'hi',
        'note': 'Hindi / Hinglish · Chatterbox reference voice · up to 700 characters',
        'reference_id': hashlib.sha256(f'{_name}.wav'.encode()).hexdigest()[:24],
    }

def is_clone(voice):
    return VOICES.get(voice, {}).get('engine') == 'Chatterbox'

TONES = {
    'natural': {'label': 'Natural', 'speed': 1.0, 'pitch': 0.0, 'filters': [], 'note': 'Original delivery; no tone processing'},
    'sweet': {'label': 'Sweet & soft', 'speed': .96, 'pitch': .4, 'filters': ['equalizer=f=3500:t=q:w=0.7:g=-2', 'equalizer=f=250:t=q:w=0.8:g=1'], 'note': 'Slightly brighter pitch, gentler pace, softer high frequencies'},
    'warm': {'label': 'Warm', 'speed': .97, 'pitch': -.3, 'filters': ['equalizer=f=220:t=q:w=0.8:g=2', 'equalizer=f=4500:t=q:w=0.7:g=-1.5'], 'note': 'A little more low-frequency warmth'},
    'calm': {'label': 'Calm & slow', 'speed': .90, 'pitch': -.2, 'filters': ['equalizer=f=3500:t=q:w=0.8:g=-1.5'], 'note': 'Slower pacing with softened brightness'},
    'bright': {'label': 'Bright & lively', 'speed': 1.05, 'pitch': .5, 'filters': ['equalizer=f=2400:t=q:w=0.8:g=1'], 'note': 'A slightly faster, brighter sound'},
    'clear': {'label': 'Clear support', 'speed': .98, 'pitch': 0., 'filters': ['highpass=f=70', 'equalizer=f=2200:t=q:w=0.8:g=1.5'], 'note': 'Gentle presence boost for spoken messages'},
}

def commercial_restricted(voice):
    import os
    return voice == 'priyamvada' and os.getenv('TTS_COMMERCIAL','0') == '1'

def available_voices():
    from .config import ROOT
    import importlib.util
    choices={}
    for key,voice in VOICES.items():
        if commercial_restricted(key):continue
        engine=voice['engine']
        present=True
        if engine=='Piper':present=(ROOT/'models/piper/priyamvada.onnx').is_file() and importlib.util.find_spec('piper') is not None
        if engine=='Kokoro':present=all((ROOT/'models/kokoro'/p).is_file() for p in ('kokoro-v1.0.onnx','voices-v1.0.bin')) and importlib.util.find_spec('kokoro_onnx') is not None
        if engine=='Chatterbox':present=(ROOT/'.venv-clone/bin/python').is_file() and (ROOT/'models/chatterbox/t3_mtl23ls_v3.safetensors').is_file()
        if present and voice.get('reference_id'):
            from .references import resolve
            try: resolve(voice['reference_id'])
            except ValueError: present=False
        if present:choices[key]=voice
    return choices
