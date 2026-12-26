"""From decided words to the finished book: one text per paragraph, hand corrections, note numbers to their references, chapters, doubts for the work list, save."""
import re,json,os,collections,bisect
import common,layout,text as X
from text import NOTE,OPEN,SHUT,MARK,seen,plain,swap
from build import NAME,LINK
from vote import median
from build import Book,context,ABBR
from lexicon import words
BEGIN=set('and but it this these those there then when while the in as if once thus they we for at on he she his her after before many some all every each such with by to had have let how what why who their our you now so not no even here through from upon never again although though because since until where whatever two a an i is are was were will shall do did can should could would'.split()) # words that often begin a sentence
DOT=re.compile(r'[.•·\s]*[.•·][.•·\s]*$')
SMALL=set('a an and as at but by for from he her him his i in is it me my no nor not of on or our she so that the thee their them then they thou thy to unto upon us was we were what when which who with ye you your be are had have has this these those shall will all if do did'.split())
def abbreviated(w,before,t):
    """Bro., Mich., Prov. – and the letters that stand for names: Bro. G, Sister C, A, B, and C"""
    return bool(re.fullmatch(ABBR+'|'+common.BOOK,w)) and '.' in t or bool(re.fullmatch('[A-Z]',w)) and bool(re.search(r"\b(?:Bro|Brother|Brethren|Brn|Sister|Sisters|Sr|Eld|Elder|Dr|Mr|Mrs|and|[A-Z])[.,]?$",before or ''))
class Doubt:
    """one question for a reader: why, the page, the words, what the engines read and where it is in the picture"""
    def __init__(s,why,page,leaf=0,box=None,reads='',weight=1,where='',tok=None): s.why=why; s.page=page; s.leaf=leaf; s.box=box; s.reads=reads; s.weight=weight; s.where=where; s.tok=tok; s.word=s.before=s.after=''; s.n=0
def reads(t): return '  '.join(f'{e}:{x}' for e,x in sorted(t.r.items(),key=lambda x:'atvuATVU'.index(x[0])))
def digits(t):
    """old-style figures: I, l and O among figures are 1 and 0"""
    t=re.sub(r'\s*:+\s*(?=[\dIlO])',':',t); one=lambda m:m[0].replace('I','1').replace('l','1').replace('O','0')
    for _ in 1,2: t=re.sub(r'(?<=[\d:,])[IlO]+(?=[\d\s,;:.\-–]|$)|(?<![A-Za-z])[IlO]+(?=[\d:])|(?<=[\d,;\-–] )[IlO]+(?=[\s,;:.\-–]|$)',one,t)
    return t
def title_case(t):
    """a heading in capitals or small capitals as the finished books write it: The Peril in Worldly Education"""
    t=re.sub(r"(?<=[a-z])(['’])S\b",r'\1s',t); t=re.sub(r'\bCo-([A-Z])(?=[a-z])',lambda m:'Co-'+m[1].lower(),t)
    if not re.search(r'\b[A-Z]{2,}\b',t): return re.sub(r'(?<=[a-z] )A(?= [A-Z][a-z])','a',t)
    small=set('a an and as at but by for from in into is nor of on or our over the their to upon with unto'.split()); W=re.split(r"([A-Za-z][A-Za-z'’]*)",t); k=0; last=len(W)-2 # the first and the last word have a capital letter
    for i in range(1,len(W),2):
        w=W[i]
        if len(w)>1 and not re.fullmatch(r"[IVXLC]+",w) or w=='A':
            low=w.lower() in small and k and i!=last and not re.search(r'[.:?!—]\s*["“]?$',W[i-1]); W[i]=w.lower() if low else w[0].upper()+w[1:].lower() if re.search('[A-Z]{2}',w) or w.isupper() else w
        k=1
    return re.sub(r'\bCo-([A-Z])(?=[a-z])',lambda m:'Co-'+m[1].lower(),''.join(W))
STOP=re.compile(r"(?:^|[\s.])(?:[A-Z]|Vt|Mich|Mass|Conn|Wis|Pa|Penn|Va|Cal|Minn|Mo|Ia|Kan|Neb|Colo|Ore|Tenn|Tex|Ky|Ga|Ala|Ark|Del|Md|Jr|Sr|Dr|St|Esq|etc|Vol|Nos|Chap|Eng)$|, (?:Me|Miss|Ill|Ind|La|Co|Wash|No)$") # an abbreviation at the end of a heading keeps its stop
def heading(t): h=title_case(t.strip(' -—_.,')); return h+('.' if STOP.search(h) and t.rstrip(' -—_,').endswith('.') else '')
def colon(t):
    """“John 4: 28” -> “John 4:28”"""
    return re.sub(r'(?<=\d)\s*:\s+(?=\d)|(?<=\d)\s+:(?=\d)',':',t)
