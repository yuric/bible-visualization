"""Checks of a built book that need no picture: references against the verses, words against the finished books, word pairs, unknown words.
Everything here is a question, not an error: look at the picture (scan.py crops), then add a line to "text" in the settings, or to "seen" when the book is right."""
import itertools,re,os,json,gzip,math,collections,difflib
import common
from lexicon import Lexicon,words,FINISHED
STOP=set('the and of to a in that is he for his him it with not be as i you my shall they was but them their unto are will have all this ye which from thy thou thee who me we her she our when by on upon had were an or if no so do your us at what there then than one said saying say hath out up into also has these those can may been would should'.split())
HE=['he be','hear bear','her ber','him bim','his bis','had bad','have nave','head bead','heart beart','modern modem','and arid','thing tiling','things tilings','form from','on oh','of off','in m','is it','it is','as us','us as','an on','no on','not hot','now how','new now','then them','them then','there these','these there','three there','this his','his this','their then','they thy','thy they','the he','the tho','to so','see sec','eat cat','ear car','far for','for far','lie he','lay day','day lay','tune time','time tune','fight light','light fight','light right','sight light','tight light','life fife','lift left','left lift','live love','love live','lose love','lost last','last lost','lest best','best rest','rest best','west rest','cast east','east cast','eye bye','even oven','ever over','over ever','every very','very every','face race','race face','grace grape','fall full','full fall','feel feet','feet feel','fear tear','tear fear','fire five','five fire','give live','god good','good god','hand band','band hand','hands bands','bands hands','hold bold','bold hold','holy only','house horse','horse house','hour four','four hour','king long','know knew','knew know','land hand','law low','low law','made mode','mode made','mail man','man men','men man','mind wind','wind mind','more mere','mere more','most must','must most','mouth month','month mouth','much such','such much','name same','same name','near hear','need heed','heed need','night might','might night','own men','past part','part past','peace place','place peace','poor pour','pour poor','pray gray','ram rain','read road','road read','said sad','sad said','save gave','gave save','seat sent','sent seat','seed seen','seen seed','send seed','side aide','sin sun','sun sin','sit sat','sat sit','some same','same some','son sun','sons suns','soul foul','stay slay','slay stay','sure pure','pure sure','take lake','lake take','tell fell','fell tell','than then','then than','that than','thine shine','shine thine','till fill','fill till','took look','look took','tree free','free tree','turn burn','burn turn','wait walk','walk wait','walls walks','want went','went want','war was','was war','ware were','were ware','way may','may way','we he','well will','will well','when then','where there','there where','which winch','white while','while white','who how','why way','wise rise','rise wise','with will','woe we','word world','world word','work word','word work','would could','could would','year yea','yea year','yet yes','you your','your you','young youth','clear dear','dear clear','clay day','close dose','come some','some come','cold gold','gold cold','core care','care core','earn cam','ease case','case ease','fault faith','fair lair','flesh fresh','fresh flesh','found round','round found','bound hound','great groat','heal beal','heed beed','honor horror','join loin','kind bind','bind kind','lead load','load lead','leaven heaven','heaven leaven','leave leaven','loss less','less loss','many marry','mercy merry','moral mortal','noble nobler','nor not','not nor','once one','once ones','one once','ought sought','sought ought','pass past','path bath','people pebble','power tower','tower power','rich each','each rich','risen riven','rock reck','sake sale','sale sake','self sell','sell self','shall shalt','shalt shall','snare share','share snare','soil soul','soul soil','sort sore','spirit spirits','spirits spirit','state slate','stone atone','thou than','though through','through though','thought though','throne throng','throng throne','tide tithe','told fold','fold told','true tree','vain rain','rain vain','vine wine','wine vine','warm worm','worm warm','weak week','week weak','wide side','side wide','wild mild','mild wild','win will','wing king','wish fish','yoke yolk','ones one','were we','eared cared','bus his','lie the','hut but','but hut','aim him','tins this','ail all','bow how','how bow','diey they','lake like','like lake','corn com','burn bum','return retum','barn bam','stem stern','stern stem','earnest eamest','learn leam','boon soon','hope hone','bone hone','bring firing','fails falls','falls fails','fail fall','fall fail','hailed failed','bail hail','calm claim','claim calm','charge change','change charge','charged changed','changed charged','council counsel','counsel council','desert dessert','lightning lightening','principal principle','principle principal','altar alter','alter altar','breath breathe','breathe breath','cloth clothe','clothe cloth','clothes clothe','bathe bath','lead led','led lead','loose lose','lose loose','naught aught','aught naught','immortal immoral','immoral immortal','prophecy prophesy','prophesy prophecy','prophet profit','profit prophet','reverend reverent','reverent reverend','eminent imminent','casual causal','morality mortality','mortality morality','martial marital','united untied','untied united','sacred scared','scared sacred','trial trail','trail trial','angel angle','angle angel','quite quiet','quiet quite','diary dairy','dairy diary','unity unify','untie unite','unite untie','conversation conservation','perfect prefect','sever severe','severe sever','human humane','humane human','bared barred','stared starred','planed planned','hoping hopping','later latter','latter later','tail tall','tall tail']
STEM=[('ieth','y'),('ies','y'),('ied','y'),('eth',''),('est',''),('ing',''),('ed',''),('es',''),('s',''),('e','')]
def stem(w):
    w=re.sub(r"'s$|'$",'',w.lower())
    for a,b in STEM:
        if w.endswith(a) and len(w)-len(a)>=3: w=w[:-len(a)]+b; break
    return w[:-1] if len(w)>4 and w[-1]==w[-2] else w
