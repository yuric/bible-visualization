"""Several readings of one page -> one line-by-line text, with a list of what stays doubtful.

1 lines: the lines of all engines are laid over each other by their height on the page
2 slots: inside a line the words are matched by spelling and place, so that every slot holds what each engine read there
3 a second scan is read in the same way and its words are matched to the slots of the page as further votes
4 every slot is decided in three parts: the marks before the word, the word, the marks after it"""
import re,math,collections,difflib,functools
from lexicon import words
WEIGHT=dict(a=1.0,t=1.0,v=.8,u=.65,A=.8,T=.8,V=.6,U=.5)   # capital letters: the same engines on the second scan
def norm(t):
    t=t.replace('¬','-').replace('’',"'").replace('‘',"'").replace('`',"'").replace('´',"'").replace('“','"').replace('”','"').replace('„','"').replace("''",'"').replace(',,','"') if t!=',,' else '"'
    t=t.replace('«','"').replace('»','"').replace('—','—').replace('–','—' ) if not re.search(r'\d[–—]\d',t) else t.replace('–','-').replace('—','-')
    t=re.sub(r'(?<!-)--(?!-)|---','—',t); t=re.sub(r'(?<=[,.;:?!"])-(?=[A-Za-z"\'])','—',t); t='—' if t in ('-','~','_') else re.sub(r'(?<=[,;:?!."])[-~]$','—',t); t=t.replace('ﬁ','fi').replace('ﬂ','fl').replace('ﬀ','ff').replace('…','...'); return t
def atoms(word):
    """an engine's word, divided at long dashes -> [[text,x0,y0,x1,y1,conf]…]"""
    t,x0,y0,x1,y1,c=word; t=norm(t); parts=[p for p in re.split(r'(—)',t) if p]
    if len(parts)<2: return [[t,x0,y0,x1,y1,c]] if t else []
    n=sum(len(p) for p in parts); out=[]; x=x0
    for p in parts: w=(x1-x0)*len(p)/n; out.append([p,round(x),y0,round(x+w),y1,c]); x+=w
    return out
class Line:
    def __init__(s): s.p=collections.defaultdict(list); s.x0=s.y0=10**9; s.x1=s.y1=0; s.a=s.b=0
    def put(s,e,ws,fit):
        if not s.p: s.a,s.b=fit
        s.p[e]+=ws; s.x0=min([s.x0]+[w[1] for w in ws]); s.x1=max([s.x1]+[w[3] for w in ws]); s.y0=min([s.y0]+[w[2] for w in ws]); s.y1=max([s.y1]+[w[4] for w in ws])
def fit(ws,slope):
    """height of the line's middle at x=0 and slope; single words borrow the page's slope"""
    c=[((w[1]+w[3])/2,(w[2]+w[4])/2,w[3]-w[1]) for w in ws]; m=sum(q for _,_,q in c) or 1; mx=sum(x*q for x,_,q in c)/m; my=sum(y*q for _,y,q in c)/m
    v=sum(q*(x-mx)**2 for x,_,q in c); b=sum(q*(x-mx)*(y-my) for x,y,q in c)/v if v>1e6 and len(c)>4 else slope; b=max(-.05,min(.05,b)); return my-b*mx,b
