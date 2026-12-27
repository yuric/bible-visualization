"""Word families of Ellen White's books, on top of the Bible's own index. Rules, file formats and worked examples: words/README.md.

  python3 words.py                      builds cache/words.json and cache/words_report.txt from cache/<ID>.json, words/*.json and books/*.json
  python3 words.py show DA [12 [3]]     chapter 12 (paragraph 3; without a chapter the whole book): every counted word with its family in [ ] where it is not obvious; [-] = looks like a word, not counted
  python3 words.py ask FORM [ID]        every place of a spelling with its family
  python3 words.py bible FORM           how the Bible's index treats a spelling: every family it has there, with a few verses each
  python3 words.py family HEAD          one family: spellings, uses in each book, links
  python3 words.py new ID               spellings of this book that nobody has confirmed yet, with the proposed family and one place each
  python3 words.py amb ID [FORM …]      spellings with more than one sense in this book: every place under its sense, the doubtful ones first
  python3 words.py ok ID [FORM …]       confirm: without FORM everything that `new ID` lists; with FORM these spellings, in `new` and in `amb`
  python3 words.py sample ID            for the final check: 400 lexical uses (-n), plus up to a quarter each for grammar and other tokens, each in its sentence; -s N another choice
  python3 words.py refs ID [chapter]    every Bible reference: the words before it, and the text of its verses
  python3 words.py few ID [10]          families that the Bible has at most 10 times: Bible places beside a place of this book (finds blade of a sword / blade of grass)
                                        with -n 5: up to five places of this book for each, taken at random, not only the first one
  python3 words.py sis ID [HEAD …]      places that stand in the plain family although it has sisters in brackets, for spellings that `amb` does not show; -n 5 at most five each
  python3 words.py snap FILE            keep the present family of every word in FILE, before rules are changed
  python3 words.py diff FILE [ID]       every place, in all books, that has another family now than in FILE: read them all before the work is handed over
  python3 words.py kin [6]              for the whole library: headwords that differ only by spelling, and new headwords with the same first 6 letters that no link joins
  python3 words.py -                    many commands on one build (4 seconds saved for each): one per line on standard input, "ask light SC -n 5"
Options: --with FILE   read one more rule file, a trial that is not in words/ yet      -n N   at most N places, taken at random but always the same      -s N   another random choice
         -f HEAD   only places counted in this family ("-" = not counted)                 -w N   words of context (default 9)
"""
import sys,json,gzip,collections,glob,os,re,random,math
from array import array
from functools import lru_cache
sys.dont_write_bytecode=True
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.normpath(HERE+'/../index')]
from common import WORD,DATA,CACHE,fingerprints,store
from guess import cands
import grammar
from components import attachments
_a,sys.argv=sys.argv,sys.argv[:1]; import english as E; sys.argv=_a      # the Bible's builder: its STOP list and its rules for related words
CONF=HERE+'/words/confirmed.json'
ORDER='PP PK DA AA GC SC ED MH COL MB EW GW LS CT TM FE CET CH CS MYP SG1 SG2 SG3 SG4 SP1 SP2 SP3 SP4 T1 T2 T3 T4 T5 T6 T7 T8 T9'.split()
strip=lambda w:w[:-2] if w[-2:] in('’s','’S') else w; title=lambda s:s[:1].upper()+s[1:].lower()
KEYS=dict(stop=list,add=dict,new=dict,names=list,p=dict,move=dict,split=list,related=list,unrelated=list,note=dict,token=list,about=str)

STOP=('A SINGLE PLACE','AN ENTRY OF A BOOK','UNKNOWN','MALFORMED','UNREADABLE')      # messages after which nothing is written: a decision would be lost
# ====================================================================== inputs
class Rules:
    """all decisions: shared files in name order, then the files of single books"""
    def __init__(S,bible,extra=()):
        S.log=collections.defaultdict(dict); S.form={}; S.new={}; S.p={}; S.rel={}; S.note={}; S.split=collections.defaultdict(list); S.rules=[]; S.book=collections.defaultdict(lambda:dict(form={},split=collections.defaultdict(list),token=[]))
        S.bible=bible
        for f in [f for f in sorted(glob.glob(HERE+'/words/*.json')) if f!=CONF]+list(extra): S.read(f,None)
        for f in sorted(glob.glob(HERE+'/books/*.json')): S.read(f,os.path.basename(f)[:-5])
        heads=set(bible)|set(S.new)
        for D,where in [(S.form,'')]+[(b['form'],id+' ') for id,b in S.book.items()]:
            for k,(h,f) in list(D.items()):
                if h and h not in heads: S.say('UNKNOWN HEADWORD, entry skipped',f'{f}: {where}{k} > {h}'); del D[k]
        for r in S.rules:
            if r['to'] and r['to'] not in heads: S.say('UNKNOWN HEADWORD, entry skipped',f"{r['file']}: split {' '.join(r['forms'])} > {r['to']}"); r['dead']=1
    def say(S,kind,text): S.log[kind][text]=1
    def put(S,D,k,h,f,what):
        if k in D and D[k][0]!=h: S.say('CONFLICT, later file wins' if D[k][1]!=f else 'CONFLICT inside one file, last entry wins',f'{what} {k}: {D[k][1]} says {D[k][0] or "not counted"!r}, {f} says {h or "not counted"!r}')
        D[k]=(h,f)
    def read(S,path,id):
        f=os.path.basename(path)
        try: d=json.load(open(path,encoding='utf8')); assert isinstance(d,dict)
        except Exception as e: S.say('UNREADABLE FILE, skipped',f'{f}: {e}'); return
        form=S.book[id]['form'] if id else S.form; q=lambda s:s.replace("'",'’').strip()
        for k,v in d.items():
            if k not in KEYS or not isinstance(v,KEYS[k]): S.say('UNKNOWN OR MALFORMED KEY, skipped',f'{f}: {k}'); continue
            if k=='stop':
                for x in v:
                    for w in q(x).split(): S.put(form,w,'',f,'form')
            elif k in('add','new'):
                for h,x in v.items():
                    if k=='new':
                        if h in S.bible: S.say('NEW FAMILY THAT THE BIBLE HAS, taken as "add"',f'{f}: {h}')
                        else: S.new.setdefault(h,f)
                    elif h not in S.bible: S.say('UNKNOWN HEADWORD, entry skipped',f'{f}: add {h}'); continue
                    for w in q(x).split(): S.put(form,w,h,f,'form')
            elif k=='move':
                for w,h in v.items(): S.put(form,q(w),h,f,'form')
            elif k=='names':
                for x in v: S.p[x]=1
            elif k=='p': S.p.update(v)
            elif k in('related','unrelated'):
                for g in v:
                    for i,a in enumerate(g):
                        for b in g[:i]: S.rel[frozenset((a,b))]=(k=='related',a==g[0] or b==g[0])
            elif k=='note': S.note.update(v)
            elif k=='split':
                for r in v:
                    try:
                        bad=set(r)-{'forms','to','re','raw','not','why'}; assert not bad,f'unknown {bad}'
                        o=dict(forms=q(r['forms']).split(),to=r['to'],re=re.compile(q(r['re'])) if r.get('re') else None,raw=re.compile(q(r['raw'])) if r.get('raw') else None,nt=re.compile(q(r['not'])) if r.get('not') else None,file=f,book=id,n=len(S.rules),hit=0)
                    except Exception as e: S.say('MALFORMED, skipped',f'{f}: split {json.dumps(r,ensure_ascii=False)} ({e})'); continue
                    S.rules.append(o)
                    for w in o['forms']: (S.book[id]['split'] if id else S.split)[w].append(o)
            elif k=='token':
                if not id: S.say('MALFORMED, skipped',f'{f}: token belongs in books/<ID>.json'); continue
                for t in v:
                    try:
                        c,p,w,n,h=t[:5]; x=q(t[5]) if len(t)>5 else ''
                        if x: assert re.search('<'+re.escape(q(w))+'(’[sS])?>',x),'the words around must hold the spelling in < >'; assert len(flat(re.sub('<.*?>',' ',x)))>2,'too few words around, give at least three'
                        S.book[id]['token'].append((str(c),int(p),q(w),int(n),h,x,f))
                    except Exception as e: S.say('MALFORMED, skipped',f'{f}: token {json.dumps(t,ensure_ascii=False)} ({e})')