def bag(t): return {stem(w) for w in words(t) if w.lower() not in STOP and len(w)>2}
def books(): return {b:json.load(open(f'{common.CACHE}/{b}.json',encoding='utf8')) for b in FINISHED if os.path.exists(f'{common.CACHE}/{b}.json')}
def before(t,p,n=260):
    """the words a reference in brackets speaks of: back to the reference or the start of the quotation before it"""
    a=max(0,p-n); q=t.rfind('“',a,p); return t[q if q>=0 and p-q>40 else a:p]
class Verses:
    def __init__(s,F):
        s.v=[bag(x) for x in gzip.open(common.DATA+'/text.gz','rt',encoding='utf8').read().split('\n')]; s.n=collections.Counter(w for b in s.v for w in b); s.old=collections.defaultdict(set)
        for B in F.values(): # the wording she uses for a verse, from the finished books
            for c in B['chapters']:
                for p in c['paras']:
                    for at,n,l,R in p['c']:
                        if at>0 and n==0 and len(R)==1 and R[0][1]-R[0][0]<4: b=bag(before(p['t'],at)); [s.old[v].update(b) for v in range(R[0][0],R[0][1]+1)]
    def weight(s,w): return math.log(31102/(s.n.get(w,0)+3))
    def fit(s,b,R,old=True):
        V=set()
        for a,z in R:
            for v in range(a,min(z,a+60)+1): V|=s.v[v]|(s.old.get(v,set()) if old else set())
        return sum(s.weight(w) for w in b&V)
def label_of(v):
    import bisect
    b=max(i for i,s in enumerate(common.START) if s[0]<=v); c=bisect.bisect_right(common.START[b],v)-1; return f'{common.BOOKS[b][0]} {c+1}:{v-common.START[b][c]+1}'
def near(R):
    """places a misread or misprinted number could have meant"""
    a,z=R; b=max(i for i,s in enumerate(common.START) if s[0]<=a); S=common.START[b]; import bisect
    c=bisect.bisect_right(S,a)-1; v=a-S[c]+1; w=min(z-a,6); out=set(); n=common.BOOKS[b][1]
    def alt(x):
        t=str(x); o={x+1,x-1,x+10,x-10}
        for i in range(len(t)):
            o|={int(t[:i]+d+t[i+1:]) for d in '0123456789'}; o|={int(t[:i]+t[i+1:] or 0)}
        for i in range(len(t)+1): o|={int(t[:i]+d+t[i:]) for d in '0123456789'}
        return o|{int(t[::-1])}
    for c1 in alt(c+1):
        if 1<=c1<=len(n) and v<=n[c1-1]: out.add((c1,v))
    for v1 in alt(v):
        if 1<=v1<=n[c]: out.add((c+1,v1))
    return [(S[c1-1]+v1-1,min(S[c1-1]+v1-1+w,S[c1-1]+n[c1-1]-1)) for c1,v1 in out]
