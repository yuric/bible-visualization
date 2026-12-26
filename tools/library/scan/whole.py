"""whole ID: is the finished book complete, and is every mark the printed one?

The work list of `build` only knows the doubts the tool had itself. This check starts from the other end: the finished text (cache_scan/<ID>.json) is laid
beside every engine's own reading of every page, as the engine gave it, before lines were matched, sorted out or voted on, and beside the ink of the picture.
It asks nothing twice: what stands under "text" or "seen" in the settings was looked at, and "checked": [[page, "words"], …] hides any other line.

 1 lines left out     every line of the first scan that is no text, with its reason, also those of one word
 2 words left out     words that two kinds of engines read and the book lacks
 3 another word       words the engines read otherwise, or hardly any engine read
 4 marks              places where the engines or the picture disagree with the mark in the book, the likeliest errors first
 5 paragraphs         lines that begin further in without a new paragraph, and the other way round
 6 ink                print in the column of the text that no line of the book covers
 7 the text itself    doubled marks, blanks on the wrong side, numbers alone on a line, pages without text"""
import re,os,sys,json,glob,math,collections,functools,bisect
import numpy as np
from PIL import Image
import common,pages,build,layout,sheet
from lexicon import Lexicon
from vote import median
WORD=re.compile(r"[A-Za-zÀ-ɏ0-9&½¼¾£]+(?:[-'’][A-Za-zÀ-ɏ0-9]+)*"); KIND=dict(a='a',t='t',v='v',u='v'); HEAVY=dict(a=1.,t=1.,v=.8,u=.4)
def bare(w): return re.sub(r'[^a-z0-9&½¼¾£ß-ɏ]','',w.lower().replace('æ','ae').replace('œ','oe'))
def nm(t):
    for a,b in (('“','"'),('”','"'),('„','"'),('«','"'),('»','"'),('‘',"'"),('’',"'"),('`',"'"),('´',"'"),("''",'"'),('–','—'),('--','—'),('•','.'),('·','.'),('¬','-'),('…','...'),('ﬁ','fi'),('ﬂ','fl')): t=t.replace(a,b)
    return t
def marks(g):
    """the marks between two words, without blanks; three or four dots are one sign"""
    g=re.sub(r'\s','',nm(g)); g=re.sub(r'[|~^*_\\/<>{}=+§†‡■♦°]','',g); g=re.sub(r"\.{3,}|(?<=[,;:])\.\.",'…',g); return g.replace("'\"",'"').replace("\"'",'"')
@functools.lru_cache(300000)
def far(a,b):
    """0 the same letters … 1 nothing in common"""
    if a==b: return 0
    if not a or not b: return 1
    row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        last,row[0]=row[0],i
        for j,y in enumerate(b,1): last,row[j]=row[j],min(row[j]+1,row[j-1]+1,last+(x!=y))
    return row[-1]/max(len(a),len(b))
def brief(x,y=''):
    """marks round the number of a note: the first one, a dash, and a quotation that begins behind it; what the engines make of the small figure itself is left out"""
    z=x+y; a=re.match(r'[.,;:?!]?["\']*[?!.]?',z)[0]; return re.sub("'",'"',re.match(r'[.,;:?!]?',a)[0])+('—' if '—' in z[1:] else '')+('"' if y.endswith('"') or re.search(r'—["\']$|\S["\'].*["\']$',z) and not y else '')
def like(a,b,d=.35): return bool(a) and bool(b) and abs(len(a)-len(b))<d*max(len(a),len(b)) and far(a,b)<d
# ---- two rows of words laid beside each other ----------------------------------------------------------------------------
def small(a,b,i0,i1,j0,j1):
    """a short stretch: every pairing of words, also one word against two -> [(from,to,from,to)…], cheapest"""
    n,m=i1-i0,j1-j0; D=[[1e9]*(m+1) for _ in range(n+1)]; B={}; D[0][0]=0
    for i in range(n+1):
        for j in range(m+1):
            d=D[i][j]
            if d>=1e9: continue
            for p,q in ((1,0),(0,1),(1,1),(1,2),(2,1),(2,2)):
                if i+p>n or j+q>m: continue
                if p and q:
                    x=''.join(a[i0+i:i0+i+p]); y=''.join(b[j0+j:j0+j+q]); f=far(x,y)
                    if p+q>2 and f>.34 or p+q>3 and f: continue
                    c=1.5*f+.12*(p+q-2)
                else: c=.72
                if d+c<D[i+p][j+q]: D[i+p][j+q]=d+c; B[i+p,j+q]=(p,q)
    out=[]; i,j=n,m
    while i or j: p,q=B[i,j]; out.append((i0+i-p,i0+i,j0+j-q,j0+j)); i-=p; j-=q
    return out[::-1]
def align(a,b):
    """long rows: runs of words that stand once in both are the anchors, what lies between is laid out by `small`"""
    out=[]; todo=[(0,len(a),0,len(b),5)]
    while todo:
        i0,i1,j0,j1,n=todo.pop(); head=[]; tail=[]
        while i0<i1 and j0<j1 and a[i0]==b[j0]: head.append((i0,i0+1,j0,j0+1)); i0+=1; j0+=1
        while i0<i1 and j0<j1 and a[i1-1]==b[j1-1]: tail.append((i1-1,i1,j1-1,j1)); i1-=1; j1-=1
        out+=head+tail
        if i0==i1: out+=[(i0,i0,j,j+1) for j in range(j0,j1)]; continue
        if j0==j1: out+=[(i,i+1,j0,j0) for i in range(i0,i1)]; continue
        if (i1-i0)*(j1-j0)<=1600: out+=small(a,b,i0,i1,j0,j1); continue
        for k in range(n,0,-1):
            A=collections.defaultdict(list); Z=collections.defaultdict(list); [A[tuple(a[i:i+k])].append(i) for i in range(i0,i1-k+1)]; [Z[tuple(b[j:j+k])].append(j) for j in range(j0,j1-k+1)]
            P=sorted((v[0],Z[g][0]) for g,v in A.items() if len(v)==1 and len(Z.get(g,()))==1); ends=[]; back=[]; idx=[]
            for q,(i,j) in enumerate(P): # the longest chain that rises in both
                x=bisect.bisect_left(ends,j); ends[x:x+1]=[j]; idx[x:x+1]=[q]; back.append(idx[x-1] if x else None)
            chain=[]; q=idx[-1] if idx else None
            while q is not None: chain.append(P[q]); q=back[q]
            if chain: break
        else:
            if (i1-i0)*(j1-j0)<=40000: out+=small(a,b,i0,i1,j0,j1)
            else: out+=[(i,i+1,j0,j0) for i in range(i0,i1)]+[(i1,i1,j,j+1) for j in range(j0,j1)]
            continue
        x,y=i0,j0
        for i,j in chain[::-1]:
            if i<x or j<y: continue
            if i>x or j>y: todo.append((x,i,y,j,k))
            out.append((i,i+1,j,j+1)); x,y=i+1,j+1
        if x<i1 or y<j1: todo.append((x,i1,y,j1,k))
    return sorted(out)
# ---- the book and the readings as rows of words --------------------------------------------------------------------------
def cut(t):
    """[(word, marks and blanks after it)…] and what stands before the first"""
    M=list(WORD.finditer(t)); return [(m[0],t[m.end():n.start() if n else len(t)]) for m,n in zip(M,M[1:]+[None])],t[:M[0].start()] if M else t
