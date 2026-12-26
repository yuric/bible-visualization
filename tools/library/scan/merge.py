"""All readings of a book into one file: sources/<ID>/pdf/merged.json.gz
{"pages":[{"n":leaf,"w":,"h":,"H":height of a word,"slope":,"m":leaf of the second scan or 0,"lines":[{"b":[x0,y0,x1,y1],"a":[height at x=0, slope],"s":[{"r":{engine:text},"b":[x0,y0,x1,y1],"q":box in the second scan}…]}…]}…]}
The first scan gives the pages, lines and places; the second only adds votes."""
import json,gzip,re,os,collections,concurrent.futures as cf
from common import SRC,store
import pages,vote,ink
def merged(book): return f'{SRC}/{book}/pdf/merged.json.gz'
def pictures(book,scan,N):
    """stops before anything is replaced: without its picture a page would lose what is measured there"""
    gone=[n for n in N if not os.path.exists(f'{pages.folder(book,scan)}/{n:04d}.png')]; assert not gone,f'{scan["item"]}: {len(gone)} pictures are missing (leaf {", ".join(map(str,gone[:9]))} …); `read {book}` makes them again'
def one(book,scan,n,areas=()):
    """a page of one scan -> (w,h,H,slope,[(Line,network)…])"""
    W,H,R=pages.readings(book,scan,n)
    if book=='LP':
        import prepare_lp
        R=prepare_lp.for_merge(scan,n,R)
    if areas:
        out=lambda w:any(a<=(w[1]+w[3])/2<=c and b<=(w[2]+w[4])/2<=d for a,b,c,d in areas); R={e:[l for l in ([w for w in l if not out(w)] for l in v) if l] for e,v in R.items()}
    stamp(R,H); L,h,sl=vote.lines(R); return W,H,h,sl,[(l,vote.network(l,h)) for l in L]
def stamp(R,H):
    """"Hosted by Google", "Digitized by …" at the foot of the picture: out, before it is laid beside the text"""
    y=[(w[2]+w[4])/2 for v in R.values() for l in v for w in l if w[2]>.75*H and re.search(r'^(?:Hosted|Digitized|G[o0]{2}g[l1i\[]e?)',w[0])]
    if not y: return
    a,b=min(y)-.012*H,max(y)+.012*H
    for e,v in R.items(): R[e]=[l for l in ([w for w in l if not a<(w[2]+w[4])/2<b] for l in v) if l]
def best(s): v=[t for t in s['r'].values() if re.search(r'\w',t)] or s['r'].values(); return collections.Counter(v).most_common(1)[0][0]
def shingles(text):
    w=re.findall(r'[a-z]{2,}',text.lower()); return {' '.join(w[i:i+3]) for i in range(len(w)-2)}
def plain(book,scan,n):
    _,_,R=pages.readings(book,scan,n); e='a' if len(R.get('a',[]))>5 else 't'; return ' '.join(w[0] for l in R.get(e,[]) for w in l)
def partners(book,S):
    """leaf of the first scan -> leaf of the second with the same text"""
    a,b=S['scans'][:2]; na,nb=pages.leaves(book,a),pages.leaves(book,b); B=[shingles(plain(book,b,k)) for k in range(1,nb+1)]; at=collections.defaultdict(list)
    for k,x in enumerate(B):
        for g in x: at[g].append(k)
    out={}
    for n in range(1,na+1):
        g=shingles(plain(book,a,n)); c=collections.Counter(k for x in g if len(at[x])<4 for k in at[x])
        if c:
            k,m=min(c.items(),key=lambda q:(-q[1],q[0])) # of two equally good leaves the first, not the one a set happens to give first
            if m>=max(4,.25*min(len(g),len(B[k]))): out[n]=k+1
    return out
