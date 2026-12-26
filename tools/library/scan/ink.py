"""Measures taken from the picture itself, line by line: size of the type (x-height), slant (italics), where the ink begins and ends."""
import numpy as np
from PIL import Image
def load(f):
    g=np.asarray(Image.open(f).convert('L'),dtype=np.float32); h,w=g.shape
    # paper = local brightness of 32-pixel tiles, so that shadows at the fold do not count as ink
    t=32; H,W=(h+t-1)//t,(w+t-1)//t; pad=np.pad(g,((0,H*t-h),(0,W*t-w)),mode='edge'); paper=np.percentile(pad.reshape(H,t,W,t).transpose(0,2,1,3).reshape(H,W,-1),85,axis=2)
    paper=np.kron(paper,np.ones((t,t),np.float32))[:h,:w]; return (paper-g)/np.maximum(paper,60)>.32
def strip(k,a,b,x0,x1,up,down):
    """the line straightened: rows a+b*x-up … +down"""
    h,w=k.shape; x0,x1=max(0,int(x0)),min(w,int(x1)); x=np.arange(x0,x1); y=np.clip((a+b*x)[None,:]+np.arange(-up,down)[:,None],0,h-1).astype(int); return k[y,x[None,:]]
def runs(on):
    """[from,to) of every unbroken stretch"""
    e=np.flatnonzero(np.diff(np.concatenate(([0],np.asarray(on,dtype=np.int8),[0])))); return list(zip(e[::2].tolist(),e[1::2].tolist()))
def band(s,H):
    """rows of the small letters in a strip whose middle is row H: the longest dense band over the middle of the line"""
    p=s.sum(1).astype(float); p=np.convolve(p,[.25,.5,.25],'same'); m=np.percentile(p[H//2:3*H//2],90) if H>4 else p.max(); best=(0,0)
    for i,j in runs(p>.42*m):
        if i<=H*1.35 and j>=H*.65 and j-i>best[1]-best[0]: best=(i,j)
    return best
def dots(k,line,xh):
    """. . . in a line, seen in the picture: [[x of every dot] …], evenly spaced and alone on the base line. The engines drop them or make them up."""
    x0,x1,a,b=line; H=int(round(1.9*xh)); l,r=max(0,int(x0-3*xh)),int(x1+9*xh); s=strip(k,a,b,l,r,H,H)
    if xh<8 or not s.any(): return []
    y0,y1=band(s[:,x0-l:x1-l],H); h=y1-y0
    if h<6: return []
    top,end=max(0,int(y1-.95*h)),int(y1+.3*h); out=[]; cur=[]; row=[]
    for i,j in runs(s[top:end].any(0))+[(10**6,10**6+9)]:
        if j-i<2: continue
        x=(i+j)/2; dot=False
        if i<10**6 and .1*h<=j-i<=.45*h:
            for a,z in runs(s[top:end,i:j].any(1)): # a line may lean, so a dot is looked for between the middle of the letters and a little under them
                a+=top; z+=top; c=(a+z)/2
                if .1*h<=z-a<=.4*h+1 and -.7*h<=c-y1<=.3*h and not s[max(0,int(a-.5*h)):a,i:j].any() and not s[z:int(z+.15*h),i:j].any(): dot=True; break
        if dot and (not cur or .6*h<=x-cur[-1]<=3.4*h and abs(c-row[-1])<=.16*h): cur.append(x); row.append(c)
        else:
            while len(cur)>2 and max(np.diff(cur))>=1.45*min(np.diff(cur)): cur=cur[1:] if abs(cur[1]-cur[0]-np.median(np.diff(cur)))>=abs(cur[-1]-cur[-2]-np.median(np.diff(cur))) else cur[:-1]
            if len(cur)>2: out.append([round(l+c_) for c_ in cur])
            cur,row=([x],[c]) if dot else ([],[])
    return out
def rules(k,line,xh):
    """long strokes in a line, seen in the picture: [[from,to,mark behind it,a letter touches its left end,its right end] …]. A dash is about two small letters long; a longer stroke stands for a name ("Bro. ——"). The engines shorten it, lose it or put it elsewhere."""
    x0,x1,a,b=line; H=int(round(1.4*xh)); l,r=max(0,int(x0-6*xh)),int(x1+9*xh)
    if xh<8: return []
    s=strip(k,a,b,l,r,H,H)
    if not s.any(): return []
    y0,y1=band(s[:,int(x0)-l:int(x1)-l],H); h=y1-y0; out=[]
    if h<6: return []
    top,end=max(0,int(y0-.1*h)),int(y1-.05*h); q=s[top:end]; near=q|np.roll(q,1,0)|np.roll(q,-1,0) # a stroke may lean by a row
    for y in range(1,len(q)-1):
        for i,j in runs(near[y]):
            if j-i<1.3*h or j-i>12*h: continue
            col=s[max(0,int(top+y-.75*h)):int(top+y+.6*h),i+2:j-2].sum(0)
            if np.mean(col<=.36*h)>.86: out.append([i,j,y]) # thin, and nothing right above or below it
    got=[]
    for i,j,y in sorted(out,key=lambda q:q[0]-q[1]):
        if not any(i<q[1] and q[0]<j for q in got): got.append([i,j,y])
    def behind(j):
        """the mark right behind a stroke, by its shape: a dot on the base line, a dot with a tail, two dots"""
        q=s[max(0,int(y0-.3*h)):int(y1+.55*h),j+1:int(j+1.3*h)]; base=y1-max(0,int(y0-.3*h)); c=runs(q.any(0)); c=[x for x in c if x[1]-x[0]>1]
        if not c or c[0][1]-c[0][0]>.48*h or c[0][0]>1.05*h: return ''
        r=[x for x in runs(q[:,c[0][0]:c[0][1]].any(1)) if x[1]-x[0]>1]
        if not r or r[0][0]<base-1.05*h or len(r)>2: return ''
        low=r[-1][1]>base+.2*h
        if len(r)==2: return ';' if low else ':'
        return '' if r[0][0]<base-.55*h else ',' if low else '.'
    own=s[max(0,int(y0-.6*h)):int(y1+.1*h)]; touch=lambda a,b:bool(own[:,max(0,int(a)):max(0,int(b))].any())
    return [[int(l+i),int(l+j),behind(j),int(touch(i-.38*h,i-1)),int(touch(j+1,j+.38*h))] for i,j,_ in sorted(got)]
def measure(k,line,H,slope):
    """k = ink picture; line = [x0,x1,a,b]; -> dict(x= x-height, i= slant in degrees, l,r = first and last ink)"""
    x0,x1,a,b=line; H=int(round(H)); s=strip(k,a,b,x0-6,x1+6,H,H)
    if s.shape[1]<8 or not s.any(): return dict(x=0,i=0,l=x0,r=x1)
    y0,y1=band(s,H); xh=y1-y0; q=s[max(0,y0-int(.8*max(xh,4))):y1+2]; n=len(q); score=[]
    if n>6 and q.sum()>60:
        ys,xs=np.nonzero(q)
        for d in range(-6,25,3):
            v=np.bincount((xs+np.tan(np.radians(d))*(ys-0.0)).astype(int)-int(min(0,np.tan(np.radians(d))*n)),minlength=q.shape[1]+n).astype(float); score.append((float((np.diff(v)**2).sum()),d))
        slant=max(score)[1]
    else: slant=0
    e=s[max(0,y0-3):y1+3].sum(0); on=np.nonzero(e)[0]; return dict(x=int(xh),i=int(slant),l=int(x0-6+on[0]) if len(on) else int(x0),r=int(x0-6+on[-1]) if len(on) else int(x1))