def flat(x):
    """the bare words of a piece of text, hyphenated words in their parts"""
    return [p.lower() for w in WORD.findall(x) for p in w.split('-')]
def books():
    out={os.path.basename(f)[:-5]:f for f in glob.glob(CACHE+'/*.json')}; out.pop('words',None)
    return {k:json.load(open(out[k],encoding='utf8')) for k in sorted(out,key=lambda x:(ORDER.index(x) if x in ORDER else 99,x))}

BRIT=[(r'our(?=(s|ed|ing|able|ably|er|ers|less|ful|fully|ite|ites|hood|ly|y)?$)','or'),(r'is(?=(e|ed|es|ing|er|ers|ation|ations)$)','iz'),(r'll(?=(ed|ing|er|ers|ous)$)','l'),(r'tre(?=s?$)','ter'),(r'pp(?=(ed|ing|er|ers)$)','p'),(r'ence(?=s?$)','ense'),(r'^in(?=closed?|closing|trust)','en'),(r'(?<=[^l])l(?=ful|ment)','ll'),(r'dgement','dgment'),(r'ae','e')]
# endings that the Bible's builder does not pair by itself: indifference/indifferent, observance/observe, intercessor/intercession, revelator/revelation, spiritism/spiritist, obstinacy/obstinate
PAIRS=[x.split('>') for x in 'ence>ent ence>e ence> ency>ent ency>ence ance>ant ance>e ance> ancy>ant ancy>ance or>ion or>e or> ator>ation ator>ate er>ion ism>ist ism>ize ism> ist> ist>y ist>ize ity> ity>e osity>ous ability>able ibility>ible ality>al ivity>ive ize> ize>y ize>e ical>ic ical>y ic>y ic>e cy>t cy>te cy>tic ive>ion ive>e ory>ion ory>e ary> ety>ious ety>ous ure>e ure>ion acity>acious al> al>e tial>ce tial>t cial>ce ial>y ious>ion ious>y ous>e ous>y ous> ation>ate ation>e ation> ition>e ion>e ion> sion>d sion>de ment> ment>e ship> hood> ness> ful> less> ly> ly>e age> en> ish>'.split()]
PREFIX=set('co re non un anti ante pre arch counter sub semi super inter'.split())
def archaic(s):
    """loveth, lovest, lovedst, saidst, crieth, sittest"""
    out=[]
    for suf in('edst','eth','est','dst','st'):
        if s.endswith(suf) and len(s)>len(suf)+1:
            b=s[:-len(suf)]; out+=[b,b+'e']+([b[:-1]+'y'] if b.endswith('i') else [])+([b[:-1]] if len(b)>2 and b[-1]==b[-2] else [])
    return out