def strangers(x,y): return max(len(x),len(y))>3 or max(len(x),len(y))>1 and (bool(re.search('[A-Za-z]',x))!=bool(re.search('[A-Za-z]',y)) or bool(re.fullmatch(r'\W*\w?\d+\W*',x)) and bool(re.fullmatch(r'\W*[A-Za-z]{2,}\W*',y)))
def align(A,B):
    """two word sequences (texts) -> list of (i0,i1,j0,j1): equal words first, the gaps by the same alignment as inside a line"""
    import difflib
    ka=[re.sub(r'\W','',x).lower() or x for x in A]; kb=[re.sub(r'\W','',x).lower() or x for x in B]; out=[]
    for op,i0,i1,j0,j1 in difflib.SequenceMatcher(None,ka,kb,False).get_opcodes():
        if op=='equal': out+=[(i0+k,i0+k+1,j0+k,j0+k+1) for k in range(i1-i0)]; continue
        n,m=i1-i0,j1-j0
        if not n or not m or n*m>4000: out+=[(i,i+1,j0,j0) for i in range(i0,i1)]+[(i1,i1,j,j+1) for j in range(j0,j1)]; continue
        D={(0,0):(0,None)}
        for i in range(n+1):
            for j in range(m+1):
                if (i,j) not in D: continue
                d=D[i,j][0]
                for a,b in ((1,1),(1,0),(0,1),(1,2),(2,1),(1,3),(3,1)):
                    if i+a>n or j+b>m: continue
                    x,y=''.join(A[i0+i:i0+i+a]).replace('-',''),''.join(B[j0+j:j0+j+b]).replace('-',''); c=.62 if a*b==0 else vote.far(x,y)*(1.2 if a*b==1 else 2.5)+(.08 if a*b>1 else 0)
                    if a*b==1 and c>.9 and strangers(x,y): c=1.3 # nothing in common: two gaps, never a pair
                    if (i+a,j+b) not in D or d+c<D[i+a,j+b][0]-1e-9: D[i+a,j+b]=(d+c,(a,b))
        i,j=n,m; seg=[]
        while i or j: a,b=D[i,j][1]; seg.append((i0+i-a,i0+i,j0+j-b,j0+j)); i-=a; j-=b
        out+=seg[::-1]
    return out
def beside(seg,A,B):
    """a pair that looks little alike (a raised figure beside a word of the next page) stands only if a sure pair stands right beside it in both scans"""
    sure={g[0]:g[2] for g in seg if g[1]-g[0]==g[3]-g[2]==1 and vote.far(A[g[0]],B[g[2]])<.3}; out=[]
    for i0,i1,j0,j1 in seg:
        if i1>i0 and j1>j0 and vote.far(''.join(A[i0:i1]),''.join(B[j0:j1]))>.4 and not any(k in sure and abs(sure[k]-j0-(k-i0))<=1 for k in (i0-2,i0-1,i1,i1+1)): out+=[(i,i+1,j0,j0) for i in range(i0,i1)]+[(i1,i1,j,j+1) for j in range(j0,j1)]
        else: out.append((i0,i1,j0,j1))
    return out