class Text:
    """the finished book as one row of words"""
    def __init__(s,B,notes):
        s.w=[]; s.k=[]; s.gap=[]; s.soft=[]; s.P=[]; s.note=set()
        for c in B['chapters']:
            s.gap[-1:]=[g+'\n' for g in s.gap[-1:]]
            for p in c['paras']:
                if p.get('h'): s.put(p['h'],'heading')
                s.gap[-1:]=[g+'\n' for g in s.gap[-1:]]; s.P.append((p,c,len(s.w))); t=p['t']; at=0
                for pos,n,label,_ in sorted((r for r in p['c'] if not r[1] and r[0]>=0),key=lambda r:r[0]):
                    s.put(t[at:pos],''); at=pos
                    if notes: s.note.add(len(s.w))
                    else: s.put(label,'label')
                s.put(t[at:],'')
    def put(s,t,soft):
        W,g=cut(t)
        if s.gap: s.gap[-1]+=g if W else t
        for w,z in W: s.w.append(w); s.k.append(bare(w)); s.gap.append(z); s.soft.append(soft)
def rows(lines,pitch):
    """an engine's lines from top to bottom, pieces of one line from left to right"""
    mid=lambda l:median([(w[2]+w[4])/2 for w in l]); L=sorted((l for l in lines if l),key=mid); out=[]
    for l in L:
        y=mid(l)
        if out and y-out[-1][0]<.42*pitch and not any(l[-1][3]>q[0][1] and l[0][1]<q[-1][3] for q in out[-1][1]): out[-1][1].append(l)
        else: out.append([y,[l]])
    return [[w for l in sorted(r,key=lambda l:l[0][1]) for w in l] for y,r in out]
class Row:
    """one engine's reading of one scan as one row of words"""
    def __init__(s): s.w=[]; s.k=[]; s.gap=[]; s.box=[]; s.leaf=[]; s.first=[]; s.alone=[]; s.line=[]; s.cut=False; s.lines=0; s.half={}; s.left={}
    def put(s,line,leaf):
        n=0; begin=len(s.w); s.lines+=1; edge=None
        for t,x0,y0,x1,y1,*_ in line:
            t=nm(t); W,g=cut(t); d=(x1-x0)/max(1,len(t)); q=len(g)
            if n==0: edge=edge if edge is not None and x0-edge<3*(y1-y0) else x0 if W or re.fullmatch(r'["\'“‘]+',t) else None
            if s.gap: s.gap[-1]+=(' ' if not s.gap[-1].endswith(' ') else '')+g
            for w,z in W:
                b=[round(x0+q*d),y0,round(x0+(q+len(w))*d),y1]; q+=len(w)+len(z)
                if s.cut and len(s.w)==begin and re.match('[A-Za-z]',w): s.w[-1]+='-'+w; s.k[-1]=bare(s.w[-1]); s.gap[-1]=z; s.half[len(s.w)-1]=(leaf,b); s.cut=False; n+=1; continue
                s.cut=False; s.w.append(w); s.k.append(bare(w)); s.gap.append(z); s.box.append(b); s.leaf.append(leaf); s.first.append(n==0); s.left.update({len(s.w)-1:edge} if n==0 and edge is not None else {}); s.alone.append(False); s.line.append(s.lines); n+=1
        new=len(s.w)-begin
        if 0<new<4 and new==n and all(re.fullmatch(r'\d{1,4}|[a-z]\d?',k) for k in s.k[-new:]) and any(re.search(r'\d',k) for k in s.k[-new:]): s.alone[-new:]=[True]*new
        s.cut=bool(new and re.match(r"\s*-[\s.,'\"]*$",s.gap[-1]))
def self_score(W,i,o):
    """how much better the word o would sit between the neighbours of word i than the word that stands there"""
    T=W.T; a=T.k[i-1] if i and not marks(T.gap[i-1]) else '.'; z=T.k[i+1] if i+1<len(T.w) and not marks(T.gap[i]) else '.'; return W.lex.score(a,o,z)-W.lex.score(a,T.k[i],z)
class Finding:
    def __init__(s,part,page,why,leaf=0,box=None,before='',word='',after='',reads='',weight=1.): s.part=part; s.page=page; s.why=why; s.leaf=leaf; s.box=box; s.before=before; s.word=word; s.after=after; s.reads=reads; s.weight=weight; s.n=0
