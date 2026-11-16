"""Opaque IDs for project recordings; never accept arbitrary file paths."""
import hashlib
from .config import ROOT
AUDIO = {'.mp3', '.wav', '.m4a', '.flac', '.ogg', '.aac'}
DEFAULT = 'recommended-01'
def catalog():
    rows = []
    recommended = ROOT / 'outputs/recording_audit/reference_candidates/candidate_01.wav'
    if recommended.is_file():
        rows.append({'id': DEFAULT, 'label': 'Komal · tested reference (recommended)', 'path': recommended})
    base = (ROOT / 'recordings').resolve()
    for path in sorted(base.rglob('*')):
        if path.suffix.lower() not in AUDIO or not path.is_file() or not path.resolve().is_relative_to(base):
            continue
        relative = path.relative_to(base).as_posix()
        rows.append({'id': hashlib.sha256(relative.encode()).hexdigest()[:24], 'label': relative, 'path': path.resolve()})
    return rows

def resolve(reference_id):
    for row in catalog():
        if row['id'] == reference_id:
            return row['path']
    raise ValueError('Recording not found; refresh recordings and select again')
