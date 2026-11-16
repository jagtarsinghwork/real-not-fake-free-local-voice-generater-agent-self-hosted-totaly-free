import tempfile,unittest
from pathlib import Path
import numpy as np
import soundfile as sf
from pydantic import ValidationError
from app.api import Request
from app.delivery import sentence_parts,gap_schedule
from app.tts_engine import TTSEngine
class FakeEngine(TTSEngine):
 def __init__(self): pass
 def _speak(self,text,path,voice,activity):
  sf.write(path,np.ones(2400)*.1,24000)
  activity(chunk_delta=1)
class DeliveryTests(unittest.TestCase):
 def test_boundaries_and_repeatable_variety(self):
  parts=sentence_parts('नमस्ते।आप कैसे हैं? बहुत अच्छा! फिर मिलेंगे।')
  self.assertEqual(len(parts),4)
  gaps=gap_schedule(parts,42)
  self.assertEqual(gaps,gap_schedule(parts,42))
  self.assertGreater(len(set(gaps)),1)
  self.assertTrue(180<=gaps[1]<=340)
 def test_rendered_gaps_and_legacy_fixed_pause(self):
  with tempfile.TemporaryDirectory() as d:
   for mode in ('fixed','adaptive'):
    result=FakeEngine().generate('नमस्ते। कैसे हैं?',output=Path(d)/(mode+'.wav'),pause_ms=150,pause_mode=mode)
    gaps=result['applied_gaps_ms']
    self.assertAlmostEqual(result['duration'],.2+sum(gaps)/1000,places=4)
    if mode=='fixed':self.assertEqual(gaps,[150])
 def test_reject_invalid_new_controls(self):
  for values in ({'temperature':2},{'cfg_weight':0},{'seed':-1},{'pause_mode':'fake'},{'room':'fake'}):
   with self.assertRaises(ValidationError):Request(text='नमस्ते',**values)
if __name__=='__main__':unittest.main()
