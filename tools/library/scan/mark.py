"""The marks as the picture shows them. A book teaches its own print: the places where every engine reads the same mark are the examples, and a doubtful place is laid beside them (nearest neighbours)."""
import collections
import numpy as np
from PIL import Image
import ink
W1,W2,ROWS=20,14,26 # the window behind a word and the one before the next word, in cells
def windows(k,items,x):
    """k = ink picture; items = [(id, middle of the word, its right end, middle of the next word or None, a, b)] -> {id: (cells behind the word, cells before the next)}; x = height of the small letters"""
    out={}; H=int(1.9*x); h_,w_=k.shape
    for i,m,e,n,a,b in items:
        l=int(max(0,m-7*x)); r=int(min(w_,(n if n is not None else e+4*x)+4*x)); s=ink.strip(k,a,b,l,r,H,H)
        if s.shape[1]<x or not s.any(): continue
        y0,y1=ink.band(s,H); h=y1-y0
        if not .7*x<h<1.4*x: h=x; y1=int(H+.5*x)
        top,low=y1-int(2.*h),y1+int(.75*h); q=np.zeros((low-top,s.shape[1]),bool); u,v=max(0,top),min(s.shape[0],low); q[u-top:v-top]=s[u:v]; on=q.any(0); a_,z_=int(m-l),int((n if n is not None else e+3.5*x)-l); gaps=[(p,z) for p,z in ink.runs(~on[a_:z_])]
        if not gaps: continue
        if n is None: p,z=next(((p,z) for p,z in gaps if z-p>=.9*h and p+a_>=e-l-1.2*x),max(gaps,key=lambda g:g[1]-g[0]))
        else: p,z=max(gaps,key=lambda g:g[1]-g[0])
        if z-p<.16*h: continue
        p+=a_; z+=a_; f=[]
        for c0,c1,cells in ((p-int(1.55*h),p,W1),(z,z+int(1.1*h),W2)):
            t=np.zeros((q.shape[0],c1-c0),np.uint8); u,v=max(0,c0),min(q.shape[1],c1); t[:,u-c0:v-c0]=q[:,u:v]*255 if cells==W1 or n is not None else 0
            f.append(np.asarray(Image.fromarray(t).resize((cells,ROWS),Image.BOX),np.uint8))
        out[i]=(f[0].ravel(),f[1].ravel())
    return out
class Teacher:
    """examples of one window: which marks do the nearest ones carry?"""
    def __init__(s,X,Y,cells,most=2500,seed=1):
        g=np.random.RandomState(seed); by=collections.defaultdict(list); [by[y].append(i) for i,y in enumerate(Y)]; keep=[]
        for y in sorted(by):
            v=by[y]
            if len(v)<8: continue
            keep+=v if len(v)<=most else sorted(g.choice(v,most,replace=False).tolist())
        s.y=[Y[i] for i in keep]; s.weigh=np.tile(np.linspace(.35,1.3,cells) if cells==W1 else np.linspace(1.3,.5,cells),ROWS).astype(np.float32); s.X=np.stack([X[i] for i in keep]).astype(np.float32)/255*s.weigh if keep else None; s.n=collections.Counter(s.y)
    def ask(s,X,k=15,skip=None):
        """[{mark: share}] for every row of X; an example never speaks for itself (distance 0)"""
        if s.X is None: return [{} for _ in X]
        out=[]; a=(s.X**2).sum(1)
        for c in range(0,len(X),256):
            Q=np.stack(X[c:c+256]).astype(np.float32)/255*s.weigh; D=np.maximum(0,a[None,:]+(Q**2).sum(1)[:,None]-2*Q@s.X.T); D[D<1e-3]=1e9; near=np.argpartition(D,k,axis=1)[:,:k]
            for q in range(len(Q)):
                d=D[q,near[q]]; w=np.exp(-(d-d.min())/max(1e-6,.35*np.median(d))); r=collections.Counter()
                for i,z in zip(near[q],w): r[s.y[i]]+=float(z)/min(1.,(s.n[s.y[i]]/300)**.25)
                t=sum(r.values()); out.append({m:v/t for m,v in r.items()})
        return out
SHAPE=(26,34)
def shapes(k,items,x):
    """[(id, box, a, b)] -> {id: cells of the whole word}, all words on the same base line and stretched to the same width"""
    out={}; H=int(1.9*x)
    for i,(x0,y0,x1,y1),a,b in items:
        l,r=int(max(0,x0-4*x)),int(min(k.shape[1],x1+4*x)); s=ink.strip(k,a,b,l,r,H,H)
        if s.shape[1]<x or not s.any(): continue
        u,v=ink.band(s,H); h=v-u
        if not .7*x<h<1.4*x: h=x; v=int(H+.5*x)
        c0,c1=max(0,int(x0-l-.15*x)),min(s.shape[1],int(x1-l+.15*x)); top,low=max(0,v-int(1.75*h)),min(s.shape[0],v+int(.55*h)); q=s[top:low,c0:c1]; on=np.flatnonzero(q.any(0))
        if len(on)<4: continue
        q=q[:,on[0]:on[-1]+1]; out[i]=np.asarray(Image.fromarray((q*255).astype(np.uint8)).resize((SHAPE[1],SHAPE[0]),Image.BOX),np.uint8).ravel()
    return out
class Shapes(Teacher):
    def __init__(s,X,Y,most=250):
        by=collections.defaultdict(list); [by[y].append(x) for x,y in zip(X,Y)]; s.y=[]; K=[]
        for y in sorted(by): v=by[y]; v=v[::max(1,len(v)//most)]; K+=v; s.y+=[y]*len(v)
        s.weigh=np.float32(1); s.X=np.stack(K).astype(np.float32)/255; s.n=collections.Counter(s.y)