def page(job):
    book,S,n,m,areas=job; W,H,h,sl,L=one(book,S['scans'][0],n,areas); out=[]
    for l,net in L:
        s=undo([dict(r={e:' '.join(v) for e,v in x.r.items()},b=box(x)) for x in net]); out.append(dict(b=[l.x0,l.y0,l.x1,l.y1],a=[round(l.a,1),round(l.b,5)],s=s,_=[best(x) for x in s]))
    k=ink.load(f'{pages.folder(book,S["scans"][0])}/{n:04d}.png'); out=[q for l in out for q in parts(k,l,h,sl)]
    for l in out: l['i']=ink.measure(k,(l['b'][0],l['b'][2],*l['a']),h,sl); l['e']=ink.dots(k,(l['b'][0],l['b'][2],*l['a']),l['i']['x'])
    names(k,out); lost=[]
    if m: # the page breaks of another printing may fall elsewhere, so the neighbours of the partner page are read too
        fa=[(i,k) for i,l in enumerate(out) for k in range(len(l['s']))]; fb=[]; nb=pages.leaves(book,S['scans'][1])
        for q in (m-1,m,m+1):
            if 1<=q<=nb: fb+=[dict(x,line=(q,i),leaf=q) for i,(l,net) in enumerate(one(book,S['scans'][1],q)[4]) for x in undo([dict(r={e:' '.join(v) for e,v in x.r.items()},b=box(x)) for x in net])]
        cap=dict(a='A',t='T',v='V',u='U'); extra=[]; A=[out[i]['_'][k] for i,k in fa]; B=[best(x) for x in fb]; seg=beside(align(A,B),A,B); used=[g for g in seg if g[1]>g[0] and g[3]>g[2]]
        for c,(i0,i1,j0,j1) in enumerate(seg):
            g=fb[j0:j1]
            if not g: continue
            votes={cap[e]:' '.join(x['r'][e] for x in g if e in x['r']) for e in 'atvu' if any(e in x['r'] for x in g)}; q=[x['b'] for x in g]; q=[min(b[0] for b in q),min(b[1] for b in q),max(b[2] for b in q),max(b[3] for b in q),g[0]['leaf']]
            if i1-i0==1: i,k=fa[i0]; out[i]['s'][k]['r'].update(votes); out[i]['s'][k]['q']=q
            elif i1==i0: extra.append((i0,j0,votes,q))
            else: # one word of the second scan over several slots: these become one slot; over a line end the votes wait for the joined word
                on=[fa[i] for i in range(i0,i1)]; l=out[on[0][0]]['s']; l[on[0][1]].setdefault('j',[]).append([len(on),votes,q])
        back={j:i0 for i0,i1,j0,j1 in used for j in range(j0,j1)}; runs=[] # words that only the second scan has, in runs
        for x in extra:
            if runs and runs[-1][-1][1]==x[1]-1: runs[-1].append(x)
            else: runs.append([x])
        for R in reversed(runs):
            j0,j1=R[0][1],R[-1][1]; i0=R[0][0]
            if j0-1 not in back or j1+1 not in back: continue # before or after this page
            ln={fb[j]['line'] for j in range(j0,j1+1)}; near={fb[j0-1]['line'],fb[j1+1]['line']}
            if len(R)>6 or areas or not ln<=near or [fb[j0]['leaf']]!=[q for q,_ in collections.Counter(fb[g[2]]['leaf'] for g in used if abs(g[0]-i0)<9).most_common(1)]: lost.append([' '.join(B[j0:j1+1]),A[i0-1] if i0 else '',R[0][3]]); continue
            for _,_,votes,q in reversed(R): # a slot of their own between the neighbours
                i,k=fa[i0] if i0<len(fa) else (len(out)-1,len(out[-1]['s'])-1); pi,pk=fa[i0-1] if i0 else (i,-1)
                if pi==i or i0>=len(fa): l=out[i]; at=k if i0<len(fa) else k+1
                else: l=out[pi]; at=pk+1
                b=l['s'][min(at,len(l['s'])-1)]['b']; l['s'].insert(at,dict(r=votes,b=[b[0],b[1],b[0],b[3]],q=q,only2=1))
    for l in out:
        l.pop('_',None); s=l['s']
        for k in range(len(s)-1,-1,-1):
            for n1,votes,q in s[k].get('j',[]):
                if k+n1<=len(s) and not any(x.get('j') for x in s[k+1:k+n1]):
                    g=s[k:k+n1]; s[k]=dict(r={e:' '.join(x['r'][e] for x in g if e in x['r']) for e in sorted({e for x in g for e in x['r']})}|votes,b=[min(x['b'][0] for x in g),min(x['b'][1] for x in g),max(x['b'][2] for x in g),max(x['b'][3] for x in g)],q=q); del s[k+1:k+n1]
    for l in out: l['s']=undo(l['s'])
    return dict(n=n,w=W,h=H,H=round(h,1),slope=round(sl,5),m=m or 0,lines=out,lost=lost)
