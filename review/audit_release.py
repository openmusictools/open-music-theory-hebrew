from pathlib import Path
import json,zipfile,re,hashlib,io,fitz,collections
from PIL import Image
from pypdf import PdfReader
from bs4 import BeautifulSoup
from urllib.parse import urlsplit,unquote
R=Path(__file__).resolve().parent;O=R/'release'
m=json.loads((O/'release-manifest.json').read_text()); problems=[];stats={}
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1024*1024):h.update(b)
 return h.hexdigest()
for a in m['assets']:
 p=O/a['name'];assert p.stat().st_size==a['bytes'] and digest(p)==a['sha256'],p.name
assert set(x['name'] for x in m['assets'])=={'all-outputs.zip','book-and-annexes.zip','book-mobile-png.zip','book-mobile-site.zip','book-mobile.pdf','everything-with-sources.zip','open-music-theory-hebrew.pdf','review-site.zip'}
# Generic privacy checks only: no local paths, secret-bearing URLs/tokens, owner account details, private audit files or audiobook files.
pat=re.compile(r'(?:/workspace/|/tmp/|/home/agent/|C:\\Users\\|/Users/[^/]+/|https?://drive\.google\.com/file/d/|ya29\.[A-Za-z0-9_-]+|gh[pousr]_[A-Za-z0-9]{25,}|[\w.+-]+@(?:gmail|dotmail|outlook|hotmail)\.com|מהדורת ביקורת פרטית|לא לפרסום|אין לפרסום|לעיון פרטי בלבד)',re.I)
def scan(n,s):
 if pat.search(s):problems.append((n,'private marker or path'))
def pdf(n,b):
 d=fitz.open(stream=b,filetype='pdf');scan(n,str(d.metadata));scan(n,d.get_xml_metadata());assert not d.embfile_count();links=0
 for i,page in enumerate(d):
  scan(f'{n}:{i+1}',page.get_text()); 
  for l in page.get_links():
   if l.get('uri'):scan(f'{n}:{i+1}:link',l['uri'])
   links+=1
  for a in page.annots() or []:scan(f'{n}:{i+1}:annotation',str(a.info))
 for x in range(1,d.xref_length()):
  try:scan(f'{n}:object-{x}',d.xref_object(x))
  except RuntimeError:pass
 return len(d),len(d.get_toc()),links
def data(n,b):
 p=Path(n)
 if p.suffix.lower() in ('.html','.md','.json','.txt','.css','.js','.svg','.yml','.py'):
  scan(n,b.decode('utf8','replace'))
 elif p.suffix.lower()=='.pdf':pdf(n,b)
 elif p.suffix.lower() in ('.png','.jpg','.jpeg','.webp','.gif'):
  im=Image.open(io.BytesIO(b));scan(n,str(im.info))
def namecheck(n):
 assert not n.startswith('/') and '..' not in Path(n).parts
 if any(x in n.lower() for x in ('audiobook','review-audit','review-build-audit','repo-update-map','review/decisions','review/mapping','readme-review','manifest.sha256')):
  problems.append((n,'internal/archive-only filename'))
for n,pages in [('open-music-theory-hebrew.pdf',940),('book-mobile.pdf',1707)]:
 s=pdf(n,(O/n).read_bytes());assert s[0]==pages and s[1]==1374,s;stats[n]=s
 check_doc=fitz.open(O/n)
 assert any(re.search(r'_(?:\s*_){5}',page.get_text()) for page in check_doc), (n,'six interval-vector blanks missing')
 reader=PdfReader(O/n);dest=reader.named_destinations;linkcount=0
 for page in reader.pages:
  for ref in page.get('/Annots',[]):
   a=ref.get_object();act=a.get('/A');target=a.get('/Dest')
   if act and act.get('/S')=='/GoTo':target=act.get('/D')
   if isinstance(target,str):
    assert target in dest,(n,target)
    linkcount+=1
 assert linkcount==(1035 if pages==940 else 1152), (n,linkcount)
for n in ['review-site.zip','book-and-annexes.zip','everything-with-sources.zip']:
 with zipfile.ZipFile(O/n) as z:
  for p in z.namelist():
   namecheck(p)
   if p.endswith('.zip'):continue
   data(n+':'+p,z.read(p))
# Compare nested outputs by stream hash/size, avoid extracting unnecessarily.
with zipfile.ZipFile(O/'all-outputs.zip') as z:
 for n in z.namelist():
  namecheck(n)
  if n=='README.he.txt':data(n,z.read(n));continue
  h=hashlib.sha256()
  with z.open(n) as f:
   while b:=f.read(1024*1024):h.update(b)
  assert h.hexdigest()==digest(O/n),n
with zipfile.ZipFile(O/'everything-with-sources.zip') as z:
 h=hashlib.sha256()
 with z.open('all-outputs.zip') as f:
  while b:=f.read(1024*1024):h.update(b)
 assert h.hexdigest()==digest(O/'all-outputs.zip')
# Every mobile page appears exactly once in full ZIP and chapter packages; manifest hashes match.
with zipfile.ZipFile(O/'book-mobile-png.zip') as full,zipfile.ZipFile(O/'book-mobile-site.zip') as site:
 j=json.loads(full.read('manifest.json'));assert j==json.loads(site.read('manifest.json'))
 assert len(j['files'])==1707 and len(j['chapters'])==290
 assert len(j['preview_pages'])==10
 pages=set();hmap={f['name']:f['sha256'] for f in j['files']}
 for f in j['files']:
  b=full.read('pages/'+f['name']);assert hashlib.sha256(b).hexdigest()==f['sha256']
  im=Image.open(io.BytesIO(b));assert im.size==(f['width'],f['height']) and f['width']==1080;im.verify();scan(f['name'],str(im.info))
 for c in j['chapters']:
  b=site.read(c['zip']);assert hashlib.sha256(b).hexdigest()==c['sha256']
  with zipfile.ZipFile(io.BytesIO(b)) as sub:
   for n in sub.namelist():
    assert n not in pages and hashlib.sha256(sub.read(n)).hexdigest()==hmap[n];pages.add(n)
 assert pages==set(hmap)
 for n in j['preview_pages']:assert hashlib.sha256(site.read(f'preview/page-{n:05d}.png')).hexdigest()==hmap[f'page-{n:05d}.png']
 for n in ('manifest.json','index.html','README.he.txt'):data('mobile:'+n,site.read(n))
 assert j['pdf_sha256']==digest(O/'book-mobile.pdf')
 stats['mobile_images']=len(pages)
# Verify local HTML links to release-site paths, supplied mobile site, and existing local media.
with zipfile.ZipFile(O/'review-site.zip') as z:
 files=set(z.namelist());missing=[]
 assert '<_ _ _ _ _ _>' in BeautifulSoup(z.read('setClassAndPrimeForm2.html'),'html.parser').get_text(), 'six interval-vector blanks missing in reader'
 for n in files:
  if not n.endswith('.html'):continue
  soup=BeautifulSoup(z.read(n),'html.parser')
  for a in soup.select('[href],[src]'):
   u=a.get('href') or a.get('src')
   if not u:continue
   r=urlsplit(u)
   if r.scheme or r.netloc or not r.path:continue
   p=(Path(n).parent/unquote(r.path)).as_posix()
   # Resolve relative POSIX dot segments.
   import posixpath
   p=posixpath.normpath(p)
   if p=='mobile/index.html':continue
   if p not in files:missing.append((n,p))
 assert not missing,missing[:20]
 stats['html_pages']=sum(n.endswith('.html') for n in files)
print('AUDIT',stats,'privacy findings',problems[:25],'total',len(problems))
assert not problems