# ====================================================================== the build
class Index:
    def __init__(S,extra=()):
        W=json.loads(gzip.open(DATA+'/words.gz').read()); S.bfam=W['fam']; S.BH={f['h']:i for i,f in enumerate(S.bfam)}; assert len(S.BH)==len(S.bfam)
        S.bform={s:f['h'] for f in S.bfam if not f.get('grammar') for s in f['f']}; S.R=R=Rules(S.BH,extra); S.B=books(); S.log=R.log
        S.K={}; S.guessed={}; S.T={**S.bform,**{k:h for k,(h,_) in R.form.items()}}; S.plain=set(E.STOP)|{k for k,(h,_) in R.form.items() if not h}
        S.read(); S.unknown(); S.assign(); S.loosen(); S.connectors(); S.publish()
    def connectors(S):
        """Fill the grammatical senses after the book-specific lexical decisions."""
        forms = grammar.table(E.STOP)
        forms.update(grammar.LIBRARY)
        S.grammar = {f['h'] for f in S.bfam if f.get('grammar')}
        S.R.p['Te Deum'] = 1
        for id, paragraphs in S.tok.items():
            for i, tokens in enumerate(paragraphs):
                f, why, text = S.fam[id][i], S.why[id][i], S.para[id][i]
                for j,(raw,left,right,q) in enumerate(tokens):
                    if f[j] or why[j] == 'citation':
                        continue
                    key = grammar.stem(raw).lower()
                    if (key in grammar.ABBREVIATIONS and raw[:1].isupper()
                            and text.startswith('.', q+len(raw))):
                        f[j] = grammar.ABBREVIATIONS[key]
                        continue
                    h = 'ex (former)' if key == 'ex' and right else forms.get(key)
                    if not h or grammar.component(raw, key, text, q, left, right):
                        continue
                    f[j] = h
                    S.grammar.add(h)
        # Unrelated senses from a lexical rule must never be folded into a new family.
        overlap = S.grammar & (S.R.new.keys() | {f['h'] for f in S.bfam if not f.get('grammar')})
        if overlap:
            raise ValueError(f'Overlapping word families: {sorted(overlap)}')
    def sense(S, h):
        """The lexical review tracks non-lexical uses together across editions."""
        return '' if h in S.grammar else h
    def key(S,raw):
        """the entry of the table that this spelling meets"""
        if raw in S.K: return S.K[raw]
        s=strip(raw); S.K[raw]=k=next((x for x in (s,s.lower(),title(s)) if x in S.T),None); return k
    def put(S,k,h): S.T[k]=h; S.guessed[k]=h; S.K.clear()
    def read(S):
        """the words of every paragraph: S.tok[id] = [[(as printed, joined on the left, joined on the right, start), …], …]"""
        S.para={}; S.tok={}; S.where={}; S.apart=set()
        for id,b in S.B.items():
            S.para[id]=[p['t'] for ch in b['chapters'] for p in ch['paras']]; S.where[id]=[(ch['no'] or '0',j+1) for ch in b['chapters'] for j,_ in enumerate(ch['paras'])]; S.tok[id]=out=[]
            for t in S.para[id]:
                L=[]
                for m in WORD.finditer(t):
                    w=m.group()
                    if '-' in w and S.key(w) is None: S.hyphen(w)
                    if '-' in w and S.key(w) is None:
                        q=m.start(); parts=w.split('-')
                        for j,x in enumerate(parts): L.append((x,j>0,j<len(parts)-1,q)); q+=len(x)+1
                    else: L.append((sys.intern(w),False,False,m.start()))
                out.append(L)
    def hyphen(S,w):
        """a hyphenated word that is in no table: corner-stone is cornerstone; co-operate and self-pity are one word too; all others fall apart into their parts"""
        l=strip(w).lower(); solid=l.replace('-',''); k=S.key(solid)
        if l in S.apart: return
        if k is not None and S.T[k]: S.put(l,S.T[k])
        elif l.split('-')[0]=='self' or l.split('-')[0] in PREFIX and l.count('-')==1:
            c=next((S.T[c] for c in cands(l)+cands(solid) if S.T.get(c)),None); h=c or (l if l[:5]=='self-' else solid)
            if h not in S.BH and h not in S.R.new: S.R.new[h]='rule'
            S.put(l,h)
        else: S.apart.add(l)
    def unknown(S):
        """a family for every spelling that is in no table: a rule finds it a home, or it opens a family of its own. It stays a proposal until someone confirms it."""
        st=collections.defaultdict(lambda:[0,0]) # lower case, capital
        for id,P in S.tok.items():
            for L in P:
                for w,_,_,_ in L:
                    if S.key(w) is None:
                        s=strip(w); l=s.lower()
                        if len(s)<2 or re.fullmatch(r'[IVXLC]+|[ivxlc]+',s) or l in S.plain: S.T.setdefault(l,'')
                        else: st[l][s[0].isupper()]+=1
        S.K.clear(); name=lambda s:s if st[s][0] else title(s)
        def home(s,depth=0):
            if depth and S.key(s) is not None: return S.T[S.key(s)]
            for c in cands(s)+[re.sub(a,b,s) for a,b in BRIT]+archaic(s):
                if c!=s and len(c)>2 and depth<3 and (S.key(c) is not None and S.T[S.key(c)] or c in st): return home(c,depth+1)
            return name(s)
        for s,h in {s:home(s) for s in sorted(st)}.items():
            if h not in S.BH and h not in S.R.new: S.R.new[h]='rule'; S.R.p.setdefault(h,int(h[:1].isupper()))
            S.put(name(s),h)
    # ---- context of one word, for the rules
    def ctx(S,L,j,n=4):
        def show(k): w,a,b,_=L[k]; return ('-' if a else '')+w+('-' if b else '')
        return ' '.join(show(k) for k in range(max(0,j-n),j))+' <'+L[j][0]+'> '+' '.join(show(k) for k in range(j+1,min(len(L),j+n+1)))
    def raw(S,t,L,j,n=60): w,_,_,q=L[j]; return t[max(0,q-n):q]+'<'+w+'>'+t[q+len(w):q+len(w)+n]
    def pick(S,rs,raw,t,L,j):
        """the split rule that decides this word, or None: the later file before the earlier one, inside a file the first rule that fits"""
        c=S.ctx(L,j); x=None; ok=[]
        for r in rs:
            if r['re'] is not None and not r['re'].search(c): continue
            if r['raw'] is not None or r['nt'] is not None: x=x or S.raw(t,L,j)
            if r['raw'] is not None and not r['raw'].search(x): continue
            if r['nt'] is not None and (r['nt'].search(c) or r['nt'].search(x)): continue
            ok.append(r)
        if not ok: return None
        last=max(r['file'] for r in ok); w=min((r for r in ok if r['file']==last),key=lambda r:r['n'])
        for r in ok:
            if r['file']!=last and r['to']!=w['to']: S.R.say('CONFLICT, later file wins',f"split {strip(raw).lower()}: {r['file']} says {r['to']!r}, {last} says {w['to']!r}")
        w['hit']+=1; return w
    def assign(S):
        R=S.R; S.fam={}; S.why={}; S.used=collections.Counter()
        for id,P in S.tok.items():
            t=S.para[id]; b=R.book.get(id) or dict(form={},split={},token=[]); F=S.fam[id]=[]; Y=S.why[id]=[]
            # Most occurrences of a spelling follow one table entry. Resolve the
            # applicable rules once per spelling, still running each matching
            # rule at every occurrence so conflicts and hit counts are retained.
            def rules(table, exact, lower):
                entries = (table.get(exact, []) if exact != lower else []) + table.get(lower, [])
                return [rule for rule in entries if 'dead' not in rule]

            entries = {}
            for i,L in enumerate(P):
                f=[]; y=[]
                for j,(w,_,_,q) in enumerate(L):
                    if w not in entries:
                        exact = strip(w)
                        lower = exact.lower()
                        k = S.key(w)
                        local = exact if exact in b['form'] else lower
                        entries[w] = (k, S.T.get(k) or '', rules(R.split, exact, lower),
                                      local if local in b['form'] else None,
                                      rules(b['split'], exact, lower))
                    k, h, shared_rules, local, book_rules = entries[w]
                    S.used[k] += 1
                    why = 'table'
                    if shared_rules:
                        r = S.pick(shared_rules,w,t[i],L,j)
                        if r: h=r['to']; why='rule'
                    if local is not None:
                        h=b['form'][local][0]; why='book'; S.used[id,local]+=1
                    if book_rules:
                        r = S.pick(book_rules,w,t[i],L,j)
                        if r: h=r['to']; why='book rule'
                    f.append(h); y.append(why)
                F.append(f); Y.append(y)
            # Inline verse numbers still appear on the page. The book title in
            # “John 3:16” is not another mention of John by the author.
            for i,p in enumerate(p for ch in S.B[id]['chapters'] for p in ch['paras']):
                for at,n,label,_ in p['c']:
                    if not n or not re.search(r'\d+:\d+',label): continue
                    for j,(raw,_,_,q) in enumerate(P[i]):
                        if at<=q<at+n and raw.lower() not in ('see', 'read', 'and'):
                            F[i][j]=''; Y[i][j]='citation'
            seen={}
            for c,p,w,n,h,x,f in b['token']:
                d=f'{id} {c}.{p} {w} > {h or "not counted"} ({f})'
                if h and h not in S.BH and h not in R.new: R.say('UNKNOWN HEADWORD, entry skipped',d); continue
                hit=S.find(id,c,p,w,n,x)
                if isinstance(hit,str): R.say('A SINGLE PLACE IS NOT FOUND ANY MORE',f'{d}: {hit}'); continue
                i,j=hit; R.put(seen,(i,j),h,f,f'{id} {c}.{p} {w}')
                if F[i][j]==h: R.say('note: changes nothing, already so',d)
                F[i][j]=h; Y[i][j]='token'
        for k,(h,f) in R.form.items():
            if not S.used[k] and k not in S.plain: R.say('note: spelling in none of these books',f'{f}: {k} > {h}')
        for r in R.rules:
            if not r['hit'] and 'dead' not in r: R.say('AN ENTRY OF A BOOK FINDS NO PLACE ANY MORE' if r['book'] in S.B else 'RULE THAT DECIDES NOTHING, the text has changed or other rules cover it',f"{r['file']}: split {' '.join(r['forms'])} > {r['to'] or 'not counted'}"+(f" re={r['re'].pattern}" if r['re'] else '')+(f" raw={r['raw'].pattern}" if r['raw'] else ''))
        for id,b in R.book.items():
            for k,(h,f) in b['form'].items():
                if id in S.B and not S.used[id,k]: R.say('AN ENTRY OF A BOOK FINDS NO PLACE ANY MORE',f'{f}: {k} > {h or "not counted"}')
    def find(S,id,c,p,w,n,x):
        """the place a hand decision means: found by the words around it, wherever they stand in the book now. Chapter, paragraph and count only choose between equal places. Returns (paragraph, word) or what is wrong."""
        T=S.tok[id]; at=next((i for i,y in enumerate(S.where[id]) if y==(c,p)),None); J=[j for j,y in enumerate(T[at]) if strip(y[0]).lower()==w.lower()] if at is not None else []
        def around(i,j,k=4): L=T[i]; a=max(0,j-k); b=min(len(L)-1,j+k); t=S.para[id][i]; return t[L[a][3]:L[j][3]]+'<'+L[j][0]+'>'+t[L[j][3]+len(L[j][0]):L[b][3]+len(L[b][0])]
        if not x: return 'it needs the words around it as sixth entry'+(', for this place: '+json.dumps(around(at,J[n-1]),ensure_ascii=False) if 0<n<=len(J) else '')
        a,b=x.split('<',1); m,b=b.split('>',1); a,m,b=flat(a),flat(m),flat(b); need=a+m+b; hit=[]
        # Every matching paragraph contains its longest required word, even
        # when a hyphenated spelling is tokenized into several parts.
        anchor = max(need, key=len)
        for i,L in enumerate(T):
            if anchor not in S.para[id][i].lower(): continue
            W_=[]; J_=[]
            for j,y in enumerate(L):
                for z in y[0].lower().split('-'): W_.append(z); J_.append(j)
            hit+=[(i,J_[k+len(a)]) for k in range(len(W_)-len(need)+1) if W_[k]==need[0] and W_[k:k+len(need)]==need]
        if len(hit)==1: return hit[0]
        if not hit: return f'the book no longer has the words {json.dumps(x,ensure_ascii=False)}'+(f'; {c}.{p} now has '+' / '.join(around(at,j) for j in J[:4]) if J else '')
        same=[y for y in hit if y[0]==at]
        if 0<n<=len(J) and (at,J[n-1]) in same: return at,J[n-1]
        return same[0] if len(same)==1 else f'{len(hit)} places have the words {json.dumps(x,ensure_ascii=False)}, give more of them'
    def loosen(S):
        """a hyphenated spelling that is counted nowhere (us-ward) cannot stand in the published table, so the page takes it apart: the same is done here, and its parts are not counted"""
        some=set(); none=set()
        for id,F in S.fam.items():
            for f,L in zip(F,S.tok[id]):
                for h,x in zip(f,L):
                    if '-' in x[0]: (some if h else none).add(S.key(x[0]))
        none-=some
        if not none: return
        for id,P in S.tok.items():
            for i,L in enumerate(P):
                if not any('-' in x[0] and S.key(x[0]) in none for x in L): continue
                T=[]; f=[]; y=[]
                for (w,a,b,q),h,z in zip(L,S.fam[id][i],S.why[id][i]):
                    parts=w.split('-') if '-' in w and S.key(w) in none else [w]
                    for j,x in enumerate(parts):
                        if S.key(x) is None: S.T[strip(x).lower()]=''; S.K.clear()
                        T.append((x,a or j>0,b or j<len(parts)-1,q)); f.append(h); y.append(z); q+=len(x)+1
                P[i]=T; S.fam[id][i]=f; S.why[id][i]=y
    # ---- the published form: a spelling table with the fewest exceptions, and the exceptions
    def publish(S):
        n=collections.Counter(); use=collections.defaultdict(collections.Counter); S.by={}
        S.family_forms=collections.defaultdict(collections.Counter)
        for id,F in S.fam.items():
            c=S.by[id]=collections.Counter()
            for f,L in zip(F,S.tok[id]):
                for h,x in zip(f,L):
                    spelling = grammar.stem(x[0])
                    use[spelling.lower() if spelling != strip(x[0]) else S.key(x[0])][h]+=1
                    if h:
                        c[h]+=1
                        S.family_forms[h][spelling.lower()]+=1
            n.update(c)
        S.total=n; new=sorted((h for h in n if h not in S.BH),key=lambda h:(-n[h],h)); S.num={**S.BH,**{h:len(S.BH)+i for i,h in enumerate(new)}}; S.newh=new
        defaults={s:f['h'] for f in S.bfam for s in f['f']}
        pub=dict(defaults); stop=[]; add=collections.defaultdict(list); ff=collections.defaultdict(list)
        for k in sorted(use):
            c=use[k]; h=max(sorted(c),key=lambda x:(c[x],x==S.T.get(k)))
            if not h and '-' in k: h=max((x for x in sorted(c) if x),key=c.get,default='') # a hyphenated spelling must stay in the table, or the page would take it apart
            if pub.get(k,'')==h: continue
            if k in defaults: stop.append(k); del pub[k]
            if h: pub[k]=h; (add if h in S.BH else ff)[h].append(k)
        for w in S.plain:
            if w in S.bform and w not in use: stop.append(w); pub.pop(w,None)
        memo={}
        def look(raw):
            if raw in memo: return memo[raw]
            s=grammar.stem(raw); memo[raw]=h=next((pub[x] for x in (s,s.lower(),title(s)) if x in pub),''); return h
        over={}
        for id,F in S.fam.items():
            o=over[id]=[]
            for i,f in enumerate(F):
                k=0
                for m in WORD.finditer(S.para[id][i]):          # counted as the page counts: a hyphenated word that is no spelling falls apart
                    w=m.group()
                    for x in ([w] if '-' not in w or look(w) else w.split('-')):
                        assert k<len(f),(id,i,w)
                        if look(x)!=f[k]: o+=[i,k,S.num[f[k]] if f[k] else -1]
                        k+=1
                assert k==len(f),('the page would count the words of this paragraph differently',id,i,k,len(f))
        rel=S.rel=S.related(); num=S.num; fam=[]; met=collections.defaultdict(set)
        for k,c in use.items():
            for h in c: met[h].add(k)
        for h in new:
            o=dict(h=h,f=sorted(ff[h],key=lambda k:(-use[k][h],k)),p=int(S.R.p.get(h,0)))
            if h in S.grammar: o['grammar']=True
            if rel.get(h): o['r']=[num[x] for x in rel[h]]
            if h in S.R.note: o['note']=S.R.note[h]
            if met[h]-set(o['f']): o['fo']=sorted(met[h]-set(o['f']))
            fam.append(o)
        S.use=use; S.out=dict(fam=fam,add={str(num[h]):sorted(v,key=lambda k:(-use[k][h],k)) for h,v in sorted(add.items(),key=lambda x:num[x[0]])},stop=sorted(stop),
                   rel={str(num[h]):[num[x] for x in rel[h]] for h in sorted(rel,key=num.get) if h in S.BH},over=over)
        # A name can have several clickable parts but contributes only once.
        S.out['parts'] = {
            id: {i: links for i, heads in enumerate(F)
                 if (links := attachments(S.tok[id][i], heads, S.para[id][i]))}
            for id, F in S.fam.items()
        }
    def related(S):
        """links of new families: made from the spelling as the Bible's builder makes them, and by hand. A Bible family lists only what is new for it."""
        heads=set(S.num)-S.grammar; no={frozenset(x) for x in E.NOT_RELATED}; hand={}
        for q,(on,near) in S.R.rel.items():
            for h in q-heads:
                if h not in S.R.new: S.R.say('UNKNOWN HEADWORD, entry skipped','link '+' / '.join(sorted(q))+f' ({h})')
            if on and q<=heads and len(q)==2: hand[q]=3.5 if near else 2.5
            elif not on: no.add(q)
        adj=collections.defaultdict(dict); ordn={h for h in heads if h[0].islower() and '(' not in h and '-' not in h}; isnew=set(S.newh)
        def link(a,b,w):
            if a!=b and a in heads and b in heads and frozenset((a,b)) not in no and (a in isnew or b in isnew or frozenset((a,b)) in hand): adj[a][b]=max(adj[a].get(b,0),w); adj[b][a]=max(adj[b].get(a,0),w)
        for h in sorted(ordn):
            for suf,reps in E.SUF:
                if not h.endswith(suf): continue
                s=h[:-len(suf)]
                if len(s)<3 and suf in('ion','ation','ition','al','ive','ant','ent'): continue
                for r in reps:
                    c=(s[:-1] if len(s)>2 and s[-1]==s[-2] else '') if r=='=' else (s[:-1]+'y' if s.endswith('i') else '') if r=='y>i' else s+r
                    if suf=='ly' and r=='le' and s[-1:] not in tuple('bpt'): continue
                    if c in ordn and (len(c)>=4 or c in E.SHORT_OK) and not (suf=='y' and r=='e' and len(c)<5): link(h,c,2)
            for a,b in PAIRS:
                if h.endswith(a) and len(h)-len(a)>=4 and h[:-len(a)]+b in ordn: link(h,h[:-len(a)]+b,2)
            for pre in E.PRE:
                c=h[len(pre):]
                if h.startswith(pre) and len(c)>=4 and c in ordn: link(h,c,1)
        for h in heads:
            if h.startswith('self-') and h[5:] in ordn: link(h,h[5:],2)
        for q,w in hand.items(): link(*sorted(q),w)
        out={}
        for h in adj:
            d=dict(adj[h])
            for a,w in adj[h].items():
                if w==2:
                    for b,w2 in adj[a].items():
                        if b!=h and b not in d and w2==2 and frozenset((h,b)) not in no: d[b]=.5
            old={S.bfam[i]['h'] for i in S.bfam[S.BH[h]].get('r',[])} if h in S.BH else set()
            L=sorted((x for x in d if x not in old),key=lambda x:(-d[x],-S.total[x],x))[:8]
            if L: out[h]=L
        return out
    def report(S):
        L=['WORDS OF THE LIBRARY',''.join(f'{x:>12}' for x in('book','words','counted','not counted','exceptions'))]; tot=collections.Counter()
        for id,F in S.fam.items():
            a=sum(map(len,F)); c=sum(S.by[id].values()); o=len(S.out['over'][id])//3; tot.update(a=a,c=c,o=o); L.append(f'{id:>12}{a:>12,}{c:>12,}{a-c:>12,}{o:>12,}')
        L.append(f"{'all':>12}{tot['a']:>12,}{tot['c']:>12,}{tot['a']-tot['c']:>12,}{tot['o']:>12,}")
        bf=sum(1 for h in S.total if h in S.BH); L+=['',f"families met: {len(S.total):,} ({bf:,} of the Bible's {len(S.BH):,}, {len(S.newh):,} new, {sum(o['p'] for o in S.out['fam']):,} of them names)",f"spellings added to Bible families: {sum(map(len,S.out['add'].values())):,} in {len(S.out['add']):,}; Bible spellings given up: {len(S.out['stop'])}"]
        nd={k:h for k,h in S.guessed.items() if S.used[k]}; L.append(f"spellings in no table, given a family by rule (see `new ID`): {len(nd):,}")
        for kind,x in sorted(S.log.items(),key=lambda x:(x[0].startswith('note'),x[0])): L+=['',f'== {kind}: {len(x)}']+['   '+y for y in x]
        L+=['','== never decided, family by rule: '+str(len(nd))]+['   '+', '.join(f'{k} > {h}' if k!=h else k for k,h in sorted(nd.items(),key=lambda x:x[0].lower()))]
        return '\n'.join(L)+'\n'

