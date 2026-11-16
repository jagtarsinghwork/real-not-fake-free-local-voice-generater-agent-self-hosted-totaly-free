import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
import soundfile as sf
from app.speech_tags import parse
from app.tts_engine import TTSEngine
from app.api import Request

class FixtureEngine(TTSEngine):
 def __init__(self):self.spoken=[]
 def _speak(self,text,path,voice,activity):
  self.spoken.append(text)
  sf.write(path,.2*np.sin(2*np.pi*440*np.arange(24000)/24000),24000)
  activity(token_delta=1,chunk_delta=1)

class TagsTests(unittest.TestCase):
 def test_reject_unsupported_and_limits(self):
  for text in ['[cough] नमस्ते','[angry] नमस्ते','[speed:3] hi','[pause:2001ms] hi','[volume:6] hi','[pitch:nan] hi','[pause]','hi [broken','hi ]','[pause:2000ms]'*6+'hi']:
   with self.subTest(text=text),self.assertRaises(ValueError):Request(text=text)
 def test_state_and_reset(self):
  s=parse('[softly][slowly] one [pause:500ms] two [reset] three')
  self.assertEqual(s[0].settings,{'volume_db':-6.,'speed':.85})
  self.assertEqual(s[1].pause_ms,500)
  self.assertEqual(s[2].settings,s[0].settings)
  self.assertEqual(s[3].settings,{})
 def test_render_pause_gain_and_model_inputs(self):
  with tempfile.TemporaryDirectory() as d:
   e=FixtureEngine();p=Path(d)/'out.wav'
   result=e.generate('[softly] नमस्ते [pause:500ms] [reset] जी',output=p,voice='komal')
   a,sr=sf.read(p)
   self.assertEqual(e.spoken,['नमस्ते','जी'])
   self.assertEqual(sr,24000);self.assertEqual(len(a),60000)
   self.assertTrue(np.all(a[24000:36000]==0))
   self.assertAlmostEqual(np.max(np.abs(a[:24000]))/np.max(np.abs(a[36000:])),10**(-6/20),places=3)
   self.assertEqual(result['input_tokens'],2)
   with self.assertRaises(FileExistsError):e.generate('[pause] hi',output=p)
 def test_speed_pitch_echo_and_ogg(self):
  with tempfile.TemporaryDirectory() as d:
   for text in ['[slowly] hi','[quickly] hi','[pitch:1] hi','[echoing] hi']:
    p=Path(d)/(str(len(list(Path(d).iterdir())))+'.ogg')
    r=FixtureEngine().generate(text,format='ogg',output=p)
    self.assertGreater(p.stat().st_size,100)
    self.assertGreater(r['duration'],.5)
 def test_failure_cleans_output(self):
  with tempfile.TemporaryDirectory() as d:
   e=FixtureEngine();p=Path(d)/'fail.wav'
   with patch.object(e,'_speak',side_effect=RuntimeError('test')):
    with self.assertRaises(RuntimeError):e.generate('[softly] hi',output=p)
   self.assertFalse(p.exists());self.assertEqual(list(Path(d).iterdir()),[])

if __name__=='__main__':unittest.main()
