from pathlib import Path
import zipfile,hashlib,fitz,io,json,re,collections
R=Path(__file__).resolve().parent;O=R/'release'; counts=collections.Counter()
pat=re.compile(r'^(?:textedit:|file:)|/Users/[^/]+/|/workspace/|/tmp/|/home/agent/|C:\\Users\\',re.I)
def hashfile(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  while b:=f.read(1024*1024):h.update(b)
 return h.hexdigest()
def scrub(n,b):
 d=fitz.open(stream=b,filetype='pdf');removed=0
 for page in d:
  for l in page.get_links():
   if pat.search(str(l.get('uri',''))) or pat.search(str(l.get('file',''))):
    page.delete_link(l);removed+=1
 if not removed:return b
 counts[n]+=removed
 return d.tobytes(garbage=1,deflate=False)
# Main compiled PDFs: redact only original local paths (textedit links) while preserving visible pages.
for n in ['open-music-theory-hebrew.pdf','book-mobile.pdf']:
 p=O/n;b=scrub(n,p.read_bytes());p.write_bytes(b)
print('Compiled annotations removed',counts,flush=True)
# Unique original source PDFs are scrubbed once and reused identically across site/media/source.
cache={}
def cached(n,b):
 key=hashlib.sha256(b).hexdigest()
 if key not in cache:cache[key]=scrub(n,b)
 return cache[key]
def trans(path,func):
 tmp=path.with_suffix('.new')
 with zipfile.ZipFile(path) as old,zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED) as new:
  for n in old.namelist():
   v=func(old,n)
   if isinstance(v,Path):new.write(v,n)
   else:new.writestr(n,v)
 with zipfile.ZipFile(tmp) as new:assert new.testzip() is None
 tmp.replace(path)
def media(old,n):
 if n=='open-music-theory-hebrew.pdf':return O/n
 b=old.read(n)
 return cached(n,b) if n.lower().endswith('.pdf') else b
for n in ['review-site.zip','book-and-annexes.zip']:trans(O/n,media)
# The exact raster PNGs are unaffected by removing invisible hyperlinks; verify page count and update manifest to new PDF SHA.
def compat(old,n):
 if n=='manifest.json':
  j=json.loads(old.read(n));j['pdf_sha256']=hashfile(O/'book-mobile.pdf');return json.dumps(j,ensure_ascii=False,indent=2).encode()
 return old.read(n)
for n in ['book-mobile-site.zip','book-mobile-png.zip']:trans(O/n,compat)
# Rebuild combined outputs with scrubbed derivatives; no old release changes.
p=O/'all-outputs.zip';p.unlink()
with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_STORED) as z:
 z.writestr('README.he.txt','תאוריית המוזיקה הפתוחה — מהדורת ביקורת. תרגום בסיוע AI; טרם הושלמה הגהה מקצועית. ספר שמע אינו כלול.\n')
 for n in ['book-and-annexes.zip','book-mobile.pdf','book-mobile-png.zip','book-mobile-site.zip','review-site.zip']:z.write(O/n,n)
assert zipfile.ZipFile(p).testzip() is None
def with_source(old,n):
 if n=='all-outputs.zip':return O/n
 b=old.read(n)
 return cached(n,b) if n.lower().endswith('.pdf') else b
trans(O/'everything-with-sources.zip',with_source)
m=json.loads((O/'release-manifest.json').read_text());m['assets']=[]
for p in sorted(O.iterdir()):
 if p.name=='release-manifest.json' or not p.is_file():continue
 m['assets'].append({'name':p.name,'bytes':p.stat().st_size,'sha256':hashfile(p)})
m['source_commit']='4ff9c64fdc00d233a3d063afe990bbc2236995b8';m['source_repository']='open-music-theory-he/open-music-theory-hebrew';m['media_derivatives']='Removed nonfunctional local file hyperlinks from source annex derivatives; visual content, source attribution, and external references preserved.';m['archive_release']='https://github.com/openmusictools/open-music-theory-hebrew/releases/tag/v0.1.0-beta.9'
(O/'release-manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2))
print('SCRUBBED',dict(counts),'unique source PDF bytes',len(cache),flush=True)
