from pathlib import Path
import json,hashlib,shutil,zipfile
R=Path.cwd();base=R.parent/'source';out=R/'reader';out.mkdir(exist_ok=True)
for f in json.loads((R/'input-paths.json').read_text()):
 p=base/f['path'];b=p.read_bytes();assert hashlib.sha256(b).hexdigest()==f['sha256'],f['path']
 q=out/f['path'];q.parent.mkdir(parents=True,exist_ok=True);q.write_bytes(b)
shutil.copyfile(R/'public_export.py',out/'scripts/export_book_private.py')
with zipfile.ZipFile(R/'source.zip','w',zipfile.ZIP_DEFLATED) as z:
 for p in sorted(out.rglob('*')):
  if p.is_file():z.write(p,p.relative_to(out))
