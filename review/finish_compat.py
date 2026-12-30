from pathlib import Path
import zipfile,json,hashlib,shutil,io
R=Path(__file__).resolve().parent;O=R/'release'
sha=lambda b:hashlib.sha256(b).hexdigest()
def replace_zip(path, transform):
 tmp=path.with_suffix('.new')
 with zipfile.ZipFile(path) as old,zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED) as new:
  transform(old,new)
 with zipfile.ZipFile(tmp) as z:assert z.testzip() is None
 tmp.replace(path)
# Add ten representative actual page images to the mobile site, same old preview URL convention.
full=O/'book-mobile-png.zip';site=O/'book-mobile-site.zip'
with zipfile.ZipFile(full) as z:
 m=json.loads(z.read('manifest.json'))
 picks=sorted(set([1,12,*[round(1+(m['pages']-1)*i/7) for i in range(8)]]))
 for c in m['chapters']:
  if len(picks)>=10:break
  if c['start'] not in picks:picks.append(c['start'])
 picks=sorted(picks[:10]);m['preview_pages']=picks
 samples={f'preview/page-{n:05d}.png':z.read(f'page-{n:05d}.png') for n in picks}
 manifest=json.dumps(m,ensure_ascii=False,indent=2).encode()
 def mobile_site(old,new):
  for p in old.namelist():
   if p=='manifest.json':b=manifest
   elif p=='index.html':
    s=old.read(p).decode();f=''.join(f'<figure><img loading="lazy" src="{n}" alt="עמוד {i}"><figcaption>עמוד {i}</figcaption></figure>' for n,i in zip(samples,picks))
    b=s.replace('</html>',f'<h2>עשר תמונות לדוגמה</h2>{f}</html>').replace('li{margin:10px 0}','li{margin:10px 0}img{max-width:100%;height:auto}').encode()
   else:b=old.read(p)
   new.writestr(p,b)
  for p,b in samples.items():new.writestr(p,b)
 replace_zip(site,mobile_site)
def full_site(old,new):
 for p in old.namelist():
  new.writestr('pages/'+p if p.endswith('.png') else p,manifest if p=='manifest.json' else old.read(p))
replace_zip(full,full_site)
# Recreate combined outputs using streamable nested ZIPs and no duplication of audio.
readme=f'תאוריית המוזיקה הפתוחה — מהדורת ביקורת v0.1.0-beta.10\nתרגום בסיוע AI; טרם הושלמה הגהה מקצועית. ספר שמע אינו כלול.\n'
# First remove old all-outputs.zip to keep scratch space and regenerate from individual verified artifacts.
p=O/'all-outputs.zip';p.unlink()
with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_STORED) as z:
 z.writestr('README.he.txt',readme)
 for n in ['book-and-annexes.zip','book-mobile.pdf','book-mobile-png.zip','book-mobile-site.zip','review-site.zip']:z.write(O/n,n)
assert zipfile.ZipFile(p).testzip() is None
# Replace only nested all-outputs in existing source bundle, preserve source files; stream large nested asset.
p=O/'everything-with-sources.zip';tmp=p.with_suffix('.new')
with zipfile.ZipFile(p) as old,zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED) as new:
 for n in old.namelist():
  if n=='all-outputs.zip':new.write(O/n,n)
  else:new.writestr(n,old.read(n))
p.unlink();tmp.replace(p)
assert zipfile.ZipFile(p).testzip() is None
m=json.loads((O/'release-manifest.json').read_text());m['assets']=[]
for p in sorted(O.iterdir()):
 if p.name=='release-manifest.json' or not p.is_file():continue
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1024*1024):h.update(b)
 m['assets'].append({'name':p.name,'bytes':p.stat().st_size,'sha256':h.hexdigest()})
(O/'release-manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2))
print('Compatibility packs updated; ten mobile previews and pages/ prefix')
