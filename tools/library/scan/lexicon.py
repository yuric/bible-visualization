"""What English of this kind looks like: word and word-pair counts from the Bible text of the page and from the finished books, and the system's word list.
Used only to choose between readings of the picture and to ask questions; no word gets into a book that no engine read, unless a person decided it."""
import re,os,json,gzip,math,collections
from common import DATA,CACHE
W=re.compile(r"[A-Za-zÀ-ÖØ-öø-ɏ]+(?:['’\-][A-Za-zÀ-ÖØ-öø-ɏ]+)*")
FINISHED='PP PK DA AA GC SC ED'.split()
def words(t): return [w.replace('’',"'") for w in W.findall(t)]
def hyphens():
    """Use a local regenerated table when present, otherwise the published counts."""
    from common import HERE
    cache = os.path.join(HERE, 'cache_scan', 'hyphens.json')
    path = cache if os.path.exists(cache) else os.path.join(HERE, 'scan', 'hyphens.json')
    with open(path, encoding='utf8') as f:
        return json.load(f)

def rebuild_hyphens():
    """Count compounds inside a line of the installed archive OCR text files."""
    import glob
    from common import HERE, store
    files = sorted(glob.glob(HERE+'/sources/*/*_djvu.txt'))
    if not files:
        raise FileNotFoundError('Regeneration needs sources/<ID>/*_djvu.txt files')
    H=collections.Counter(); J=collections.Counter()
    for g in files:
        with open(g, encoding='utf8', errors='replace') as source:
            for l in source:
                for w in re.findall(r"(?<![\w-])[A-Za-z]+(?:-[A-Za-z]+)?(?![\w-])",l.strip()): (H if '-' in w else J)[w.lower()]+=1
    out={}
    for h,n in H.items():
        a,b=h.split('-')
        if n>1 and len(a)>1 and len(b)>1: out[h]=[n,J.get(a+b,0)]
    folder = os.path.join(HERE, 'cache_scan')
    os.makedirs(folder, exist_ok=True)
    store(os.path.join(folder, 'hyphens.json'), json.dumps(out))
    return out
ALIKE=set('ad ao ae as ce co ct eo es ft bh hn bn nu nr uv vy il lt it rt rv gq vw cr mn li'.split())
class Lexicon:
    def __init__(s,skip=()):
        s.one=collections.Counter(); s.two=collections.Counter(); s.low=collections.Counter(); s.texts={}
        s.add(gzip.open(DATA+'/text.gz','rt',encoding='utf8').read().split('\n'))
        for b in FINISHED:
            f=f'{CACHE}/{b}.json'
            if b in skip or not os.path.exists(f): continue
            s.add([p['t'] for c in json.load(open(f,encoding='utf8'))['chapters'] for p in c['paras']])
        s.dict=set()
        for f in ('/usr/share/dict/words','/usr/share/dict/propernames'):
            if os.path.exists(f): s.dict|={x.strip() for x in open(f,encoding='utf8')}
        s.n=sum(s.one.values())
    def add(s,texts,weight=1):
        for t in texts:
            p='.'
            for part in re.split(r'([.;:!?—“”"])',t):
                if re.match(r'[.;:!?—“”"]',part): p='.'; continue
                for w in words(part):
                    l=w.lower(); s.one[w]+=weight; s.low[l]+=weight; s.two[p,l]+=weight; p=l
        s.n=sum(s.one.values())
    def known(s,w):
        """2 = used in the finished books or the Bible, 1 = in the word list or built from a word there, 0 = unknown"""
        w=w.replace('’',"'"); l=w.lower()
        if s.low.get(l): return 2
        if l in s.dict or w in s.dict or w.capitalize() in s.dict: return 1
        b=re.sub(r"'s$|s'$|'$",'',l)
        if b!=l and s.known(b): return 1
        if '-' in l and all(s.known(x) for x in l.split('-') if x): return 1
        for a,z in (('s',''),('es',''),('ies','y'),('ed',''),('ed','e'),('d',''),('ing',''),('ing','e'),('ly',''),('er',''),('er','e'),('est',''),('est','e'),('eth',''),('eth','e'),('ieth','y'),('ied','y'),('ily','y'),('ness',''),('iness','y'),('less',''),('ment',''),('ful',''),('fully','ful')):
            if l.endswith(a) and len(l)-len(a)>2:
                x=l[:len(l)-len(a)]+z
                if x in s.dict or s.low.get(x): return 1
                if len(x)>3 and x[-1]==x[-2] and (x[:-1] in s.dict or s.low.get(x[:-1])): return 1
        for a in ('un','re','over','in','non','self','fore','out','mis'):
            if l.startswith(a) and len(l)-len(a)>3 and (l[len(a):] in s.dict or s.low.get(l[len(a):])): return 1
        return 0
    def twin(s,p,w,n,low=None,least=5,two=None):
        """a common word one letter away that would sit much better between the two neighbours than this rare one"""
        l=w.lower().replace('’',"'"); low=low or s.low
        if low.get(l,0)>2 or len(l)<2 or "'" in l or '-' in l: return None
        abc='abcdefghijklmnopqrstuvwxyz'; C={l[:i]+l[i+1:] for i in range(len(l))}|{l[:i]+c+l[i+1:] for i in range(len(l)) for c in abc}|{l[:i]+c+l[i:] for i in range(len(l)+1) for c in abc}
        keep=s.low,s.two
        if two is not None: s.low,s.two=low,two # as if the book itself had not been read: its own slip must not speak for itself
        def near(c): # letters that look alike when worn, or a first or last letter that did not print
            if len(c)!=len(l): return len(c)==len(l)+1 and len(l)>1 and (c[1:]==l or c[:-1]==l and c[-1] not in 'sdr')
            x=[a+b for a,b in zip(l,c) if a!=b]; return len(x)==1 and (x[0] in ALIKE or x[0][::-1] in ALIKE)
        me=s.score(p,l,n); C=[(s.score(p,c,n)-me,c) for c in C if c!=l and low.get(c,0)>=30 and near(c)]; s.low,s.two=keep; d,c=max(C,default=(0,'')); return c if d>least else None
    def p1(s,w):
        w=w.replace('’',"'"); c=s.low.get(w.lower(),0)
        if c: return (c+.5)/s.n
        return {0:1e-10,1:2e-7,2:1e-6}[s.known(w)]
    def score(s,prev,w,nxt):
        """log probability of w between two words (lower case, '.' = start or end of a phrase); words of a hyphenated or divided word count one after the other"""
        ws=words(w)
        if not ws: return math.log(1e-7)
        t=0; p=prev
        for x in ws+([nxt] if nxt else []):
            l=x.lower(); u=s.p1(x) if x!='.' else .1; c=s.low.get(p,0) if p!='.' else s.n/12
            b=(s.two.get((p,l),0))/c if c else 0; k=c/(c+8.) if c else 0
            t+=math.log(k*.75*b+(1-k*.75)*u) if x!='.' else 0; p=l
        return t
