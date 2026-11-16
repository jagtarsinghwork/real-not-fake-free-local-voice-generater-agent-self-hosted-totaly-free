import unittest
from unittest.mock import patch
from pydantic import ValidationError
from app.api import Request, Service
from app.voice_options import VOICES, available_voices
from app.references import resolve
from app.library import cache_key

class NamedVoicesTest(unittest.TestCase):
    def test_named_references_and_routing(self):
        keys=[]
        for name in ('meera','tara','kavya','naina','riya'):
            with self.subTest(voice=name):
                request=Request(text='नमस्ते।',voice=name,reference_id='recommended-01')
                self.assertEqual(resolve(request.reference_id).name,name.title()+'.wav')
                self.assertIn(name,available_voices())
                data=request.model_dump()
                service=object.__new__(Service)
                with patch.object(Service,'generate_clone',return_value={'result':'clone'}) as clone:
                    self.assertEqual(service._generate(data),{'result':'clone'})
                    clone.assert_called_once_with(data)
                keys.append(cache_key(data))
                self.assertNotEqual(cache_key(data),cache_key({**data,'expression':.7}))
                with self.assertRaises(ValidationError):Request(text='अ'*701,voice=name)
        self.assertEqual(len(set(keys)),5)
    def test_existing_voices(self):
        self.assertEqual(Request(text='नमस्ते',voice='komal').reference_id,'recommended-01')
        self.assertEqual(Request(text='अ'*701,voice='inaya').voice,'inaya')

if __name__=='__main__':unittest.main()
