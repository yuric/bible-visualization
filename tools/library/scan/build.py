"""merged.json.gz + scans/<ID>.json -> the finished book, the work list and the reports.
Every decision by hand is in scans/<ID>.json, so that a rebuild gives the same book."""
import re,json,gzip,os,collections,functools,itertools
from common import clean,BOOK
import layout,vote,merge
from lexicon import Lexicon,words,hyphens
class Token:
    __slots__=('r','page','box','q','leaf','m','full','d','t','note','cut','line','kind','doubt','two','ask')
    def __init__(s,slot,l,cut=None):
        s.r=dict(slot['r']); s.page=l.page['no']; s.leaf=l.page['n']; s.m=l.page['m']; s.box=[slot['b']]; s.q=[slot.get('q')]; s.full={e for e in l.engines}; s.d=None; s.t=''; s.note=[]; s.cut=cut; s.line=l; s.kind='w'; s.doubt=[]; s.two=slot.get('only2',0); s.ask=None
def ends(r,x=None):
    """how much of the vote sees a hyphen at the end; it need not have printed in the second copy if the first alone gives a known word with the next line's first word x"""
    def part(r): n=sum(vote.WEIGHT[e] for e in r); return sum(vote.WEIGHT[e] for e,t in r.items() if re.search(r"[A-Za-z]-['\"]?$",t))/n if n else 0
    if x and re.match(r'["\']?[a-z]',layout.rough(x)): # specks behind the hyphen; the word that comes of it must be one
        q={e:re.sub(r"(?<=[A-Za-z])\s?[-—][\s.,:;•·*'\"—]*$",'-',t) for e,t in r.items()}
        if q!=r and part(q)>=.6 and part(r)<.99 and layout._words()(re.sub(r'\W','',layout.rough(dict(r=q)))+re.sub(r'\W+$','',layout.rough(x)))==2: r.update(q)
    a=part(r); b=part({e:t for e,t in r.items() if e in 'atvu'})
    return b if b>a and x and layout._words()(re.sub(r'\W','',layout.rough(dict(r=r))+layout.rough(x)))==2 else a
ONE,TWO=set('atvu'),set('ATVU'); QUOTE='"\''
@functools.lru_cache(100000)
def steps(a,b):
    """letters and marks to change to make a into b (blanks do not count; single and double quotation marks are half alike)"""
    a,b=(re.sub(r'\s','',x) for x in (a,b)); row=list(range(len(b)+1))
    for i,x in enumerate(a,1):
        last,row[0]=row[0],i
        for j,y in enumerate(b,1): last,row[j]=row[j],min(row[j]+1,row[j-1]+1,last+(0 if x==y else .5 if x in QUOTE and y in QUOTE else 1))
    return row[-1]
def only(x,E): return bool(x['r']) and not x['r'].keys()-E
def most(r): return collections.Counter(r.values()).most_common(1)[0][0] if r else ''
def gain(y,before,after):
    """how much better the readings of the second scan fit those of the first at y, if the slots before and after it (which only the second scan has) belong to it; and the joined readings"""
    a={e:t for e,t in y['r'].items() if e in ONE}; b={e:t for e,t in y['r'].items() if e in TWO}; j={e:' '.join(x['r'][e] for x in before+[y]+after if e in x['r']) for e in sorted({e for x in before+[y]+after for e in x['r']}&TWO)}
    old,new=most(b),most(j); g=0; good=0
    for e,t in a.items():
        p,q=steps(t,old),steps(t,new); n=max(len(re.sub(r'\s','',x)) for x in (t,old,new)) or 1
        if min(p,q)>.6*n: continue # this engine has read something else altogether
        g+=vote.WEIGHT[e]*(p-q); good+=q<=.3*n
    return (g if good else -9),j
def reunite(S):
    """a word or a mark that only the second scan has, although the first has it too, in the slot next door (“thee sorrowing.” Jesus,” in one slot beside thee | sorrowing.” | Jesus,): the readings are laid together again.
    Without this the second scan outvotes the first with words it has as well, and the word is lost."""
    S=[dict(x,r=dict(x['r'])) for x in S if x['r']]; i=0
    while i<len(S): # slots of the second scan beside slots of the first with the same words
        if only(S[i],TWO):
            j=i
            while j<len(S) and only(S[j],TWO): j+=1
            for A,B in ((range(i,j),range(j,min(len(S),j+j-i+2))),(range(i-1,max(-1,i-(j-i)-3),-1),None)):
                B=B if B is not None else A; k=0; run=list(range(i,j)) if B is not A else list(range(j-1,i-1,-1)); near=[q for q in itertools.takewhile(lambda q:only(S[q],ONE),B)]
                for q in near:
                    if k<len(run) and S[run[k]]['r'] and vote.far(most(S[run[k]]['r']),most(S[q]['r']))<.35: S[q]['r'].update(S[run[k]]['r']); S[q]['q']=S[run[k]].get('q'); S[run[k]]['r']={}; k+=1
            i=j
        i+=1
    S=[x for x in S if x['r']]; i=0
    while i<len(S):
        if not only(S[i],TWO): i+=1; continue
        j=i
        while j<len(S) and only(S[j],TWO): j+=1
        p=S[i-1] if i and S[i-1]['r'].keys()&ONE else None; n=S[j] if j<len(S) and S[j]['r'].keys()&ONE else None; best=(.3,0,0,None,None); size=min(j-i,6)
        G=[gain(p,[],S[i:i+m]) if p and m else (0,None) for m in range(size+1)]; H=[gain(n,S[j-k:j],[]) if n and k else (0,None) for k in range(size+1)]
        for m in range(size+1):
            for k in range(size+1-m):
                if m+k and G[m][0]+H[k][0]>best[0]+1e-9 and min(G[m][0],H[k][0])>=0: best=(G[m][0]+H[k][0],m,k,G[m][1],H[k][1])
        _,m,k,a,b=best
        if m: p['r'].update(a); p['q']=p.get('q') or S[i].get('q')
        if k: n['r'].update(b); n['q']=n.get('q') or S[j-1].get('q')
        S[i:j]=S[i+m:j-k]; i=j-m-k+1 if n else j-m-k
    for i,x in enumerate(S): # a mark that some engines read as a word of its own and the others at the word beside it
        if not x['r'] or not all(re.fullmatch(r'\s*["\'?!:;,)]{1,3}\s*',t) for t in x['r'].values()): continue
        m=re.sub(r'\s','',most(x['r'])); w=lambda y,f:sum(vote.WEIGHT[e] for e,t in y['r'].items() if e not in x['r'] and f(t)); p,n=S[i-1] if i else None,S[i+1] if i+1<len(S) else None
        back=w(p,lambda t:re.search(r'\w',t) and re.sub(r'\s','',t).endswith(m)) if p else 0; on=w(n,lambda t:re.search(r'\w',t) and re.sub(r'\s','',t).startswith(m)) if n and m in QUOTE else 0
        if max(back,on)<.5: continue
        y=n if on>back else p
        for e,t in x['r'].items():
            u=y['r'].get(e)
            if u and not (re.sub(r'\s','',u).startswith(m) if y is n else re.sub(r'\s','',u).endswith(m)): y['r'][e]=t.strip()+u if y is n else u+t.strip()
        x['r']={}
    return [z for x in S if x['r'] for z in divide(x)]