class Finished(Book):
    def __init__(s,book,S,log=print):
        super().__init__(book,S,log); s.doubts=[]; s.marks=[]; s.report=collections.defaultdict(list); s.report['dots against the picture']+=s.unseen; s.report['put right: divided words, specks between words']+=s.mended
        s.L=S.get('note_list') or (s.foot() if S.get('notes') else []); s.superscripts(); s.openings(); s.suspect()
        first={(T[0].page):T[0].box[0][1] for T in s.opening.values()}
        for page,why,txt,l,ok in s.pd:
            if ok and not l.hand and not(page in first and 0<l.y-first[page]<4*S['_body']['pitch']): # beside a large first letter the lines stand in
                d=s.ask('paragraph? '+why,page,l.page['n'],[l.x0,l.y0,min(l.x1,l.x0+500),l.y1],txt,14); d.word=l.t[:40]; d.fixed=1; d.line=l.t[:40]
        for p in s.P:
            for l in p['L']:
                if l.kind in 'BV' and l.s and p['no'] in set(s.pages) and l.xh<.84*s.S['_body']['x'] and l.c<.88*s.S['_body']['c'] and len(l.s)>2: s.report['small type taken into the text'].append((p['no'],l.kind,l.own[:90]))
        s.partners(); s.par=[s.compose(q) for q in s.pars if q['kind']!='X']; s.quotes(); s.correct(); s.place_notes(); s.assemble()
    def ask(s,*a,**k): d=Doubt(*a,**k); s.doubts.append(d); return d
    # ---- words -----------------------------------------------------------------------------------------------------------
    def superscripts(s):
        """a word of its own that some engine reads as the number of a note of this page is that note's mark; what only the second scan has beside a picture is not in the text"""
        want=collections.defaultdict(set); [want[p].add(str(n)) for p,n,*_ in s.L]; pic={p[0] for p in s.S.get('pictures',[])}
        for q in s.pars:
            T=q['T']
            for i,t in enumerate(T):
                if t.kind!='w' or not t.t: continue
                num=[re.sub(r'\D','',x) for x in t.r.values()]
                if t.t=='I' and i+1<len(T) and re.match(r'[a-z]',T[i+1].t or '') and sum(x.strip()=='I' for x in t.r.values())>=len(t.r)/2: continue # the word I, not a figure 1
                if i and T[i-1].kind=='w' and not re.search(r'[A-Za-z]{2}|\d{3}',t.t) and len(t.t)<6 and set(num)&want[t.page] and sum(len(x)<5 for x in t.r.values())>len(t.r)/2 and re.search(r'[.,;:?!"\'—]$',T[i-1].t):
                    if re.match(r'["\'“‘]+\s?[IAO]\b',t.t): T[i-1].note+=[x for x in num if x]; continue # “I after a note number
                    s.report['taken as the number of a note'].append((t.page,T[i-1].t,t.t,reads(t))); T[i-1].note+=[x or '?' for x in num]; t.t=''
                elif t.page in pic and t.r.keys()&set('ATVU') and not any(re.search('[A-Za-z]{2}|^\W*[AIO]\W*$',x) for e,x in t.r.items() if e in 'atvu') and re.search('[A-Za-z]{2}',t.t): t.t=''
    def openings(s):
        """the first word of a chapter: a large first letter and small capitals become ordinary letters; a reader looks at every one"""
        s.opening={}; fresh=False
        for q in s.pars:
            if q['kind']=='X': fresh=True; continue
            if q['kind']!='P' or not fresh: continue
            fresh=False; T=[t for t in q['T'] if t.kind=='w' and t.t][:12]
            for i,t in enumerate(T):
                w=re.sub(r'[^A-Za-z]','',t.t)
                if not w or not w.isupper() or i and len(w)<2 and not(w=='A' or w=='I'): break
                new=t.t.lower() if i and w!='I' and s.lex.one.get(w.capitalize(),0)<=s.lex.one.get(w.lower(),0) else t.t.capitalize() if w!='I' else t.t; new=re.sub(r'^(\W*)([a-z])',lambda m:m[1]+(m[2].upper() if i==0 else m[2]),new); t.t=new
            for t in q['T'][:q['T'].index(T[0])+2] if T else []: t.note=[] # a large I is no note number
            if T: s.opening[q['first']]=T; s.ask('first words of a chapter',T[0].page,T[0].leaf,[T[0].box[0][0]-260,T[0].box[0][1]-60,T[min(5,len(T)-1)].box[0][2]+60,T[0].box[0][3]+140],reads=' | '.join(reads(t) for t in T[:2]),weight=9,tok=(T[0],T[min(4,len(T)-1)]))
    SMALL=set('a an the my our their its your thy every into'.split()); OF=set('of to in from by with for upon at how very'.split()); SAY=re.compile(r'\b(?:sa(?:id|ying|ith|ys?)|spake|answer\w*|cr(?:y|ied|ying)|ask\w*|written|whisper\w*|declar\w*|word|question|repl\w+|read)\b',re.I); START=set('The It In But And We They This These There Those When While If As For Let Every All Many None Not Our You A An So Then With By To Thus Such Some'.split())
    def alone(s,T,i,kind='P'):
        """what only this scan (or this book's one scan) says and what looks odd: a word met nowhere else, a rare word beside a common one, a mark where none is likely, a paragraph without an end"""
        t=T[i]
        if re.fullmatch(r'\W*\d\W*',t.t or '') and i and re.search(r'[a-z]$',T[i-1].t or '') and re.match(r'[a-z]',context(T,i,1) or '') and sum(re.sub(r'\W','',x)==re.sub(r'\W','',t.t) for e,x in t.r.items() if e in 'ATV')<2: return 'a figure among the words'
        if not re.search(r'[A-Za-z]',t.t or ''): return ''
        b=[s.votes.parts(x) for e,x in t.r.items() if e in 'ATV']; core=re.sub(r"[^\w'’-]",'',t.d['core']); w=words(t.t); end=re.search(r'[A-Za-z’\']([.,;:?!"”’\')—-]*)$',t.t); end=end[1] if end else ''; same=sum(re.sub(r"[^\w'’-]",'',p[1])==core for p in b)>1
        if t.d.get('strange'): return 'only the second scan reads so'
        lone=len(w)==1
        if not same:
            new=[x.lower().replace('’',"'") for x in w if x.lower().replace('’',"'") in s.fresh and not abbreviated(x,T[i-1].t if i else '',t.t)]
            if any(s.often[x]<3 or x not in s.told for x in new): s.told.update(new); return 'unknown word' # a name the book uses often is asked once
            if lone and w[0].islower():
                o=s.lex.twin(context(T,i,-1),w[0],context(T,i,1),s.plain,two=s.plain2)
                if o and s.often[w[0].lower()]<3 and w[0].lower() not in s.told: s.told.add(w[0].lower()); return f'a rare word; “{o}”?'
        if sum(p[2]==end or p[2].replace('"','')==end.replace('"','') for p in b)>1: return ''
        q=T[i+1] if i+1<len(T) else None; nx=q.t if q is not None and q.kind=='w' else ''
        if q is not None and q.kind!='w' or '..' in t.t: return ''
        if q is None or not any(x.kind=='w' and x.t for x in T[i+1:]): return 'no mark at the end of a paragraph' if kind=='P' and sum(bool(re.search(r'[.?!:]',p[2])) for p in b)<2 and not re.search(r'[.?!:;—]["”’\')]*$',t.t) else ''
        if lone and re.search(r'[.,;:]$',end) and (w[0] in s.SMALL or w[0].lower() in s.OF and re.match(r'[a-z]{3,}',nx) and words(nx)[0] not in SMALL): return 'a mark after a small word'
        if end==',' and re.match(r"[A-Z][a-z]*",nx) and words(nx)[0] in s.START and not s.SAY.search(' '.join(x.t or '' for x in T[max(0,i-9):i+1])): return 'a comma before a capital letter'
        return ''
    def sure(s,T,i,me):
        """two engines of different make read the same common word with the same marks, and what the third made of it is no word that would fit here"""
        t=T[i]; r={e:x.strip() for e,x in t.r.items() if e in 'atvu'}; bare=lambda x:re.sub(r"[^\w'’-]",'',x).lower(); a=[r.get(e) for e in 'at']
        d=t.d; R={bare(x) for x in t.r.values()}-{me,''}; real=lambda w:s.plain.get(w,0)>1 or re.search(r'\d',w)
        if len(me)>1 and s.plain.get(me,0)>4 and min(d['ma'],d['mz'])>=1.5 and any(bare(x)==me for x in r.values()) and R and not any(real(w) or ' ' in w or abs(len(w)-len(me))>1 or sum(p!=q for p,q in zip(w,me))>(2 if len(me)>5 else 1) and len(w)==len(me) for w in R) and not any(' ' in x for x in r.values()): return True # worn letters: the others read no word at all (ean, vou, ineulcation)
        if not a[0] or a[0].replace(' ','')!=(a[1] or '').replace(' ','') or bare(a[0])!=me or len(me)<2 or s.lex.known(me)<2 or not re.fullmatch(r"[\"'(]*[A-Za-z'’-]+[.,;:?!\"')]*",a[0]): return False
        p,n=context(T,i,-1),context(T,i,1); k=s.lex.score(p,me,n)
        return all(not s.lex.known(o) or s.lex.score(p,o,n)<k-2 for o in {bare(x) for e,x in r.items() if e in 'vu'}-{me,''})
    def stops(s):
        """the mark after a word in the two scans: a dot inside a sentence that only one of them has is a speck; other differences are for the reader (a speck, a worn letter, a correction of the later printing)"""
        out={}; end=lambda x:(re.sub(r"[^.,;:?!—-]",'',re.sub(r'.*[^\W\d_]','',x,flags=re.S))+' ')[0].strip()
        for q in s.pars:
            T=[t for t in q['T'] if t.kind=='w' and t.t]
            for i,t in enumerate(T):
                if not re.search(r'\w',t.t): continue
                a=[end(x) for e,x in t.r.items() if e in 'atvu']; B={e:end(x) for e,x in t.r.items() if e in 'ATVU'}
                if len(B)<3 or len(a)<2: continue
                y,k=collections.Counter(B.values()).most_common(1)[0]; me=end(t.t); nx=T[i+1].t if i+1<len(T) else ''
                if y==me or k<3 or len({'V' if e in 'VU' else e for e,v in B.items() if v==y})<2 or '..' in t.t or '..' in nx: continue
                lower=bool(re.match(r'\W*[a-z]',nx));
                if me=='.' and not y and lower: t.t=re.sub(r'\.(?=\W*$)','',t.t); s.report['dot only in the first scan, left out'].append((t.page,t.t,nx)); continue
                if y=='.' and not me and lower or y=='—' and nx.startswith('—') or y=='-' and lower and not me and s.lex.known(re.sub(r'\W','',t.t)) and not s.lex.known(re.sub(r'\W','',t.t+nx)) and s.lex.low.get(re.sub(r'\W*$','',t.t+'-'+nx).lower(),0)<1: continue
                if t is T[-1] and (y in('.','?','!',':') and not me or me and not y): continue # done at the end of the paragraph
                out[id(t)]=f'the scans differ in the mark: {me or "none"} / {y or "none"}'
        return out
    def holes(s):
        """a hole in a line, where a word may have failed to print in every reading: the line begins or ends short between two full ones, or two words stand far apart"""
        X=s.S['_body']['x']; pitch=s.S['_body']['pitch']; first=set(); last=set(); mine=collections.defaultdict(list); out={}; why='a hole in the line: did a word not print?'
        for q in s.pars:
            T=[t for t in q['T'] if t.kind=='w' and t.t]
            if T: first.add(id(T[0].line)); last.add(id(T[-1].line))
            for t in T: mine[id(t.line)].append(t)
        doubted={id(l) for _,_,_,l,_ in s.pd}; use=set(s.pages)
        for p in s.P:
            if p['no'] not in use: continue
            G=[l for l in p['L'] if l.kind=='B' and l.s]
            for k,l in enumerate(G):
                M=mine[id(l)]
                if len(M)<2: continue
                if 0<k<len(G)-1:
                    up,dn=G[k-1],G[k+1]
                    if .5*pitch<abs(l.y-up.y)<1.4*pitch and .5*pitch<abs(dn.y-l.y)<1.4*pitch:
                        if not {id(l),id(up),id(dn)}&(first|doubted) and abs(up.x0-dn.x0)<.7*X and 1.6*X<l.x0-max(up.x0,dn.x0)<14*X: out[id(M[0])]=why
                        if not {id(l),id(up),id(dn)}&last and not id(dn) in doubted and abs(up.x1-dn.x1)<.7*X and 1.6*X<min(up.x1,dn.x1)-l.x1<14*X: out[id(M[-1])]=why
                W=sorted([(x['b'],layout.rough(x)) for x in l.s if layout.rough(x).strip()],key=lambda x:x[0]); H=[(b[0]-a[2],v,w,b) for (a,v),(b,w) in zip(W,W[1:])]
                if len(H)>4:
                    m=median([h[0] for h in H])
                    for h,v,w,b in H:
                        if h-m>(1.6 if re.search(r'\w$',v) and re.match(r'\w',w) else 3)*X and not re.search(r'[.•·—]\W*$',v) and not re.match(r'\W*[.•·—]',w): out[id(min(M,key=lambda t:abs(t.box[0][0]-b[0])))]=why
        return out
    def suspect(s):
        """which words a reader should look at"""
        S=s.S; low=S.get('margin',5); count=collections.Counter(w.lower() for q in s.pars for t in q['T'] if t.kind=='w' for w in words(t.t)); told=set()
        stops=s.stops(); holes=s.holes(); s.often=count; s.told=told
        inside=collections.Counter(); small=collections.Counter() # capitals in the middle of a sentence, and the same words written small
        for q in s.pars:
            T=[t for t in q['T'] if t.t]
            for p,t in zip(T,T[1:]):
                w=re.sub(r"\W",'',t.t)
                if re.fullmatch(r'[A-Z][a-z]*',w) and p.kind==t.kind=='w' and re.search(r'[a-z]$',p.t): inside[w.lower()]+=1
                elif re.fullmatch('[a-z]+',w): small[w]+=1
        for q in s.pars:
            if q['kind']=='X': continue # the chapter title comes from settings, never from these OCR words
            T=q['T']
            for i,t in enumerate(T):
                if t.kind!='w' or q['first'] in s.opening and t is s.opening[q['first']][0]: continue # asked with the first words
                d=t.d; mine={e for e in t.r if e in 'atvu'}; kinds=len(mine&{'a','t'})+bool(mine&{'v','u'}); why=''
                if t.t and t.t not in ('—',) and not DOT.match(t.t):
                    cores={re.sub(r"[^\w'’-]",'',s.votes.parts(x)[1]).lower() for e,x in t.r.items() if e in 'atvATV'}-{''}; me=re.sub(r"[^\w'’-]",'',d['core']).lower()
                    first=[re.sub(r"[^\w'’-]",'',s.votes.parts(x)[1]) for e,x in t.r.items() if e in 'atv']; other=[s.votes.parts(x)[1] for e,x in t.r.items() if e in 'ATV']
                    if t.t.lower() not in told and any(w.lower() in s.fresh and w.islower() and count[w.lower()]<3 for w in words(t.t)): why='a word found nowhere else'; told.add(t.t.lower())
                    elif len(first)==3 and len(set(first))==1 and d['ma']>=1.5 and d['mz']>=1.5 and s.lex.known(first[0]) and first[0]==re.sub(r"[^\w'’-]",'',d['core']): # three engines agree on the scan of this book
                        o=collections.Counter(re.sub(r"[^\w'’-]",'',x) for x in other).most_common(1)
                        if o and o[0][1]>1 and o[0][0].replace('-','')!=first[0].replace('-','') and s.lex.known(o[0][0]): s.report['the other scan reads'].append((t.page,first[0],o[0][0],' '.join(u.t for u in T[max(0,i-3):i+4] if u.kind=='w')))
                    elif s.sure(T,i,me): pass
                    elif d['m']<low: why='readings differ'
                    elif kinds<2 and len(re.sub(r'\W','',d['core']))>1: why='one engine only'
                    elif min(d['ma'],d['mz'])<1.5: why='marks differ'
                    elif not all(s.lex.known(w) for w in words(t.t)) and (len(cores)>1 or t.t.lower() not in told): why='' if all(s.lex.known(w) or abbreviated(w,T[i-1].t if i else '',t.t) for w in words(t.t)) else 'unknown word'; told.add(t.t.lower())
                    elif d['m']<2.4*low and any(c!=me and s.lex.known(c)==2 and len(c)>1 for c in cores): why='another real word was read'
                    elif len({'v' if e in 'vu' else e for e,x in t.r.items() if e in 'atvu' and len(re.findall(r'[A-Za-z]{2,}|\b[IAa]\b',x))>max(1,len(re.findall(r'[A-Za-z]{2,}|\b[IAa]\b',t.t)))})>1: why='word left out: '+max((x for e,x in t.r.items() if e in 'atvu'),key=len)
                    elif t.doubt: why='hyphen at the line end: '+' or '.join(t.doubt[0][1:])
                elif t.two: why=f'the other scan has a word here: {d["other"]}' if d.get('other') else ''
                elif not t.t and sum(bool(re.search(r'[A-Za-z]{2}|\b[IAO]\b',x)) for e,x in t.r.items() if e in 'atv')>1 or not t.t and d['two'] is not None and d['m']<low and not t.note and re.search(r'[A-Za-z]{2}',d['two'] or '') and any(e in 'atvu' for e in t.r): why='word left out'
                if not why and i and T[i-1].kind=='w' and re.fullmatch('[a-z]+',T[i-1].t or '') and re.match(re.escape(T[i-1].t or '')+r'\b',t.t or '') and T[i-1].t not in('that','had','verily','very'): why='the same word twice'
                if not why and re.search(r'[a-z]$',t.t or '') and q['kind']=='P' and (n:=next((u for u in T[i+1:i+3] if u.t),None)) is not None and n.kind=='w' and re.fullmatch(r'[A-Z][a-z]*[,;]?',n.t) and (w:=re.sub(r'\W','',n.t).lower()) in BEGIN and re.sub(r'\W','',t.t).lower() not in LINK and small[w]>7 and 25*inside[w]<small[w]+50: why='a capital follows, but no stop is seen'
                if not why and re.search(r'[/\\|<>{}=+]',t.t or ''): why='a sign among the words'
                if not why and t.t and len(mine)>2 and sum(e in 'vu' and bool(re.search(r'\w\W?\s*—\s*[;,.]?$',x)) for e,x in t.r.items())>1 and not any(re.search('[-—]',x) for e,x in t.r.items() if e in 'at') and T[i+1:] and T[i+1].line is t.line and not(T[i+1].t or '').startswith('—'): why='a long dash that one engine saw: does it stand for a name?'
                why=why or stops.get(id(t),'') or holes.get(id(t),'') or s.alone(T,i,q['kind'])
                if not why and re.fullmatch(r"\W*[b-hj-kmnp-uwyzB-HJ-NP-Z]\W*",t.t) and not re.search(r'[A-Z]\.|\d',t.t) and not abbreviated(re.sub(r'\W','',t.t),T[i-1].t if i else '',t.t): why='unknown word'
                if t.ask and not why.startswith('word left out') and not(t.ask[0].startswith('a stop') and not t.t.endswith('.')) and not(t.ask[0].startswith('a comma') and not re.search(r'[,;]$',t.t)): s.ask(t.ask[0],t.page,t.leaf,t.box[0],reads=reads(t),weight=9,tok=(t,t.ask[1])); continue
                if why: s.ask(why,t.page,t.leaf,t.box[0],reads=reads(t),weight=10-min(d['m'],10),tok=(t,t))
    def partners(s):
        """a quotation mark that lost the vote, although its partner stands there: it is put in where an engine has read it"""
        sign=lambda t,x:sum({'a':1,'t':1,'v':.8,'u':.4,'A':.6,'T':.6,'V':.5,'U':.3}[e] for e,y in t.r.items() if re.search(x,y))
        P=[q for q in s.pars if q['kind']!='X']
        for q,after in zip(P,P[1:]+[None]):
            T=[t for t in q['T'] if t.kind=='w' and t.t]; nx=next((t.t for t in (after['T'] if after else []) if t.kind=='w' and t.t),'')
            if q['kind']!='P' or not any('"' in t.t for t in T): continue
            E=[]
            for i,t in enumerate(T):
                if not re.search(r'\w',t.t): E+=[(i,'?')]*t.t.count('"'); continue
                if re.match(r"[\W]*\"\W*\w",t.t): E.append((i,'a'))
                if re.search(r'\w[^"]*"\W*$',t.t): E.append((i,'z'))
            on=False; at=0
            def opens(a,b):
                c=[(q+(1 if not k or re.search(r'[,:—]$',T[k-1].t) else 0),k) for k in range(a,b) if re.search(r'\w',T[k].t) and '"' not in T[k].t for q in [sign(T[k],r'^\W*["“]\s*\W?\w')+(.5*sign(T[k],r"^\W*'\s?[A-Z]") if k and re.search(r'[,:—]$',T[k-1].t) else 0)] if q>=.5]; c=[x for x in c if x[0]>=(.8 if x[1] and not re.search(r'[,:—.?!]$',T[x[1]-1].t) else 1.3)]
                if not c: return False
                k=max(c)[1]; T[k].t=re.sub(r"^(—?)\s*'?\s*(?=\w)",r'\1"',T[k].t); s.report['a quotation mark put in, because its partner stands there and an engine reads it'].append((T[k].page,' '.join(t.t for t in T[max(0,k-3):k+4]))); return True
            def shuts(a,b):
                c=[(sign(T[k],r'\w\W*["”]\W*$')+(1 if re.search(r'[.,;?!]$',T[k].t) else 0),k) for k in range(a,b) if re.search(r'\w',T[k].t) and not T[k].t.endswith('"')]; c=[x for x in c if x[0]>=1.6]
                if not c: return False
                k=max(c)[1]; T[k].t=(re.sub(r"'$",'',T[k].t) if not any(re.match(r"\W*'\w",t.t) for t in T[a:k+1]) else T[k].t)+'"'; s.report['a quotation mark put in, because its partner stands there and an engine reads it'].append((T[k].page,' '.join(t.t for t in T[max(0,k-3):k+4]))); return True
            for n,(i,c) in enumerate(E):
                nxt=E[n+1][1] if n+1<len(E) else ''
                if c=='a' and on: on=shuts(at,i) or not(nxt=='a' and re.search('[.?!]$',T[i-1].t)); at=i
                elif c=='z' and not on:
                    n1=T[i+1] if i+1<len(T) else None; at0=at; at=i+1
                    if not opens(at0,i+1) and n1 is not None and '"' not in n1.t and nxt!='a' and re.search(r'\w',n1.t) and (sign(n1,r'^\W*["“]\s*\W?\w')>=.8 or re.search(r'[:—]"$',T[i].t) and re.match('[A-Z]',n1.t)): T[i].t=re.sub(r'"$','',T[i].t); n1.t='"'+n1.t; on=True; at=i+1 # it was hung on the word before
                elif c=='?': on=not on; at=i
                else: on=c=='a'; at=i if on else i+1
            if on and not nx.startswith(('"',"'")): shuts(at,len(T))
    # ---- text of a paragraph ---------------------------------------------------------------------------------------------
    def compose(s,q):
        """tokens -> text with marks"""
        T=q['T']; o=''; pg=None; want={};
        for d in s.doubts:
            if d.tok: want.setdefault(id(d.tok[0]),[]).append(('a',d)); want.setdefault(id(d.tok[1]),[]).append(('b',d))
        dots=0
        for i,t in enumerate(T):
            if t.page!=pg: pg=t.page; o+=X.page(pg)
            if t.kind=='/': o=o.rstrip()+' / '; continue
            w=t.t; before=plain(o); head=''.join(chr(OPEN+s.doubts.index(d)) for k,d in want.get(id(t),[]) if k=='a'); tail=''.join(chr(SHUT+s.doubts.index(d)) for k,d in want.get(id(t),[]) if k=='b')
            if t.note and re.search(r'\.\.$',w) and not any(x.isdigit() for x in t.note): t.note=[] # the dots, not a number
            if t.note or s.L and re.search(r'[.,;:?!—]["”’\']+$',w): s.marks.append(dict(page=t.page,read=t.note,tok=t)); tail+=chr(NOTE+len(s.marks)-1)
            if not w: o+=head+tail; continue
            if DOT.match(w): # dots standing alone
                n=len(re.sub(r'\s','',w)); more=bool(re.search(r'\.\.$',before))
                if n==1 and not more and not (i+1<len(T) and T[i+1].kind=='w' and DOT.match(T[i+1].t or 'x')): o+=head+'.'+tail; continue
                o+=head+('' if more or re.search(r'[.?!][”’"\']*$',before) or not before or before[-1] in '“‘"\'—' else ' ')+'.'*n+tail; continue
            glue=not before or before.endswith((' ','—')) or w.startswith('—') or re.search(r'(?:^|[\s—])["\'(]+$',before)
            if w[0] in ',;:!?.)' and not w.startswith('...'): glue=True
            if re.fullmatch(r'["\'”’]+[.,;:!?]*',w) and before.count('"')%2: glue=True
            if q['kind'] in 'VM' and re.search(r'(?:^|/\s*)—$',before): glue=False # the name under a poem
            if re.search('—"$',before) and before.count('"')%2==0: glue=False # “… thirst—” startles: the mark closes
            o+=head+('' if glue else ' ')+w+tail
        p,ix=seen(o)
        for m in reversed(list(re.finditer(r'([;:,?!"])\1+|[?!]\.(?=\s|$)|(?<=\d)-\s+(?=\d)|(?<=\d),—(?=\d{3}\b)',p))): o=swap(o,ix,*m.span(),{'-':'-',',':','}.get(m[0][0],m[0][0])) # one mark read twice; figures divided at a line end
        o=s.ellipses(o); p,ix=seen(o)
        for m in reversed(list(re.finditer(r'(?<=[^\s/])\s+—\s*(?=[^\s/])|(?<=[^\s/])—\s+(?=[^\s/])',p))): o=swap(o,ix,*m.span(),'—')
        o=o.replace(NAME,'——')
        return dict(kind=q['kind'],first=q['first'],t=o,src=q)
    def ellipses(s,o):
        """three dots, four after the end of a sentence, blanks as in the finished books"""
        p,ix=seen(o)
        for m in reversed(list(re.finditer(r'(\.?)(\s*)(\.(?:\s?\.)+)',p))):
            a,z=m.span(); n=m[0].count('.'); prev=p[a-1] if a else ' '; nxt=re.match(r'[\s/“‘"\']*(.)',p[z:]+' .'); up=nxt[1].isupper() or not p[z:].strip()
            if m[1] and not m[2] and n==3 and re.search(r'\w$',p[:a]) and not up: r=' ...'
            elif prev in ',;:' or m[1] and p[:a+1][-1:] in ',;:': r=' ...'
            elif n>=4: r='....'
            elif m[1] and prev not in ' ': r='....' if up else ' ...' if prev.isalnum() else '...'
            elif prev in '?!”’' and not m[2]: r='...'
            else: r='...' if a==0 or prev in ' “‘"\'—?!' else ' ...'
            if n not in (3,4) or (n==4)!=(r=='....'): s.report['dots'].append((X.page_at(X.pages(o),a),p[max(0,a-30):z+20],r))
            if re.match(r'\w',p[z:]): r+=' '
            o=swap(o,ix,a,z,r); p,ix=seen(o)
        return o
    def quotes(s):
        for i,p in enumerate(s.par):
            t,ix=seen(p['t']); X.EVEN.clear(); d,doubt=X.direct(t); s.report['a pair of marks, one read as single, one as double: made double']+=[(p['first'],x) for x in X.EVEN]; p['t']=''.join(x for x in s.lay(p['t'],d));
            t,ix=seen(p['t'])
            for m in reversed(list(re.finditer(r'(?<=[“‘])\s+(?=\w)|(?<=\S)\s+(?=”)',t))): p['t']=swap(p['t'],ix,*m.span(),'') # no blank inside a mark
            t,ix=seen(p['t']); deep=0; gone=[]
            for k,c in enumerate(t):
                deep=1 if c=='“' else 0 if c=='”' else deep; a=t[k-1:k]; z=t[k+1:k+2]
                if deep or not a: continue
                if c=='‘' and (re.search(r'\w\s$',t[max(0,k-2):k]) or re.search(r'[,;]\s$',t[max(0,k-2):k]) and z.islower()) and not re.search(r"[^\Ws]’(?!\w)|[.,;:?!]’",t[k+1:]): gone.append(k)
                elif c=='’' and re.match(r'\s[a-z]',t[k+1:]) and re.search(r'[a-rt-z]$',t[:k]) and not re.search(r'‘[^’]*$',t[:k]) and not re.search(r"\b(?:th|o|an|wi|tho|thro|altho)$",t[:k]): gone.append(k)
            before,after=(plain(s.par[j]['t']).strip() if 0<=j<len(s.par) else '' for j in (i-1,i+1))
            if re.match(r'‘[A-Z]',t.strip()) and not re.search(r'’(?!\w)',t) and '“' not in t and (re.search('[:—]$',before) or before[:1]=='“' or after[:1] in('“','"')): k=t.index('‘'); p['t']=swap(p['t'],ix,k,k+1,'“'); t,ix=seen(p['t']); gone=[] # one of two strokes did not print
            for k in reversed(gone): s.report['a single mark alone outside a quotation: left out'].append((X.page_at(X.pages(p['t']),k),t[max(0,k-25):k+25])); p['t']=swap(p['t'],ix,k,k+1,'')
            for k in doubt: s.report['quotes'].append((X.page_at(X.pages(p['t']),k),d[max(0,k-25):k+25]))
    def lay(s,t,new):
        """new plain characters (same number) into the marked text"""
        k=0
        for c in t:
            if MARK.match(c): yield c
            else: yield new[k]; k+=1
    # ---- corrections by hand ---------------------------------------------------------------------------------------------
    def find(s,page,ctx):
        """paragraphs and places at which the words stand on this page"""
        # Hand edits preserve page markers. Narrow the search to paragraphs
        # touching this page, including paragraphs crossing a page break.
        if getattr(s,'_indexed',None) is not s.par:
            s._indexed=s.par; s._on_page=collections.defaultdict(list)
            for p in s.par:
                for n in {n for _,n in X.pages(p['t'])} or {0}: s._on_page[n].append(p)
        hit=[]
        for p in s._on_page.get(page,()):
            t,ix=seen(p['t'])
            if ctx not in t: continue
            P=X.pages(p['t'])
            for m in re.finditer(re.escape(ctx),t):
                if X.page_at(P,m.start())==page or X.page_at(P,m.end()-1)==page: hit.append((p,ix,m.start(),m.end()))
        return hit
    def correct(s):
        """settings: "text": [[page, "words as they are", "words as printed", why], …]"""
        s.done=0; s.later=[]
        for page,old,new,why in s.S.get('text',[]):
            if isinstance(old,list): # alternate body readings of the same printed passage
                if not old or not all(isinstance(words,str) and words for words in old):
                    raise ValueError(f'Invalid alternate body readings on page {page}')
                matches=[words for words in old if s.find(page,words)]
                if len(matches)>1:
                    s.log(f'CHECK text: page {page}: multiple alternate readings stand there for “{new}”')
                    continue
                old=matches[0] if matches else old[0]
            hit=s.find(page,old)
            if old in new and s.find(page,new): # already right; but the same words may stand on the page a second time, still as they were
                there=[(id(p),a,b) for p,_,a,b in s.find(page,new)]
                if [1 for p,_,a,b in hit if not any(q==id(p) and x<=a and b<=y for q,x,y in there)]: s.log(f'CHECK text: page {page}: “{old}” and “{new}” both stand there; is it settled? Give the entry more words')
                hit=[]
            if len(hit)==1: p,ix,a,b=hit[0]; p['t']=swap(p['t'],ix,a,b,new); s.done+=1; s.settle(p,old,new,page)
            elif not hit and new and s.find(page,new):
                s.settle(None,old,new,page); near=[d for d in (-1,1,-2,2,-3,3) if s.find(page+d,old)]
                if near: s.log(f'CHECK text: page {page}: “{old}” does not stand there, but on page {page+near[0]}; is the page right?')
            elif not hit: s.later.append([page,old,new,0]) # a heading, perhaps
            else: s.log(f'CHECK text: page {page}: “{old}” stands there {len(hit)} times')
        for page,ctx,*why in s.S.get('seen',[]):
            if not ctx: continue # a stray mark, see place_notes
            hit=s.find(page,ctx) or s.find(page,ctx.rstrip('.:?!;')) # the stop at the end may come from the other scan, later
            if not hit: s.log(f'CHECK seen: page {page}: “{ctx}” does not stand there')
            for p,ix,a,b in hit: s.quiet(p,ix[a],ix[b-1]+1)
        for p in s.par: p['t']=re.sub(rf'\s+(?=[{X.MARKS}]*$)','',re.sub(rf'^([{X.MARKS}]*)\s+',r'\1',re.sub(rf' ([{X.MARKS}]*) ',r' \1',p['t']))) # blanks that a word taken out has left
        s.par=[p for p in s.par if plain(p['t']).strip()]
        for i,p in enumerate(s.par):
            t=plain(p['t']).strip()
            if p['kind']=='P' and not re.search(r'[.?!:;—,…][”’)\]]*$|[.?!][”’]+[?!.]$',t):
                k=next((k for k in reversed(p['src']['T']) if k.kind=='w' and k.t),None); z=collections.Counter(s.votes.parts(x)[2] for e,x in k.r.items() if e in 'ATVU') if k else {} # the stop did not print in this copy, but did in the other
                if z and z.most_common(1)[0][1]>2 and re.fullmatch(r'[.:?!;]',z.most_common(1)[0][0]) and t.endswith(re.sub(r'\W+$','',k.t)): j=max(j for j,c in enumerate(p['t']) if not MARK.match(c) and c!=' '); p['t']=p['t'][:j+1]+z.most_common(1)[0][0]+p['t'][j+1:]; s.report['stop from the other scan'].append((X.page_at(X.pages(p['t']),len(t)-1),plain(p['t'])[-40:])); continue
            if p['kind']=='P' and not re.search(r'[.?!:;—,…][”’)\]]*$|[.?!][”’]+[?!.]$',t): s.report['no mark at the end'].append((X.page_at(X.pages(p['t']),len(plain(p['t']))-1),t[-60:]))
    def settle(s,p,old,new,page):
        for q,ix,a,b in s.find(page,new)[:1] if new else []: s.quiet(q,ix[a],ix[b-1]+1)
    def quiet(s,p,a,b):
        """doubts whose word lies between two places of the marked text are answered"""
        t=p['t']
        for i,c in enumerate(t):
            o=ord(c)
            if OPEN<=o<SHUT:
                j=t.find(chr(o-OPEN+SHUT),i); x=len(plain(t[:i])); y=len(plain(t[:j])) if j>=0 else x; lo=len(plain(t[:a])); hi=len(plain(t[:b]))
                if lo<=x+1 and y<=hi+1: s.doubts[o-OPEN].n=-1
    # ---- notes at the foot of the page -----------------------------------------------------------------------------------
    def foot(s):
        """the small print under the text -> [[page, number, reference]…]; “Based on …” belongs to the chapter"""
        out=[]; known={(a,b) for a,b,*_ in s.S.get('foot_notes',[])}; pages_by_hand={a for a,*_ in s.S.get('foot_notes',[])}; s.based={}
        for p in s.P:
            if p['no'] not in s.pages: continue
            G=[l for l in p['L'] if l.kind=='N']; rows=[]
            for l in sorted(G,key=lambda l:l.y):
                if rows and l.y-rows[-1][0].y<.35*s.S['_body']['pitch']: rows[-1].append(l)
                else: rows.append([l])
            T=[x for r in rows for x in sorted(r,key=lambda l:l.x0)]
            if not T: continue
            from build import tokens,context
            K=[t for t in tokens(dict(lines=T)) if t.kind=='w']; s.votes.notes=False; txt=''; low=99; at=[]
            for i,t in enumerate(K): d=s.votes.decide({e:digits(x) for e,x in t.r.items()},'.','.',set(t.full)); w=(d['a']+d['core']+d['z']) if d['core'] else ''; at+=[(len(txt),t,d['m'])]; txt+=(' ' if txt and w else '')+w
            s.votes.notes=True; txt=digits(re.sub(r'\s+',' ',txt)); m=re.search(r'(?:This chapter is )?[Bb]ased (?:up)?on (.*)$',txt)
            if m: s.based[p['no']]=re.sub(r'\s*\(?\d+\)?$' if re.search(r'\(\d+\)$',m[1]) else r'[\s.]*$','',m[1]).strip(); txt=txt[:m.start()]
            if p['no'] in pages_by_hand: continue
            B=[m for m in re.finditer(common.BOOK+r'(?=\s*\d)',txt,re.I)]; starts=[]
            for m in B:
                before=txt[:m.start()].rstrip(); lead=re.search(r'[\W\d_a-zA-Z]{0,4}$',before)[0]
                if not starts or not before.endswith(';'): starts.append(m.start())
            starts+= [len(txt)]
            for k,(a,b) in enumerate(zip(starts,starts[1:])):
                ref=txt[a:b].strip(); mark=re.search(r'(\S*)\s*$',txt[:a])[1]
                if k+2<len(starts) or True: ref=re.sub(r'(?<=[\d.])[\s.]+\W*[\d\W]{0,3}$','',ref) if k+2<len(starts) else re.sub(r'\s*\(?\d*\)$','',ref)
                r,_,junk=common.parse(re.sub(r'\b(?:A\. )?R\. ?V\.|margin','',ref)); tk=[t for q,t,_ in at if a<=q<b]; low=min([mm for q,_,mm in at if a<=q<b] or [0]); digit=re.sub(r'\D','',mark)
                out.append([p['no'],k+1,ref]); s.report['foot notes'].append((p['no'],k+1,ref,'' if digit[:1]==str(k+1) else f'mark {mark!r}'))
                if tk and (not r or None in r or low<4 or junk or digit and digit!=str(k+1)): s.ask('note at the foot',p['no'],p['n'],tk[0].box[0][:2]+tk[-1].box[0][2:],f'{mark} {ref}  '+' | '.join(reads(t) for t in tk),15); s.doubts[-1].word=ref; s.doubts[-1].fixed=1
            if not B and re.search(r'[A-Za-z]{3}',txt): s.ask('small print at the foot that is no reference',p['no'],p['n'],[T[0].x0,T[0].y0,T[-1].x1,T[-1].y1],txt,15); s.doubts[-1].word=txt; s.doubts[-1].fixed=1
        return out+[x[:3] for x in s.S.get('foot_notes',[])]
    # ---- notes -----------------------------------------------------------------------------------------------------------
    def place_notes(s):
        """the numbers of the notes on a page and the marks read on it are laid beside each other in order; what is left over is a question"""
        want=collections.defaultdict(list); s.notes=[]; import check; V=check.Verses(check.books()) if s.L else None; hold={}
        def fits(h,ref):
            if (h[0],ref) not in hold:
                r=[x for x in common.parse(ref)[0] if x]; b=check.bag(check.before(plain(s.par[h[1]]['t'][:h[2]]),10**6)[-300:]); f=V.fit(b,r) if r else 9; hold[h[0],ref]=-1.5*min(1,f/22) if f>8 else 0 if len(b)<3 else .5
            return hold[h[0],ref]
        for page,n,ref,*_ in s.L: want[page].append((n,ref))
        have=collections.defaultdict(list)
        for i,p in enumerate(s.par):
            for k,c in enumerate(p['t']):
                o=ord(c)
                if NOTE<=o<OPEN: have[s.marks[o-NOTE]['page']].append((o-NOTE,i,k))
        s.where={}; open_=[]; free=[]; hand={(a,b):c for a,b,c,*_ in s.S.get('marks',[])}
        for page in sorted(set(want)|set(have)):
            W=[w for w in want[page] if (page,w[0]) not in hand]; H=have[page]; n,m=len(W),len(H); D=[[1e9]*(m+1) for _ in range(n+1)]; B={}; D[0][0]=0
            for i in range(n+1):
                for j in range(m+1):
                    if i<n and D[i][j]+3<D[i+1][j]: D[i+1][j]=D[i][j]+3; B[i+1,j]=(i,j)
                    if j<m and D[i][j]+s.loose(H[j][0])<D[i][j+1]: D[i][j+1]=D[i][j]+s.loose(H[j][0]); B[i,j+1]=(i,j)
                    if i<n and j<m and D[i][j]+s.unlike(H[j][0],W[i][0])+fits(H[j],W[i][1])<D[i+1][j+1]: D[i+1][j+1]=D[i][j]+s.unlike(H[j][0],W[i][0])+fits(H[j],W[i][1]); B[i+1,j+1]=(i,j)
            i,j=n,m; pair={}
            while i or j:
                a,b=B[i,j]
                if a<i and b<j: pair[i-1]=j-1
                i,j=a,b
            for i,(num,ref) in enumerate(W):
                if i in pair and not s.marks[H[pair[i]][0]]['read']: s.report['note without a mark, placed by its verse'].append((page,num,ref,check.before(plain(s.par[H[pair[i]][1]]['t'][:H[pair[i]][2]]),10**6)[-70:]))
                if i in pair: s.where[H[pair[i]][0]]=(num,ref); s.marks[H[pair[i]][0]]['cost']=s.unlike(H[pair[i]][0],num)
                else: open_.append((page,num,ref))
            for j,h in enumerate(H):
                if j not in pair.values() and s.loose(h[0])>1 and (len(pair)<len(W) or len(s.marks[h[0]]['read'])-s.marks[h[0]]['read'].count('?')>2): free.append((page,h[0]))
        for k,(num,ref) in list(s.where.items()): # paired with a mark nobody could read: a mark with the right number on a page near by is better
            page=s.marks[k]['page']; c=[(abs(pg-page),pg,j) for pg,j in free if 0<abs(pg-page)<=3 and s.marks[j]['read'].count(str(num))>1]
            if s.marks[k].get('cost',0)>=1 and c: _,pg,j=min(c); del s.where[k]; s.where[j]=(num,ref); s.marks[j]['cost']=1; free.remove((pg,j)); s.report['notes on another page'].append((page,num,ref,f'mark on page {pg}'))
        for page,num,ref in open_[:]: # the table names a wrong page, or the word before the mark began on the page before
            c=[(abs(pg-page),pg,k) for pg,k in free if -1<=pg-page<=5 and s.marks[k]['read'].count(str(num))>1]
            if c: _,pg,k=min(c); s.where[k]=(num,ref); s.marks[k]['cost']=1; free.remove((pg,k)); open_.remove((page,num,ref)); s.report['notes on another page'].append((page,num,ref,f'mark on page {pg}'))
        for page,num,ref in open_: s.ask(f'note {num} ({ref}) has no mark',page,s.leaf(page),None,weight=20)
        for page,h in free:
            k=s.marks[h]; why=f'mark read as {"/".join(k["read"])}, but no note'
            if set(x for x in k['read'] if x!='?')<={str(page),str((page-1)//16+1),str(page)[1:]}|{re.sub(r'\D','',r[:m.end()][m.start():]) for n,r in want[page] for m in re.finditer(r'\d+\s?:\s?\d+(?:\D{1,2}\d+)*',r)}: continue # the page number, the number of the sheet or figures of the note itself
            if any(x[0]==page and x[1]=='' and x[2].startswith('mark read as') for x in s.S.get('seen',[])): continue
            s.ask(why,page,k['tok'].leaf,k['tok'].box[-1],reads(k['tok']),12,tok=(k['tok'],k['tok']))
        for (page,num),ctx in hand.items():
            ref=[r for n,r in want.get(page,[]) if n==num]; hit=next((h for d in (0,1,-1,2,3,4,5) for h in [s.find(page+d,ctx)] if h),[]) # the table may name a wrong page
            if len(hit)!=1 or not ref: s.log(f'CHECK marks: page {page} note {num}: “{ctx}” stands there {len(hit)} times'); continue
            p,ix,a,b=hit[0]; s.marks.append(dict(page=page,read=[],tok=None,cost=0)); p['t']=p['t'][:ix[b-1]+1]+chr(NOTE+len(s.marks)-1)+p['t'][ix[b-1]+1:]; s.where[len(s.marks)-1]=(num,ref[0])
    def leaf(s,page): return next((p['n'] for p in s.P if p['no']==page),0)
    def loose(s,k):
        """price of a mark without a note"""
        r=s.marks[k]['read']; d=[x for x in r if x.isdigit()]; return (0 if not r else .1 if len(r)==1 else .4) if not d else 1+.5*len(d)
    def unlike(s,k,num):
        r=s.marks[k]['read']; n=str(num)
        if n in r: return .1*sum(x.isdigit() and x!=n for x in r)/len(r)
        d=[x for x in r if x.isdigit()]; return 2.4 if not r else (1.9 if len(r)==1 else 1.2) if not d else 1.0 if any(set(x)&set(n) for x in d) else 2.2
    # ---- chapters --------------------------------------------------------------------------------------------------------
    def assemble(s):
        S=s.S; CH=[dict(no=c[0],title=common.clean(c[1]),paras=[],page=c[2]) for c in S['chapters']]; s.refs=[]; head=None; ctx=None; places=S.get('places',{}); s.cites=0; home={}; k=-1; base={**getattr(s,'based',{}),**{c:r for c,r in S.get('based',[])}}
        raw=''; seq={id(p['src']):p for p in s.par}; opened=[]; titled={q['nr'] for q in s.pars if q['kind']=='X'} # a chapter whose title line is still to come opens there: SG2 has the pages 294 and 295 twice
        for q in s.pars:
            if q['kind']=='X':
                n=q['nr']
                if n is None: s.log(f'CHECK chapter title on page {q["first"]}')
                else: k=n; opened.append(n)
                head=None; ctx=None; continue
            p=seq.get(id(q))
            if p is None: continue
            t,ix=seen(p['t'])
            if q['kind']=='T':
                raw=(raw+' ' if head else '')+re.sub(r'(?<=[a-z])- (?=[A-Z])','-',re.sub(r'\s+',' ',t)).strip(); head=heading(raw)
                for x in s.later: # corrections by hand that name the heading as it is finished
                    if x[0] in(q['first'],q['lines'][-1].page['no']) and x[1] in head: head=head.replace(x[1],x[2],1); x[3]=1
                    elif x[2] and x[2] in head: x[3]=1
                s.report['subheadings'].append((q['first'],head)); p['ch']=k; p['i']=None; continue
            while k+1<len(CH) and CH[k+1]['page']<q['first'] and k+1 not in opened and k+1 not in titled: k+=1; opened.append(k); s.log(f'CHECK chapter {CH[k]["no"]}: its title was not seen on page {CH[k]["page"]}')
            if k<0: s.log(f'CHECK text before the first chapter: page {q["first"]}'); continue
            c=CH[k]; s.only=[]; row=s.paragraph(p,ctx,places,c)
            if not row:
                if s.only and c['paras']: b=c['paras'][-1]; b['c']+=[[len(b['t']),0,l,r] for l,r in s.only]; s.report['a paragraph of nothing but references, set behind the paragraph before'].append((q['first'],'; '.join(l for l,_ in s.only)[:200]))
                elif s.only: s.log(f'CHECK references: page {q["first"]}: “{s.only[0][0]}” stands alone before the first paragraph and is lost')
                continue
            para,ctx=row
            if head: para['h']=head; head=None
            p['ch']=k; p['i']=len(c['paras']); c['paras'].append(para)
            home[id(para)]=p
        for page,old,new,hit in s.later:
            if not hit: s.log(f'CHECK text: page {page}: “{old}” stands there 0 times')
        for c in CH:
            if c['page'] in base or str(c['no']) in base:
                lab=base.get(c['page'],base.get(str(c['no']))); r,_,_=common.parse(lab);
                if not r or None in r: s.log(f'CHECK “Based on {lab}”, page {c["page"]}: no such place'); r=[x for x in r if x]
                s.report['based on'].append((c['page'],lab))
                if r: c['paras'][0]['c'].insert(0,[-1,0,colon(lab),r])
        flat=[p for c in CH for p in c['paras']]
        for c in CH:
            for a,b in zip(c['paras'],c['paras'][1:]+[{'t':''}]):
                for i,w in X.balance(a['t'],b['t']):
                    m=home[id(a)]['t']; k=plain(m).find(a['t'][max(0,i-25):i+1]); pg=X.page_at(X.pages(m),k+min(25,i)) if k>=0 else a['pg']; s.report['balance'].append((pg,w,a['t'][max(0,i-40):i+20]))
        s.chapters=[{k:v for k,v in c.items() if k!='page'} for c in CH]
        for c in CH:
            if not c['paras']: s.log(f'CHECK chapter {c["no"]} {c["title"]} is empty')
    def paragraph(s,p,ctx,places,c):
        # Non-scriptural notes may sit inside a printed citation (SP4 p. 248).
        # Drop their markers before matching the book and verse together.
        def keep(ch):
            if not MARK.match(ch): return True
            k=ord(ch)-NOTE
            return NOTE<=ord(ch)<OPEN and k in s.where and not re.fullmatch(r'(?:A\. )?R\. ?V\.|[Mm]argin\.?',s.where[k][1])
        t=''.join(ch for ch in p['t'] if keep(ch)); P=X.pages(p['t'])
        t=colon(re.sub(r'\s+',' ',t).strip()); t,refs,ctx,bad=common.detach(t,ctx,places); refs=common.named(t,refs); t,refs=common.tidy(t,refs)
        for x in bad: s.report['no such place'].append((p['first'],x))
        o='';at=0;new=[]; R=sorted(refs,key=lambda r:r[0]); shift=lambda k:len(MARK.sub('',t[:k]))
        rows=[[shift(a) if a>=0 else a,n,l,r] for a,n,l,r in R]
        notes=[]
        for m in MARK.finditer(t):
            num,ref=s.where[ord(m[0])-NOTE]
            if s.S.get('source_notes'):
                # Endnotes to other works are displayed verbatim, never as verse numbers.
                notes.append([shift(m.start()),ref])
                continue
            r,_,junk=common.parse(re.sub(r'\*?\b(?:A\. )?R\. V\.|margin|\*?Noyes. Translation|\*?Leeser.s Translation','',s.S.get('note_places',{}).get(ref,ref)))
            if None in r or not r: s.log(f'CHECK note {num} page {p["first"]}: {ref} is no place'); r=[x for x in r if x]
            if r: rows.append([shift(m.start()),0,common.clean(colon(ref)),r]); s.refs.append((p,s.marks[ord(m[0])-NOTE]['page'],num,ref,r,shift(m.start())))
        t=MARK.sub('',t)
        for r in rows: # a note number read before the closing mark of the quotation it stands behind
            m=re.match(r'[.,;:!?]?[”’]+',t[r[0]:]) if r[0]>0 and not r[1] and t[r[0]-1] not in '”’' else None
            if m: r[0]+=m.end()
        rows.sort(key=lambda r:r[0])
        if not t: s.only=[[l,r] for _,n,l,r in rows if not n]; return None
        if common.clean(t)!=t: s.report['not clean'].append((p['first'],t[:60]))
        result=dict(pg=p['first'],t=t,c=rows)
        if notes: result['n']=notes
        return result,ctx
    def save(s,folder):
        S=s.S; assert S.get('id')==s.id,f'the settings of {s.id} have the id {S.get("id")}'; common.CACHE=folder; common.save(dict(id=S['id'],title=S['title'],short=S['short'],year=S['year'],edition=S['edition'],source=S['source'],chapters=[c for c in s.chapters if c['paras']]))
