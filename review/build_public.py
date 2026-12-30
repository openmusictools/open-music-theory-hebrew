from pathlib import Path
import re,json,zipfile,hashlib,io,html,collections,shutil,fitz,os
from urllib.parse import urlsplit,unquote
from PIL import Image
R=Path(__file__).resolve().parent; O=R/'release'; O.mkdir(exist_ok=True)
S=R/'site-public'; S.mkdir(exist_ok=True)
tag='v0.1.0-beta.10'; base=f'https://github.com/openmusictools/open-music-theory-hebrew/releases/download/{tag}/'
archive='https://github.com/openmusictools/open-music-theory-hebrew/releases/tag/v0.1.0-beta.9'
sha=lambda b:hashlib.sha256(b).hexdigest()
def zipwrite(p,items):
 with zipfile.ZipFile(p,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as z:
  for name,bytes_ in items:z.writestr(name,bytes_)
 with zipfile.ZipFile(p) as z:assert z.testzip() is None
def publictext(s):
 return s.replace('מהדורת ביקורת פרטית — לא לפרסום','מהדורת ביקורת — בטא').replace('מהדורת ביקורת פרטית','מהדורת ביקורת').replace('מהדורה לעיון פרטי בלבד.','מהדורת ביקורת ציבורית; לא הושלמה הגהה מקצועית.').replace('אין לפרסם.','').replace('אין לפרסום;','').replace('<meta name="robots" content="noindex,nofollow">','').replace('לעיון בלבד. תרגום','מהדורת ביקורת. תרגום').replace('לעותק הביקורת','למהדורת הביקורת').replace('בעותק ביקורת זה','במהדורה זו')
notice='מהדורת ביקורת בעברית, בסיוע בינה מלאכותית; טרם הושלמה הגהה מקצועית עצמאית. אין ספר שמע במהדורה זו.'
credit='מקור: Kris Shaffer, Bryn Hughes ו־Brian Moseley; עריכה: Kris Shaffer ו־Robin Wharton; Hybrid Pedagogy Publishing. עיבוד עברי עצמאי, טקסט CC BY-SA 4.0. חומרי מדיה לפי רישיונות פרטניים.'
readme=f'תאוריית המוזיקה הפתוחה — {tag}\n{notice}\n{credit}\n'
with zipfile.ZipFile(R/'source.zip') as src:
 font=src.read('assets/print-fonts/NotoSansHebrew.ttf')
 (R/'NotoSansHebrew.ttf').write_bytes(font)
 # Source allowlist; keep reading material/file names, original license attribution and selected glossary; no build audit, private decisions or archived audio.
 source_items={}
 for p in src.namelist():
  if p.endswith("/"):continue
  if p.startswith(('Graphics/','Worksheets/','assets/print-fonts/','reading/v2-integrations/')) or ('/' not in p and p.endswith('.md') and p!='README.md') or p=='docs/translation-policy-and-glossary.md':
   if p.endswith(('.mp3','.wav','.ogg','.flac','.m4a')):continue
   source_items[p]=src.read(p)
 source_items['README.md']=readme.encode()
 # Media package from source, preserves exact authorized original PDF/image assets.
 media={p:b for p,b in source_items.items() if p.startswith(('Graphics/','Worksheets/')) and Path(p).suffix.lower() in ('.png','.jpg','.jpeg','.svg','.gif','.webp','.pdf')}
 # HTML glossary converted without internal quality journal links.
 import markdown
 glossary=markdown.markdown(source_items['docs/translation-policy-and-glossary.md'].decode(),extensions=['tables'])
with zipfile.ZipFile(R/'site.zip') as src:
 for p in src.namelist():
  if p.endswith("/"):continue
  if p in ('REVIEW-AUDIT.json','README-review.he.txt','REVIEW-BUILD-AUDIT.json','MANIFEST.sha256'):continue
  b=src.read(p)
  if p.endswith('.html'):
   s=publictext(b.decode());s=s.replace('</head>','<script defer src="review-public.js"></script></head>')
   s=s.replace('</header>','<nav class="controls"><a href="index.html#downloads">הורדות</a><a href="contents.html">תוכן העניינים</a><button type="button" data-font="1">א+</button><button type="button" data-font="-1">א−</button><button type="button" data-dark>בהיר / כהה</button><a href="https://github.com/openmusictools/open-music-theory-hebrew/issues/new">משוב</a><a href="https://openmusictools.github.io/">כלי מוזיקה פתוחים</a></nav></header>')
   s=s.replace('</body>',f'<footer>{credit} | <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a> · <a href="{archive}">ארכיון מהדורות קודמות</a></footer></body>')
   b=s.encode()
  f=S/p;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
landing=S/'index.html';s=landing.read_text()
assets=[('open-music-theory-hebrew.pdf','PDF הספר'),('book-and-annexes.zip','PDF וחומרי העזר'),('book-mobile.pdf','PDF מותאם לטלפון'),('book-mobile-png.zip','כל התמונות לנייד'),('book-mobile-site.zip','תמונות לפי פרקים'),('all-outputs.zip','כל הפלטים ללא קבצי מקור'),('everything-with-sources.zip','כל הפלטים וקובצי המקור')]
cards=''.join(f'<li><a href="{base+n}">{label}</a></li>' for n,label in assets)
s=s.replace('<h1>תוכן עניינים — מהדורת ביקורת</h1>',f'<h1>תאוריית המוזיקה הפתוחה — מהדורת ביקורת</h1><p class="notice">{notice}</p><section id="downloads"><h2>הורדות</h2><ul>{cards}</ul><p><a href="mobile/index.html">הורדות תמונות לפי פרקים באתר</a> · <a href="docs/translation-policy-and-glossary.html">מדיניות ומילון מונחים</a> · <a href="{archive}">מהדורות קודמות בארכיון</a></p></section><h2>תוכן עניינים</h2><label>חיפוש בתוכן העניינים <input type="search" data-search placeholder="שם פרק או מושג"></label>')
landing.write_text(s)
(S/'review-public.js').write_text("""(()=>{const d=document.documentElement;let n=Number(localStorage.getItem('omt-font')||1);const size=()=>d.style.setProperty('--zoom',n);size();if(localStorage.getItem('omt-dark')==='1')d.classList.add('dark');document.querySelectorAll('[data-font]').forEach(b=>b.addEventListener('click',()=>{n=Math.max(.8,Math.min(1.5,n+Number(b.dataset.font)*.1));size();localStorage.setItem('omt-font',n)}));document.querySelector('[data-dark]')?.addEventListener('click',()=>{d.classList.toggle('dark');localStorage.setItem('omt-dark',d.classList.contains('dark')?'1':'0')});document.querySelector('[data-search]')?.addEventListener('input',e=>{document.querySelectorAll('main>ol>li').forEach(li=>li.hidden=!li.textContent.toLowerCase().includes(e.target.value.toLowerCase()))})})();""")
with (S/'review.css').open('a') as f:f.write("\nmain{font-size:calc(1rem * var(--zoom,1))}.controls{display:flex;align-items:center;gap:12px;flex-wrap:wrap;margin-top:8px}.controls button{font:inherit;border:1px solid #7999ac;border-radius:3px;padding:3px 8px;background:white;color:#163b58}.dark body{background:#17252f;color:#eef5fa}.dark main{background:#263a46;color:#eef5fa;border-color:#476170}.dark h1,.dark h2,.dark h3,.dark a{color:#b8e5ff}.dark .notice,.dark blockquote,.dark th{background:#3b4e58;color:white}.dark .muted{color:#c1d0dc}.dark footer{color:#c1d0dc}input[data-search]{padding:8px;width:min(100%,400px)}")
(S/'docs').mkdir(exist_ok=True)
(S/'docs/translation-policy-and-glossary.html').write_text(f'<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="stylesheet" href="../review.css"><title>מדיניות ומילון מונחים</title><header><a href="../index.html">מהדורת ביקורת</a></header><main>{glossary}</main></html>')
for p in ('translation-notes','translation-questions-final'):
 (S/f'docs/{p}.html').write_text(f'<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><title>תיעוד מהדורה קודמת</title><link rel="stylesheet" href="../review.css"><main><h1>תיעוד מהדורה קודמת</h1><p>המסמך אינו חלק ממהדורת הביקורת הקוראת. ניתן לעיין בתיעוד הקודם <a href="{archive}">בארכיון</a> ולשלוח משוב דרך <a href="https://github.com/openmusictools/open-music-theory-hebrew/issues/new">GitHub</a>.</p><a href="../index.html">חזרה לספר</a></main></html>')
(S/'.nojekyll').touch()
# Replace only private review label on first cover, preserving all other pages and original annexes.
for key,name in [('pdf','open-music-theory-hebrew.pdf'),('mobile','book-mobile.pdf')]:
 doc=fitz.open(R/(key+'.pdf'));page=doc[0]
 rects=[fitz.Rect(b[:4]) for b in page.get_text('blocks') if 'מהדורת ביקורת פרטית' in b[4] or b[4].strip()=='לפרסום']
 assert rects
 box=rects[0]
 for r in rects:
  box|=r;page.add_redact_annot(r+(-1,-2,1,2),fill=(1,1,1))
 page.apply_redactions(images=0,graphics=0,text=0)
 box=fitz.Rect(32,box.y0-2,page.rect.width-22,box.y1+3)
 rc=page.insert_htmlbox(box,'<div dir="rtl">מהדורת ביקורת — בטא</div>',css='@font-face{font-family:Heb;src:url(NotoSansHebrew.ttf)}div{font-family:Heb;font-size:16pt;color:#153e64;text-align:right}',archive=fitz.Archive(str(R)))
 assert rc[0]>=0,rc
 assert 'ביקורת פרטית' not in page.get_text()
 doc.set_metadata(dict(title='Open Music Theory — Hebrew review edition',author='Open Music Theory contributors; Hebrew edition contributors',subject='Hebrew review edition; AI-assisted; professional proofreading pending',producer='PyMuPDF'))
 doc.save(O/name,garbage=1,deflate=False)
# Existing verified mobile images, only page 1 changed to match sanitized PDF.
mob=fitz.open(O/'book-mobile.pdf');page=mob[0];png=page.get_pixmap(matrix=fitz.Matrix(1080/page.rect.width,1080/page.rect.width),alpha=False).tobytes('png')
chapters={};j=None
for file in sorted(R.glob('v*.zip')):
 z=zipfile.ZipFile(file);j=json.loads(z.read('manifest.json')) if j is None else j
 for p in z.namelist():
  if p.startswith('chapters/') and p.endswith('.zip'):
   assert p not in chapters;chapters[p]=z.read(p)
assert len(chapters)==290
# Strip PNG text metadata without changing decoded pixels; existing files are already generated; detect metadata before copying.
allpages={};meta_keys=collections.Counter()
for p,data in sorted(chapters.items()):
 z=zipfile.ZipFile(io.BytesIO(data));items=[]
 for q in z.namelist():
  b=png if q=='page-00001.png' else z.read(q)
  im=Image.open(io.BytesIO(b));im.load()
  meta_keys.update(im.info.keys())
  if any(k.lower() in ('exif','xmp','comment','description','author','software','timestamp','date','creation time') for k in im.info):
   buf=io.BytesIO();im.save(buf,format='PNG');b=buf.getvalue()
  assert q not in allpages;allpages[q]=b;items.append((q,b))
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED,compresslevel=1) as zz:
  for q,b in items:zz.writestr(q,b)
 chapters[p]=buf.getvalue()