def names(k,L):
    """long strokes that stand for a name: l["k"]=[[from,to,mark behind it,letters that touch it] …]"""
    x=sorted(l['i']['x'] for l in L if l['i']['x']); x=x[len(x)//2] if x else 0
    for l in L:
        l.pop('k',None); r=[q for q in ink.rules(k,(l['b'][0],l['b'][2],*l['a']),x) if q[1]-q[0]>=3.1*x] if len(l['s'])>1 else []
        if r: l['k']=r
def undo(slots):
    """a slot that most engines read as the same number of words is that many slots; one engine's missing or extra blank is no reason to keep them together"""
    out=[]
    for s in slots:
        R={e:t.split() for e,t in s['r'].items()}; c=collections.Counter()
        for e,w in R.items(): c[len(w)]+=vote.WEIGHT[e]
        k,n=c.most_common(1)[0]; tot=sum(c.values())
        if k<2 or n<.55*tot or any(x in ('.','—') or not re.search(r'\w',x) for w in R.values() for x in w): out.append(s); continue
        model=collections.Counter(tuple(w) for w in R.values() if len(w)==k).most_common(1)[0][0]; at=[sum(len(x) for x in model[:i]) for i in range(k+1)]; new=[dict(s,r={}) for _ in range(k)]; b=s['b']
        for e,w in R.items():
            if len(w)!=k:
                t=''.join(w); w=[]; q=[round(a*len(t)/at[-1]) for a in at]
                for i in range(1,k): # the cut goes where the two sides fit best
                    q[i]=max(range(max(q[i-1]+1,q[i]-3),min(len(t)-1,q[i]+3)+1),key=lambda c:-vote.far(t[q[i-1]:c],model[i-1])-vote.far(t[c:c+len(model[i])],model[i]),default=q[i])
                w=[t[q[i]:q[i+1]] for i in range(k)]
            for i,x in enumerate(w):
                if x: new[i]['r'][e]=x
        for i,x in enumerate(new):
            x['b']=[round(b[0]+(b[2]-b[0])*at[i]/at[-1]),b[1],round(b[0]+(b[2]-b[0])*at[i+1]/at[-1]),b[3]]
            if x['r']: out.append(x)
    return out
def parts(k,l,h,sl):
    """a caption that stands so near the text that every engine read across: the size or slant of the type changes at a gap"""
    s=l['s']; f=lambda g:ink.measure(k,(min(x['b'][0] for x in g),max(x['b'][2] for x in g),*l['a']),h,sl)
    for i in range(1,len(s)):
        if s[i]['b'][0]-max(x['b'][2] for x in s[:i])>.55*h:
            a,b=s[:i],s[i:]
            if min(len(''.join(l['_'][:i])),len(''.join(l['_'][i:])))<4: continue
            p,q=f(a),f(b)
            if min(p['x'],q['x'])>5 and (max(p['x'],q['x'])*.84>min(p['x'],q['x']) and abs(p['i']-q['i'])>=6 or max(p['x'],q['x'])*.78>min(p['x'],q['x'])):
                bb=lambda g:[min(x['b'][0] for x in g),min(x['b'][1] for x in g),max(x['b'][2] for x in g),max(x['b'][3] for x in g)]
                return [dict(b=bb(a),a=l['a'],s=a,_=l['_'][:i])]+parts(k,dict(b=bb(b),a=l['a'],s=b,_=l['_'][i:]),h,sl)
    return [l]
def box(x): b=list(x.x.values()); return [sorted(c[i] for c in b)[(len(b)-1)//2 if i<2 else len(b)//2] for i in range(4)] # the middle one of the engines' boxes
def areas(book,S):
    """leaf -> the pictures on it (settings "pictures", by printed page; the page numbers come from the last merge)"""
    import layout; out=collections.defaultdict(list)
    if not S.get('pictures') or not os.path.exists(merged(book)): return out
    P=layout.prepare(json.load(gzip.open(merged(book),'rt',encoding='utf8'))); no,_=layout.printed(P,S); leaf={v:k for k,v in no.items() if v}
    for p,x0,y0,x1,y1,*_ in S['pictures']: out[leaf[p]].append((x0,y0,x1,y1))
    return out
def specks(f,boxes,area):
    """small dark spots of the paper: outside the words, and with nothing beside them (print that nobody read stands in rows): [(x,y)…]"""
    import numpy as np
    from PIL import Image,ImageFilter
    im=Image.open(f).convert('L'); W,H=im.size; g=np.asarray(im,float); bg=np.asarray(im.resize((W//8,H//8),Image.BOX).filter(ImageFilter.MaxFilter(5)).resize((W,H)),float); k=g<.75*bg; all_=k.copy(); m=np.zeros(k.shape,bool); m[max(0,int(area[1])):int(area[3]),max(0,int(area[0])):int(area[2])]=1; k&=m
    for x0,y0,x1,y1 in boxes: k[max(0,int(y0)-6):int(y1)+7,max(0,int(x0)-12):int(x1)+13]=0
    ys,xs=np.nonzero(k); left=set(zip(ys.tolist(),xs.tolist())) if len(ys)<40000 else set(); out=[]
    while left:
        a=[left.pop()]; part=[]
        while a:
            y,x=a.pop(); part.append((y,x))
            for q in ((y-1,x),(y+1,x),(y,x-1),(y,x+1)):
                if q in left: left.discard(q); a.append(q)
        Y=[y for y,_ in part]; X=[x for _,x in part]
        if 9<=len(part)<=260 and max(max(Y)-min(Y),max(X)-min(X))<28 and int(all_[max(0,min(Y)-9):max(Y)+10,max(0,min(X)-24):max(X)+25].sum())<=len(part)+3: out.append(((min(X)+max(X))/2,(min(Y)+max(Y))/2))
    return sorted(out)
def same(book,S,P,n=30):
    """are the two scans photographs of one copy? Then the specks of the paper stand at the same places. -> (specks looked at, found again, found by chance)"""
    import numpy as np
    g=[pages.folder(book,s) for s in S['scans'][:2]]; P=[p for p in P if p['m'] and len(p['lines'])>20]; P=[P[len(P)*i//n] for i in range(1,n)] if len(P)>n else P; tot=hit=ran=0
    for p in P:
        f=[f'{g[0]}/{p["n"]:04d}.png',f'{g[1]}/{p["m"]:04d}.png']; w=[(s['b'],s['q']) for l in p['lines'] for s in l['s'] if s.get('q') and s['q'][4]==p['m'] and s['b'][2]-s['b'][0]>60]
        if len(w)<40 or not all(map(os.path.exists,f)): continue
        a=np.array([[(x[0]+x[2])/2,(x[1]+x[3])/2,1] for x,_ in w]); c=np.array([[(y[0]+y[2])/2,(y[1]+y[3])/2] for _,y in w]); keep=np.ones(len(w),bool)
        for _ in range(5): T=np.linalg.lstsq(a[keep],c[keep],rcond=None)[0]; e=np.abs(a@T-c).max(1); keep=e<=max(4,2.5*np.median(e))
        X=[s['b'] for l in p['lines'] for s in l['s']]; Y=[s['q'][:4] for l in p['lines'] for s in l['s'] if s.get('q')]; wide=lambda X:(min(x[0] for x in X)-40,min(x[1] for x in X)-40,max(x[2] for x in X)+40,max(x[3] for x in X)+40)
        A=specks(f[0],X,wide(X)); B=specks(f[1],Y,wide(Y))
        if not A or not B or len(A)>400 or len(B)>400: continue
        q=np.array([[x,y,1] for x,y in A])@T; b=np.array(B); near=lambda d:int((np.abs((q+d)[:,None]-b[None]).max(2).min(1)<7).sum()); tot+=len(A); hit+=near([0,0]); ran+=near([37,23])
    return tot,hit,ran
def one_witness(D):
    """both scans show the same copy: an engine that reads the same in both has read it once, so only what it reads otherwise the second time counts"""
    for p in D['pages']:
        for l in p['lines']:
            for x in l['s']:
                if x.get('only2'): continue # it stays a question
                r=x['r']
                for e in 'atvu':
                    E=e.upper()
                    if E in r and (e not in r or r[e].replace(' ','')==r[E].replace(' ','')): r[e]=r.get(e) or r[E]; del r[E]
def _dots(job):
    f,p=job; k=ink.load(f)
    for l in p['lines']: l['e']=ink.dots(k,(l['b'][0],l['b'][2],*l['a']),l['i']['x'])
    names(k,p['lines']); return p
def run(book,S,what=None,jobs=int(os.environ.get("JOBS",8))):
    """all pages, or only some printed pages again ("pictures" = every page with a picture in the settings)"""
    if book=='LP':
        import prepare_lp
        prepare_lp.verify()
    if book in ('T3','T4'):
        import prepare_testimonies
        prepare_testimonies.verify(book,S)
    if what=='dots': # only the dots and the long strokes, measured again
        D=json.load(gzip.open(merged(book),'rt',encoding='utf8')); g=pages.folder(book,S['scans'][0]); pictures(book,S['scans'][0],[p['n'] for p in D['pages']])
        with cf.ProcessPoolExecutor(jobs) as ex: D['pages']=list(ex.map(_dots,[(f'{g}/{p["n"]:04d}.png',p) for p in D['pages']],chunksize=8))
        store(merged(book),json.dumps(D,ensure_ascii=False)); print(book,sum(len(l['e'] or []) for p in D['pages'] for l in p['lines'] if 'e' in l),'places with dots,',sum(len(l.get('k',[])) for p in D['pages'] for l in p['lines']),'strokes for a name'); return
    two=len(S['scans'])>1 and all(os.path.exists(pages.folder(book,s)) for s in S['scans'][:2]); n=pages.leaves(book,S['scans'][0]); at=areas(book,S)
    if what:
        import layout; old=json.load(gzip.open(merged(book),'rt',encoding='utf8')); no,_=layout.printed(layout.prepare(json.load(gzip.open(merged(book),'rt',encoding='utf8'))),S); leaf={v:k for k,v in no.items() if v}
        todo=sorted(at) if what=='pictures' else [leaf[k] for x in what.split(',') for p,_,q in [x.partition('-')] for k in range(int(p),int(q or p)+1)]; P={p['n']:p['m'] for p in old['pages']}
    else: P=partners(book,S) if two else {}; a,z=S.get('leaves',[1,n]); todo=range(a,z+1)
    pictures(book,S['scans'][0],todo)
    if two and not what and 'same_copy' not in S: pictures(book,S['scans'][1],[P[k] for k in todo if k in P]) # `same` looks at them
    ex=cf.ProcessPoolExecutor(jobs); out=list(ex.map(page,[(book,S,k,P.get(k),at.get(k,())) for k in todo],chunksize=1 if what else 4)); ex.shutdown()
    if what: new={p['n']:p for p in out}; out=[new.get(p['n'],p) for p in old['pages']]
    D=dict(pages=out)
    if two and not what:
        t,h,r=same(book,S,out)
        if t<20: t,h,r=same(book,S,out,150)
        D['same']=S.get('same_copy',bool(h>=4 and h>=.3*t and h>=8*r)); print(f'specks of the paper: {h} of {t} stand at the same places in both scans ({r} by chance)'+(': the two scans show one copy and count as one witness' if D['same'] else ''))
    elif what and 'same' in old: D['same']=old['same']
    store(merged(book),json.dumps(D,ensure_ascii=False)); print(book,len(out),'pages,',sum(1 for p in out if p['m']),'with a partner in the second scan,',sum(len(l['s']) for p in out for l in p['lines']),'words')
