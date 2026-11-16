"""Bounded plain-text extraction. Never executes document instructions or fetches links."""
import io,json,sys
from pathlib import Path
MAX_BYTES=5*1024*1024
MAX_CHARS=100000

def extract(data:bytes,filename:str):
 if len(data)>MAX_BYTES:raise ValueError('Maximum file size is 5 MB')
 suffix=Path(filename).suffix.lower()
 if suffix=='.pdf':
  if not data.startswith(b'%PDF-'):raise ValueError('This does not look like a PDF')
  from pypdf import PdfReader
  reader=PdfReader(io.BytesIO(data))
  if reader.is_encrypted:raise ValueError('Password-protected PDFs are not supported')
  if len(reader.pages)>50:raise ValueError('Use a PDF with at most 50 pages')
  parts=[];count=0
  for page in reader.pages:
   text=page.extract_text() or '';count+=len(text)
   if count>MAX_CHARS:raise ValueError('Extracted text exceeds 100,000 characters; split the document')
   parts.append(text)
  text='\n\n'.join(parts)
 elif suffix in ('.md','.markdown','.txt'):
  try:text=data.decode('utf-8-sig')
  except UnicodeDecodeError as exc:raise ValueError('Save the document as UTF-8 text') from exc
 else:raise ValueError('Supported formats: PDF, Markdown (.md), and UTF-8 text (.txt)')
 if len(text)>MAX_CHARS:raise ValueError('Text exceeds 100,000 characters; split the document')
 if not text.strip():raise ValueError('No text found. Scanned/image PDFs need OCR first; OCR is not included')
 if '\x00' in text:raise ValueError('Binary content is not accepted as text')
 return {'filename':Path(filename).name[:240],'text':text.strip(),'characters':len(text.strip()),'requires_review':True}

if __name__=='__main__':
 try:
  import resource
  resource.setrlimit(resource.RLIMIT_CPU,(20,20))
  if sys.platform.startswith('linux'):resource.setrlimit(resource.RLIMIT_AS,(768*1024*1024,768*1024*1024))
  result=extract(sys.stdin.buffer.read(MAX_BYTES+1),sys.argv[1])
  print(json.dumps(result,ensure_ascii=False))
 except Exception as exc:
  print(json.dumps({'error':str(exc) if isinstance(exc,ValueError) else 'Could not read this document. Try exporting it as text.'}));sys.exit(1)
