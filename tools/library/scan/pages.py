"""From the Internet Archive to readings: download the PDFs, make a picture of every page, let every engine read it.

A reading of one page is a list of lines; a line is a list of words [text, x0, y0, x1, y1, confidence 0…1] in pixels of OUR picture of that page (about 2400 high = 300 dpi of a common book; y downwards).
Engines: a = the archive's own OCR (word boxes in _djvu.xml.gz) · v = Vision with language correction · u = Vision without · t = Tesseract 5
Everything lands in sources/<ID>/pdf/<item>/ (ignored by git); each step leaves alone what is there already."""
import re,os,json,gzip,html,subprocess,time,shutil,concurrent.futures as cf
from pathlib import Path
import hashlib,tempfile
from common import SRC
HERE=os.path.dirname(os.path.abspath(__file__)); AGENT='book-text-tool/1.0'; TALL=2400; JOBS=int(os.environ.get('JOBS',8))
def folder(book,scan): return f'{SRC}/{book}/pdf/{scan["item"]}'
def pdf(book,scan): return f'{SRC}/{book}/pdf/{scan.get("pdf") or scan["item"]+".pdf"}'
def address(book,item):
    """the item's PDF: it has the name of the OCR file"""
    j=json.load(open(f'{SRC}/{book}/sources.json',encoding='utf8')); u=next((v['url'] for v in j.values() if v['item'].rsplit('/',1)[1]==item and v['url'].endswith(('_djvu.txt','_djvu.xml'))),None)
    return re.sub(r'_djvu\.\w+$','.pdf',u) if u else f'https://archive.org/download/{item}/{item}.pdf'
def checked_xml(stream, record):
    """The archive publishes uncompressed XML. Bound the read for local gzips too."""
    data = stream.read(record['bytes'] + 1)
    if len(data) != record['bytes'] or hashlib.sha256(data).hexdigest() != record['sha256']:
        raise ValueError(f"Unexpected XML size or checksum for {record['xml']}")
    return data

def fetch_input(path, url, record=None):
    """Only install a complete download. For OCR verify the original bytes before packing."""
    path = Path(path)
    if path.exists():
        if record:
            with gzip.open(path, 'rb') as f:
                checked_xml(f, record)
        else:
            with path.open('rb') as f:
                if f.read(5) != b'%PDF-':
                    raise ValueError(f'Expected PDF at {path}')
        print('there', path)
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        raw = Path(tmp) / 'download'
        limit = ['--max-filesize', str(record['bytes'])] if record else []
        print('downloading', url, flush=True)
        subprocess.run(['curl', '-sS', '-L', '--fail', '--retry', '2', '--retry-delay', '20',
                        '-A', AGENT, *limit, '-o', str(raw), '--', url], check=True)
        with raw.open('rb') as f:
            if record:
                data = checked_xml(f, record)
            elif f.read(5) != b'%PDF-':
                raise ValueError(f'Expected PDF from {url}')
        if record:
            packed = Path(tmp) / 'archive.gz'
            packed.write_bytes(gzip.compress(data, compresslevel=6, mtime=0))
            raw = packed
        os.replace(raw, path)
    time.sleep(8)