def references(B,V):
    rows=[]
    for c in B['chapters']:
        for i,p in enumerate(c['paras']):
            for k,(at,n,l,R) in enumerate(p['c']):
                if at<0 or not R: continue
                b=bag(p['t'][max(0,at-300):at+(160 if n else 0)]) if n else bag(before(p['t'],at)); f=V.fit(b,R); need=.12*sum(V.weight(w) for w in b)
                b2=bag(p['t'][max(0,at-700):at+(500 if n else 100)]) if f<9 else b; f2=V.fit(b2,R) if f<9 else f
                best=max(((V.fit(b,[r]),r) for r in near(R[0])),default=(0,None))
                if len(R)==1 and best[0]>f+14 and best[0]>1.8*f: rows.append((p['pg'],l,f'fits {f:.0f}, but {label_of(best[1][0])} fits {best[0]:.0f}',before(p['t'],at,150)))
                elif f<6 and f2<11: rows.append((p['pg'],l,f'shares no telling words with the verse ({f:.0f}/{f2:.0f})',before(p['t'],at,150)))
    return rows
def flat(B):
    W=[]
    for c in B['chapters']:
        for p in c['paras']:
            for m in re.finditer(r"[A-Za-zÀ-ɏ]+(?:['’\-][A-Za-zÀ-ɏ]+)*",p['t']): W.append((m[0],p['pg'],p['t'],m.start()))
            W.append(('¶',p['pg'],p['t'],0))
    return W
def shared(B,F,n=4):
    """places where four words before and four words after agree with a finished book, but one or two words between them do not"""
    low=lambda w:w.lower().replace('’',"'"); ix=collections.defaultdict(list); G=[]
    for b,X in F.items():
        W=[low(w[0]) for w in flat(X)]; k=len(G); G.append((b,W,flat(X)))
        for i in range(len(W)-n+1):
            if '¶' not in W[i:i+n]: ix[tuple(W[i:i+n])].append((k,i))
    A=flat(B); W=[low(w[0]) for w in A]; rows=collections.OrderedDict(); same=0
    for i in range(len(W)-n+1):
        g=tuple(W[i:i+n])
        if g not in ix or '¶' in g: continue
        votes=collections.Counter(); ok=0
        for k,j in ix[g]:
            X=G[k][1]
            if i+n<len(W) and j+n<len(X) and W[i+n]==X[j+n]: ok+=1; continue
            for a in (0,1,2):
                for b in (0,1,2):
                    if (a or b) and i+n+a+n<=len(W) and W[i+n+a:i+n+a+n]==X[j+n+b:j+n+b+n] and '¶' not in W[i+n:i+n+a+n]: votes[' '.join(x[0] for x in G[k][2][j+n:j+n+b]),G[k][0]]+=1; break
                else: continue
                break
        same+=ok>0
        if votes and not ok: # only words that look alike: the rest is her own rewording
            bare=lambda x:re.sub(r'[^a-z]','',x.lower()); like=0
            for (w,b),c in votes.items():
                k=len(w.split()); m=' '.join(x[0] for x in A[i+n:i+n+max(1,k)]); x,y=bare(m),bare(w)
                if x==y: like=0; break
                if y and (difflib.SequenceMatcher(None,x,y,False).ratio()>.74 or len(x)==len(y)<4 and sum(p!=q for p,q in zip(x,y))<2 or abs(len(x)-len(y))==1 and max(len(x),len(y))<4 and (x in y or y in x)): like=1
            if not like: continue
            rows[i]=(A[i][1],' '.join(x[0] for x in A[i:i+n]),' '.join(x[0] for x in A[i+n:i+n+3]),', '.join(f'“{w}” {b}'+(f' ×{c}' if c>1 else '') for (w,b),c in votes.most_common(3)))
    return list(rows.values()),same