# ====================================================================== reading tools
@lru_cache(maxsize=65536)
def fold(w):
    return strip(w).lower()

def obvious(w,h):
    s=strip(w).lower(); b=h.lower(); return b==s or b in cands(s)
def place(X,id,i): c,p=X.where[id][i]; return f'{id} {c}.{p}'
def line(X,id,i,j,n=9):
    t=X.para[id][i]; L=X.tok[id][i]; a=L[max(0,j-n)][3]; k=min(len(L)-1,j+n); q=L[j][3]; w=L[j][0]; return f'{t[a:q]}<{w}>{t[q+len(w):L[k][3]+len(L[k][0])]}'
def places(X,forms,ids):
    # amb, ask and ok look up one spelling at a time. Build its book index
    # once instead of rereading millions of tokens for each ambiguity.
    F={f.lower() for f in forms}
    if not hasattr(X,'positions'): X.positions={}
    for id in ids:
        if len(F)==1:
            if id not in X.positions:
                P=X.positions[id]=collections.defaultdict(lambda: array('I'))
                for i,L in enumerate(X.tok[id]):
                    for j,x in enumerate(L):
                        slots=P[fold(x[0])]
                        slots.append(i)
                        slots.append(j)
            slots=iter(X.positions[id].get(next(iter(F)),()))
            for i,j in zip(slots,slots): yield id,i,j
        else:
            for i,L in enumerate(X.tok[id]):
                for j,x in enumerate(L):
                    if strip(x[0]).lower() in F: yield id,i,j