def dashed(r,hit):
    """is there a long dash? half of the vote sees it, or the two engines that measure lengths best and no second scan speaks against it"""
    return sum(vote.WEIGHT[e] for e in hit)>=.5*sum(vote.WEIGHT[e] for e in r) or {'a','t'}<=set(hit) and not set(r)&set('ATVU')
def divide(x):
    """a slot of several words becomes several slots, the marks with the word they belong to; a dash behind, before or between words becomes a slot of its own"""
    b=x['b']; w=min(45,(b[2]-b[0])//3); mid=(b[0]+b[2])//2
    D={e:re.match(r"^([—_])\s*(?=[\"']?\s?\w)",t) for e,t in x['r'].items()}
    if dashed(x['r'],[e for e,m in D.items() if m]): return [dict(x,r={e:'—' for e,m in D.items() if m},b=[b[0],b[1],b[0]+w,b[3]])]+divide(dict(x,r={e:re.sub(r'^[—_-]\s*','',t) for e,t in x['r'].items()},b=[b[0]+w,b[1],b[2],b[3]]))
    D={e:re.match(r"^(\W*\w+[.,;:!?]?[\"']?)\s*(?:—|-(?=[\"'])|_(?=[\"']))\s*([\"']?\s?\w+\W*)$",t) for e,t in x['r'].items()}
    if dashed(x['r'],[e for e,m in D.items() if m]):
        one={e:m[1] for e,m in D.items() if m}; two={e:m[2] for e,m in D.items() if m}
        for e,t in x['r'].items():
            m=re.match(r'^(\W*\w+\S*)\s+(\S*\w+\W*)$',t) if e not in one else None
            if m: one[e],two[e]=m[1],m[2]
        return [dict(x,r=one,b=[b[0],b[1],mid-w//2,b[3]]),dict(x,r={e:'—' for e,m in D.items() if m},b=[mid-w//2,b[1],mid+w//2,b[3]]),dict(x,r=two,b=[mid+w//2,b[1],b[2],b[3]])]
    D={e:re.match(r"^(.*\w.*?)\s*(?:—|(?<=:)\s?-\s*—)\s*$",re.sub(r'\s+(?=[,;:])','',t)) for e,t in x['r'].items()}
    if dashed(x['r'],[e for e,m in D.items() if m]):
        b=x['b']; c=b[2]-min(45,(b[2]-b[0])//3); return divide(dict(x,r={e:m[1] if m else x['r'][e] for e,m in D.items()},b=[b[0],b[1],c,b[3]]))+[dict(x,r={e:'—' for e,m in D.items() if m},b=[c,b[1],b[2],b[3]])]
    if sum(vote.WEIGHT[e] for e,t in x['r'].items() if len(re.findall(r"[A-Za-z][\w'-]*",t))>1)<.5*sum(vote.WEIGHT[e] for e in x['r']) or any(re.search(r'[.•·]\s*[.•·]|—',t) for t in x['r'].values()): return [x]
    r={e:re.sub(r'\s+(["\'])$',r'\1',re.sub(r'^(["\'])\s+(?=\w)',r'\1',re.sub(r'\s+(?=[,.;:!?])','',t))) for e,t in x['r'].items()}
    shut=sum(bool(re.search(r'\S["\']\s+\w',t)) for t in r.values()); open_=sum(bool(re.search(r'\s["\']\w',t)) for t in r.values())
    for e,t in r.items():
        if re.search(r'\S\s+["\']\s+\w',t): r[e]=re.sub(r'(\S)\s+(["\'])\s+(?=\w)',r'\1\2 ' if shut>open_ or shut==open_ and re.search(r'[.,!?;]\s+["\']\s+\w',t) and not re.search(r'(?:sa(?:id|y|ying|ith)|answered|cried),\s+["\']\s',t) else r'\1 \2',t)
    return merge.undo([dict(x,r=r)])
def at_home(L_):
    """the second scan breaks its lines elsewhere: words and marks at the end of a line that stand at the beginning of the next in the first scan go there, and the other way round"""
    for a,b in zip(L_,L_[1:]):
        for l,m,end in ((a,b,True),(b,a,False)):
            S=l.s[::-1] if end else l.s; run=list(itertools.takewhile(lambda x:only(x,TWO),S))
            if not run or len(run)==len(S): continue
            run=run[::-1] if end else run; o=m.s if end else m.s[::-1]; o=[x for x in o if x['r'].keys()&ONE][:len(run)+3]; o=o if end else o[::-1]; t=re.sub(r'\s','',' '.join(most(x['r']) for x in run))
            def fit(e):
                u=re.sub(r'\s','',' '.join(x['r'][e] for x in o if e in x['r'])); u=u[:len(t)] if end else u[-len(t):]; return steps(u,t)/max(1,len(t)) if u else 1
            if sum(vote.WEIGHT[e] for e in ONE if fit(e)<(.35 if len(t)>2 else .1))>=.8 and (re.search(r'\w\w',t) or t in ('"','?"','."','!"',',"')):
                l.s=l.s[:-len(run)] if end else l.s[len(run):]; m.s=run+m.s if end else m.s+run
def resplit(S):
    """two slots in which the engines agree on the letters but not on where a word ends (of-the | soil. and of | the soil.): divided as most of them do whose words are all known; and a small a that the others read as a sign (&, •, #)"""
    known=layout._words(); S=[dict(x,r=dict(x['r'])) for x in S]; let=lambda t:re.sub(r'[^A-Za-z]','',t); out=[]; i=0
    while i<len(S):
        x=S[i]; y=S[i+1] if i+1<len(S) else None; i+=1; out.append(x)
        if y is None or not x['r'].keys()&ONE or not y['r'].keys()&ONE: continue
        for e,t in list(x['r'].items()): # —" at the end of a slot opens the next word
            m=re.search(r'\s*—\s*(["\'])$',t)
            if m and m.start() and (re.search(r'["\']$',t[:m.start()]) or any(re.match(r'\W*["\']\s?\w',z) for z in y['r'].values())) and e in y['r']: x['r'][e]=t[:m.start()]; y['r'][e]='—'+m[1]+y['r'][e]
        if any(t.startswith('—') for t in y['r'].values()): S[i:i+1]=divide(y); y=S[i]
        if set(x['r'])=={'a'} and re.fullmatch(r'["\']?[aAI]',x['r']['a']): # only the archive's engine sees the word
            for e,t in list(y['r'].items()):
                m=re.match(r'\s*["\']?([&•#*©@+])\s+(?=\S)' if 'I' not in x['r']['a'] else r'\s*["\']?([T1l|!])\s+(?=\S)',t)
                if m: x['r'][e]=x['r']['a']; y['r'][e]=t[m.end():]
        T={e:x['r'][e]+' '+y['r'][e] for e in x['r'] if e in y['r']}; c=collections.Counter(let(t) for t in T.values()); j,n=c.most_common(1)[0] if c else ('',0); T={e:t for e,t in T.items() if let(t)==j}
        if len({'v' if e in 'vu' else e for e in T if e in ONE})<2 or len({len(let(x['r'][e])) for e in T})<2 or n<.6*len(x['r'].keys()|y['r'].keys()) or any(re.search(r'\d',t) for t in T.values()): continue
        cuts=collections.Counter(); sure={}
        for t in T.values():
            w=[let(z) for z in re.split(r'\s+|-(?=[A-Za-z])',t) if let(z)]
            if all(known(z) and (len(z)>1 or z in 'aIAO') for z in w): cuts[tuple(map(len,w))]+=1; sure[tuple(map(len,w))]=min(known(z) for z in w)
        if not cuts: continue
        best=max(cuts,key=lambda k:(sure[k],cuts[k],len(k),k)); b,c=x['b'],y['b']; at=0; new=[]
        for k in best: new.append(dict(x if at<best[0] else y,r={},b=[int(b[0]+(c[2]-b[0])*at/len(j)),min(b[1],c[1]),int(b[0]+(c[2]-b[0])*(at+k)/len(j)),max(b[3],c[3])])); at+=k
        for e,t in T.items():
            k=n=0; word=''
            for ch in t:
                if re.match('[A-Za-z]',ch):
                    if n==best[k] and k+1<len(best): m=re.search(r'(?<=\s)["\'(]+$',word); lead=m[0] if m else ''; new[k]['r'][e]=re.sub(r'[\s-]+$','',word[:len(word)-len(lead)]); word=lead; k+=1; n=0
                    n+=1
                word+=ch
            new[k]['r'][e]=word
            for z in new: z['r'].update({e:re.sub(r'(?<=[A-Za-z])[\s-]+(?=[A-Za-z])','',z['r'][e]).strip()} if e in z['r'] else {})
        out[-1:]=new; i+=1
    return [x for x in out if x['r']]
NEXT=re.compile(r"""^(.*?[A-Za-z].*?(?:[.,;:!?'"—)]|\d)[^A-Za-z]*?)\s*((?:["']\s?(?:[IAO]|[A-Z][a-z]{1,2})|(?<=\s)[A-Z][a-z]{1,2}))\s*([.\s]*)$""")
def split_slots(S):
    """a short first word of the next sentence (“I, If, He) that hangs on the word and the note number before it becomes a slot of its own"""
    out=[]; S=list(S)
    for i,x in enumerate(S): # the second scan's word in a place of its own although the first scan has it next door
        if x['r'] and not x['r'].keys()&set('atvu'):
            for y in S[max(0,i-1):i]+S[i+1:i+2]:
                if y['r'] and not y['r'].keys()&set('ATVU') and word(y) and word(y)==word(x): y['r']={**y['r'],**x['r']}; y['q']=x.get('q') or y.get('q'); x['r']={}; break
    S=[x for x in S if x['r']]
    for x in S:
        R={e:NEXT.match(t) for e,t in x['r'].items()}; R={e:m for e,m in R.items() if m and (re.match(r'["\'].*[a-z]|[A-Z]',m[2]) or re.search(r'\s$|["\'][^A-Za-z]*$',x['r'][e][:m.start(2)]))}
        if sum(vote.WEIGHT[e] for e in R)<.45*sum(vote.WEIGHT[e] for e in x['r']): out.append(x); continue
        b=x['b']; c=b[2]-min(60,(b[2]-b[0])//4); out+=[dict(x,r={e:R[e][1] if e in R else t for e,t in x['r'].items()},b=[b[0],b[1],c,b[3]]),dict(x,r={e:m[2]+m[3] for e,m in R.items()},b=[c,b[1],b[2],b[3]])]; SPLIT.append(dict(x['r']))
    return out
SPLIT=[]
word=lambda x:re.sub(r'\W','',vote.collections.Counter(x['r'].values()).most_common(1)[0][0]) if x['r'] else ''
NAME='⸺'
def blanks(S,l):
    """a long stroke seen in the picture stands for a name (Bro. ——): it gets a slot of its own, whatever the engines made of it; the letters beside it (B——t) stay with it"""
    xh=l.xh or 25; E=sorted(l.engines)
    for i,j,mark,left,right in l.k or []:
        m=(i+j)/2; keep=[]; y=l.d['b']; first=last=''
        for x in S:
            b=x['b']; cover=min(b[2],j)-max(b[0],i); t=layout.rough(x); letters=re.search(r'[A-Za-z0-9]',t)
            if (not letters or len(t)<3 and cover>.7*(b[2]-b[0])) and (cover>.3*(b[2]-b[0]) or i<(b[0]+b[2])/2<j or b[0]>=i and b[0]<j+1.6*xh and re.fullmatch(r'[.,;:!?\s—_-]+',t)): continue
            if right and i<b[2] and b[0]<j+xh and (g:=re.fullmatch(r"\W{0,4}?\s*['‘’•]?\s?s([.,;:]?)",t)): last="'s"+g[1]; continue # Bro. ——'s
            q={e:re.match(r'^(\W?[A-Z])(?:\s*[—–_-]+\s*|\s+|)([a-z])(.*)$',v) for e,v in x['r'].items()}
            if cover>.9*(j-i) and left and right and i-b[0]<2.4*xh and any(q.values()): # one slot reads over the stroke: B——t appeared
                first,last=(collections.Counter(v[g] for v in q.values() if v).most_common(1)[0][0] for g in (1,2)); r={e:v[3].strip() for e,v in q.items() if v and v[3].strip()}; tail={e:re.match(r"(?:'s)?[.,;:]?",v)[0] for e,v in r.items()}; r={e:v[len(tail[e]):].strip() for e,v in r.items()}; r={e:v for e,v in r.items() if v}
                if tail: last+=collections.Counter(tail.values()).most_common(1)[0][0]
                if r: keep.append(dict(x,r=r,b=[j+int(1.2*xh),b[1],b[2],b[3]]))
                continue
            keep.append(x)
        k=next((k for k,x in enumerate(keep) if (x['b'][0]+x['b'][2])/2>m),len(keep))
        for a,cut in ((k-1,r'(?<=[\w.,;:])(?:\s*[—–_~<-]+)+\W*$'),(k,r"^\s*[—–_~→•*-]+\s*(?=\W?\w)")):
            if 0<=a<len(keep): keep[a]=dict(keep[a],r={e:re.sub(cut,'',t) for e,t in keep[a]['r'].items()})
        if 0<k and left and not first and re.fullmatch(r'\W?[A-Z]',layout.rough(keep[k-1])): first=layout.rough(keep[k-1]); keep.pop(k-1); k-=1
        if k<len(keep) and right and not mark and not last and (q:=re.fullmatch(r"([a-z]?['‘’•]s|[a-z]{1,2})([.,;:]?)",layout.rough(keep[k]).replace(' ',''))): last=re.sub("^[‘’•]","'",q[1])+q[2]; keep.pop(k)
        keep.insert(k,dict(b=[i,y[1],j,y[3]],r={e:first+NAME+(last or mark) for e in E})); S=keep
    return S
def tokens(par):
    """slots of a paragraph in reading order; words divided at a line end are one token, lines of poetry are kept apart by a slash token"""
    out=[]; L_=par['lines']; j=0
    for a,b in zip(L_,L_[1:]): # the second scan breaks its lines elsewhere: its word may hang on the wrong side of the line end
        if not a.s or not b.s: continue
        for l,k,y in ((a,-1,b.s[0]),(b,0,a.s[-1])):
            x=l.s[k]
            if len(l.s)>1 and x['r'] and not x['r'].keys()&set('atvu') and y['r'].keys()&set('atvu') and word(x) and word(x)==word(y): y['r']={**x['r'],**y['r']}; y['q']=y.get('q') or x.get('q'); l.s=l.s[:-1] if k else l.s[1:]
    at_home(L_)
    for i,l in enumerate(L_):
        S=blanks(resplit(split_slots(reunite(l.s))),l)
        if i and l.kind=='V' and L_[i-1].kind=='V' and not(re.match(r'\W*[a-z]',l.t) and l.x0>L_[i-1].x0+layout_ind*.4): t=Token(dict(r={},b=[0,0,0,0]),l); t.kind='/'; out.append(t)
        while i and len(S)>1 and out and out[-1].kind=='w' and ends(out[-1].r)>=.45 and not re.search(r'\w',layout.rough(S[0])): S=S[1:] # a speck before the second half
        while i and len(S)>1 and out and out[-1].kind=='w' and ends(out[-1].r,S[1])>=.45 and not S[0]['r'].keys()&set('atAT') and {'a','t'}<=l.engines and re.match('[a-z]',layout.rough(S[1])) and layout._words()(re.sub(r'\W','',layout.rough(dict(r=out[-1].r))+layout.rough(S[1])))==2: S=S[1:] # what Vision alone made of a stain before the second half
        for k,x in enumerate(S):
            if i and k==0 and len(out)>1 and out[-1].kind==out[-2].kind=='w' and not re.search(r'\w',layout.rough(dict(r=out[-1].r))) and ends(out[-2].r)>=.45 and re.match(r'[a-z]',layout.rough(x)): out.pop() # a speck behind the hyphen
            if i and k==0 and out and out[-1].kind=='w' and ends(out[-1].r,x)>=.45 and re.match(r'\W*[A-Za-z]',layout.rough(x)):
                a=out[-1]; r={}
                for e in sorted(set(a.r)|set(x['r'])):
                    if e in a.r and e in x['r']: r[e]=re.sub(r"-['\"]?$",'',a.r[e])+x['r'][e]
                r.update({e:t for e,t in a.r.items() if e in 'ATVU' and e not in r and not re.search(r"-\W*$",t) and len(t)>len(layout.rough(dict(r=a.r)))})
                for _,v,_ in x.get('j',[])+(a.line.s[-1].get('j',[]) if a.line.s else []): r.update({e:t for e,t in v.items() if len(t)>len(a.r.get('t',a.r.get('v','')))})
                if r: a.cut=re.sub(r"\W",'',layout.rough(dict(r=a.r))); a.r=r; a.box.append(x['b']); a.q.append(x.get('q')); a.full=a.full&l.engines or a.full; continue
            out.append(Token(x,l))
    return out
layout_ind=70
_say=lambda t:(words(t) or [''])
def context(T,i,step):
    k=i+step
    while 0<=k<len(T):
        t=T[k]
        if t.kind=='/': k+=step; continue
        x=t.t or layout.rough(dict(r=t.r)); w=words(x)
        if not w:
            if re.search(r'[.;:!?—]',x): return '.'
            k+=step; continue
        if step<0: return '.' if re.search(r'[.;:!?—]\W*\d*$',x) else w[-1].lower()
        return w[0]
    return '.'
DOTS=re.compile(r'[.•·\s]*[.•·][.•·\s]*')
def tidy_marks(a,w,z):
    w=re.sub(r'\s+(?=[,.;:!?])','',w); t=re.sub(r'[<>{}|\\^~_=]','',a+w+z); return re.sub(r'(?<=\S)\s*[.•·](?:\s?[.•·]){2,}(?=\W*$)',lambda m:'...' if len(re.sub(r'\s','',m[0]))==3 else '....',t)
def only_first(D):
    """the readings of the second scan taken away again (scan.py alone)"""
    for p in D['pages']:
        for l in p['lines']:
            for x in l['s']: x['r']={e:t for e,t in x['r'].items() if e in 'atvu'}
            l['s']=[x for x in l['s'] if x['r'] and not x.get('only2')]
ABBR=r'(?i)etc|viz|vs|chaps?|vers?|vols?|nos?|pp?|secs?|arts?|cts|ib|ibid|cf|bros?|brn|eld|elds|dr|mrs?|messrs|prof|rev|gen|st|co|jan|feb|mar|apr|aug|sept?|oct|nov|dec|mich|wis|ill|mass|conn|vt|penn|cal|minn|mo|ind|kan|neb|r|v|a|m'
def raised(r):
    """readings that agree on nothing, some of them figures: a small raised number"""
    w=collections.defaultdict(set)
    for e,t in r.items(): w[re.sub(r'[^a-z]','',t.lower())].add('v' if e in 'vuVU' else e.lower())
    return any(re.search(r'\d',t) for t in r.values()) and not any((len(k)>1 or k in 'iao') and k and len(v)>1 for k,v in w.items()) and not any(re.fullmatch(r'\W*[IVXO]+\W*',t) for t in r.values()) and not any(re.search('[A-Za-z]{4}|\d{3}',t) for t in r.values())
MONTH=re.compile(r"(?i)\b(?:Jan|Feb|Mar|Apr|Aug|Sept?|Oct|Nov|Dec|(?:jan|febr)uary|march|april|may|june|july|august|(?:septem|octo|novem|decem)ber|vols?|pp?|pages?|chap(?:ter|s)?|nos?|secs?)[.,]?$")
def figure(T,i):
    """a number that belongs to the text although a mark stands before it: Sept. 29, pages 68, 69"""
    p=T[i-1].t or ''; n=re.sub(r'\D','',T[i].t or '') or max((re.sub(r'\D','',x) for x in T[i].r.values()),key=len,default='')
    if MONTH.search(p) and sum(re.sub(r'\D','',x)==n for x in T[i].r.values())>=.6*len(T[i].r): return True
    m=re.search(r'(\d+),$',p); return bool(m and n and int(n)>int(m[1]) and i>1 and re.search(r'(?i)pages?|pp?\.|\d,?$|vol',' '.join(t.t or '' for t in T[max(0,i-5):i-1])))
ART=set('a an the my our their its thy your every'.split()); LINK=ART|set('his her of to in for and that this it is was by we he she not with from as at be are on or but'.split())
GLUE=set('the of and have has had not that with his her their them was were is be been to for from which who you your our they he she it in on at by but as this shall would'.split()) # small words that worn print runs into the next one
class Book:
    def __init__(s,book,S,log=print,words=True):
        global layout_ind
        s.id=book; s.S=S; s.log=log; D=json.load(gzip.open(merge.merged(book),'rt',encoding='utf8')); only_first(D) if S.get('_alone') else merge.one_witness(D) if S.get('same_copy',D.get('same')) else None; s.P=layout.prepare(D,S); no,_=layout.printed(s.P,S)
        for p in s.P: p['no']=no[p['n']]
        s.ch=S['chapters']; starts=collections.defaultdict(list); [starts[c[2]].append((i,c[1])) for i,c in enumerate(s.ch)]; layout.classify(s.P,S,[S['title']]+[c[1] for c in s.ch]+S.get('heads',[]),starts); layout_ind=S['_body']['indent']
        out=set(); [out.update(range(a,b+1)) for a,b,_ in S.get('leave_out',[])]; a,b=S['pages']; s.pages=[n for n in range(a,b+1) if n not in out]; s.pars,s.pd=layout.flow(s.P,S,set(s.pages))
        if not words: return
        for q in s.pars: q['T']=tokens(q)
        s.old=hyphens(); s.lex=Lexicon(skip=S.get('skip_lexicon',[])); s.votes=vote.Votes(s.lex,bool(S.get('notes'))); s.smallcaps(); s.learn(); s.decide(); s.mend(); s.dots()
    def smallcaps(s):
        """names in small capitals (GoD, LoRD, GOD) are written God, Lord as in the finished books; a row of three or more words in capitals stays"""
        worn={'GOO':'GOD','GON':'GOD','GOP':'GOD','GOB':'GOD','GQD':'GOD','LORO':'LORD','LORP':'LORD'}; name=lambda w:s.lex.known(w.capitalize()) and not re.fullmatch('[IVXLC]+',w); mixed=re.compile(r"[A-Z][A-Za-z]*[a-z][A-Za-z]*[A-Z][A-Za-z]*|[A-Z]{2,}[a-z]+(?!['’]?s\b)|[A-Z]{2,}[a-z]{2,}"); caps=re.compile(r'\b[A-Z]{3,}\b'); s.small=collections.Counter()
        for o,q in zip([None]+s.pars,s.pars):
            T=[t for t in q['T'] if t.kind=='w']; T=T[6:] if o and o['kind']=='X' and q['kind']=='P' else T; big=[sum(bool(caps.search(x)) for x in t.r.values())*2>len(t.r) for t in T]
            for i,t in enumerate(T):
                if any(re.search(r'\bG[oO][onpb]\b',x) for x in t.r.values()): t.r={e:re.sub(r'\bG[oO][onpb]\b','God',x) for e,x in t.r.items()}
                if not any(mixed.search(x) or caps.search(x) for x in t.r.values()): continue
                row=big[i] and (sum(big[max(0,i-2):i])==2 or sum(big[i+1:i+3])==2 or sum(big[max(0,i-1):i+2])==3)
                if row: continue
                t.r={e:re.sub(r'\b(?:GO[ONPB]|GQD|LOR[OP])\b',lambda m:worn[m[0]],re.sub(r'\b(?:Go[ONPB]|Lor[OP])\b',lambda m:worn[m[0].upper()],x)) for e,x in t.r.items()}
                r={e:mixed.sub(lambda m:m[0].capitalize() if name(m[0]) else m[0],caps.sub(lambda m:m[0].capitalize() if name(m[0]) else m[0],x)) for e,x in t.r.items()}
                r={e:re.sub(r"(?<=[a-z])(['’])S\b",r'\1s',x) for e,x in r.items()}
                if r!=t.r: t.r=r; s.small[re.sub(r'\W','',collections.Counter(r.values()).most_common(1)[0][0])]+=1
    def learn(s):
        """words on which at least three engines agree belong to the book's own vocabulary"""
        s.own=collections.Counter(); texts=[]
        for q in s.pars:
            line=[]
            for t in q['T']:
                c=collections.Counter(vote.split(x)[1] for x in t.r.values()); w,n=c.most_common(1)[0] if c else ('',0)
                if n>=3 and n==len(t.r) and w and not (t.cut and not s.lex.known(w)): s.own[w]+=1; line.append(layout.rough(dict(r=t.r)))
                else: line.append('.')
            texts.append(' '.join(line).replace('\u00ad',''))
        s.fresh={w.lower().replace('’',"'") for x in texts for w in words(x) if not s.lex.known(w)}; s.plain=s.lex.low.copy(); s.plain2=s.lex.two.copy(); s.lex.add(texts,2)
    def decide(s):
        for q in s.pars:
            T=q['T']
            for turn in (0,1):
                for i,t in enumerate(T):
                    if t.kind=='/': t.t='/'; continue
                    second={'A','T','V','U'}&{e for x in t.line.s for e in x['r']}; full={e for e in t.full if e in 'atvu'}|(second if t.r.keys()&second or len(second)>1 else set())
                    d=t.d=s.votes.decide(t.r,context(T,i,-1),context(T,i,1),full); d['strange']=bool(d['core'] and t.r.keys()&set('ATVU') and t.r.keys()&set('atvu') and min(vote.far(d['core'],vote.split(x)[1]) for e,x in t.r.items() if e in 'atvu')>.45); t.note=[x for x in d['n'] if d['core']]; t.t=tidy_marks(d['a'],s.whole(t,d['core']),d['z']) if d['core'] else ''
                    if t.r and not t.r.keys()&set('atvu'): # only the other scan has a word here: a question, never text; but a dash that the engines hung on different words of this scan is one
                        t.two=1; t.t=''; t.note=[]; d['other']=''; c=collections.Counter(re.sub(r'\s','',x) for x in t.r.values()); x,n=c.most_common(1)[0]; kinds=len({'v' if e in 'VU' else e for e,y in t.r.items() if re.sub(r'\s','',y)==x}); p,q=(T[k] if 0<=k<len(T) and T[k].kind=='w' else None for k in (i-1,i+1))
                        if n>2 and re.fullmatch(r'["\']*—["\']*',x):
                            if q and q.t.startswith('—') or p and p.t.endswith('—'): pass
                            elif p and re.search(r'[,;:.!?"\']$',p.t) or any('—' in y for u in (p,q) if u for e,y in u.r.items() if e in 'atvu'): t.t='—'
                            else: d['other']='—'
                        elif kinds>1 and t.line.kind in 'BV' and not re.search(r'\d',x) and (x=='I' or s.lex.known(re.sub(r'\W+$','',x)) and not re.match(BOOK,x)): d['other']=x
                        continue
                    k=i-1
                    while k>0 and T[k].kind=='w' and not T[k].t: k-=1
                    if s.S.get('notes') and i and T[k].kind=='w' and not figure(T,i) and (not t.t and any(re.search(r'\d',x) for x in d['n']) or re.fullmatch(r'\W*[sSlI]?\d{1,2}\W*',t.t) and re.search(r'[.,;:!?"\']$',T[k].t) and not re.match(r'[a-z]',context(T,i,1)) or re.fullmatch(r'[*°®†]+',t.t) or t.t and re.search(r'[.!?]["\']*$',T[k].t) and raised(t.r)): # a superscript standing alone
                        T[k].note+=[re.sub(r'\D','',x) or '?' for x in t.r.values()]; t.t=''
                    if d['pre'] and i: T[i-1].note+=d['pre']
    def mend(s):
        """what worn print and specks leave behind: a hyphen nobody read at the line end, a speck between two words, a stop that was a comma. Sure cases are put right, the others asked (t.ask)"""
        s.mended=[]; L=s.lex; strong=lambda w:L.known(w)==2 or w.lower() in L.dict
        for q in s.pars:
            T=[t for t in q['T'] if t.kind=='/' or t.t]
            for t in T:
                m=re.fullmatch(r"(\W*[A-Za-z]?[a-z]+)[.•·]([a-z]{2,}\W*)",t.t) if t.kind=='w' else None
                if m and len(m[1])>1: s.mended.append((t.page,t.t,m[1]+' '+m[2])); t.t=m[1]+' '+m[2]
                if t.kind=='w' and t.line.kind=='B' and re.fullmatch(r'[/\\|]',t.t): s.mended.append((t.page,t.t,'a sign, left out')); t.t=''
                if t.kind!='w' or not re.search('[A-Za-z]',t.t): continue
                m=re.fullmatch(r'(\W*)([A-Za-z]?[a-z]{4,})(\W*)',t.t) if not t.cut else None
                if m and not L.low.get(m[2].lower()) and m[2].lower() not in L.dict and m[2] not in L.dict and not any(re.sub(r'\W','',x).lower() in L.dict for x in t.r.values()): # thechurch, facultieshave
                    C=[(min(L.low.get(a,0),L.low.get(b,0)),i) for i in range(1,len(m[2])) for a,b in [(m[2][:i].lower(),m[2][i:])] if (a in GLUE and len(b)>2 or b in GLUE and len(a)>3) and (L.two.get((a,b),0)>1)]; c=max(C,default=(0,0))
                    if c[0]>30: s.mended.append((t.page,t.t,m[2][:c[1]]+' '+m[2][c[1]:])); t.t=m[1]+m[2][:c[1]]+' '+m[2][c[1]:]+m[3]; continue
                n=re.sub(r'(?<=[A-Za-z]{2})([,;])(?=[A-Za-z])',r'\1 ',re.sub(r"^(\W?)-(?=[a-z]{2})",r'\1',t.t)) # not,for · -we
                n=re.sub(r'(?<![A-Za-z.])([A-Za-z]{2,})\.(?=[A-Z][a-z])',lambda m:m[1]+(' ' if m[1].lower() in ART else '. '),n) if not re.match(r'\W*(?:Mc|Mac)',n) else n # the.Lord · him.They
                n=re.sub(r'(?i)-inlaw\b','-in-law',n); m=re.fullmatch(r"(\W*)([A-Za-z]+)-([a-z]+)(\W*)",n) if not t.cut else None
                if m and m[2].lower() in LINK:
                    j=(m[2]+m[3]).lower(); h=f'{m[2]}-{m[3]}'.lower()
                    if not L.low.get(h) and not sum(s.old.get(h,[0])[:1])>5 and (m[3] not in('day','morrow','night','wit','be','do','law') or (m[2]+m[3]).lower()=='tobe'):
                        if L.known(j)==2: n=m[1]+m[2]+m[3]+m[4] # her-self
                        elif L.known(m[3]): n=m[1]+m[2]+' '+m[3]+m[4] # the-circulation
                if n!=t.t: s.mended.append((t.page,t.t,n)); t.t=n
            for o,p,t in zip([None]+T,T,T[1:]):
                if p.kind!='w' or t.kind!='w' or not p.t: continue
                if re.fullmatch(r'\W?[Ss]elf',p.t) and (p.line is not t.line or any('-' in x for x in p.r.values())) and re.fullmatch(r'[a-z]{4,}\W*',t.t) and L.low.get('self-'+re.sub(r'\W','',t.t),0)>1: s.mended.append((p.page,p.t+' '+t.t,'self-')); p.t+='-'+t.t; p.r={e:v+'-' +t.r.get(e,'') for e,v in p.r.items()}; p.box+=t.box; t.t=''; t.r={}
                if re.fullmatch(r'["\'(]*[1l|!]',p.t) and re.fullmatch('[a-z]{2,}[,;]?',t.t) and s.plain2.get(('i',re.sub(r'\W','',t.t)),0)>2 and re.sub(r'\W','',t.t) not in('and','to','of','or','in','on','at','for','with','is') and not(o is not None and re.search(r'(?:\d|'+BOOK+r'|page|chapter|verse)\W*$',o.t or '')): s.mended.append((p.page,p.t+' '+t.t,'I')); p.t=re.sub('[1l|!]$','I',p.t)
                m=re.fullmatch(r"(\W*)([A-Za-z]+)([.-])",p.t); w=m and m[2].lower()
                if p.t.endswith('A.') and o is not None and not re.search(r'[.?!:;,—]["\']*$',o.t or '.'): continue # Brother A. was
                if m and (m[3]=='.' and (w in ART and w!='a' and re.match('[A-Za-z]',t.t) or p.t[-2:-1] in 'IA' and w in('i','a') and re.match('[a-z]{2}',t.t)) or m[3]=='-' and p.line is t.line and w in LINK and re.match('[A-Za-z]',t.t)): s.mended.append((p.page,p.t+' '+t.t,p.t[:-1]+' '+t.t)); p.t=p.t[:-1] # The. Lord · I. suffered · the- Bible
            for p,t in zip(T,T[1:]):
                if p.kind=='/' or t.kind=='/' or not p.t or p.ask: continue
                m=re.fullmatch(r"""(["'(]*)([A-Za-z]{2,}|(?:[A-Za-z]+-)+)([.,:;'•·-]{0,2})""",p.t); n=re.match(r"[a-z]{2,}(?![\w'-])",t.t)
                if not m or not n: continue
                a,b,z=m[2],n[0],m[3]; j=a+b; dash=z.endswith('-') or any(re.search(r"[A-Za-z][^\w\s]*-",x) for x in p.r.values())
                if p.line is not t.line:
                    if p.cut or p.line.kind!='B': continue
                    if z in('','-') and strong(j) and not(L.known(a) and L.known(b)): s.mended.append((p.page,p.t+' | '+t.t,j)); p.t=m[1]+a+t.t; p.box=p.box+t.box; t.t=''; t.r={}; t.note,p.note=[],p.note+t.note; continue
                    if strong(j) and (dash or z and not L.two.get((a.lower(),b)) and L.low.get(j.lower(),0)>2): p.ask=('a divided word?',t); continue
                elif z.endswith('-'): p.ask=('a hyphen inside a line',t); continue
                if z=='.' and not re.fullmatch('[ivxlc]+',b) and not re.fullmatch(BOOK,a.rstrip('.')+'.') and not re.fullmatch(ABBR,a):
                    c=[v for e,x in p.r.items() if e in 'atAT' for v in re.findall(r'([,;])[^\w]*$',x)]
                    if c:
                        s.mended.append((p.page,p.t,'stop read, '+c[0]+' in another reading')); p.t=re.sub(r'\.(?=\W*$)',c[0],p.t) # a small letter follows: it is the comma that one engine saw
                        if len(c)<2: p.ask=('a comma or a speck?',p)
                    else: p.ask=('a stop before a small letter',p)
    def dots(s):
        """three or four dots as the picture shows them (ink.dots); what the engines say about them only counts where the picture shows none"""
        s.unseen=[]; many=lambda x:max([len(re.sub(r'[^.•·]','',m)) for m in re.findall(r'[.•·](?:\s*[.•·])+',x)],default=0); letters=lambda t:re.search(r'[A-Za-z0-9]',t.t)
        for q in s.pars:
            T=q['T']; on={}
            for i,t in enumerate(T):
                if t.kind=='w': on.setdefault(id(t.line),[]).append(i)
            for at in on.values():
                l=T[at[0]].line; done=set()
                if l.e is None: continue
                claim=lambda i:0<=i<len(T) and T[i].kind=='w' and (any(re.search(r'\w.*[.•·]\s*[.•·]\W*$',x) for x in T[i].r.values()) or i+1<len(T) and T[i+1].line is T[i].line and not letters(T[i+1]) and any(re.search(r'[.•·]',x) for x in T[i+1].r.values()))
                for i in at: # dots hanging in front of the next word
                    if letters(T[i]): T[i].t=re.sub(r'^(["\']?)\s*(?:[.•·]\s*)+(?=["\']*\w)',r'\1',T[i].t)
                for run in l.e:
                    a=[i for i in at if letters(T[i]) and T[i].box[0][0]<run[0]-4]; i=a[-1] if a else at[0]-1
                    near=[k for k in (i,i-1,i+1) if claim(k) and k not in done and T[k].kind=='w' and letters(T[k])]; i=near[0] if near else i
                    if i<0 or T[i].kind!='w': T[at[0]].t='... '+T[at[0]].t; s.unseen.append((l.page['no'],'dots before the first word of a paragraph',l.t[:40])); continue
                    k=i+1
                    while k<len(T) and T[k].line is l and T[k].kind=='w' and not letters(T[k]) and (DOTS.fullmatch(T[k].t) or not T[k].t): T[k].t=''; k+=1
                    t=T[i]; w=re.sub(r'\s*\.+$','',t.t); close=sum(bool(re.search(r'[a-z]\.',x)) for x in t.r.values())>=.6*len(t.r); a=a and not (close and re.match(r'["\']*[A-Z]',next((u.t for u in T[k:] if letters(u)),''))) # the first dot stands by the word: it ends the sentence
                    t.t=w+('.'*len(run) if len(run)>3 else '....' if not a and t.t.endswith('.') else ' ...'); t.note=[x for x in t.note if x.isdigit()]; done.add(i)
                for i in at:
                    t=T[i]
                    if i==at[0] and i not in done and re.fullmatch(r'[.•·]',t.t) and i+1<len(T) and letters(T[i+1]): t.t=''; continue # a speck in the margin
                    if i in done or not (letters(t) and re.search(r'\.\s*\.',t.t)) and not (DOTS.fullmatch(t.t) and i-1 not in done): continue
                    if len(t.box)>1 and l.e is not None and i==at[-1] and i+1<len(T) and T[i+1].line.e: continue # its dots stand on the next line
                    k=i+1; n=collections.Counter()
                    while k<len(T) and T[k].line is l and T[k].kind=='w' and not letters(T[k]) and (DOTS.fullmatch(T[k].t) or not T[k].t): k+=1
                    for u in T[i:k]:
                        for e,x in u.r.items():
                            m=re.search(r'(?:[.•·]\s*)+$',x); n[e]+=len(re.findall(r'[.•·]',m[0])) if m else 0
                    if len({e.lower() for e,v in n.items() if v>2})>1 and any('atvu'.find(e)>=0 for u in T[i:k] for e in u.r) and len({'v' if e in 'vu' else e for e,v in n.items() if v>2 and e in 'atvu'})<2:
                        s.unseen.append((t.page,'dots the picture does not show: left out',l.t[-50:])); n.clear()
                    c=[v for v in n.values() if v>2]; done.update(range(i,k)); w=re.sub(r'\s*\.+$','',t.t)
                    if len({'v' if e in 'vuVU' else e.lower() for e,v in n.items() if v>2})>1:
                        c=collections.Counter(c).most_common(1)[0][0]; t.t=w+('....' if c>3 else ' ...').lstrip('' if w else ' '); s.unseen.append((t.page,'dots the picture does not show: kept',l.t[-50:]))
                        for u in T[i+1:k]: u.t=''
                    elif letters(t):
                        t.t=w+('' if re.search(r'[,;:?!]$',w) else '.')
                        for u in T[i+1:k]: u.t=''
                    elif re.search(r'\.\s*\.',t.t): t.t='.' if i and re.search(r'\w$',T[i-1].t) else ''
    def whole(s,t,w):
        """a word divided at the line end: with or without a hyphen, as the book and the others write it"""
        if not t.cut: return w
        a,b=t.cut,w[len(t.cut):]
        if not b or not a or w[:len(a)].lower()!=a.lower(): return w
        a=w[:len(a)] # JEho|vah has become Jehovah
        if '-' in w: # heart-to-|heart, heart-|to-heart
            a1,b1=re.split('-',a)[-1],re.match(r"[A-Za-z']*",b)[0]; return a+'-'+b if a1 and b1 and not s.lex.known(a1+b1) and s.lex.known(a1) and s.lex.known(b1) and w[len(a)]!='-' else w
        if len(re.sub(r'\W','',a))<2 or len(re.sub(r'\W','',b))<2: return w
        j=a+b; h=a+'-'+b; m=re.match(r"[A-Za-z']+",b); jl=words(j)[0].lower() if words(j) else j; hl=f"{a.lower()}-{m[0].lower()}" if m else h; nj,nh=s.lex.low.get(jl,0),s.lex.low.get(hl,0)
        oh,oj=s.old.get(hl.replace("'s",''),[0,0])
        if oh+oj>2 and max(oh,oj)>2*min(oh,oj): r=h if oh>oj else j # the old books are the better witness: the finished ones are modern editions
        elif a.lower()=='self' and m and s.lex.known(m[0]): r=h
        elif nj!=nh: r=h if nh>nj else j
        elif s.lex.known(jl): r=j
        else: r=h if s.lex.known(a) and m and s.lex.known(m[0]) else j; None if r==h and min(len(a),len(m[0]))>3 and s.lex.known(a)==s.lex.known(m[0])==2 else t.doubt.append(('hyphen?',h,j))
        return r
