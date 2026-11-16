"""Download and SHA-256 verify the documented Kokoro ONNX release."""
import hashlib
import subprocess
from pathlib import Path

ROOT=Path(__file__).resolve().parent/'models'/'kokoro'
FILES={
 'kokoro-v1.0.onnx':'beb0d1848dee9a49da392cc3df26958d46cfa35d321edf434f52949153f0df3a',
 'voices-v1.0.bin':'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d',
}
def digest(path):
 with path.open('rb') as file: return hashlib.file_digest(file,'sha256').hexdigest()
def main():
 ROOT.mkdir(parents=True,exist_ok=True)
 for name,expected in FILES.items():
  target=ROOT/name
  if target.exists():
   if digest(target)!=expected: raise RuntimeError(f'{name}: checksum mismatch; move aside the file before retrying')
   print(f'{name}: verified');continue
  part=ROOT/(name+'.download')
  subprocess.run(['curl','-fL','--retry','3','--connect-timeout','30','--max-time','1800',f'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.1/{name}?download=1','-o',str(part)],check=True)
  if digest(part)!=expected: raise RuntimeError(f'{name}: checksum mismatch')
  part.replace(target)
  print(f'{name}: downloaded and verified')
if __name__=='__main__':main()