def spread(L,n,seed): return [L[k] for k in sorted(random.Random(seed).sample(range(len(L)),n))] if n and len(L)>n else L
def senses(X):
    """spellings (lower case) that can mean more than one family: {form: {headwords, '' = not counted}}"""
    out=collections.defaultdict(set)
    for f in X.bfam:
        if f.get('grammar'): continue
        for s in f['f']+f.get('fo',[]): out[s.lower()].add(f['h'])
    for s in list(out):
        if len(out[s])<2: del out[s]
    for D in [X.R.split]+[b['split'] for b in X.R.book.values()]:
        for s,rs in D.items(): l=s.lower(); out[l]|={r['to'] for r in rs}|{X.T.get(X.key(l)) or ''}
    for k,h in X.T.items():
        l=k.lower()
        if k!=l and l in X.T and X.T[l]!=h: out[l]|={h,X.T[l]}
    return {s:v for s,v in out.items() if len(v)>1}
def doubt(X,form,book=None):
    """for each place of a spelling: how well its neighbours fit the chosen sense (low = look here). Learned from the chosen senses themselves; each place is judged by all the others."""
    feat={}; cnt=collections.defaultdict(collections.Counter); tot=collections.Counter()
    for id,i,j in places(X,[form],X.tok):
        L=X.tok[id][i]; f={(d,L[j+d][0].lower()) for d in(-2,-1,1,2) if 0<=j+d<len(L)}|{('n',L[k][0].lower()) for k in range(max(0,j-5),min(len(L),j+6)) if k!=j and L[k][0].lower() not in E.STOP}
        if book is None or id==book: feat[id,i,j]=f
        h=X.fam[id][i][j]; tot[h]+=1
        for x in f: cnt[h][x]+=1
    out={}; nplaces=sum(tot.values())
    for p,f in feat.items():
        h=X.fam[p[0]][p[1]][p[2]]; sc={}
        for s in tot: own=s==h; N=tot[s]-own; sc[s]=math.log(max(N,.3)/nplaces)+math.fsum(math.log((cnt[s][x]-own+.2)/(N+1)) for x in f)
        out[p]=sc[h]-max([v for s,v in sc.items() if s!=h] or [sc[h]-99])
    return out
