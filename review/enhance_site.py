from pathlib import Path
import zipfile,json,hashlib,re,html
from bs4 import BeautifulSoup
R=Path(__file__).resolve().parent;O=R/'release'
config=R/'feedback-public.json'
if not config.exists():config=R/'ci/feedback-public.json'
fb=json.loads(config.read_text())
site=O/'review-site.zip';tmp=site.with_suffix('.new')
records=[]
search='<div class="chapter-search"><label>חיפוש בכל הספר <input type="search" data-search placeholder="מושג, פרק או ביטוי…" autocomplete="off"></label><div class="search-results" data-search-results role="status" aria-live="polite"></div></div>'
with zipfile.ZipFile(site) as old,zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_DEFLATED,compresslevel=1) as new:
 for p in old.namelist():
  b=old.read(p)
  if p.endswith('.html') and '/' not in p:
   s=b.decode()
   soup=BeautifulSoup(s,'html.parser');title=soup.title.get_text(strip=True) if soup.title else p
   main=soup.find('main')
   if main and p not in ('index.html','contents.html'):
    for a in main.select('nav,.muted,.chapter-search'):a.extract()
    records.append({'title':title,'path':p,'body':main.get_text(' ',strip=True)})
   # remove old TOC-only search control, put full text search on all main reader pages
   s=re.sub(r'<label>חיפוש בתוכן העניינים <input[^>]*></label>','',s)
   s=s.replace('<main>','<main>'+search,1)
   s=s.replace('<script defer src="review-public.js"></script>','<script defer src="search-index.js"></script><script defer src="review-public.js"></script>')
   s=s.replace('<body>','<body data-feedback-tool="תאוריית המוזיקה הפתוחה">',1)
   s=s.replace('<a href="https://github.com/openmusictools/open-music-theory-hebrew/issues/new">משוב</a>','<button type="button" data-open-feedback>משוב</button><a href="https://github.com/openmusictools/open-music-theory-hebrew/issues/new">דיווח על טעות</a>')
   s=s.replace('</body>',fb['FEEDBACK_HTML']+'<style>'+fb['FEEDBACK_CSS']+'</style><script>'+fb['FEEDBACK_JS']+'</script></body>')
   b=s.encode()
  elif p=='review-public.js':
   s=b.decode()
   s=s.replace("document.querySelector('[data-search]')?.addEventListener('input',e=>{document.querySelectorAll('main>ol>li').forEach(li=>li.hidden=!li.textContent.toLowerCase().includes(e.target.value.toLowerCase()))})","""document.querySelectorAll('[data-search]').forEach(input=>input.addEventListener('input',()=>{const out=input.closest('.chapter-search').querySelector('[data-search-results]');out.replaceChildren();const q=input.value.trim().toLocaleLowerCase('he');if(q.length<2)return;const terms=q.split(/\\s+/);const rows=(window.OMT_SEARCH||[]).filter(r=>terms.every(t=>(r.title+' '+r.body).toLocaleLowerCase('he').includes(t))).sort((a,b)=>Number(b.title.toLocaleLowerCase('he').includes(q))-Number(a.title.toLocaleLowerCase('he').includes(q))).slice(0,30);if(!rows.length){out.textContent='לא נמצאו תוצאות';return}for(const r of rows){const a=document.createElement('a');a.href=r.path;a.textContent=r.title;const snippet=document.createElement('small');const i=Math.max(0,r.body.toLocaleLowerCase('he').indexOf(terms[0])-35);snippet.textContent=r.body.slice(i,i+130);a.append(snippet);out.append(a)}}))""")
   assert 'OMT_SEARCH' in s;b=s.encode()
  elif p=='review.css':
   b+=b"\n.chapter-search{margin:0 0 16px}.chapter-search label{display:block}.chapter-search input{font:inherit;margin-inline-start:8px}.search-results a{display:block;padding:8px;border-bottom:1px solid #cdd8e3}.search-results small{display:block;color:#526879}.dark .search-results small{color:#bfd2df}"
  new.writestr(p,b)
 new.writestr('search-index.js','window.OMT_SEARCH='+json.dumps(records,ensure_ascii=False,separators=(',',':'))+';\n')
assert zipfile.ZipFile(tmp).testzip() is None
tmp.replace(site)
# refresh combined packages with newly verified reader, preserving all scrubbed source derivatives
p=O/'all-outputs.zip';p.unlink()
with zipfile.ZipFile(p,'w',compression=zipfile.ZIP_STORED) as z:
 z.writestr('README.he.txt','תאוריית המוזיקה הפתוחה — מהדורת ביקורת. תרגום בסיוע AI; טרם הושלמה הגהה מקצועית. ספר שמע אינו כלול.\n')
 for n in ['book-and-annexes.zip','book-mobile.pdf','book-mobile-png.zip','book-mobile-site.zip','review-site.zip']:z.write(O/n,n)
p=O/'everything-with-sources.zip';tmp=p.with_suffix('.new')
with zipfile.ZipFile(p) as old,zipfile.ZipFile(tmp,'w',compression=zipfile.ZIP_STORED) as new:
 for n in old.namelist():
  if n=='all-outputs.zip':new.write(O/n,n)
  else:new.writestr(n,old.read(n))
tmp.replace(p)
m=json.loads((O/'release-manifest.json').read_text());m['assets']=[]
for p in sorted(O.iterdir()):
 if p.name=='release-manifest.json' or not p.is_file():continue
 h=hashlib.sha256()
 with p.open('rb') as f:
  while b:=f.read(1024*1024):h.update(b)
 m['assets'].append({'name':p.name,'bytes':p.stat().st_size,'sha256':h.hexdigest()})
(O/'release-manifest.json').write_text(json.dumps(m,ensure_ascii=False,indent=2))
print('full-text indexed chapter pages',len(records),flush=True)