def pairs(B,L):
    """words that are easily misread as another word, where the other word would sit better between its neighbours"""
    C=collections.defaultdict(set); [C[a].add(b) for a,b in (x.split() for x in HE)]; [C[b].add(a) for a,b in (x.split() for x in HE)]; rows=[]; A=flat(B)
    P=lambda t,k,step: '.' if re.search(r'[.;:!?—“”"/]',t[k:k+4] if step>0 else t[max(0,k-4):k]) else ''
    for i,(w,pg,t,at) in enumerate(A):
        l=w.lower().replace('’',"'")
        if l not in C: continue
        a=P(t,at,-1) or (words(A[i-1][0])[-1].lower() if i and A[i-1][0]!='¶' else '.'); z=P(t,at+len(w),1) or (words(A[i+1][0])[0].lower() if i+1<len(A) and A[i+1][0]!='¶' else '.')
        me=L.score(a,l,z)
        for o in C[l]:
            d=L.score(a,o,z)-me
            if d>5: rows.append((round(d,1),pg,w,o,t[max(0,at-50):at+len(w)+40]))
    return [r[1:] for r in sorted(rows,key=lambda r:-r[0])]
ODD=re.compile(r"[a-z]- [a-z]|(?<![’'\w])[b-hj-np-z] (?=[a-z])|[a-z][A-Z]| [,.;:](?!\.\.)|\(\s|\s\)|[a-z]\.[a-z]|[A-Z][a-z]+[A-Z]|[a-z]\d|[^\x20-\x7e“”‘’—éèæœüöïâêçñÆ½¼¾§°–£]|[.,;:]{2}(?!\.)(?<!\.\.)|(?<=[a-z] )(?!I\b|O\b)[A-Z] |[a-z]-$|^\W*[a-z]")
def twice(B,n=7,far=80):
    """the same run of words twice close together: a line set or read twice (many are meant so)"""
    A=[a for a in flat(B)]; at={}; rows=[]; last=-9
    for i in range(len(A)-n):
        k=tuple(w[0].lower() for w in A[i:i+n])
        if '¶' not in k and k in at and i-at[k]<far and i>last+n: rows.append((A[i][1],' '.join(w[0] for w in A[i:i+n]))); last=i
        elif k in at and i-at[k]<far: last=i
        at[k]=i
    return rows
def missing(book,S,B,L):
    """words of the second scan that found no place beside the first one and stand nowhere in the finished text near that page: a line the first scan has lost?"""
    import merge,layout,gzip
    if len(S['scans'])<2 or not os.path.exists(merge.merged(book)): return []
    D=json.load(gzip.open(merge.merged(book),'rt',encoding='utf8')); P=layout.prepare(D,S); no,_=layout.printed(P,S); a,z=S['pages']; bare=lambda w:re.sub(r"[^a-z]",'',w.lower()); at=collections.defaultdict(list); rows=[]
    for w,pg,_,_ in flat(B): at[pg].append(bare(w))
    for p in P:
        n=no.get(p['n']) or 0
        if not a<=n<=z: continue
        near=[w for k in range(n-6,n+5) for w in at[k] if w]+[bare(w) for l in p['L'] for w in l.t.split() if bare(w)]; G={tuple(near[i:i+3]) for i in range(len(near)-2)}
        for t,left,_ in p.get('lost',[]):
            W=[x for x in re.sub(r'(?<=[a-z])- (?=[a-z])','',t).split() if bare(x)]; w=[bare(x) for x in W]; new=[i for i in range(len(w)-2) if tuple(w[i:i+3]) not in G]
            if len(new)>2 and sum(L.known(x)>0 for x in W)>.8*len(W) and max(len(list(g)) for k,g in itertools.groupby(range(len(w)-2),lambda i:i in new) if k)>3: rows.append((n,f'after “{left}”',' '.join(W[i] for i in new)[:200]))
    return rows
def differences(A,B):
    """[page, words before, words of A, words of B, words after] for every place where two versions of a book differ"""
    a=[x for x,*_ in A]; b=[x for x,*_ in B]; i=k=0; rows=[]
    while i<len(a) and k<len(b):
        if a[i]==b[k]: i+=1; k+=1; continue
        for w in (60,300,1500):
            m=difflib.SequenceMatcher(None,a[i:i+w],b[k:k+w],False); t=[x for x in m.get_matching_blocks() if x.size>=8]
            if t: break
        else: rows.append((A[i][1],'','the versions part here','','')); break
        for o,p,q,r,z in m.get_opcodes():
            if p>=t[0].a and r>=t[0].b: break
            if o!='equal': rows.append((B[min(k+r,len(B)-1)][1],' '.join(a[max(0,i+p-4):i+p]),' '.join(a[i+p:i+q]),' '.join(b[k+r:k+z]),' '.join(a[i+q:i+q+3])))
        i+=t[0].a; k+=t[0].b
    return rows