def bible(form,n=3,seed=7):
    """the Bible's own places of a spelling: {headword or '-': [(verse, text with the word marked), …]}"""
    fam,look,ov,verses=bible_text(); out=collections.defaultdict(list)
    for v,t in enumerate(verses):
        if form.lower() not in t.lower(): continue
        k=0
        for m in re.finditer(r'[A-Za-z]+(?:[’\-][A-Za-z]+)*',t):
            w=m.group(); q=m.start()
            for x in ([w] if '-' not in w or look(w)>=0 else w.split('-')):
                if strip(x).lower()==form.lower(): f=ov.get((v,k),look(x)); out[fam[f]['h'] if f>=0 else '-'].append((ref(v),t[max(0,q-60):q]+'<'+x+'>'+t[q+len(x):q+len(x)+50]))
                q+=len(x)+1; k+=1
    return out
def ref(v):
    global REF
    if not REF: REF=[f"{b['s']} {c+1}:{x+1}" for b in json.load(open(DATA+'/data.json'))['books'] for c,k in enumerate(b['c']) for x in range(k)]
    return REF[v]
REF=[]
def conf(): return json.load(open(CONF,encoding='utf8')) if os.path.exists(CONF) else dict(forms={},amb={})
def newlist(X,id):
    C=conf()['forms']; c=collections.Counter(); first={}
    for i,L in enumerate(X.tok[id]):
        for j,x in enumerate(L):
            k=X.key(x[0])
            if X.T[k]==X.bform.get(k,'') and (k in X.bform or k.lower() in E.STOP or len(k)<2): continue
            c[k]+=1; first.setdefault(k,(i,j))
    return {k:(n,first[k]) for k,n in c.items() if C.get(k)!=X.T[k]}
def moved(X):
    """confirmed spellings with several senses whose counts are no longer what they were: the text or a rule has changed, look again"""
    for id,A in conf()['amb'].items():
        c=collections.defaultdict(collections.Counter)
        for L,F in zip(X.tok.get(id,[]),X.fam.get(id,[])):
            for x,h in zip(L,F): c[strip(x[0]).lower()][X.sense(h) or '-']+=1
        for k,was in A.items():
            now=' '.join(f'{h}:{n}' for h,n in sorted(c[k].items()))
            if id in X.B and now!=was: X.R.say('CONFIRMED BEFORE, now with other counts: look with `amb ID FORM`, then `ok ID FORM`',f'{id} {k}: was {was}, is {now or "gone"}')
def signature(X,id,form): return ' '.join(f'{h or "-"}:{n}' for h,n in sorted(collections.Counter(X.sense(X.fam[i][a][b]) for i,a,b in places(X,[form],[id])).items()))

ONE={}
@lru_cache(maxsize=1)
def bible_text():
    """The Bible spelling table and verse text are shared by a batch of reviews."""
    W=json.loads(gzip.open(DATA+'/words.gz').read())
    table={s:i for i,f in enumerate(W['fam']) for s in f['f']}
    o=W['over']
    overrides={(o[i],o[i+1]):o[i+2] for i in range(0,len(o),3)}
    @lru_cache(maxsize=65536)
    def look(raw):
        w=strip(raw)
        return next((table[x] for x in (w,w.lower(),title(w)) if x in table),-1)
    verses=gzip.open(DATA+'/text.gz').read().decode('utf8').split('\n')
    return W['fam'],look,overrides,verses

@lru_cache(maxsize=1)
def bible_examples():
    """Count every occurrence but keep only the two examples printed by few."""
    fam,look,ov,verses=bible_text()
    counts=collections.Counter(); examples=collections.defaultdict(list)
    for v,t in enumerate(verses):
        k=0
        for m in re.finditer(r'[A-Za-z]+(?:[’\-][A-Za-z]+)*',t):
            w=m.group(); q=m.start()
            for x in ([w] if '-' not in w or look(w)>=0 else w.split('-')):
                f=ov.get((v,k),look(x))
                if f>=0:
                    h=fam[f]['h']
                    if counts[h]<2: examples[h].append(t[max(0,q-28):q]+'<'+x+'>'+t[q+len(x):q+len(x)+22])
                    counts[h]+=1
                q+=len(x)+1; k+=1
    return counts,examples

def few(X,id,most,n=0):
    """the Bible's places of its rare families beside this book's, to see whether both mean the same"""
    counts,examples=bible_examples()
    rare={h for h in X.by[id] if h in X.BH and 0<counts[h]<=most and not X.bfam[X.BH[h]]['p']}
    here={}
    for i,F in enumerate(X.fam[id]):
        for j,h in enumerate(F):
            if h in rare and (n or h not in here): here.setdefault(h,[]).append((i,j))
    for h in sorted(here,key=str.lower):
        yield f'{h} {counts[h]}/{X.by[id][h]} | '+' | '.join(examples[h])+' || '+' | '.join(f'{place(X,id,i)} {line(X,id,i,j,4)}' for i,j in spread(here[h],n,7))