def bared(a):
    """ink of one page that no box covers, in pieces: [(x0,y0,x1,y1,ink)…]; the mask is made coarser by 6 pixels and gathered sideways"""
    f,cover,bounds,edge,items,words,x=a; import ink,mark; k=ink.load(f); seen=mark.windows(k,items,x),mark.shapes(k,words,x)
    if bounds is None: return [],0,seen
    lo,top,hi,low=bounds; m=k.copy(); H,W=m.shape
    for x0,y0,x1,y1 in cover: m[max(0,int(y0)):int(y1),max(0,int(x0)):int(x1)]=False
    m[:,:max(0,int(lo))]=False; m[:,int(hi):]=False; m[:max(0,int(top))]=False; m[int(low):]=False; z=6; g=m[:H//z*z,:W//z*z].reshape(H//z,z,W//z,z).sum((1,3)); on=g>3; done=np.zeros_like(on); out=[]
    for y,x in zip(*np.nonzero(on)):
        if done[y,x]: continue
        st=[(y,x)]; done[y,x]=1; pts=[]
        while st:
            p,q=st.pop(); pts.append((p,q))
            for c in (p-1,p,p+1):
                for d in range(q-3,q+4):
                    if 0<=c<on.shape[0] and 0<=d<on.shape[1] and on[c,d] and not done[c,d]: done[c,d]=1; st.append((c,d))
        Y=[p for p,_ in pts]; X=[q for _,q in pts]; out.append((min(X)*z,min(Y)*z,(max(X)+1)*z,(max(Y)+1)*z,int(sum(g[p] for p in pts))))
    # letters stand on clean paper, the ink of a picture on grey
    grey=np.asarray(Image.open(f).convert('L')); paper=lambda x0,y0,x1,y1:np.percentile(grey[max(0,int(y0)-8):int(y1)+8,max(0,int(x0)-8):int(x1)+8],80) if x1>x0 and y1>y0 and y1>0 and x1>0 else 255; usual=np.median([paper(*b) for b in cover[::max(1,len(cover)//40)]]) if cover else 255
    out=[o for o in out if paper(*o[:4])>.9*usual]
    side=0
    if edge is not None: e=k[int(top):int(low),:3] if edge==0 else k[int(top):int(low),-3:]; side=len(ink.runs(e.any(1)))
    return out,side,seen
class Whole:
    def __init__(s,book,S):
        s.id=book; s.S=S; s.F=[]; s.B=json.load(open(f'{common.HERE}/cache_scan/{book}.json',encoding='utf8')); s.T=Text(s.B,bool(S.get('notes'))); s.lex=Lexicon(); s.K=build.Book(book,S,words=False); s.pitch=S['_body']['pitch']
        use=set(s.K.pages); s.leaf={p['n']:p for p in s.K.P if p['no'] in use}; s.R={}; s.read(); s.lay(); s.lines(); s.left(); s.extra(); s.other(); s.mark(); s.indents(); s.ink(); s.text()
    # ---- readings ----
    def read(s):
        """every engine of every scan; words that stand in a line the tool put aside are left to `left`"""
        s.names=[x for x in (bare(x) for x in [s.S['title'],s.S['short']]+[c[1] for c in s.S['chapters']]+s.S.get('heads',[])) if len(x)>3]
        s.stamps={}; s.areas=collections.defaultdict(list); s.inside=collections.defaultdict(set); [s.areas[q[0]].append(q[1:5]) for q in s.S.get('pictures',[])]
        for k_,scan in enumerate(s.S['scans'][:2]):
            k=k_
            if k==0: L=sorted(s.leaf)
            else:
                c=collections.Counter(x['q'][4] for p in s.leaf.values() for l in p['L'] for x in l.s if x.get('q')); L=sorted(n for n,m in c.items() if m>20)
            got={}
            for n in L:
                try: got[n]=pages.readings(s.id,scan,n)
                except FileNotFoundError: pass
            # heads and stamps: what stands first or last on many pages (“THE GREAT CONTROVERSY”, “Hosted by Google”)
            ends=collections.Counter(k for W,H,R in got.values() for q in {e:rows(R.get(e,[]),H/40) for e in 'av'}.values() for k in {re.sub(r'\d','',bare(''.join(w[0] for w in l))) for l in q[:2]+q[-2:] if len(l)<13} if len(k)>5); stamps=[]
            for t,m in ends.most_common(60):
                if m<4: break
                if not any(like(t,x,.3) for x in stamps): stamps.append(t)
            s.stamps[k_]=stamps+s.names
            for n,(W,H,R) in got.items():
                A=[l for l in s.leaf[n]['L'] if l.kind not in 'BVT'] if k==0 else []; Z=[l for l in s.leaf[n]['L'] if l.kind in 'BVT'] if k==0 else []; own=str(s.leaf[n]['no']) if k==0 else ''
                area=s.areas[s.leaf[n]['no']] if k==0 else []
                def aside(w):
                    x,y=(w[1]+w[3])/2,(w[2]+w[4])/2
                    if any(a[0]<=x<=a[2] and a[1]<=y<=a[3] for a in area): s.inside[s.leaf[n]['no']].update(bare(z) for z in WORD.findall(w[0])); return True
                    hit=lambda l:l.x0-12<=x<=l.x1+12 and abs(y-(l.y0+l.y1)/2)<.45*s.pitch; return any(hit(l) for l in A) and not any(hit(l) for l in Z)
                for e in 'atvu':
                    r=s.R.setdefault((k,e),Row()); out=rows(R.get(e,[]),s.pitch if k==0 else H/40)
                    if k==0: out=[l for l in ([w for w in l if not aside(w)] for l in out) if l]
                    bad=lambda l,z:own and re.sub(r'\W','',' '.join(w[0] for w in l))==own or s.head(l,stamps+(s.names if k>0 and z<3 else [])) or k>0 and re.fullmatch(r'\W*(?:\d+|\w{0,2})\W*(?:\d+|\w{0,2})\W*',' '.join(w[0] for w in l)); q=len(out); out=[l for z,l in enumerate(out) if not((z<4 or z>q-4) and bad(l,z))]
                    for l in out:
                        if l: r.put(l,n)
        s.R={k:r for k,r in s.R.items() if len(r.w)>.3*len(s.T.w)}
    def head(s,l,names): k=re.sub(r'\d','',bare(''.join(w[0] for w in l))); return len(l)<14 and (any(like(k,x) for x in names) or bool(re.fullmatch('chapter[ivxlcy1]*',k)))
    def head_like(s,k): k0=k; k=re.sub(r'^chapter[ivxlcy1]*(?= |$)','',re.sub(r'\d','',re.sub(r'chapter (?=[ivxlcy1]+\b)','chapter',k))).replace(' ',''); return bool(re.search('[a-z]',k0)) and not k or any(like(k,x,.25) for q in s.stamps.values() for x in q)
    def lay(s):
        """got[i][engine] = (its word, first and last place in its row); more[i][engine] = words it has before word i"""
        n=len(s.T.w); s.got=[{} for _ in range(n)]; s.more=collections.defaultdict(dict)
        for e,r in s.R.items():
            for i0,i1,j0,j1 in align(s.T.k,r.k):
                if i0==i1: s.more[i0].setdefault(e,[]).append(j0); continue
                if j0==j1: continue
                x=''.join(r.k[j0:j1]); y=''.join(s.T.k[i0:i1])
                for i in range(i0,i1): s.got[i][e]=(x if i1-i0==1 else s.T.k[i] if x==y else x,j0,j1)
        no={k:p['no'] for k,p in s.leaf.items()}; s.page=[0]*n; seen=[None]*n
        for i in range(n):
            c=collections.Counter(no[s.R[e].leaf[g[1]]] for e,g in s.got[i].items() if e[0]==0); seen[i]=c.most_common(1)[0][0] if c else None
        last=next((x for x in seen if x),0)
        for i in range(n):
            if seen[i] and (last<=seen[i]<=last+1 or last<=seen[i] and seen[i:i+12].count(seen[i])>5): last=seen[i]
            s.page[i]=last
    def lines(s):
        """the line of the first scan on which word i stands"""
        s.on=[None]*len(s.T.w)
        for i,g in enumerate(s.got):
            e=next((e for e in ((0,'t'),(0,'v'),(0,'a'),(0,'u')) if e in g),None)
            if not e: continue
            r=s.R[e]; j=g[e][1]; b=r.box[j]; m,y=(b[0]+b[2])/2,(b[1]+b[3])/2; L=[l for l in s.leaf[r.leaf[j]]['L'] if l.kind in 'BVT' and l.x0-30<m<l.x1+30]
            if L: s.on[i]=min(L,key=lambda l:abs(l.d['a'][0]+l.d['a'][1]*m-y))
    def kinds(s,E): return {(k,KIND[e]) for k,e in E}
    def box(s,i):
        for d in (0,1,-1,2,-2,3,-3):
            if 0<=i+d<len(s.got):
                for e in ((0,'t'),(0,'v'),(0,'a'),(0,'u')):
                    if e in s.got[i+d]: r=s.R[e]; j=s.got[i+d][e][1]; return r.leaf[j],r.box[j]
        return 0,None
    def find(s,part,i,j,why,reads,weight=1.,box=None):
        """a question about the words i … j-1 of the book"""
        N=len(s.T.w); t=lambda a,b:''.join(s.T.w[k]+(s.T.gap[k] or ' ') for k in range(max(0,a),min(b,N))); leaf,b=box or s.box(min(i,N-1)); w=''.join(s.T.w[k]+(s.T.gap[k] if k<j-1 else '') for k in range(i,j))
        f=Finding(part,s.page[min(i,N-1)],why,leaf,b,t(i-6,i),w,(s.T.gap[j-1] if j>i else '')+t(j,j+5),reads,weight); f.i=i; f.j=j; s.F.append(f); return f
    def says(s,i,E): return '  '.join(f"{'' if k==0 else k+1}{e}:{s.word(i,(k,e))}" for k,e in E)
    def word(s,i,e): g=s.got[i].get(e); r=s.R[e]; return '–' if not g else ' '.join(r.w[g[1]:g[2]])
    def between(s,f):
        """a question about what stands between two words shows both words, so that the answer can be written as it is printed; at the end of a paragraph the side in doubt"""
        i=f.i if f.part==4 else f.i-1; g=s.T.gap[i]; N=len(s.T.w); t=lambda a,b:''.join(s.T.w[k]+s.T.gap[k] for k in range(max(0,a),min(b,N))).replace('\n',' ¶ ')
        if '\n' not in g: f.before,f.word,f.after=t(i-5,i),s.T.w[i]+g+s.T.w[i+1],s.T.gap[i+1].split('\n')[0]+t(i+2,i+6); return
        a,b=g.split('\n')[0],g.split('\n')[-1]; left=f.part==2 or s.parted(f.me)[0]!=s.parted(f.best)[0]
        if left: f.before,f.word,f.after=t(i-6,i),s.T.w[i]+a,' ¶ '+b+t(i+1,i+4)
        else: f.before,f.word,f.after=t(i-4,i)+s.T.w[i]+a+' ¶ ',b+s.T.w[i+1],s.T.gap[i+1]+t(i+2,i+7)
    # ---- 1 ----
    def left(s):
        """every line that is not text, with its reason; running heads, titles, notes and specks only in one list"""
        s.same=collections.defaultdict(list); add=lambda k,p,t:s.same[k].append((p['no'],t))
        titles={re.sub(r'\d','',bare(x)) for c in s.B['chapters'] for x in [c['title']]+[q['h'] for q in c['paras'] if 'h' in q]}-{''}
        for p in s.leaf.values():
            K=[l for l in p['L'] if l.kind in 'BVT']
            for l in p['L']:
                if l.kind in 'BVT': continue
                t=l.own.strip() or l.t; k=re.sub(r'\d','',bare(t))
                if l.kind=='H' and l.why in('head','number of the chapter') and (len(k)<3 or any(like(k,x,.3) for x in s.names)): add('running heads and page numbers',p,t); continue
                if l.kind=='H' and not l.hand and len(k)>3 and K and l.y<min(m.y for m in K) and l.y<min((m.y for m in p['L'] if m is not l and re.search(r'\w\w',m.t)),default=9e9) and any(like(k,x,.25) for x in titles): add('running heads and page numbers',p,t); continue
                if l.kind=='H' and re.fullmatch(r'[\W\d_]*\d[\W\d_]*[ıilIlOo]?\W*',t): add('running heads and page numbers',p,t); continue
                if l.kind=='X' or re.fullmatch('chapter[ivxlc]*',k): add('chapter titles',p,t); continue
                if l.kind=='N' and s.S.get('notes'): add('notes at the foot',p,t); continue
                if not re.search(r'\w',t) and l.x1-l.x0<1.2*s.pitch: add('specks',p,t); continue
                inside=bool(K) and min(m.y for m in K)-1.2*s.pitch<l.y<max(m.y for m in K)+1.2*s.pitch; good=[w for w in WORD.findall(t) if s.lex.known(w) and (len(w)>1 or w in 'aAIO')]; column=not K or l.x1>min(m.x0 for m in K)-s.pitch and l.x0<max(m.x1 for m in K)+s.pitch; line=len(re.findall(r'[—_=~@¢«»|\-]',t))>=2
                if l.kind=='J' and not l.hand and (line and not any(len(w)>3 for w in good) or 'one engine' in l.why and (not good or not column) or not re.search(r'[a-zA-Z]{2}',t) and t not in 'IOAa'): add('ornaments, rules and scratches that an engine took for letters',p,t); continue
                f=Finding(1,p['no'],f'{l.kind} {l.why}',p['n'],[l.x0,l.y0,l.x1,l.y1],'',t[:110],'','  '.join(f'{e}:'+' '.join(x['r'][e] for x in l.s if e in x['r'])[:60] for e in 'atvu' if any(e in x['r'] for x in l.s)),(3 if inside else 0)+(2 if good else 0)-(4 if l.hand else 0)); f.key=k; s.F.append(f)
        G=[]; # a caption or a motto of several lines is one entry
        for f in sorted((f for f in s.F if f.part==1),key=lambda f:(f.page,f.box[1])):
            if G and G[-1].page==f.page and G[-1].why==f.why and f.why[0] in 'CMNJ' and f.box[1]-G[-1].box[3]<.8*s.pitch and len(f.key)>3 and len(G[-1].key)>3: g=G[-1]; g.word+=' / '+f.word; g.reads=''; g.weight=max(g.weight,f.weight); g.box=[min(g.box[0],f.box[0]),g.box[1],max(g.box[2],f.box[2]),f.box[3]]; g.key+=f.key; continue
            G.append(f)
        s.F=[f for f in s.F if f.part!=1]+G; s.aside=s.inside; [s.aside[p['no']].update(bare(w) for l in p['L'] if l.kind not in 'BVT' for w in WORD.findall(l.t)+WORD.findall(l.own)) for p in s.leaf.values()]
        often=collections.Counter(f.key for f in s.F if f.part==1 and len(f.key)>3)
        for f in s.F[:]:
            if f.part==1 and often[f.key]>(1 if f.why=='H head' else 4): s.same['the same line on many pages'].append((f.page,f.word)); s.F.remove(f)
    # ---- 2 ----
    def extra(s):
        notes=bool(s.S.get('notes'))
        for i in sorted(s.more):
            if not 0<i<len(s.T.w): continue
            C=collections.defaultdict(list)
            for e,J in s.more[i].items():
                r=s.R[e]; J=[j for j in J if r.k[j] and not(notes and re.fullmatch(r'\d{0,2}[a-z]?',r.k[j]) and (i in s.T.note or j and not r.gap[j-1].endswith(' ')))]
                if J: C[' '.join(r.k[j] for j in J)].append((e,J))
            G=[] # readings that are nearly the same count together
            for k,v in sorted(C.items(),key=lambda x:-len(x[1])):
                g=next((g for g in G if far(k.replace(' ',''),g[0].replace(' ',''))<.4 or min(len(k),len(g[0]))>2 and (k in g[0] or g[0] in k)),None); g[1].extend(v) if g else G.append([k,list(v)])
            for k,v in G:
                E=[e for e,_ in v]; K=s.kinds(E); first=[x for x in v if x[0][0]==0]; words=[w for w in k.split() if s.lex.known(w)==2 and (len(w)>1 or w in 'aio')]; short=len(k.replace(' ',''))<2 and k not in 'aio&'
                around=s.T.k[max(0,i-60):i+60]; seen=lambda:sum(w in around for w in k.split())>=.6*len(k.split())
                if s.head_like(k) or {z for _,z in K}=={'v'} and len(k.split())>1 and seen() or len(k.split())>1 and f' {k} ' in f" {' '.join(s.T.k[max(0,i-60):i+60])} " and not first and len(K)<2 or len(k.split())>2 and f' {k} ' in f" {' '.join(s.T.k[max(0,i-60):i+60])} " and len(K)<3: continue
                if len(K)<2 and not(len(words)>2 and len(words)>.7*len(k.split()) and sum(map(len,words))>9) or short and len(K)<3: continue
                e,J=(first or v)[0]; r=s.R[e]; b=(r.leaf[J[0]],[r.box[J[0]][0],r.box[J[0]][1],r.box[J[-1]][2] if r.line[J[0]]==r.line[J[-1]] else r.box[J[0]][2],r.box[J[0]][3]]) if e[0]==0 else None
                near=set().union(*(s.aside.get(s.page[min(i,len(s.page)-1)]+d,set()) for d in (-1,0,1))); W=[w for w in k.split() if len(w)>2]
                if not first and W and sum(w in near or any(far(w,x)<.3 for x in near if len(x)>3) for w in W)>=.6*len(W): continue
                if re.fullmatch('[ilIo1&j]{1,3}',k) and (re.search(r'\d',s.T.w[i-1]+s.T.w[i]) or k in s.T.k[i-1:i+1] or 'i' in s.T.k[i-1:i+1]): continue # a figure or the word I in another shape
                s.find(2,i,i,'the engines have words that the book lacks: '+' '.join(r.w[j] for j in J)[:120],'  '.join(f"{'' if q==0 else q+1}{x}:"+' '.join(s.R[q,x].w[j] for j in Y)[:60] for (q,x),Y in v),len(K)+.5*len(words)+(1 if first else 0)-(1 if k in s.T.k[max(0,i-3):i+3] else 0),b)
    # ---- 3 ----
    def other(s):
        E=sorted(s.R)
        for i in range(len(s.T.w)):
            if s.T.soft[i] =='label': continue
            me=s.T.k[i]; g=s.got[i]; K=s.kinds(e for e in g if g[e][0]==me); C=collections.defaultdict(list); [C[g[e][0]].append(e) for e in g if g[e][0]!=me]
            known=s.lex.known(s.T.w[i]); best=max(C.items(),key=lambda x:(len(s.kinds(x[1])),len(x[1])),default=None); w=0
            kb=len(s.kinds(best[1])) if best else 0; good=best and s.lex.known(best[0])
            if kb>1 and (kb>=len(K) or good and kb>=.5*len(K)): w=2+kb-len(K)*.5+(1 if good else -1)
            if len(K)<2: w=max(w,2.5-len(K)-(.5 if known==2 else 0)+(1 if best and s.lex.known(best[0]) else 0))
            if not known and not re.search(r'\d',me) and best and s.lex.known(best[0]): w=max(w,3)
            if best and not w and s.lex.known(best[0])==2 and known and len(me)>1:
                d=self_score(s,i,best[0])
                if d>4: w=1+d/8
            if len({KIND[e] for k,e in g if k==0 and g[k,e][0]==me})>2: w=0
            if best and known==2 and K and not good and not(' ' in best[0] and all(s.lex.known(x) for x in best[0].split())): w=0 # the other reading is no word: closer/cioser
            if best and w and re.search(r'\n\s*\n|^$',s.T.gap[i-1] if i else '') and bare(s.T.w[i][1:])==best[0]: w=0 # the large first letter of a chapter
            if best and s.S.get('notes') and re.sub(r'\b\d+[a-z]?\b','',best[0]).split()==[me]: w=0 # the number of a note
            if known and len(me)>1 and s.lex.low.get(me,0)<3 and not s.T.soft[i] and not re.fullmatch('[IVXLC]+',s.T.w[i]) and not(len(me)<4 and s.T.gap[i].startswith('.')):
                a=s.T.k[i-1] if i and not marks(s.T.gap[i-1]) else '.'; z=s.T.k[i+1] if i+1<len(s.T.w) and not marks(s.T.gap[i]) else '.'; o=s.lex.twin(a,s.T.w[i],z)
                if o: s.find(3,i,i+1,f'a rare word; «{o}» would sit better',s.says(i,E),4); continue
            if w and best and len(K)>1 and s.lex.known(me) and self_score(s,i,best[0])<-4: w=0
            if w>0:
                f=s.F[-1] if s.F and s.F[-1].part==3 else None
                if not best and f and f.why.startswith('hardly') and f.till==i-1: f.till=i; f.word=''.join(s.T.w[k]+s.T.gap[k] for k in range(f.i,i))+s.T.w[i]; f.after=s.T.gap[i]+''.join(s.T.w[k]+s.T.gap[k] for k in range(i+1,min(i+6,len(s.T.w)))); f.weight=max(f.weight,w); continue # a run of such words is one question
                f=s.find(3,i,i+1,'read otherwise' if best else 'hardly any engine read it',s.says(i,E),w); f.till=i
    # ---- 4 ----
    def mark(s):
        """the marks between two words of the book against those of every engine"""
        E=sorted(s.R); s.gaps=[]
        for i in range(len(s.T.w)-1):
            if s.T.soft[i]=='label' or s.T.soft[i+1]=='label' or s.T.soft[i]=='heading' and s.T.soft[i+1]=='': continue
            me=marks(s.T.gap[i]); C=collections.defaultdict(list); note=i+1 in s.T.note
            for e in E:
                g,h=s.got[i].get(e),s.got[i+1].get(e)
                if g and h and (h[1]==g[2] or note and 0<h[1]-g[2]<3):
                    r=s.R[e]; x=re.sub(r'^-$','',marks(r.gap[g[2]-1])); x=brief(x,marks(r.gap[h[1]-1]) if h[1]>g[2] else '') if note else x; C[x].append(e)
            if not C: continue
            me=brief(me) if note else me; s.gaps.append((i,me,{x:list(v) for x,v in C.items()})); n=sum(HEAVY[e] for v in C.values() for _,e in v); ok=sum(HEAVY[e] for _,e in C.get(me,[]))
            if ok>=.99*n: continue
            best=max(((x,v) for x,v in C.items() if x!=me),key=lambda x:sum(HEAVY[e] for _,e in x[1]))
            f=s.find(4,i,i+1,f'mark «{me or "none"}», also read «{best[0] or "none"}»','  '.join(f"{x or 'none'} "+' '.join(('' if k==0 else str(k+1))+e for k,e in v) for x,v in sorted(C.items(),key=lambda x:-len(x[1]))),1-ok/n); f.me=me; f.best=best[0]; f.C=C; f.feat=[1-ok/n,sum(HEAVY[e] for _,e in best[1])/n,*s.sense(i,me)]
    PAIRS=[p.split() for p in 'he be|hook book|hut but|had bad|hear bear|her ber|him bim|it if|is if|tear fear|then them|now how|new now|on oh|on or|or of|so to|we he|me we|lie he|he the|been seen|tune time|life fife|live love|lost last|race face|for far|than that|not nor|in m|must most|cast east|cat eat|far ear|band hand|bold hold|bow how|bead head|hath bath|modern modem|tiling thing|arid and|tho the|see sec|same some|come came|men man|those these|even oven|full fall|ail all|bat hat|hod god|dear clear|bum burn|deans means|horn born'.split('|')]
    def twins(s):
        """common words that differ in one worn letter (he, be): every place where the other word would sit about as well or better, and sure examples of both -> s.lookalikes for the picture"""
        s.lookalikes=collections.defaultdict(list); s.ask=collections.defaultdict(list); C=collections.defaultdict(set); want=collections.defaultdict(list); [(C[a].add(b),C[b].add(a)) for a,b in s.PAIRS]
        for i,k in enumerate(s.T.k):
            if k in C and not s.T.soft[i] and s.got[i] and s.T.w[i].islower(): want[k].append(i)
        def put(i):
            if i in done: return True
            e=next((e for e in ((0,'t'),(0,'v'),(0,'a'),(0,'u')) if e in s.got[i] and s.got[i][e][2]-s.got[i][e][1]==1),None)
            if not e: return False
            r=s.R[e]; j=s.got[i][e][1]; b=r.box[j]; m,y=(b[0]+b[2])/2,(b[1]+b[3])/2; L=[l for l in s.leaf[r.leaf[j]]['L'] if l.kind in 'BVT' and l.x0-30<m<l.x1+30]
            if j in r.half or not L: return False
            l=min(L,key=lambda l:abs(l.d['a'][0]+l.d['a'][1]*m-y)); s.lookalikes[r.leaf[j]].append((i,b,*l.d['a'])); done.add(i); return True
        done=set(); s.good=collections.defaultdict(list)
        for k,I in want.items():
            sure=lambda i:all(g[0]==k for g in s.got[i].values()) and len(s.got[i])>2; d={i:{o:self_score(s,i,o) for o in C[k]} for i in I}; J=[i for i in I if sure(i) and max(d[i].values())<-3]; s.good[k]=[i for i in J[::max(1,len(J)//220)] if put(i)]
            for i in I:
                for o,v in d[i].items():
                    read=sum(g[0]==o for g in s.got[i].values())
                    if (v>.5 or read and v>-3) and put(i): s.ask[k,o].append((i,v,read))
    def shapes(s):
        import mark
        for (k,o),I in sorted(s.ask.items()):
            A=[i for i in s.good[k] if i in s.form]; B=[i for i in s.good[o] if i in s.form]
            I=[x for x in I if x[0] in s.form]
            if len(A)<20 or len(B)<20 or not I: continue
            for (i,v,read),a in zip(I,mark.Shapes([s.form[i] for i in A+B],[k]*len(A)+[o]*len(B)).ask([s.form[i] for i,_,_ in I],k=11)):
                q=a.get(o,0); s.shape.append((i,k,o,round(v,2),read,round(q,2)))
                if q>.5 and v+8*(q-.5)>1.5 or q>.25 and v>4 and read: f=s.find(3,i,i+1,f'by its shape and its neighbours rather «{o}»',s.says(i,sorted(s.R)),3+q+v/10)
    def sense(s,i,me):
        """what the words say about the mark between them: a stop before a small letter; a single quotation mark that belongs to nothing; a mark between two words that usually follow each other; no mark where they never do"""
        a,b=s.T.w[i],s.T.w[i+1]; low=b[0].islower(); two=s.lex.two.get((s.T.k[i],s.T.k[i+1]),0); stop=bool(re.search(r'[.!?](?!…)',me)) and low and not re.search('"',me) and len(a)>3; lone=me.count("'")==1 and not a.endswith('s'); odd=bool(re.search(r'[.,;:!?]{2}|["\'][.,;:]|["\']{2}',me))
        return [float(stop),float(lone),float(odd),math.log1p(two) if me and me!='-' else 0.,math.log1p(two) if not me else 0.,float(me=='' and not low and s.lex.known(b.lower())==2 and b!='I')]
    def places(s):
        """where to look at a mark in the picture: every doubtful place, every place with a mark, and one in ten of the others: {leaf: [(i, middle of the word, its end, middle of the next, line)]}"""
        out=collections.defaultdict(list); doubt={f.i for f in s.F if f.part==4}; s.sure={}
        for i,me,C in s.gaps:
            first={x:[e for e in v if e[0]==0] for x,v in C.items()}; one=[x for x,v in first.items() if v]; same=len(one)==1 and one[0]==me and len({KIND[e[1]] for e in first[me]})>2
            if i not in doubt and (not me and i%10 or not same) or i+1 in s.T.note and i not in doubt or '—' in me: continue
            e=next((e for e in ((0,'t'),(0,'v'),(0,'a'),(0,'u')) if e in s.got[i] and e in s.got[i+1]),None)
            if not e: continue
            r=s.R[e]; j=s.got[i][e][2]-1; n=s.got[i+1][e][1]; leaf,b=r.half.get(j,(r.leaf[j],r.box[j])); y=(b[1]+b[3])/2; m=(b[0]+b[2])/2; L=[l for l in s.leaf[leaf]['L'] if l.kind in 'BVT' and l.x0-30<m<l.x1+30]
            if not L: continue
            l=min(L,key=lambda l:abs(l.d['a'][0]+l.d['a'][1]*m-y)); c=r.box[n]; same_line=r.line[n]==(r.line[j] if j not in r.half else r.line[j]+1) and r.leaf[n]==leaf and c[0]>b[0]
            out[leaf].append((i,m,b[2],(c[0]+min(c[2],c[0]+2*(c[3]-c[1])))/2 if same_line else None,*l.d['a']))
            if same: s.sure[i]=me
        return out
    @staticmethod
    def parted(m): a=re.search(r'(?:(?<=[^\'"])|^)["\'(\[]+$',m); return (m[:a.start()],m[a.start():]) if a and not re.fullmatch(r'["\']+',m) else (m,'')
    def judge(s):
        """the doubtful marks beside the sure ones: how much does the picture speak for the mark in the book, and for another one"""
        import mark
        def split(i,m): # is a quotation mark between two words the end of the first or the beginning of the second? the blank tells
            g=nm(s.T.gap[i]).replace('\n',' '); a,b=g.split(None,1) if re.search(r'\S\s+\S',g) else (g,'') if not g[:1].isspace() else ('',g); return marks(a),marks(b)
        I=[i for i in s.sure if i in s.seen]; D=[f for f in s.F if f.part==4 and f.i in s.seen]
        if len(I)<300 or not D: return
        A=mark.Teacher([s.seen[i][0] for i in I],[split(i,s.sure[i])[0] for i in I],mark.W1); B=mark.Teacher([s.seen[i][1] for i in I],[split(i,s.sure[i])[1] for i in I],mark.W2)
        for f,a,b in zip(D,A.ask([s.seen[f.i][0] for f in D]),B.ask([s.seen[f.i][1] for f in D])):
            x,y=split(f.i,f.me); f.see=(a,b); f.p=a.get(x,0)*b.get(y,0) if f.i+1 not in s.T.note else max([v for m,v in a.items() if m[:1]==f.me[:1]],default=0); top=max(a.items(),key=lambda v:v[1])[0]+max(b.items(),key=lambda v:v[1])[0]; f.top=top
            f.reads+=f"   the picture: {' '.join(f'{m or chr(8211)} {v:.0%}' for m,v in sorted(a.items(),key=lambda v:-v[1])[:3] if v>.05)}"+(f" ¦ {' '.join(f'{m or chr(8211)} {v:.0%}' for m,v in sorted(b.items(),key=lambda v:-v[1])[:2] if v>.05)}" if y or max(b,key=b.get,default='') else '')
    # ---- 5 ----
    def indents(s):
        """where does a line begin? against the lines round it, in every engine and scan"""
        starts={i for p,c,i in s.T.P}; first={i for p,c,i in s.T.P if p is c['paras'][0] or p.get('h')}; votes=collections.defaultdict(list)
        for e,r in s.R.items():
            if e[1]=='u': continue
            L=collections.defaultdict(list); at={g[e][1]:i for i,g in reversed(list(enumerate(s.got))) if e in g}
            for j in range(len(r.w)):
                if r.first[j] and j in at: L[r.leaf[j]].append(j)
            for J in L.values():
                for q,j in enumerate(J):
                    near=sorted(r.left.get(k,r.box[k][0]) for k in J[max(0,q-4):q+5] if k!=j and abs(r.box[k][1]-r.box[j][1])<6*s.pitch)
                    if len(near)<3: continue
                    votes[at[j]].append((e,(r.left.get(j,r.box[j][0])-median(near[:max(3,len(near)*2//3)]))/s.S['_body']['indent']))
        for i in sorted(votes):
            if s.on[i] is None or s.on[i].kind=='V' or i and s.on[i-1] is not None and s.on[i-1].kind=='V': continue
            v=votes[i]; n=len(s.kinds([e for e,_ in v])); inn=s.kinds([e for e,d in v if .5<d<1.6]); out=s.kinds([e for e,d in v if d<.35]); tell=' '.join(f"{'' if k==0 else k+1}{e}:{d:.1f}" for (k,e),d in v)
            if i and i not in starts and len(inn)>max(1,.5*n) and s.T.soft[i]=='' and (s.T.w[i][0].isupper() or re.search(r'[.?!]["”’]*\s*$',s.T.gap[i-1])): s.find(5,i,i+1,'the line begins further in, but no new paragraph',tell,1+(2 if re.search(r'[.?!]["”’]*\s*$',s.T.gap[i-1]) else 0)+(1 if s.T.w[i][0].isupper() else -1))
            elif i in starts and i not in first and len(out)>max(1,.5*n): s.find(5,i,i+1,'a new paragraph, but the line does not begin further in',tell,2)
        for i in sorted(starts-first):
            g=[e for e in s.got[i] if e[0]==0]
            if i not in votes and g and not any(s.R[e].first[s.got[i][e][1]] for e in g): s.find(5,i,i+1,'a new paragraph in the middle of a line','',2.5)
        X=s.S['_body']
        for i in range(1,len(s.T.w)):
            l=s.on[i]
            if l is not None and l is not s.on[i-1] and l.kind=='B' and not l.hand and len(l.s)<9 and 0<l.c<.83*X['c'] and 0<(l.xh or 0)<.94*X['x'] and l.x0>median([m.x0 for m in l.page['L'] if m.kind=='B' and len(m.s)>5],l.x0)+1.6*X['indent']:
                f=s.find(5,i,next((j for j in range(i+1,min(i+12,len(s.T.w))) if s.on[j] is not l),i+1),'a line in smaller letters away from the margin: a caption?',f'letters {l.c/X["c"]:.0%} of the usual width',3)
            else: continue
            q=re.search(r'[“‘"\']+$',f.before); f.before,f.word=(f.before[:q.start()],q[0]+f.word) if q else (f.before,f.word); q=re.match(r'[.,;:!?”’"\']+',f.after); f.word,f.after=(f.word+q[0],f.after[q.end():]) if q else (f.word,f.after)
        # a wide hole between two words that follow each other in the book: a caption beside the text, a word lost, two columns
        for i in range(1,len(s.T.w)):
            E=[]; near=[]
            for e,g in s.got[i].items():
                h=s.got[i-1].get(e)
                if e[0]==0 and h and g[1]==h[2] and h[2]-1 not in s.R[e].half:
                    r=s.R[e]; near.append(e); q=[r.box[z][0]-r.box[z-1][2] for z in range(max(1,g[1]-14),min(len(r.box),g[1]+14)) if z!=g[1] and r.line[z]==r.line[g[1]]==r.line[z-1]]; most=max(q,default=0)
                    if r.box[g[1]][0]-r.box[g[1]-1][2]<1.8*most: continue
                    if '..' not in s.T.gap[i-1] and r.line[g[1]]==r.line[g[1]-1] and r.box[g[1]][0]-r.box[g[1]-1][2]>4.2*s.S['_body']['x']+(1.6*s.S['_body']['x'] if re.search(r'[—”"]|\.\.',s.T.gap[i-1]) else 0): E.append(e)
            if len(s.kinds(E))>1 or E and len(E)==len(near) and len(E)>1: s.find(5,i-1,i+1,'a wide hole between these two words','',2.5)
    # ---- 6 ----
    def ink(s):
        import multiprocessing as mp; scan=s.S['scans'][0]; look=s.places(); s.shape=[]; s.twins(); J=[]; P=[]; x=s.S['_body']['x']; pics=collections.defaultdict(list); [pics[q[0]].append(q) for q in s.S.get('pictures',[])]; boxes=collections.defaultdict(list)
        size=lambda t:sum(3 if c=='—' else 1.2 if c in '“”"?!()[]' else .8 for c in t)*x+(.7*x if t else 0)
        for i,g in enumerate(s.got): # every word of the book, where each engine saw it, with the marks the book gives it: a mark the book lacks stays bare
            a=re.search(r'[“‘"\'(\[]*$',s.T.gap[i-1])[0] if i else ''; z=re.sub(r'\s','',re.sub(r'[“‘"\'(\[]+$','',s.T.gap[i])); m=size(z)+(2.2*x if i+1 in s.T.note else 0)
            if a=='' and re.search(r'—\s*$',s.T.gap[i-1] if i else ''): a='—'
            for e,(_,j0,j1) in g.items():
                if e[0]: continue
                r=s.R[e]; last=len(boxes[r.leaf[j0]])
                for j in range(j0,j1):
                    b=r.half[j] if j in r.half else (r.leaf[j],r.box[j]); boxes[r.leaf[j]].append(r.box[j]) if j in r.half else None
                    boxes[b[0]].append([b[1][0]-(size(a) if j==j0 and j not in r.half else 0),b[1][1],b[1][2]+(m if j==j1-1 else 0),b[1][3]])
        for n,p in sorted(s.leaf.items()):
            K=[l for l in p['L'] if l.kind in 'BVT']; f=f'{pages.folder(s.id,scan)}/{n:04d}.png'
            if not os.path.exists(f): continue
            cover=[(b[0]-8,b[1]-4,b[2]+10,b[3]+4) for b in boxes[n]]+[(l.x0-8,l.y0-3,l.x1+10,l.y1+3) for l in p['L'] if l.kind not in 'BVT']
            J.append((f,cover,None if not K or p['no'] in pics else (min(l.x0 for l in K)-.8*s.pitch,min(l.y0 for l in K)-.6*s.pitch,max(l.x1 for l in K)+.8*s.pitch,min(max(l.y1 for l in p['L'])+1.6*s.pitch,p['h']*.985)),((0 if n%2==0 else 1) if scan.get('half') else None),look.get(n,[]),s.lookalikes.get(n,[]),x)); P.append((n,p,K))
        if not J: return
        with mp.get_context('spawn').Pool(int(os.environ.get('JOBS',4))) as pool: out=pool.map(bared,J,8)
        s.seen={}; s.form={}; [(s.seen.update(q[0]),s.form.update(q[1])) for _,_,q in out]; s.judge(); s.shapes()
        for (n,p,K),(pieces,side,_) in zip(P,out):
            if side>5: s.F.append(Finding(6,p['no'],f'print touches the cut between the two pages in {side} places: "cuts" in the settings',n,None,weight=9))
            for x0,y0,x1,y1,k in pieces:
                w,h=x1-x0,y1-y0
                if max(w,h)<1.3*x and not any(b[1]<(y0+y1)/2<b[3]+.5*x and b[0]-4*x<(x0+x1)/2<b[2]+4*x for b in boxes[n]): continue # a speck far from every word
                if h<.55*x or w<.7*x or k<.12*w*h or k<4*x or h>2.6*s.pitch and w<2.5*s.pitch: continue
                if h<x and w>2*s.pitch and not any(b[1]<y0 and b[3]>y1 and b[2]>x0-3*s.pitch and b[0]<x1+3*s.pitch for b in boxes[n]): continue # a rule between two parts
                f=Finding(6,p['no'],f'print that no line covers, x {x0}–{x1}, y {y0}–{y1}',n,[x0,y0,x1,y1],weight=(2 if .8*x<h<2.4*s.pitch and .12<k/(w*h)<.6 else 0)+min(3,w/s.pitch)); s.F.append(f)
    # ---- 7 ----
    ODD=re.compile(r"[,;:]{2}|[.?!][,;:]|[,;:]\.(?!\.)|[“‘(\[]\s|\s[”)\]]|\s’(?=\s)|[“”]{2}|(?<!\.)\.\.(?!\.)|\s[,;:.?!](?!\.\.)|[a-z]’S\b|\b[A-Z]{2,}[a-z]+|\b[A-Z][a-z]+[A-Z]\w*|[a-z][.,;:!?][A-Za-z]|\w[-—]\s\w|\s-\w|\w -|&|—,|[“‘]$|(?<=\s)[b-hj-np-zB-HJ-NP-Z](?=\s[a-z])|(?<=[a-z]{3})\. (?=[a-z])|[|~^*_\\<>{}=+§†‡■♦]|(?<=\S)/|/(?=\S)")
    def text(s):
        """what needs no picture to be suspected"""
        for p,c,i0 in s.T.P:
            for q,t in ((0,p.get('h') or ''),(1,p['t'])):
                for m in s.ODD.finditer(t):
                    if re.fullmatch(r'\.[a-z]|[A-Z]’s',m[0]) or re.search(r'\b(?:i\.e|e\.g|M\.D|a\.m|p\.m|Mc|Mac)\W?$',t[max(0,m.start()-3):m.end()]): continue
                    k=min(max(0,i0+len(WORD.findall(t[:m.start()+1]))-1),len(s.T.w)-1) if q else i0; f=s.find(7,k,k+1,f'odd marks or letters «{m[0]}»','',2); u,v=m.span(); u=t.rfind(' ',0,u+(m[0][:1]==' ' or u and t[u-1]!=' '))+1 if u and t[u-1:u]!=' ' else u; v=v if t[v-1:v]==' ' or t[v:v+1]==' ' else t.find(' ',v) if t.find(' ',v)>0 else len(t); f.before=t[max(0,u-30):u]; f.word=t[u:v]; f.after=t[v:v+30]
        for i,g in enumerate(s.got):
            if s.T.soft[i]=='' and re.fullmatch(r'\d{1,4}|[a-z]\d?',s.T.k[i]) and len(s.kinds(e for e in g if e[0]==0 and s.R[e].alone[g[e][1]]))>1: s.find(7,i,i+1,'a number alone on its line stands in the text',s.says(i,sorted(s.R)),3)
        have=collections.Counter(s.page); there={p['no'] for p in s.K.P}; s.F+=[Finding(7,n,'this page gave no text' if n in there else 'there is no picture of this page',weight=4) for n in s.K.pages if have[n]<5]
def quiet(f,S):
    """was it looked at before? the words under "seen" or the new words under "text" hold the place asked about; "checked" hides whatever has these words"""
    t=nm(f.before+f.word+f.after); a=len(nm(f.before)); b=a+len(nm(f.word))
    for p,w,*_ in S.get('checked',[]):
        if p==f.page and w and (w==f.word[:60] or w==f.why.split(', ',1)[-1] if f.part in(1,6) else len(w)>7 and w in (f.before+f.word+f.after).replace('\n',' ')): return True
    if f.part in(2,3,4,7):
        for p,w in [(x[0],nm(x[1])) for x in S.get('seen',[])]+[(x[0],nm(x[2])) for x in S.get('text',[])]:
            if w and abs(p-f.page)<2 and len(w)<70:
                k=t.find(w)
                while k>=0:
                    if k<=a and b<=k+len(w)+(0 if f.part==4 else 1): return True
                    k=t.find(w,k+1)
    if f.part==5: return any(abs(x[0]-f.page)<2 and bare(x[1])[:12] and bare(f.word+f.after).startswith(bare(x[1])[:12]) for x in S.get('breaks',[]))
    return False
# how likely is the mark in the book wrong? fitted to the corrections of eight finished books, each tried with the weights of the other seven: the first 300 places of a book hold 97 in 100 of its wrong marks
LIKELY=dict(one=-6.17,engines=4.38,picture=1.69,both=.98,alt=.9,stop=4.05,lone=3.33,odd=.48,mark=.29,none=-.51,capital=1.89,first=-.18,two=-.61,quote=-.44)
def likely(f):
    p=getattr(f,'p',.5); a=f.feat; see=getattr(f,'see',None); alt=max((see[0].get(m,0) for m in f.C if m!=f.me),default=0) if see else 0; one=[x for x,v in f.C.items() if any(e[0]==0 for e in v)]; w=LIKELY
    x=w['one']+w['engines']*a[0]+w['picture']*(1-p)+w['both']*(1-p)*a[0]+w['alt']*alt+w['stop']*a[2]+w['lone']*a[3]+w['odd']*a[4]+w['mark']*a[5]+w['none']*a[6]+w['capital']*a[7]+w['first']*(one==[f.me])+w['two']*any(e[0] for v in f.C.values() for e in v)+w['quote']*(('"' in f.me)!=('"' in f.best)); return 1/(1+math.exp(-x))
PART={1:'lines of the first scan that are no text',2:'words the engines have and the book lacks',3:'words read otherwise',4:'marks, the likeliest errors first',5:'where paragraphs and lines begin',6:'print that no word of the book covers',7:'the text itself'}
def whole(book,S,most='400',*a):
    """work/whole.txt: every question numbered, with what the engines read; work/whole/sheet….png: their pictures; whole ID [most marks]. Answers: `answer ID FILE whole`"""
    import work
    W=Whole(book,S); D=work.folder(book)
    for f in W.F:
        if f.part==4: f.weight=likely(f)
        if f.part in(2,4): W.between(f)
        if f.part==5: f.line=(W.on[f.i].t if W.on[f.i] is not None else '')[:40]
    F=[f for f in W.F if not quiet(f,S)]; W.kept=F; marks_=sorted((f for f in F if f.part==4),key=lambda f:-f.weight); less=[f for k,f in enumerate(marks_) if k>=int(most) or f.weight<.012]; drop=set(map(id,less)); minor=[f for f in F if f.part==1 and f.weight<2]; drop|=set(map(id,minor))
    Q=sorted((f for f in F if id(f) not in drop),key=lambda f:(f.part,-f.weight if f.part==4 else 0,f.page,f.box[1] if f.box else 0,f.box[0] if f.box else 0)); keys={}
    os.makedirs(D+'/whole',exist_ok=True); [os.remove(x) for x in glob.glob(D+'/whole/sheet*.png')]; out=[]; last=0
    for n,f in enumerate(Q,1):
        f.n=n
        if f.part!=last: last=f.part; out.append(f'\n{f.part} {PART[f.part].upper()} ({sum(q.part==f.part for q in Q)})')
        out.append(f'{n} p.{f.page} [{f.why}] …{f.before}«{f.word}»{f.after}…'.replace('\n',' ¶ ')+(f'\n      {f.reads}' if f.reads else '')); keys[n]=[f.page,f.before.split('¶ ')[-1],f.word,f.after.split(' ¶')[0],f.why,getattr(f,'line',''),f.part]
    json.dump(keys,open(D+'/whole.json','w',encoding='utf8'),ensure_ascii=False)
    out.append('\nLINES LEFT OUT WITHOUT A QUESTION')
    for k,v in W.same.items():
        c=collections.defaultdict(list); [c[re.sub(r'\d+','#',t)].append(p) for p,t in v]; out.append(f'{k} ({len(v)}): '+'; '.join(f'{t[:60]} p.{",".join(map(str,P[:4]))}'+(f'… {len(P)}×' if len(P)>4 else '') for t,P in sorted(c.items(),key=lambda x:-len(x[1]))[:400]))
    out+=[f'p.{f.page} [{f.why}] {f.word}' for f in sorted(minor,key=lambda f:f.page)]; out.append(f'\nMARKS THE ENGINES READ DIFFERENTLY, BUT HARDLY WRONG ({len(less)})'); out+=[f'p.{f.page} …{f.before[-30:]}«{f.word}»{f.after[:20]}… {f.reads}'.replace('\n',' ¶ ') for f in less]
    open(D+'/whole.txt','w',encoding='utf8').write('\n'.join(out).lstrip()+'\n')
    for f in Q:
        f.tell=f.why; f.why='paragraph? '+f.why if f.part==5 else f.why if f.part!=4 else f'«{f.me or "none"}» or «{f.best or "none"}»'
    sheet.crops(book,S,[f for f in Q if f.box and f.leaf],D+'/whole'); c=collections.Counter(f.part for f in Q); print('whole: '+', '.join(f'{PART[k]} {c[k]}' for k in sorted(c))+f'; left out without a question: {sum(map(len,W.same.values()))+len(minor)} lines, {len(less)} marks'); print(D+'/whole.txt'); print(D+'/whole/sheet01.png …'); return W