def fetch(book,S):
    """one file at a time, a pause between them, nothing that is there already"""
    with open(os.path.join(HERE, 'archive-inputs.json'), encoding='utf8') as f:
        pinned = json.load(f).get(book, {})
    for s in S['scans']:
        item = s['item']
        if item in pinned:
            record = pinned[item]
            fetch_input(pdf(book,s), s.get('url') or record['pdf'])
            name = s.get('xml', item+'_djvu.xml.gz')
            if name == item+'_djvu.xml.gz':
                fetch_input(Path(SRC)/book/name, record['xml'], record)
            elif name and not (Path(SRC)/book/name).is_file():
                raise FileNotFoundError(f'Provide the custom XML named in scans/{book}.json: {name}')
            continue
        f=pdf(book,s)
        if os.path.exists(f): print('there',f); continue
        os.makedirs(os.path.dirname(f),exist_ok=True); url=s.get('url') or address(book,s['item']); print('downloading',url,flush=True)
        r=subprocess.run(['curl','-sS','-L','--fail','--retry','2','--retry-delay','20','-A',AGENT,url,'-o',f+'.part'])
        if r.returncode: print('  failed; not tried again'); continue
        os.replace(f+'.part',f); print('  ',os.path.getsize(f)//1000000,'MB'); time.sleep(8)
def program():
    """the Vision program, compiled when it is new"""
    exe=os.path.join(os.environ.get('SCAN_BIN') or f'{SRC}/.bin','ocr'); src=HERE+'/ocr.swift'
    if not os.path.exists(exe) or os.path.getmtime(exe)<os.path.getmtime(src): os.makedirs(os.path.dirname(exe),exist_ok=True); subprocess.run(['swiftc','-O',src,'-o',exe],check=True)
    return exe
def dpi(book,scan):
    """the resolution that gives page pictures of about TALL pixels (many files lie about their own); settings can say otherwise"""
    if scan.get('dpi'): return scan['dpi']
    h=sorted(float(x) for x in re.findall(r'size:\s+[\d.]+ x ([\d.]+)',subprocess.run(['pdfinfo','-f','1','-l','60',pdf(book,scan)],capture_output=True,text=True).stdout)); return round(TALL*72/h[len(h)//2])
def count(f): return int(re.search(r'Pages:\s+(\d+)',subprocess.run(['pdfinfo',f],capture_output=True,text=True).stdout)[1])
def leaves(book,scan): return count(pdf(book,scan))*(2 if scan.get('half') else 1)
def fold(im):
    """where a picture of two book pages is cut: in the widest empty strip near the middle. Letters are dark against the paper beside them, the shadow of the fold is not"""
    import numpy as np
    from PIL import Image,ImageFilter
    W,H=im.size; s=im.crop((int(.3*W),int(.1*H),int(.7*W),int(.9*H))); s=s.resize((s.width//4,s.height//4),Image.BOX); paper=np.asarray(s.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.BoxBlur(4))).astype(float); g=np.asarray(s).astype(float); w=g.shape[1]
    empty=(g<.72*paper).mean(0)<.012; runs=[]
    for x in range(w):
        if not empty[x]: continue
        if runs and x-runs[-1][1]<=4: runs[-1][1]=x+1 # a speck or the line of the fold does not part a strip
        else: runs.append([x,x+1])
    if not runs: return W//2
    a,b=max(runs,key=lambda r:r[1]-r[0]-.15*max(0,abs((r[0]+r[1])/2-w/2)-.1*w)-(1e3 if r[1]<.25*w or r[0]>.75*w else 0)); a,b=int(.3*W)+4*a,int(.3*W)+4*b; m=min((b-a)//2,70); return min(max(W//2,a+m),b-m)
def halves(book,scan,jobs=6):
    """two book pages in one picture ("half": true): each picture is cut in the empty strip between the pages (settings "cuts" can say otherwise); page n of the file becomes leaves 2n-1 and 2n. halves.json keeps where the cuts are; pictures thrown away by `clean` are cut there again, because the readings count from there"""
    from PIL import Image
    f=pdf(book,scan); d=folder(book,scan); n=count(f); res=dpi(book,scan); os.makedirs(d,exist_ok=True); g=d+'/halves.json'; at={}
    if os.path.exists(g):
        with open(g) as src: at=json.load(src)
    there=lambda m:os.path.exists(f'{d}/{m:04d}.png'); todo=[k for k in range(1,n+1) if str(k) not in at or not(there(2*k-1) and there(2*k))]
    def one(k):
        t=f'{d}/whole{k:04d}'; subprocess.run(['pdftoppm','-gray','-png','-singlefile','-r',str(res),'-f',str(k),'-l',str(k),f,t],check=True); im=Image.open(t+'.png').convert('L'); os.remove(t+'.png'); W,H=im.size; cut=(scan.get('cuts') or {}).get(str(k)); old=at.get(str(k))
        if old: assert [W,H]==old[1:],f'{scan["item"]}, picture {k}: {W}x{H}, but it was cut and read at {old[1]}x{old[2]}; was "dpi" changed?'; cut=old[0]
        elif cut is None: cut=fold(im)
        else: cut=int(cut*W)
        for m,b in ((2*k-1,(0,0,cut,H)),(2*k,(cut,0,W,H))):
            if not(old and there(m)): im.crop(b).save(f'{d}/{m:04d}.png')
        return str(k),old or [cut,W,H]
    with cf.ThreadPoolExecutor(jobs) as ex: at.update(ex.map(one,todo))
    with open(g,'w') as out: json.dump(at,out)
    print(scan['item'],n,'pictures cut in two')
def restore(book,scan,exe,res,jobs=4):
    """pictures thrown away by `clean`, made again as they were made: by Apple's program, by pdftoppm where that one refuses, and to the old size where `repair` did it (NNNN.again). The readings stay, so a picture must have the size at which it was read"""
    from PIL import Image
    f=pdf(book,scan); d=folder(book,scan); size={}
    for n in range(1,leaves(book,scan)+1):
        if os.path.exists(f'{d}/{n:04d}.json') and not os.path.exists(f'{d}/{n:04d}.png'):
            with open(f'{d}/{n:04d}.json',encoding='utf8') as src: j=json.load(src)
            size[n]=(j['w'],j['h'])
    if not size: return
    def fits(n):
        if not os.path.exists(f'{d}/{n:04d}.png'): return False
        with Image.open(f'{d}/{n:04d}.png') as im: return im.size==size[n]
    def one(n):
        g=f'{d}/{n:04d}'; make=lambda *how:subprocess.run(['pdftoppm','-gray','-png','-singlefile',*how,'-f',str(n),'-l',str(n),f,g],check=True)
        if os.path.exists(g+'.again'): make('-scale-to-x',str(size[n][0]),'-scale-to-y',str(size[n][1]))
        else:
            r=subprocess.run([exe,f,d,res,str(n),str(n),'pictures'],capture_output=True,text=True); assert r.returncode!=2,f'{exe} is older than ocr.swift: delete it'
            if not fits(n): make('-r',res)
        if fits(n): return 0
        if os.path.exists(g+'.png'): os.remove(g+'.png') # never a picture that the boxes of the readings do not fit
        return n
    with cf.ThreadPoolExecutor(jobs) as ex: bad=[n for n in ex.map(one,size) if n]
    assert not bad,f'{scan["item"]}: pictures that do not come back in the size at which they were read: {bad}; was "dpi" or the PDF changed?'
    print(scan['item'],len(size),'pictures made again; their readings stay')
def vision(book,scan,jobs=4,again=False):
    f=pdf(book,scan); d=folder(book,scan); n=leaves(book,scan); exe=program(); step=12; res=str(dpi(book,scan))
    if scan.get('half'): halves(book,scan)
    else: restore(book,scan,exe,res) # first of all: the Vision program would read a page without a picture anew
    todo=[a for a in range(1,n+1,step) if any(not os.path.exists(f'{d}/{k:04d}.json') for k in range(a,min(n,a+step-1)+1))]
    with cf.ThreadPoolExecutor(jobs) as ex:
        for r in ex.map(lambda a:subprocess.run([exe,f,d,res,str(a),str(min(n,a+step-1))],capture_output=True,text=True),todo):
            if r.returncode or 'failed' in r.stdout or 'no picture' in r.stdout: print(r.stdout[-300:],r.stderr[-300:])
    left=[k for k in range(1,n+1) if not os.path.exists(f'{d}/{k:04d}.json')]
    if left and not again and not scan.get('half'): # Apple's reader refuses a few PDFs
        print(scan['item'],len(left),'pictures made by pdftoppm',flush=True)
        with cf.ThreadPoolExecutor(6) as ex: list(ex.map(lambda k:subprocess.run(['pdftoppm','-gray','-png','-singlefile','-r',res,'-f',str(k),'-l',str(k),f,f'{d}/{k:04d}'],check=True),left))
        return vision(book,scan,jobs,True)
    print(scan['item'],n,'pages; read by Vision:',sum(os.path.exists(f'{d}/{k:04d}.json') for k in range(1,n+1)))
TSV_HEADER = 'level page_num block_num par_num line_num word_num left top width height conf text'.split()

def check_tsv(path):
    """Tesseract emits a page row even for a blank image."""
    with path.open(encoding='utf8') as f:
        if f.readline().rstrip('\n').split('\t') != TSV_HEADER:
            raise ValueError(f'Incomplete Tesseract header: {path}')
        rows = 0
        for line in f:
            cols = line.rstrip('\n').split('\t', 11)
            if not line.endswith('\n') or len(cols) != 12 or (rows == 0 and cols[0] != '1'):
                raise ValueError(f'Incomplete Tesseract row {rows+1}: {path}')
            rows += 1
        if not rows:
            raise ValueError(f'Missing Tesseract page row: {path}')

def tesseract(book,scan,jobs=JOBS):
    d=folder(book,scan); todo=[f[:-4] for f in sorted(os.listdir(d)) if re.fullmatch(r'\d{4}\.png',f) and not os.path.exists(f'{d}/{f[:-4]}.tsv')]; env=dict(os.environ,OMP_THREAD_LIMIT='1')
    def one(k):
        Path(f'{d}/{k}.part.tsv').unlink(missing_ok=True)
        with tempfile.TemporaryDirectory(dir=d) as tmp:
            base = Path(tmp) / k
            r = subprocess.run(['tesseract',f'{d}/{k}.png',str(base),'-l','eng','--psm',
                                str(scan.get('psm',3)),'--dpi','300','tsv'],
                               capture_output=True,text=True,env=env)
            if r.returncode:
                raise RuntimeError(f'Tesseract failed for {book} {k} ({r.returncode}): {r.stderr[-200:]}')
            result = base.with_suffix('.tsv')
            check_tsv(result)
            os.replace(result, f'{d}/{k}.tsv')
    with cf.ThreadPoolExecutor(jobs) as ex: list(ex.map(one,todo))
    print(scan['item'],'read by Tesseract:',sum(f.endswith('.tsv') for f in os.listdir(d)))
def repair(book,scan):
    """pages on which Vision sees far fewer words than the archive's OCR or Tesseract: the picture is made again by another program (some PDF layers stay white) and read again"""
    d=folder(book,scan); f=pdf(book,scan); bad=[]
    if scan.get('half'): return
    for n in range(1,leaves(book,scan)+1):
        W,H,R=readings(book,scan,n); w={e:sum(len(re.sub(r'\W','',x[0]))>1 for l in R.get(e,[]) for x in l) for e in 'atv'}
        if max(w['a'],w['t'])>40 and w['v']<.4*max(w['a'],w['t']) and not os.path.exists(f'{d}/{n:04d}.again'): bad.append(n)
    for n in bad:
        W,H,_=readings(book,scan,n); subprocess.run(['pdftoppm','-gray','-png','-singlefile','-scale-to-x',str(W),'-scale-to-y',str(H),'-f',str(n),'-l',str(n),f,f'{d}/{n:04d}'],check=True); open(f'{d}/{n:04d}.again','w').close()
        for x in ('json','tsv'):
            if os.path.exists(f'{d}/{n:04d}.{x}'): os.remove(f'{d}/{n:04d}.{x}')
    if bad: print(scan['item'],'pictures made again:',bad); vision(book,scan); tesseract(book,scan)
def archive_pages(f):
    """_djvu.xml.gz -> [(width, height, [line…])] with the boxes in its own pixels"""
    s=gzip.open(f,'rt',encoding='utf8').read(); out=[]
    for p in s.split('<OBJECT ')[1:]:
        h=p[:p.index('>')]; W,H=int(re.search(r'\bwidth="(\d+)"',h)[1]),int(re.search(r'\bheight="(\d+)"',h)[1]); L=[]
        for l in re.findall(r'<LINE>(.*?)</LINE>',p,re.S):
            w=[]
            for a,t in re.findall(r'<WORD ([^>]*)>(.*?)</WORD>',l,re.S):
                c=[int(x) for x in re.search(r'coords="([\d,\-]+)"',a)[1].split(',')]; q=re.search(r'x-confidence="(-?\d+)"',a); t=html.unescape(t).strip()
                if t: w.append([t,min(c[0],c[2]),min(c[1],c[3]),max(c[0],c[2]),max(c[1],c[3]),max(0,int(q[1]))/100 if q else .5])
            if w: L.append(w)
        out.append((W,H,L))
    return out
def tsv(f):
    L={}
    for r in open(f,encoding='utf8').read().split('\n')[1:]:
        c=r.split('\t')
        if len(c)>11 and c[0]=='5' and c[11].strip(): x,y,w,h=map(int,c[6:10]); L.setdefault(tuple(c[2:5]),[]).append([c[11].strip(),x,y,x+w,y+h,max(0,float(c[10]))/100])
    return list(L.values())
def seen(j):
    """Vision's lines as words: its boxes belong to the blank-separated words in order"""
    out=[]
    for l in j:
        t=l['t'].split(' '); t=[x for x in t if x]
        if t: out.append([[x,*b,l['p']] for x,b in zip(t,l['w'])])
    return out
def fit(A,T):
    """where the archive's words really stand: its OCR may have counted the bare picture and the PDF page has a margin around it. Words that stand once in both readings give scale and place"""
    c=lambda L:{k:v[0] for k,v in _group(L).items() if len(v)==1 and len(k)>4}; a,t=c(A),c(T); q=[((a[k][1]+a[k][3])/2,(a[k][2]+a[k][4])/2,(t[k][1]+t[k][3])/2,(t[k][2]+t[k][4])/2) for k in sorted(a.keys()&t.keys())]
    if len(q)<12: return A
    med=lambda v:sorted(v)[len(v)//2]
    if med([abs(x[2]-x[0]) for x in q])<18 and med([abs(x[3]-x[1]) for x in q])<13: return A # it fits
    out=[]
    for i in (0,1): # scale from pairs that stand far apart
        s=[(y[i+2]-x[i+2])/(y[i]-x[i]) for j,x in enumerate(q) for y in q[j+1:] if abs(y[i]-x[i])>300]; k=med(s) if len(s)>9 else 1; out.append((k,med([x[i+2]-k*x[i] for x in q])))
    (sx,ox),(sy,oy)=out; return [[[w[0],round(w[1]*sx+ox),round(w[2]*sy+oy),round(w[3]*sx+ox),round(w[4]*sy+oy),w[5]] for w in l] for l in A]
def _group(L):
    g={}
    for l in L:
        for w in l: g.setdefault(w[0],[]).append(w)
    return g
def tall(l,R):
    """does this line of Vision run over two printed lines? Two rows of another engine lie in its height"""
    y0,y1=_mid([w[2] for w in l]),_mid([w[4] for w in l]); x0,x1=l[0][1],l[-1][3]
    if len(l)<3: return False
    for e in 'ta':
        y=sorted((k[2]+k[4])/2 for k in ([min(w[0] for w in q),0,_mid([w[2] for w in q]),0,_mid([w[4] for w in q])] for q in R.get(e,[]) if sum(len(w[0]) for w in q)>4 and min(q[-1][3],x1)-max(q[0][1],x0)>.3*(x1-x0)) if y0<(k[2]+k[4])/2<y1)
        if len(y)>1 and y[-1]-y[0]>.3*(y1-y0): return True
    return False
def _mid(v): return sorted(v)[len(v)//2]
def agreed(R):
    """long words that both the archive's OCR and Tesseract read"""
    import collections
    c=lambda e:collections.Counter(re.sub(r'\W','',w[0]).lower() for l in R.get(e,[]) for w in l if len(re.sub(r'\W','',w[0]))>3); return c('a')&c('t') if R.get('a') and R.get('t') else c('t')
def share(R):
    """how much of that Vision has: 0 … 1"""
    import collections
    k=agreed(R); v=collections.Counter(re.sub(r'\W','',w[0]).lower() for l in R['v'] if not tall(l,R) for w in l); n=sum(k.values()); return sum((k&v).values())/n if n>30 else 1
def again(book,scan,jobs=3):
    """Vision loses lines where the page has wide margins, and reads two close lines as one: such a page is read again from two pieces cut close round the type, with white rows between close lines; the boxes are counted back. The better reading stays, the first one is kept as NNNN.first"""
    from PIL import Image
    d=folder(book,scan); exe=program(); GAP=44; EDGE=30; todo=[]
    for n in range(1,leaves(book,scan)+1):
        if os.path.exists(f'{d}/{n:04d}.first') or not os.path.exists(f'{d}/{n:04d}.png') or not os.path.exists(f'{d}/{n:04d}.json'): continue
        W,H,R=readings(book,scan,n,True); two=any(tall(l,R) for e in 'vu' for l in R[e])
        if two or share(R)<.93: todo.append((n,two))
    t=f'{d}/again'; os.makedirs(t,exist_ok=True); better=[]
    def one(job):
        n,two=job; W,H,R=readings(book,scan,n,True); im=Image.open(f'{d}/{n:04d}.png').convert('L'); w,h=im.size; rows=[]; x=[k for e in 'at' for l in R.get(e,[]) for k in l if re.search(r'\w{3}',k[0]) and k[4]-k[2]<90]
        if len(x)<8: return
        q=len(x)//200; x0=max(0,sorted(k[1] for k in x)[q]-70); x1=min(w,sorted(k[3] for k in x)[-1-q]+70); y0=max(0,min(k[2] for k in x)-45); y1=min(h,max(k[4] for k in x)+45)
        for e in 'ta':
            for l in R.get(e,[]):
                if sum(len(k[0]) for k in l)<3: continue
                y=_mid([(k[2]+k[4])/2 for k in l])
                if _mid([k[4]-k[2] for k in l])<70 and all(abs(y-r)>24 for r in rows): rows.append(y)
        rows.sort(); px=im.crop((int(x0+.1*(x1-x0)),0,int(x1-.1*(x1-x0)),h)).point(lambda v:255 if v<128 else 0).resize((1,h),Image.BOX).load(); cuts=[]
        for a,b in zip(rows,rows[1:]):
            if b-a>=30: cuts.append(min(range(int(a+(b-a)*.35),int(b-(b-a)*.3)+1),key=lambda y:(px[0,y],abs(y-(a+b)/2))))
        cuts=[c for c in cuts if y0<c<y1]; gap=GAP if two else 0; mid=min(cuts,key=lambda c:abs(c-(y0+y1)/2),default=None); parts=[(y0,mid),(mid,y1)] if mid and y1-y0>700 else [(y0,y1)]; J=dict(on=[],off=[])
        for i,(a,b) in enumerate(parts):
            c=[k for k in cuts if a<k<b]; paper=sorted(im.crop((x0,a,x1,b)).resize((50,50)).tobytes())[1800]; new=Image.new('L',(x1-x0,b-a+gap*len(c)+2*EDGE),paper); y=a; at=[]
            for k,z in enumerate(c+[b]): at.append((EDGE+y-a+gap*k,y,z)); new.paste(im.crop((x0,y,x1,z)),(0,at[-1][0])); y=z
            nr=2*n-1+i; new.save(f'{t}/{nr:04d}.png'); subprocess.run([exe,'none.pdf',t,'72',str(nr),str(nr)],capture_output=True)
            if not os.path.exists(f'{t}/{nr:04d}.json'): return
            j=json.load(open(f'{t}/{nr:04d}.json',encoding='utf8')); os.remove(f'{t}/{nr:04d}.png'); os.remove(f'{t}/{nr:04d}.json')
            def back(y):
                p,u,z=max((q for q in at if q[0]<=y),default=at[0]); return min(u+y-p,z)
            for e in ('on','off'):
                for l in j[e]:
                    for q in [l['b'],*l['w']]: m,k=(q[1]+q[3])/2,q[3]-q[1]; m=back(m); q[0]+=x0; q[2]+=x0; q[1]=round(m-k/2); q[3]=round(m+k/2)
                J[e]+=j[e]
        old=json.load(open(f'{d}/{n:04d}.json',encoding='utf8')); N=dict(R,v=seen(J['on']),u=seen(J['off'])); a,b=share(R),share(N)
        if b<a: open(f'{d}/{n:04d}.first','w').close(); return # an empty file: looked at, the first reading was better
        os.rename(f'{d}/{n:04d}.json',f'{d}/{n:04d}.first'); json.dump(dict(old,**J),open(f'{d}/{n:04d}.json','w',encoding='utf8'),ensure_ascii=False); better.append((n,round(a,2),round(b,2)))
    with cf.ThreadPoolExecutor(jobs) as ex: list(ex.map(one,todo))
    if not os.listdir(t): os.rmdir(t)
    print(scan['item'],'pages on which Vision lost lines or read two as one:',len(todo),'· read again and better:',len(better),*(f'· share of the words before {sum(x[1] for x in better)/len(better):.2f}, now {sum(x[2] for x in better)/len(better):.2f}' for _ in better[:1])); return better
def readings(book,scan,n,raw=False):
    """page n (from 1) of a scan: (width, height, {engine:lines})"""
    d=folder(book,scan); j=json.load(open(f'{d}/{n:04d}.json',encoding='utf8'))
    if book in ('T3','T4'):
        import prepare_testimonies
        j=prepare_testimonies.annotations(book,scan['item'],n,j)
    W,H=j['w'],j['h']; R={'v':seen(j['on']),'u':seen(j['off'])}
    f=f'{d}/{n:04d}.tsv'
    if os.path.exists(f): R['t']=tsv(f)
    a=archive(book,scan); k=((n+1)//2 if scan.get('half') else n)-1+shift(book,scan)
    if a and 0<=k<len(a):
        w,h,L=a[k]
        if scan.get('half'):
            global _H
            if d not in _H: _H[d]=json.load(open(d+'/halves.json'))
            cut,full,_=_H[d][str((n+1)//2)]; o=cut if n%2==0 else 0; q=full/w; R['a']=[[[t,round(x0*q)-o,round(y0*H/h),round(x1*q)-o,round(y1*H/h),c] for t,x0,y0,x1,y1,c in l if (x0+x1)/2*q>=cut and n%2==0 or (x0+x1)/2*q<cut and n%2] for l in L]; R['a']=[l for l in R['a'] if l]
        else: R['a']=[[[t,round(x0*W/w),round(y0*H/h),round(x1*W/w),round(y1*H/h),c] for t,x0,y0,x1,y1,c in l] for l in L]
    if not raw:
        if R.get('a') and R.get('t'): R['a']=fit(R['a'],R['t'])
        for e in 'vu': R[e]=[l for l in R[e] if not tall(l,R)] # two lines read as one are no reading
    return W,H,R
_A={}; _H={}; _S={}
def shift(book,scan):
    """the archive's OCR may count its pictures otherwise than the PDF (a colour card, a cover left out): the shift at which its words are those Tesseract reads"""
    if 'xml_shift' in scan: return scan['xml_shift']
    if not archive(book,scan): return 0
    d=folder(book,scan)
    if d not in _S:
        a=archive(book,scan); two=2 if scan.get('half') else 1; N=leaves(book,scan)//two; score={k:0 for k in range(-4,5)}; bag=lambda t:set(re.findall(r'[a-z]{5,}',t.lower()))
        for i in range(1,24):
            n=N*i//24; t=set().union(*[bag(' '.join(w[0] for l in tsv(f'{d}/{m:04d}.tsv') for w in l)) for m in range(two*(n-1)+1,two*n+1) if m>0 and os.path.exists(f'{d}/{m:04d}.tsv')])
            for k in score:
                if t and 0<=n-1+k<len(a): score[k]+=len(t&bag(' '.join(w[0] for l in a[n-1+k][2] for w in l)))/len(t)
        _S[d]=max(score,key=lambda k:(score[k],-abs(k)))
        if (_S[d] or score[_S[d]]<8) and __import__('multiprocessing').parent_process() is None: print(f'{scan["item"]}: the archive OCR is shifted by {_S[d]} pictures (agreement {score[_S[d]]/23:.2f}; at 0: {score[0]/23:.2f})',flush=True)
    return _S[d]
def archive(book,scan):
    f=scan.get('xml',scan['item']+'_djvu.xml.gz')
    if not f: return None
    if f not in _A: _A[f]=archive_pages(f'{SRC}/{book}/{f}')
    return _A[f]
def clean(book,S):
    """the page pictures away (they can be made again from the PDF); the readings stay"""
    for s in S['scans']:
        d=folder(book,s)
        for f in os.listdir(d):
            if f.endswith('.png'): os.remove(f'{d}/{f}')