def sis(X,id,heads,n,s):
    """places in the plain family of a headword that has sisters "(…)", where the spelling has one sense only and so is not in `amb`"""
    A=senses(X); S=collections.defaultdict(set); G=collections.defaultdict(list)
    for h in X.num:
        if h.endswith(')') and ' (' in h: S[h.split(' (')[0]].add(h)
    for i,(L,F) in enumerate(zip(X.tok[id],X.fam[id])):
        for j,h in enumerate(F):
            if h in S and strip(L[j][0]).lower() not in A and (not heads or h in heads): G[h].append((i,j))
    for h,P in sorted(G.items(),key=lambda x:x[0].lower()):
        yield f'## {h} ({len(P)}); sisters: {", ".join(sorted(S[h]))}'
        for i,j in spread(P,n,s): yield f'  {place(X,id,i)} {line(X,id,i,j,5)}'
def refs(id,ch=None):
    B=json.load(open(f'{CACHE}/{id}.json',encoding='utf8')); V=gzip.open(DATA+'/text.gz').read().decode('utf8').split('\n'); n=0
    R=[f"{b['s']} {c+1}:{x+1}" for b in json.load(open(DATA+'/data.json',encoding='utf8'))['books'] for c,k in enumerate(b['c']) for x in range(k)]
    for C in B['chapters']:
        for j,p in enumerate(C['paras']):
            prev=0
            for c in p.get('c',[]):
                n+=1; pos,ln,lab,rs=c[:4]
                if not ch or str(C['no'] or 0)==ch:
                    yield f"{n}. {id} {C['no']}.{j+1} [{lab}]{' in the text' if ln else ''} "+('…'+p['t'][max(prev,pos-230):pos] if pos>=0 else '(whole paragraph or chapter)')
                    for x,y in rs: yield f"    = {R[x]}{'' if x==y else ' - '+R[y]}: "+(lambda t: t if len(t)<=460 else t[:250]+' [...] '+t[-200:])(' / '.join(V[x:y+1]))
                prev=pos+ln if pos>=0 else prev
