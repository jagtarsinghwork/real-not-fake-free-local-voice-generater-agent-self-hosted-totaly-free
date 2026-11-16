import io,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from pypdf.generic import DictionaryObject,NameObject,DecodedStreamObject
from app.document_import import extract,MAX_BYTES
from app import api
from test_product_api import FakeService

def pdf(text=True,encrypted=False):
 w=PdfWriter();p=w.add_blank_page(width=300,height=300)
 if text:
  font=DictionaryObject({NameObject('/Type'):NameObject('/Font'),NameObject('/Subtype'):NameObject('/Type1'),NameObject('/BaseFont'):NameObject('/Helvetica')})
  p[NameObject('/Resources')]=DictionaryObject({NameObject('/Font'):DictionaryObject({NameObject('/F1'):w._add_object(font)})})
  stream=DecodedStreamObject();stream.set_data(b'BT /F1 12 Tf 20 200 Td (Product support) Tj ET');p[NameObject('/Contents')]=w._add_object(stream)
 if encrypted:w.encrypt('private')
 out=io.BytesIO();w.write(out);return out.getvalue()

class DocumentTests(unittest.TestCase):
 def test_text_and_pdf(self):
  for name in ['facts.md','facts.txt','facts.markdown']:
   self.assertEqual(extract('नमस्ते'.encode(),name)['text'],'नमस्ते')
  self.assertIn('Product support',extract(pdf(),'facts.pdf')['text'])
 def test_reject_bad_documents(self):
  for data,name in [(b'', 'empty.txt'),(b'x','bad.pdf'),(pdf(False),'scan.pdf'),(pdf(encrypted=True),'locked.pdf'),(b'\x00','binary.txt'),(b'x','file.exe'),(b'x'*(MAX_BYTES+1),'big.txt')]:
   with self.subTest(name=name),self.assertRaises(ValueError):extract(data,name)
 def test_http_extraction_auth_and_limits(self):
  with patch.object(api,'Service',FakeService),patch.object(api,'API_KEY','test-admin'),TestClient(api.app) as c:
   self.assertEqual(c.post('/kb/extract?filename=f.md',content=b'hello').status_code,401)
   h={'Authorization':'Bearer test-admin'}
   r=c.post('/kb/extract?filename=f.pdf',content=pdf(),headers=h)
   self.assertEqual(r.status_code,200,r.text);self.assertIn('Product support',r.json()['text'])
   self.assertEqual(c.post('/kb/extract?filename=f.md',content=b'x'*(MAX_BYTES+1),headers=h).status_code,413)
   self.assertEqual(c.post('/kb/extract?filename=f.exe',content=b'x',headers=h).status_code,422)
   self.assertEqual(c.get('/legal/privacy.html').status_code,200)
   self.assertIn('DRAFT',c.get('/legal/privacy.html').text)
   self.assertEqual(c.get('/legal/unknown.html').status_code,404)
 def test_commercial_voice_guard(self):
  with patch.dict('os.environ',{'TTS_COMMERCIAL':'1'}):
   from app.voice_options import available_voices
   self.assertNotIn('priyamvada',available_voices())
   with self.assertRaises(ValueError):api.Request(text='नमस्ते',voice='priyamvada')
if __name__=='__main__':unittest.main()