def alone(book,S,*a):
    """the book built from the first scan alone, with the same hand decisions, against the finished one: what the second scan has changed without a question"""
    import copy,finish,work,io,contextlib
    if len(S['scans'])<2: print('there is only one scan'); return
    D=work.folder(book); T=copy.deepcopy(S); T['_alone']=1; q=io.StringIO()
    with contextlib.redirect_stdout(q): F=finish.Finished(book,T); F.save(D)
    f=f'{D}/{book}.json'; X=json.load(open(f,encoding='utf8')); os.remove(f); B=json.load(open(f'{common.HERE}/cache_scan/{book}.json',encoding='utf8'))
    t=lambda B:[(w,p['pg']) for c in B['chapters'] for p in c['paras'] for w in (['¶']+(['[H]']+p['h'].split()+['[/H]'] if p.get('h') else [])+p['t'].split())]; rows=differences(t(X),t(B))
    open(D+'/alone.txt','w',encoding='utf8').write('page | before | first scan alone | finished book | after\n'+'\n'.join(' | '.join(map(str,r)) for r in rows)+'\n'); print(len(rows),'places where the first scan alone gives something else: every one must be right in the finished book'); print(D+'/alone.txt')
def run(book,S,*a):
    import work
    f=next(f for f in (f'{common.HERE}/cache_scan/{book}.json',f'{common.CACHE}/{book}.json') if os.path.exists(f)); B=json.load(open(f,encoding='utf8')); F=books(); F.pop(book,None); L=Lexicon((book,)); out=[]
    done={(x[0],x[1]) for x in S.get('checked',[])}; right=lambda r,k:(r[0],r[k]) in done
    def show(title,rows,k=None):
        rows=[r for r in rows if not any(p==r[0] and any(w in str(x) for x in r[1:]) for p,w in done)]; out.append(f'{title.upper()} ({len(rows)})\n'+'\n'.join(' | '.join(str(x) for x in r) for r in rows)+'\n'); return f'{title} {len(rows)}'
    rows,same=shared(B,F); t=[show('references that may not fit',references(B,Verses(F))),show('other words in a quotation the finished books share',rows),show('another word would sit better here',pairs(B,L))]
    own=collections.Counter(w[0].lower() for w in flat(B)); t.append(show('words found nowhere else',[(pg,w,x[max(0,k-40):k+40]) for w,pg,x,k in flat(B) if w!='¶' and not L.known(w) and own[w.lower()]<3]))
    t.append(show('double words',[(p['pg'],p['t'][max(0,m.start()-30):m.end()+30]) for c in B['chapters'] for p in c['paras'] for m in re.finditer(r'\b(\w+) \1\b',p['t']) if m[1].lower() not in('that','had')]))
    t.append(show('only the second scan has these words',missing(book,S,B,L))); t.append(show('the same words twice',twice(B))); t.append(show('odd pieces',[(p['pg'],m[0],p['t'][max(0,m.start()-30):m.end()+30]) for c in B['chapters'] for p in c['paras'] for m in ODD.finditer(p['t'])]))
    t.append(show('a note in an odd place',[(p['pg'],r[2],p['t'][max(0,r[0]-30):r[0]]+'[ ]'+p['t'][r[0]:r[0]+20]) for c in B['chapters'] for p in c['paras'] for r in p['c'] if not r[1] and r[0]>=0 and (re.match(r'[^\s—]',p['t'][r[0]:]) or not re.search(r'[”.,;:!?—’)]$',p['t'][:r[0]]))]))
    made=[(pg,x) for w,pg,_,k in flat(B) if w!='¶' and own[w.lower()]<3 for x in ([w]+w.split('-') if '-' in w else [w]) if '-' not in x and L.known(x)==1 and not {x,x.lower(),x.capitalize()}&L.dict and not re.search("['’]s$",x)]
    out.append(f'WORDS KNOWN ONLY BY THEIR ENDINGS ({len(made)}): read them once, a slip stands out\n'+' '.join(f'{p}:{w}' for p,w in made)+'\n')
    g=work.folder(book)+'/check.txt'; open(g,'w',encoding='utf8').write('\n'.join(out)); print('check: '+', '.join(t)+f'; {same} runs of five words shared with the finished books'); print(g)
