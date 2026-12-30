from pathlib import Path as P
from urllib.parse import urlsplit,unquote
import json,markdown,yaml,html,re,hashlib,shutil,collections
from bs4 import BeautifulSoup
root=P('reader'); out=P('site');out.mkdir(exist_ok=True)
manifest=json.loads((root/'reading/v2-integrations/manifest.json').read_text())
integrations={e['target']:e for e in manifest['chapters']}
notice='> **הרחבה מגרסה 2 — בטא:** ההסברים והוראות דפי העבודה שלהלן נבדקו מול המקור. דוגמאות התווים בדפי העבודה נשמרו במקורן; כותרותיהם באנגלית. קישורי השמע ושירותי החוץ טרם אומתו במלואם. הרחבה זו מיועדת למהדורת הקריאה וטרם נכללת בספר השמע.\n\n'
css="""@font-face{font-family:OMT Hebrew;src:url(assets/print-fonts/NotoSansHebrew.ttf)}@font-face{font-family:OMT Music;src:url(assets/print-fonts/NotoMusic-Regular.ttf);unicode-range:U+2669-266F,U+1D100-1D1FF}*{box-sizing:border-box}body{font-family:'OMT Music','OMT Hebrew',sans-serif;line-height:1.75;background:#f3f6fa;color:#162536;margin:0}header{background:#163b58;color:white;padding:14px 24px}header a{color:white}main{max-width:850px;margin:20px auto;padding:24px;background:white;border:1px solid #cdd8e3;border-radius:10px}h1,h2,h3{line-height:1.4;color:#153e64}header h1{color:white}a{color:#1d6090;overflow-wrap:anywhere}img{max-width:100%;height:auto;object-fit:contain}table{border-collapse:collapse;width:100%;font-size:.88em;display:block;overflow:auto}td,th{border:1px solid #ccd8e3;padding:6px;vertical-align:top}th{background:#edf3f8}figure{margin:15px 0}bdi,code{direction:ltr;unicode-bidi:isolate}pre{white-space:pre-wrap;direction:ltr;text-align:left}blockquote,.notice{background:#edf5fc;border-inline-start:4px solid #658dab;padding:10px 14px;margin:10px 0}.missing{background:#fff4dd;padding:10px;border:1px solid #d9b973}.nav{display:flex;justify-content:space-between;gap:15px;flex-wrap:wrap}.muted{font-size:.9em;color:#526879}footer{padding:15px;text-align:center;color:#526879}details{margin:.8em 0}summary{cursor:pointer}li{margin:.35em 0}@media(max-width:680px){main{margin:0;padding:18px;border-radius:0;border:0}header{padding:12px 18px}h1{font-size:1.5em}table{font-size:.83em}}"""
(out/'review.css').write_text(css)
mapping=json.load(open('chapter-map.json'));chapters={m['chapter']:m['repo_root'] for m in mapping};assert len(chapters)==156
extra=['hebrew-introduction.md','fixed-and-movable-do.md','contents.md','omt-v2-additions.md']
paths=list(dict.fromkeys(extra+list(chapters.values())))
titles={};data={}; counts=collections.Counter();holds=[];external=set()
for n in paths:
 p=root/n;s=p.read_text();m=re.match(r'^---\n(.*?)\n---\n',s,re.S);meta=yaml.safe_load(m[1]) if m else {};body=s[m.end():] if m else s
 e=integrations.get(n)
 if e:
  assert hashlib.sha256(p.read_bytes()).hexdigest()==e['base_sha256']
  body=body.rstrip()+'\n\n---\n\n'+notice+(root/'reading/v2-integrations'/e['addition']).read_text().strip()+'\n'
 body=re.sub(r'\{\{\s*page\.title\s*\}\}\s*\n[=]+\s*\n','',body)
 body=re.sub(r'\{\{\s*site\.(?:url|baseurl)\s*\}\}','https://open-music-theory-he.github.io/open-music-theory-hebrew',body)
 if n=='contents.md':body=re.sub(r'(?m)^\*\*מצב העבודה:\*\*.*$','**מהדורת ביקורת פרטית:** אין לפרסום; הגהה אנושית ואימות מוזיקלי עדיין נדרשים.',body)
 titles[n]=str(meta.get('title',n[:-3]));data[n]=body
# use only assets in authorized source, no network load. Copy referenced assets on demand.
def asset(p):
 f=out/p
 if not f.exists():f.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(root/p,f)
def urlparts(u):
 u=html.unescape(u).strip();s=urlsplit(u)
 for prefix in ('https://open-music-theory-he.github.io/open-music-theory-hebrew/','https://openmusictheory.github.io/','https://openmusictheory.com/'):
  if u.startswith(prefix):return urlparts(u[len(prefix):])
 if s.scheme or s.netloc: return None,s.fragment
 return unquote(s.path).lstrip('/'),s.fragment
