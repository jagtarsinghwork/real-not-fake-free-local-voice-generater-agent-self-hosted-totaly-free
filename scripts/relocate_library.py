from pathlib import Path
import sys,json
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from app import library
count=0;missing=0
with library.connect() as db:
 for row in db.execute('SELECT id,result FROM audio').fetchall():
  result=json.loads(row['result']);target=ROOT/'outputs'/Path(result['path']).name
  if target.is_file():
   result['path']=str(target);db.execute('UPDATE audio SET result=? WHERE id=?',(json.dumps(result),row['id']));count+=1
  else:missing+=1
print(f'Relocated {count} records; {missing} missing files left unchanged.')
