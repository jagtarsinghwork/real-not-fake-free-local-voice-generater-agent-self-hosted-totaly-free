import unittest
from unittest.mock import patch
from pydantic import ValidationError
from app.api import Request
from app.voice_options import VOICES, TONES
from app.tts_engine import TTSEngine

class VoiceControls(unittest.TestCase):
    def test_old_requests_keep_original_delivery(self):
        request=Request(text='नमस्ते')
        self.assertEqual((request.voice,request.tone,request.speed,request.pitch,request.pause_ms),('inaya','natural',None,None,0))

    def test_reject_unknown_and_out_of_range_controls(self):
        for values in ({'voice':'fake'},{'tone':'whisper'},{'speed':.79},{'speed':1.21},{'pitch':-2.1},{'pitch':2.1},{'pause_ms':-1},{'pause_ms':401},{'speed':float('nan')}):
            with self.subTest(values=values),self.assertRaises(ValidationError):
                Request(text='नमस्ते',**values)

    @patch("app.api.resolve")
    def test_every_catalog_option_is_accepted(self, mock_reference):
        for voice in VOICES:
            for tone in TONES:
                Request(text='Hello' if VOICES[voice]['language'].startswith('en') else 'नमस्ते',voice=voice,tone=tone)

    def test_custom_voice_rejects_unsafe_or_invalid_reference_controls(self):
        for values in ({'reference_id':'../../etc/passwd'}, {'reference_start':-1}, {'expression':1.1}, {'text':'अ'*701}):
            payload={'text':'नमस्ते','voice':'komal',**values}
            with self.subTest(values=values),self.assertRaises(ValidationError):
                Request(**payload)

    def test_english_voice_rejects_hindi_text(self):
        with self.assertRaises(ValidationError):
            Request(text='नमस्ते', voice='af_heart')

    def test_engine_rejects_bad_controls_before_writing(self):
        engine=TTSEngine.__new__(TTSEngine)
        for values in ({'voice':'fake'},{'tone':'unknown'},{'speed':0},{'pitch':float('inf')},{'pause_ms':999}):
            with self.subTest(values=values),self.assertRaises(ValueError):
                engine.generate('नमस्ते',**values)

if __name__=='__main__': unittest.main()