def wrap(n,title,content,ix):
 prev=paths[ix-1][:-3]+'.html' if ix>0 else 'index.html'
 nxt=paths[ix+1][:-3]+'.html' if ix<len(paths)-1 else 'index.html'
 return f'<!doctype html><html lang="he" dir="rtl"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>{html.escape(title)}</title><link rel="stylesheet" href="review.css"></head><body><header><a href="index.html">תאוריית המוזיקה הפתוחה | מהדורת ביקורת פרטית</a></header><main><nav class="nav"><a href="{prev}">הקודם</a><a href="index.html">תוכן העניינים</a><a href="{nxt}">הבא</a></nav><p class="muted">לעיון בלבד. תרגום בסיוע AI; לא עבר הגהה מקצועית עצמאית.</p><h1>{html.escape(title)}</h1>{content}</main><footer>אין לפרסם או לשתף גרסת ביקורת זו</footer></body></html>'
for ix,n in enumerate(paths):
 soup=BeautifulSoup(markdown.markdown(data[n].replace("&lt;_ _ _ _ _ _&gt;", "&lt;&#95; &#95; &#95; &#95; &#95; &#95;&gt;"),extensions=['tables','fenced_code','footnotes','toc','attr_list']),'html.parser')
 for t in soup.find_all(['script','style']):t.decompose()
 for t in soup.find_all(['iframe','audio','video','object','embed']):
  note=soup.new_tag('div',attrs={'class':'notice'});note.string='מדיה או תרגול אינטראקטיבי — הפניה בלבד: '
  for u in filter(None,[t.get('src') or t.get('data')]+[s.get('src') for s in t.find_all('source')]):
   a=soup.new_tag('a',href=u,dir='ltr');a.string=u;note.append(a);note.append(' ');external.add(u)
  t.replace_with(note)
 for t in soup.find_all('img'):
  u=t.get('src','');p,_=urlparts(u)
  if p and (root/p).is_file() and (root/p).resolve().is_relative_to(root.resolve()):
   asset(p);t['src']=p;counts['image_refs']+=1
  else:
   note=soup.new_tag('div',attrs={'class':'missing'});note.string='איור לא זמין בעותק המקומי: '+(t.get('alt') or u);t.replace_with(note);holds.append({'chapter':n,'kind':'image','target':u})
 for a in soup.find_all('a',href=True):
  u=a['href'];p,frag=urlparts(u)
  if u.startswith(('https://','http://')) and urlsplit(u).path.lower().endswith(('.mp3','.wav','.ogg','.m4a','.flac')):
   external.add(u);a['title']='הפניה למדיה המקורית ברשת; לא הועתקה לעותק הביקורת';continue
  if p is None:external.add(u);continue
  if not p:continue
  md=p[:-5]+'.md' if p.endswith('.html') else p
  if md in titles:a['href']=md[:-3]+'.html'+('#'+frag if frag else '');counts['chapter_links']+=1
  elif (root/p).is_file() and (root/p).resolve().is_relative_to(root.resolve()) and P(p).suffix.lower() in ('.pdf','.png','.jpg','.jpeg','.svg','.gif','.webp'):
   asset(p);a['href']=p+('#'+frag if frag else '');counts['asset_links']+=1
  else:
   a['class']=a.get('class',[])+['missing-link'];a['title']='קישור מקומי לא נכלל בעותק ביקורת זה';holds.append({'chapter':n,'kind':'local_link','target':u})
   # preserve original address in an explicit disabled link, never pretend available offline.
   a['data-original-href']=u;del a['href']
 (out/(n[:-3]+'.html')).write_text(wrap(n,titles[n],str(soup),ix))
for p in (root/'assets/print-fonts').iterdir():
 if p.is_file():asset(p.relative_to(root).as_posix())
li=''.join(f'<li><a href="{html.escape(n[:-3]+".html")}">{html.escape(titles[n])}</a></li>' for n in extra if n in titles)
li+=''.join(f'<li value="{i}"><a href="{html.escape(n[:-3]+".html")}">{html.escape(titles[n])}</a></li>' for i,n in sorted(chapters.items()))
(out/'index.html').write_text(wrap('index.md','תוכן עניינים — מהדורת ביקורת',f'<div class="notice">156 פרקים ממוספרים; תיקונים ב־98 פרקים. מהדורה לעיון פרטי בלבד. קישורי שמע ותרגילים מקוונים נשמרים כהפניות, ללא הורדה.</div><ol>{li}</ol>',0))
report={'numbered_chapters':len(chapters),'html_pages':len(paths)+1,'counts':dict(counts),'unavailable':holds,'external_links':sorted(external),'active_integrations':len(integrations),'dormant_rondo':True}
(out/'REVIEW-AUDIT.json').write_text(json.dumps(report,ensure_ascii=False,indent=2))
print({k:v for k,v in report.items() if k not in ('unavailable','external_links')},'unavailable',collections.Counter(x['kind'] for x in holds))