assert len(allpages)==1707
j['source']='Open Music Theory Hebrew public review edition '+tag;j['visual_qa']='AI sample review; professional verification and proofreading pending.'
j['pdf_sha256']=sha((O/'book-mobile.pdf').read_bytes())
for f in j['files']:
 b=allpages[f['name']];f['bytes']=len(b);f['sha256']=sha(b);f['width'],f['height']=Image.open(io.BytesIO(b)).size
for c in j['chapters']:
 b=chapters[c['zip']];c['bytes']=len(b);c['sha256']=sha(b)
manifest=json.dumps(j,ensure_ascii=False,indent=2).encode()
li=''.join(f'<li><a href="{c["zip"]}">{c["number"]:03d} — {html.escape(c["title"])}</a> · עמודים {c["start"]}–{c["end"]}</li>' for c in j['chapters'])
mi=f'<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>תמונות לנייד — מהדורת ביקורת</title><style>body{{font:18px/1.6 sans-serif;max-width:900px;margin:auto;padding:16px}}li{{margin:10px 0}}</style><h1>תאוריית המוזיקה הפתוחה — תמונות לנייד</h1><p>{notice}</p><p>{credit}</p><p><a href="{base}book-mobile-png.zip">כל התמונות</a> · <a href="{base}book-mobile.pdf">PDF לנייד</a> · <a href="../index.html">חזרה לספר</a></p><ol>{li}</ol></html>'
zipwrite(O/'book-mobile-site.zip',[('index.html',mi.encode()),('manifest.json',manifest),('README.he.txt',readme.encode()),*chapters.items()])
zipwrite(O/'book-mobile-png.zip',[('README.he.txt',readme.encode()),('manifest.json',manifest),*sorted(allpages.items())])
# Local public review site archive plus mobile site release asset separately; downloaded and extracted by Pages workflow.
zipwrite(O/'review-site.zip',[(p.relative_to(S).as_posix(),p.read_bytes()) for p in sorted(S.rglob('*')) if p.is_file()])
zipwrite(O/'book-and-annexes.zip',[('README.he.txt',readme.encode()),('open-music-theory-hebrew.pdf',(O/'open-music-theory-hebrew.pdf').read_bytes()),*sorted(media.items())])
zipwrite(O/'all-outputs.zip',[('README.he.txt',readme.encode()),*((n,(O/n).read_bytes()) for n in ['book-and-annexes.zip','book-mobile.pdf','book-mobile-png.zip','book-mobile-site.zip','review-site.zip'])])
zipwrite(O/'everything-with-sources.zip',[('README.he.txt',readme.encode()),('all-outputs.zip',(O/'all-outputs.zip').read_bytes()),*((f'קבצי-מקור/{p}',b) for p,b in sorted(source_items.items()))])
summary={'tag':tag,'edition':'public-review','audio':'not included; prior release archived','chapters':156,'pdf_pages':940,'mobile_pages':1707,'assets':[]}
for p in sorted(O.iterdir()):
 if p.is_file():summary['assets'].append({'name':p.name,'bytes':p.stat().st_size,'sha256':sha(p.read_bytes())})
(O/'release-manifest.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print('SUMMARY',summary,'PNG META KEYS',meta_keys)