def main(a):
    if a and a[0]=='-':
        for l in sys.stdin:
            if l.split(): print('>>>',l.strip()); main(l.split()+a[1:]); print()
        return
    opt=dict(n=0,w=9,s=7,f=None); extra=[]
    while True:
        k=next((i for i,x in enumerate(a) if x in('--with','-n','-w','-s','-f')),None)
        if k is None: break
        if a[k]=='--with': extra.append(a[k+1])
        else: opt[a[k][1]]=a[k+1] if a[k]=='-f' else int(a[k+1])
        del a[k:k+2]
    cmd=a[0] if a else 'build'
    if cmd=='bible':
        B=bible(a[1]); print(f'{a[1]} in the Bible: '+', '.join(f'{h} {len(v)}' for h,v in sorted(B.items(),key=lambda x:-len(x[1]))) if B else f'{a[1]}: not in the Bible translation')
        for h,v in B.items(): print(f'# {h}'); [print('  ',r,x) for r,x in spread(v,opt['n'] or 6,opt['s'])]
        return
    k=tuple(extra); X=ONE[k]=ONE.get(k) or Index(extra); id=next((x for x in a[1:] if x in X.B),None); out=[]
    if cmd=='build': moved(X)
    bad=sum(len(v) for k,v in X.log.items() if k.startswith(STOP))
    if bad and cmd!='build': print(f'attention: {bad} decisions made by hand do not hold for the present texts, run words.py to see them',file=sys.stderr)
    if cmd=='build':
        if bad: pass
        elif extra: print('trial: cache/words.json is left as it is')
        else:
            store(CACHE+'/words.json',json.dumps(dict(X.out,inputs=fingerprints(X.B)),ensure_ascii=False,separators=(',',':')))
            store(CACHE+'/words_report.txt',X.report())
        out=X.report().split('\n== never decided')[0].split('\n'); out=out[:next((i for i,x in enumerate(out) if x.startswith('== note')),len(out))]
        if bad: print('\n'.join(out)+f'\nSTOPPED: {bad} decisions made by hand do not hold for the present texts (see above). Nothing was written, cache/words.json is the old one.'); sys.exit(1)
    elif cmd=='show':
        F,T=X.fam[id],X.tok[id]; am=senses(X)
        for i,(c,p) in enumerate(X.where[id]):
            if len(a)>2 and c!=a[2] or len(a)>3 and str(p)!=a[3]: continue
            t=X.para[id][i]; o=''; at=0
            for j,(w,_,_,q) in enumerate(T[i]):
                h=F[i][j]; e=q+len(w); s=strip(w).lower(); tag=''
                if h: tag=f'[{h}]' if not obvious(w,h) else '[=]' if s in am and h not in(s,strip(w)) else ''; tag+='[new]' if X.key(w) in X.guessed else ''
                elif s in am or s not in X.plain and len(s)>1: tag='[-]'
                o+=t[at:e]+tag; at=e
            out.append(f'{c}.{p} {o}{t[at:]}')
    elif cmd=='ask':
        P=list(places(X,[a[1]],[id] if id else X.tok)); c=collections.Counter(X.fam[b][i][j] or '-' for b,i,j in P); out.append(f'{a[1]}: {len(P)} places: '+', '.join(f'{h} {n}' for h,n in c.most_common())+'   (* = decided by a rule, not by the table)')
        for b,i,j in spread([p for p in P if opt['f'] is None or (X.fam[p[0]][p[1]][p[2]] or '-')==opt['f']],opt['n'],opt['s']): out.append(f'{place(X,b,i)} [{X.fam[b][i][j] or "-"}{"" if X.why[b][i][j]=="table" else "*"}] {line(X,b,i,j,opt["w"])}')
    elif cmd=='family':
        w=' '.join(a[1:])
        for h in [x for x in X.num if x==w] or [x for x in X.num if x.split(' (')[0].lower()==w.lower()]:
            c=X.family_forms.get(h,collections.Counter())
            out+=[f'{h}  ({"the Bible" if h in X.BH else "new, "+X.R.new.get(h,"grammar")}{", name" if (X.bfam[X.BH[h]]["p"] if h in X.BH else X.R.p.get(h)) else ""})  number {X.num[h]}',f'  in the books {X.total[h]}: '+' '.join(f'{b} {X.by[b][h]}' for b in X.by if X.by[b][h]),'  spellings: '+', '.join(f'{k} {n}' for k,n in c.most_common())]
            if h in X.BH: f=X.bfam[X.BH[h]]; out.append('  in the Bible: '+', '.join(f['f']+['('+x+')' for x in f.get('fo',[])])+'; linked: '+', '.join(X.bfam[i]['h'] for i in f.get('r',[])))
            out.append('  linked here: '+', '.join(X.rel.get(h,[])))
            o=[x for x in X.num if x!=h and x.split(' (')[0].lower()==h.split(' (')[0].lower()]
            if o: out.append('  other senses: '+', '.join(o))
        out=out or ['no such family']
    elif cmd=='kin':
        n=int(a[1]) if len(a)>1 else 6; al=lambda h: re.sub('[^a-z]','',h.lower()); isnew=set(X.newh); near=collections.defaultdict(set); G=collections.defaultdict(list); K=collections.defaultdict(set)
        for h,L in X.rel.items():
            for x in L: near[h].add(x); near[x].add(h)
        for f in X.bfam:
            for x in f.get('r',[]): near[f['h']].add(X.bfam[x]['h']); near[X.bfam[x]['h']].add(f['h'])
        for h in X.num:
            if '(' in h or not X.total[h] and h not in X.BH: continue
            k=al(h)
            for p,q in(('our','or'),('re$','er'),('ise$','ize'),('ence$','ance'),('e$',''),(r'(.)\1',r'\1')): k=re.sub(p,q,k)
            K[k].add(h)
            if X.total[h] and h[0].islower(): G[al(h)[:n]].append(h)
        out.append('## headwords that differ only by a hyphen, a capital or a British spelling: one family?')
        out+=['  '+' | '.join(f'{h}{" (new)" if h in isnew else ""} {X.total[h]}' for h in sorted(v)) for k,v in sorted(K.items()) if len(v)>1 and v&isnew]
        out.append(f'## new headwords with the same first {n} letters as another family, without a link, direct or by a third family: sisters?')
        for h in sorted(isnew):
            o=[x for x in G.get(al(h)[:n],[]) if x!=h and x not in near[h] and not near[x]&near[h]] if len(al(h))>=n and h[0].islower() and '(' not in h and not h.startswith('self-') else []
            if o: out.append(f'  {h}: '+', '.join(o))
    elif cmd=='new':
        N=newlist(X,id); out.append(f'{id}: {len(N)} spellings to confirm. "+" = a new family, "=" = joins a family of the Bible, "~" = never decided, proposed by rule')
        for k,(n,(i,j)) in sorted(N.items(),key=lambda x:((X.T[x[0]] or '~').lower(),x[0].lower())): h=X.T[k]; out.append(f'{k} {n} {"~" if k in X.guessed else ""}{"not counted" if not h else ("=" if h in X.BH else "+")+h}{" (name)" if h and h not in X.BH and X.R.p.get(h) else ""} | {place(X,id,i)} {line(X,id,i,j,min(opt["w"],6))}')
    elif cmd=='amb':
        A=senses(X); C=conf()['amb'].get(id,{}); forms=[x.lower() for x in a[1:] if x!=id]; here=collections.Counter(strip(x[0]).lower() for L in X.tok[id] for x in L); m=0
        for s in sorted(forms or [s for s in A if here[s]]):
            if s not in A: out.append(f'{s}: one sense only, {here[s]} places'); continue
            if not forms and s in C and C[s]==signature(X,id,s): continue
            D=doubt(X,s,id); G=collections.defaultdict(list); m+=1
            for p in places(X,[s],[id]): G[X.fam[id][p[1]][p[2]]].append(p)
            out.append(f'\n## {s} ({here[s]}); senses: '+', '.join(sorted(h or 'not counted' for h in A[s])))
            for h,P in sorted(G.items(),key=lambda x:(len(x[1]),x[0])):
                P.sort(key=lambda p:(D[p],p)); out.append(f'# {h or "not counted"} ({len(P)})')
                for p in P[:opt['n'] or None]: out.append(f'  {place(X,id,p[1])}{" ?" if D[p]<1 else ""} {line(X,id,p[1],p[2],min(opt["w"],7))}')
        out.insert(0,f'{id}: {m} spellings with several senses, not yet confirmed. "?" = the neighbours speak for another sense')
    elif cmd=='sample':
        n=opt['n'] or 400; P=[(id,i,j) for i,F in enumerate(X.fam[id]) for j in range(len(F))]; m=0
        for name,L,k in(('lexical',[p for p in P if X.sense(X.fam[id][p[1]][p[2]])],n),('grammar',[p for p in P if X.fam[id][p[1]][p[2]] in X.grammar],n//4),('other',[p for p in P if not X.fam[id][p[1]][p[2]]],n//4)):
            out.append(f'## {name}: {min(k,len(L))} of {len(L)}')
            for b,i,j in spread(L,k,opt['s']): m+=1; out.append(f'{m} {place(X,b,i)} [{X.fam[b][i][j] or "-"}] {line(X,b,i,j,max(opt["w"],12))}')
    elif cmd=='snap': json.dump({b:X.fam[b] for b in X.fam},open(a[1],'w',encoding='utf8'),ensure_ascii=False); out.append(f'written: {a[1]}')
    elif cmd=='diff':
        old=json.load(open(a[1],encoding='utf8')); G=collections.defaultdict(list)
        for b in ([id] if id else X.fam):
            for i,F in enumerate(X.fam[b]):
                if b not in old or i>=len(old[b]) or len(old[b][i])!=len(F): out.append(f'{place(X,b,i)}: the text has changed'); continue
                for j,h in enumerate(F):
                    if h!=old[b][i][j]: G[strip(X.tok[b][i][j][0]).lower(),old[b][i][j] or '-',h or '-'].append((b,i,j))
        out.append(f'{sum(map(len,G.values()))} places changed')
        for (s,x,y),P in sorted(G.items()): out.append(f'# {s}: {x} > {y} ({len(P)})'); out+=[f'  {place(X,b,i)} {line(X,b,i,j,min(opt["w"],5))}' for b,i,j in spread(P,opt['n'],opt['s'])]
    elif cmd=='few': out+=few(X,id,int(next((x for x in a[1:] if x.isdigit()),10)),opt['n'])
    elif cmd=='sis': out+=sis(X,id,[x for x in a[1:] if x!=id],opt['n'],opt['s'])
    elif cmd=='refs': out+=refs(id,next((x for x in a[1:] if x!=id),None))
    elif cmd=='ok':
        C=conf(); forms=[x for x in a[1:] if x!=id]; A=senses(X); done=0
        for k in newlist(X,id):
            if not forms or k in forms or k.lower() in forms: C['forms'][k]=X.T[k]; done+=1
        for s in sorted({f.lower() for f in forms}):
            if s in A: C['amb'].setdefault(id,{})[s]=signature(X,id,s); done+=1
        C['forms']=dict(sorted(C['forms'].items(),key=lambda x:(x[0].lower(),x[0]))); C['amb']={k:dict(sorted(v.items())) for k,v in sorted(C['amb'].items())}
        json.dump(C,open(CONF,'w',encoding='utf8'),ensure_ascii=False,indent=0); out.append(f'{done} confirmed')
    else: out.append(__doc__)
    print('\n'.join(out))
if __name__=='__main__':
    try: main(sys.argv[1:])
    except BrokenPipeError: os.dup2(os.open(os.devnull,os.O_WRONLY),1)