def median(v,d=0): v=sorted(v); return v[len(v)//2] if v else d
def lines(R,order='tavu'):
    """readings of one page -> [Line…] from top to bottom"""
    L=[]; R={e:[[a for w in l for a in atoms(w)] for l in R.get(e,[])] for e in R}; R={e:[l for l in v if l] for e,v in R.items()}
    hs=[w[4]-w[2] for e in R for l in R[e] if len(l)>4 for w in l]; H=median(hs,40)
    R={e:[x for l in v for x in torn(l,H)] for e,v in R.items()}; begin=[(e,l[0][1],(l[0][2]+l[0][4])/2) for e in R for l in R[e]]; other=lambda e,w:any(q!=e and {q,e}!={'u','v'} and abs(x-w[1])<.7*H and abs(y-(w[2]+w[4])/2)<.4*H for q,x,y in begin)
    R={e:[x for l in v for x in torn(l,H,lambda w,e=e:other(e,w))] for e,v in R.items()}
    slopes=[fit(l,0)[1] for e in R for l in R[e] if len(l)>5]; sl=median(slopes)
    for e in order:
        for l in sorted(R.get(e,[]),key=lambda l:-len(l)):
            if max(w[4]-w[2] for w in l)>8*H: continue # a picture taken for a letter
            f=fit(l,sl); x0=min(w[1] for w in l); x1=max(w[3] for w in l); best=None
            for m in L:
                gap=max(m.x0-x1,x0-m.x1)
                if gap>2.2*H: continue
                if gap>.7*H and len({q for q,x,y in begin if abs(x-max(x0,m.x0))<.7*H and abs(y-f[0]-f[1]*x)<.4*H}-{'u'})>1: continue # two engines begin a line here
                mx=(max(x0,m.x0)+min(x1,m.x1))/2; d=abs(f[0]+f[1]*mx-m.a-m.b*mx)
                d2=d+.5*H*(1-max(0,min(x1,m.x1)-max(x0,m.x0))/(x1-x0+1)) # rather the line that lies beside its whole length
                if d<.45*H and (best is None or d2<best[0]) and not clash(m.p.get(e,[]),l): best=(d2,m)
            if not best and len(l)>2: # a large first letter lifts the line of an engine from its height: known by its words
                mine=''.join(w[0] for w in l).lower()
                for m in L:
                    if abs(f[0]-m.a)<1.4*H and min(x1,m.x1)-max(x0,m.x0)>.7*(x1-x0) and not m.p.get(e):
                        r=max(difflib.SequenceMatcher(None,mine,''.join(w[0] for w in v).lower(),False).ratio() for v in m.p.values())
                        if r>.75 and (best is None or -r<best[0]): best=(-r,m)
            if best: best[1].put(e,l,f)
            else: m=Line(); m.put(e,l,f); L.append(m)
    for m in sorted(L,key=lambda m:m.x1-m.x0): # a piece an engine has set apart, inside a line the others read whole
        for n in L:
            if n is m or not n.p or n.x1-n.x0<m.x1-m.x0: continue
            x=(m.x0+m.x1)/2
            if abs(m.a+m.b*x-n.a-n.b*x)<.55*H and min(m.x1,n.x1)-max(m.x0,n.x0)>.7*(m.x1-m.x0) and not any(clash(n.p.get(e,[]),v) for e,v in m.p.items()):
                for e,v in m.p.items(): n.p[e]=n.p.get(e,[])+v
                m.p={}; break
    L=[m for m in L if m.p]
    for m in L:
        for e in m.p: m.p[e].sort(key=lambda w:w[1])
    return sorted(L,key=lambda m:m.a+m.b*(m.x0+m.x1)/2),H,sl
def torn(l,H,starts=lambda w:False):
    """a line an engine has read across a picture or a gap between columns, in its pieces; smaller gaps count when another engine begins a line there"""
    l=sorted(l,key=lambda w:w[1]); out=[[l[0]]]
    for w in l[1:]:
        g=w[1]-max(x[3] for x in out[-1])
        if g>2.2*H or g>.7*H and starts(w): out.append([w])
        else: out[-1].append(w)
    return out
def clash(have,new):
    """the same engine already has words at this place"""
    n=sum(1 for w in new for h in have if min(w[3],h[3])-max(w[1],h[1])>.5*min(w[3]-w[1],h[3]-h[1],10**6)+1); return n>max(1,.3*len(new))
_f=str.maketrans({'0':'o','1':'l','I':'l','i':'l','|':'l','!':'l','5':'s','S':'s','C':'c','O':'o','e':'c','6':'b','h':'b','8':'b','9':'g'})
@functools.lru_cache(200000)
def far(a,b):
    """0 same … 1 nothing in common"""
    if a==b: return 0
    x=re.sub(r"[^\w]",'',a); y=re.sub(r"[^\w]",'',b)
    if not x or not y: return .55 if not x and not y else .95
    if x.lower()==y.lower(): return .05
    if x.translate(_f).lower()==y.translate(_f).lower(): return .12
    return 1-difflib.SequenceMatcher(None,x,y,False).ratio()*.95
class Slot:
    __slots__=('r','x','mark','line')
    def __init__(s): s.r={}; s.x={}; s.mark=None; s.line=None
    def text(s,e): return ' '.join(s.r.get(e,[]))
def gather(net,ws,e,H):
    """one engine's words of a line into the network of slots (ordinary alignment; one word may lie over two slots and the other way round)"""
    if not net:
        for w in ws: s=Slot(); s.r[e]=[w[0]]; s.x[e]=[w[1],w[2],w[3],w[4],w[5]]; net.append(s)
        return net
    n,m=len(net),len(ws); INF=1e9; D=[[INF]*(m+1) for _ in range(n+1)]; B=[[None]*(m+1) for _ in range(n+1)]; D[0][0]=0
    box=[(min(b[0] for b in s.x.values()),max(b[2] for b in s.x.values())) for s in net]; T=[sorted({' '.join(v) for v in s.r.values()}) for s in net]
    def place(a0,a1,b0,b1):
        o=min(a1,b1)-max(a0,b0); return 0 if o>0 else min(1.,-o/H/2+.3)
    def cost(i0,i1,j0,j1):
        t=''.join(w[0] for w in ws[j0:j1]); g=min(far(x,t) for x in T[i0]) if i1-i0==1 else min(far(''.join(p),t) for p in zip(*[(T[k]*4)[:4] for k in range(i0,i1)]))
        return g+.6*place(box[i0][0],box[i1-1][1],ws[j0][1],ws[j1-1][3])
    GAP=.62
    for i in range(n+1):
        for j in range(m+1):
            if D[i][j]>=INF: continue
            d=D[i][j]
            for a,b in ((1,1),(1,0),(0,1),(1,2),(2,1),(1,3),(3,1)):
                if i+a>n or j+b>m: continue
                c=GAP if a*b==0 else cost(i,i+a,j,j+b)+(.08 if a*b>1 else 0)
                if d+c<D[i+a][j+b]-1e-9: D[i+a][j+b]=d+c; B[i+a][j+b]=(a,b)
    ops=[]; i,j=n,m
    while i or j: a,b=B[i][j]; ops.append((i-a,a,j-b,b)); i-=a; j-=b
    out=[]
    for i,a,j,b in reversed(ops):
        if a==0: s=Slot()
        else:
            s=net[i]
            for k in net[i+1:i+a]: # slots an engine has read as one word become one
                for q in k.r:
                    if q in s.r: s.r[q]=s.r[q]+k.r[q]; x=s.x[q]; y=k.x[q]; s.x[q]=[min(x[0],y[0]),min(x[1],y[1]),max(x[2],y[2]),max(x[3],y[3]),min(x[4],y[4])]
                    else: s.r[q]=k.r[q]; s.x[q]=k.x[q]
        if b: g=ws[j:j+b]; s.r[e]=[w[0] for w in g]; s.x[e]=[min(w[1] for w in g),min(w[2] for w in g),max(w[3] for w in g),max(w[4] for w in g),min(w[5] for w in g)]
        out.append(s)
    return out
def network(line,H,order='tavu'):
    net=[]
    for e in order:
        if line.p.get(e): net=gather(net,line.p[e],e,H)
    return net
PART=re.compile(r"^([\"'(\[*†‡•■♦.,_~|^]*)(.*?)([.,;:!?\"')\]*†‡•_~|^}{><»«\\/]*(?:\d{1,3}\s?)?[.,;:!?\"')\]*]*)$",re.S)
def split(t):
    """marks before, word, marks after (a note number stays with the marks after); pure marks count as marks after"""
    t=t.strip()
    if t=='—' or re.fullmatch(r'\W+',t): return '',t,''
    if re.fullmatch(r"[\"'(\[]*[\d:,;\-. ]+[.,;:!?\"')\]]*",t): m=re.match(r"^([\"'(\[]*)(.*?)([.,;:!?\"')\]]*)$",t); return m.groups()
    m=PART.match(t); a,w,z=m.groups()
    if not w: return '',t,''
    return a,w,z

# ---- deciding one slot -------------------------------------------------------------------------------------------------
class Votes:
    """decides slots with the help of a lexicon; notes=True: numbers after a word are note marks, not text"""
    LM=.6; SURE=4.0
    def __init__(s,lex,notes=False): s.lex=lex; s.notes=notes; s.cache={}
    def parts(s,t):
        """-> marks before, word, marks after, note number behind it ('?' = a mark no engine can read), note number before it"""
        t=t.strip(); n=pre=''
        if s.notes:
            m=re.match(r"^[*°]*(\d{1,2})[*°.]*\s+(?=[\"']?[A-Za-z])",t)
            if m: pre,t=m[1],t[m.end():]
            m=re.match(r"^(.*?[A-Za-z][A-Za-z'\-]*)((?:\s*[.,;:!?\"'—]|\s*\)){1,4})(\s?[^\s]{1,3}(?:\s[^\s]{1,2})?)?$",t) # word, marks, a superscript read as anything
            if m and (m[3] or re.search(r"\s|[.,;:!?][\"']+[?!]$",m[2]) or re.search(r"[\"'].*[\"']",m[2])):
                z=re.sub(r'\s','',m[2]); r=re.sub(r'\s','',m[3] or ''); k=re.match(r"[.,;:!?]?(?:'\"|\"'|\"|')?[.,;:!?—]?",z).end(); r=z[k:]+r; z=z[:k]
                if re.search(r"[.,;:!?][\"']+[?!]$|\"'$",z): r=z[-1]+r; z=z[:-1] # a small raised figure read as a mark
                if re.search(r"[A-Za-z]{3}",r) or not (re.search(r'[".,;?!:]',z) or z=="'" and re.search(r'\d',r)) or re.fullmatch(r"\s+(?:[A-Z]?[a-z]{2,3}|[IAaO])",m[3] or ''): pass
                else:
                    d=re.sub(r'\D','',r); n=d if d and len(d)<3 else '?' if r else ''; t=m[1]+z+('—' if r.endswith('—') and len(r)>1 else '')
            elif re.match(r"^.*[A-Za-z]{3,}\d{1,2}$",t): m=re.match(r"^(.*?)(\d{1,2})$",t); t,n=m[1],m[2]
        a,w,z=split(t); z=re.sub(r'[*†‡•_~|^}{><»«\\/]','',z); a=re.sub(r'[*†‡•■♦.,_~|^]','',a); return a,w.strip(),z.replace(' ',''),n,pre
    def pick(s,V,lm=None):
        """V: [(engine,reading)] -> (best, margin over the next, second best)"""
        C=dict.fromkeys(r for _,r in V);
        if len(C)==1 and lm is None: return next(iter(C)),99,None
        if not C: return '',99,None
        S={}
        for c in C:
            t=0
            for e,r in V:
                w=WEIGHT[e]
                if e in 'uU' and any(x==('v' if e=='u' else 'V') and y==r for x,y in V): w=.25 # Vision agreeing with itself says little
                if r==c: continue
                k=s.cache.get((r,c))
                if k is None: k=s.cache[r,c]=2.5 if r.lower()==c.lower() else 5+4*far(r,c)
                t-=w*k
            S[c]=round(t+(s.LM*lm(c) if lm else 0),9) # rounded: a tie must not hang on the order of the sum
        o=sorted(S,key=lambda c:-S[c]); return o[0],S[o[0]]-S[o[1]] if len(o)>1 else 99,o[1] if len(o)>1 else None
    def decide(s,r,prev,nxt,full,last=False):
        """r {engine:text} -> dict(w lead+word+trail, core, margin, second, …). full = engines that read this line at all"""
        P={e:s.parts(t) for e,t in r.items() if t}; V=[(e,p[1]) for e,p in P.items()]; mine=[e for e in P if e in 'atvu']; sure=len({*mine}&{'a','t'})+bool({*mine}&{'v','u'})>1
        V+=[(e,'') for e in sorted(full) if e not in P and (e in 'atvu' or not sure)] # what two engines see on the first scan is there
        core,m,two=s.pick(V,lambda c:s.lex.score(prev,c,nxt) if c else -6.);
        if not core: return dict(core='',a='',z='',n=[p[1]+p[2] for p in P.values()],pre=[],m=m,two=two,ma=99,mz=99)
        if ' ' not in core: # a reading that runs on into the next page or a caption: only its first word counts here
            for e,p in list(P.items()):
                if ' ' in p[1]:
                    f=re.match(r"^\W*[A-Za-z'\-]+[^A-Za-z]*",r[e]); q=s.parts(re.sub(r"(['\"]+)[^'\"]*['\"]$",r'\1',f[0].strip())) if f else p
                    if far(q[1],core)<.35: P[e]=q
                    else: del P[e]
        near=[(e,p) for e,p in P.items() if far(p[1],core)<.5] or list(P.items())
        a,ma,_=s.pick([(e,p[0]) for e,p in near]); z,mz,z2=s.pick([(e,p[2]) for e,p in near],None)
        dots=[(len(re.sub(r'[^.•·]','',m[2])),m[1]) for t in r.values() for m in [re.search(r"\w\s?([,;:!?]?)\s*((?:[.•·]\s*){2,})$",t)] if m] # three or four dots are often read by one engine only, but none invents them
        if dots and (max(dots)[0]>2 or len(dots)>1): n,q=max(dots); z=q+'.'*(4 if n>3 and not q else 3); ma=max(ma,2); mz=99
        if re.fullmatch(r'[,;:]\.',z): z=z[0]+'...'; mz=max(mz,2) # the first of three dots
        return dict(core=core,a=a,z=z,n=[p[3] for _,p in near if p[3]],pre=[p[4] for p in P.values() if p[4]],m=m,two=two,ma=ma,mz=mz,z2=z2)
