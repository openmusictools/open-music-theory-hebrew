import concurrent.futures,hashlib,json,os,pathlib,zipfile,fitz,io,html
from PIL import Image
P=pathlib.Path; pdf=P('result/open-music-theory-static.pdf').resolve(); png=P('pages');png.mkdir(exist_ok=True)
def digest(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def init():
 global DOC
 DOC=fitz.open(pdf)
def one(i):
 p=DOC[i];scale=1080/p.rect.width; pix=p.get_pixmap(matrix=fitz.Matrix(scale,scale),alpha=False)
 path=png/f'page-{i+1:05d}.png'
 if pix.width!=1080:
  image=Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
  image.resize((1080,round(pix.height*1080/pix.width)),Image.Resampling.LANCZOS).save(path,compress_level=6)
 else:pix.save(path)
 with Image.open(path) as im:
  w,h=im.size;assert w==1080;im.verify()
 return {'page':i+1,'name':path.name,'width':w,'height':h,'bytes':path.stat().st_size,'sha256':digest(path)}
if __name__=='__main__':
 d=fitz.open(pdf);N=len(d);rec=[]
 with concurrent.futures.ProcessPoolExecutor(max_workers=6,initializer=init) as ex:
  for j,x in enumerate(ex.map(one,range(N),chunksize=8),1):
   rec.append(x)
   if j%200==0:print('rasterized',j,'/',N,flush=True)
 assert [x['page'] for x in rec]==list(range(1,N+1))
 # Split reading by existing top-level PDF bookmarks, following the project's mobile workflow.
 starts={0:'פתיחה ותוכן עניינים'}
 for level,title,page in d.get_toc():
  if level==1 and 1<=page<=N:starts[page-1]=title
 segments=[];bound=sorted(starts)
 for i,j in enumerate(bound):
  k=bound[i+1] if i+1<len(bound) else N
  if k>j:segments.append({'number':len(segments)+1,'title':starts[j],'start':j+1,'end':k})
 assert sum(s['end']-s['start']+1 for s in segments)==N
 manifest={'format':'PNG','width_pixels':1080,'mobile_pdf_page_mm':[100,178],'source':'private review tree 35c400dff1c2124dc02ec3d59717851a481257c4 + verified 98 chapter overlay','pages':N,'pdf_sha256':digest(pdf),'chapters':segments,'files':rec,'original_pdf_annexes':'Original PDF page sizes preserved; rendered width 1080 with original aspect ratio; enlarge detailed notation as needed.','visual_qa':'AI sample review only; audit separately. Not for publication.'}
 P('mobile-manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
 readme='תאוריית המוזיקה הפתוחה — מהדורת ביקורת פרטית כתמונות לנייד. אין לפרסם. קראו לפי מספור הקבצים; פריסה צרה של הטקסט, רוחב תמונה 1080 פיקסלים, נספחים שומרים על יחס המידות המקורי. יש להגדיל נספחים מפורטים. לא נעשתה הגהה אנושית או בדיקת נגינה.\n'
 # single file full set, sorted, CRC and exact content checks
 full=P('OMT-private-mobile-png-20261229.zip')
 with zipfile.ZipFile(full,'w',zipfile.ZIP_STORED,allowZip64=True) as z:
  for x in rec:z.write(png/x['name'],'pages/'+x['name'])
  z.write('mobile-manifest.json','manifest.json');z.writestr('README.he.txt',readme)
 with zipfile.ZipFile(full) as z:
  assert z.testzip() is None
  for x in rec:assert hashlib.sha256(z.read('pages/'+x['name'])).hexdigest()==x['sha256']
 print('full png archive',N,full.stat().st_size,digest(full),flush=True)
 # Chapter-sized archive files and preview webpage: same pattern as existing project.
 site=P('mobile-site');(site/'chapters').mkdir(parents=True,exist_ok=True)
 for s in segments:
  n=f'chapter-{s["number"]:03d}.zip';s['zip']='chapters/'+n
  q=site/s['zip']
  with zipfile.ZipFile(q,'w',zipfile.ZIP_STORED) as z:
   for x in rec[s['start']-1:s['end']]:z.write(png/x['name'],x['name'])
  with zipfile.ZipFile(q) as z:assert z.testzip() is None and len(z.namelist())==s['end']-s['start']+1
  s['bytes']=q.stat().st_size;s['sha256']=digest(q)
 (site/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))
 cards=''.join(f'<li><a href="{s["zip"]}">{s["number"]:03d} — {html.escape(s["title"])}</a> · עמודים {s["start"]}–{s["end"]} · {s["bytes"]/1048576:.1f} MB</li>' for s in segments)
 (site/'index.html').write_text('<!doctype html><html lang="he" dir="rtl"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="robots" content="noindex,nofollow"><title>תאוריית המוזיקה — תמונות לנייד</title><style>body{font:18px/1.6 Arial,sans-serif;max-width:950px;margin:auto;padding:16px;background:#faf9f3;color:#202c2a}a{color:#21684f}li{margin:10px 0}</style><h1>מהדורת ביקורת פרטית — תמונות לנייד</h1><p>'+readme+'</p><ol>'+cards+'</ol></html>')
 (site/'README.he.txt').write_text(readme)
 # Site package split into nonoverlapping at most ~80MiB chapter volumes if needed;
 # chapter ZIPs never split, HTML index and manifest stored in first and each volume.
 max_size=80*1024*1024;volumes=[];cur=[];size=0
 for s in segments:
  if cur and size+s['bytes']>max_size:volumes.append(cur);cur=[];size=0
  cur.append(s);size+=s['bytes']
 if cur:volumes.append(cur)
 for i,v in enumerate(volumes,1):
  file=P(f'OMT-private-mobile-chapters-{i:02d}-of-{len(volumes):02d}.zip')
  with zipfile.ZipFile(file,'w',zipfile.ZIP_STORED) as z:
   for n in ('index.html','manifest.json','README.he.txt'):z.write(site/n,n)
   for s in v:z.write(site/s['zip'],s['zip'])
  with zipfile.ZipFile(file) as z:assert z.testzip() is None
  print('chapter volume',file,len(v),file.stat().st_size,digest(file),flush=True)
 P('chapter-volumes.json').write_text(json.dumps([{'number':i,'segments':[x['number'] for x in v],'start':v[0]['start'],'end':v[-1]['end']} for i,v in enumerate(volumes,1)],indent=2))
