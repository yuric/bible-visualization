"""Shared by every book of the library: Bible references, clean text, and the checks each parsed book must pass.

A parsed book is written to cache/<ID>.json:
{ "id":"DA", "title":"The Desire of Ages", "short":"Desire of Ages", "year":1898, "edition":"…", "source":"https://…",
  "chapters":[ { "no":"1", "title":"“God With Us”", "paras":[ { "pg":19, "t":"clean text", "c":[ [pos, len, "label", [[v0,v1],…]], … ] } ] } ] }
pg   page of the print edition on which the paragraph begins (0 = unknown)
t    the paragraph, one line, printed references taken out
c    references in reading order. len 0: the printed label was taken out of the text at pos (t[:pos] + label + t[pos:] is the source again).
     len > 0: the reference is part of her sentence and stays in the text at t[pos:pos+len]; label repeats it.
     pos -1: a reference that belongs to the whole chapter (“This chapter is based on …”), kept with its first paragraph.
     [v0,v1] are verse numbers of the page, 0 = Genesis 1:1 … 31101 = Revelation 22:21, both ends included. A label that names no Bible verse is not a reference.
Optional: h, on a paragraph = the subheading printed above it (never counted). "parts", on the book = [[index of the chapter it begins with, "Testimony No. 31"], …] when a volume is made of
booklets whose page numbers each begin again.
"""
import re,json,gzip,os,html,unicodedata
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.normpath(HERE+'/../..'); DATA=ROOT+'/data'; SRC=HERE+'/sources'; CACHE=HERE+'/cache'
BOOKS=[(b['r'],b['c']) for b in json.load(open(DATA+'/data.json',encoding='utf8'))['books'][:66]]
START=[];_v=0
for _n,_c in BOOKS:
    START.append([]); 
    for _x in _c: START[-1].append(_v); _v+=_x
assert _v==31102
ALIAS='''genesis gen ge|exodus exod ex|leviticus lev|numbers num numb|deuteronomy deut|joshua josh|judges judg|ruth|1 samuel 1 sam|2 samuel 2 sam|1 kings 1 kgs|2 kings 2 kgs|1 chronicles 1 chron 1 chr|2 chronicles 2 chron 2 chr|ezra|nehemiah neh|esther esth|job|psalms psalm ps pss psa|proverbs prov|ecclesiastes eccl eccles|song of solomon song of songs canticles cant s of sol s of s song solomon's song solomon’s song|isaiah isa|jeremiah jer|lamentations lam|ezekiel ezek eze|daniel dan|hosea hos|joel|amos|obadiah obad|jonah|micah mic|nahum nah|habakkuk hab|zephaniah zeph|haggai hag|zechariah zech|malachi mal|matthew matt mat|mark|luke|john jno|acts|romans rom|1 corinthians 1 cor|2 corinthians 2 cor|galatians gal|ephesians eph|philippians phil|colossians col|1 thessalonians 1 thess|2 thessalonians 2 thess|1 timothy 1 tim|2 timothy 2 tim|titus|philemon philem|hebrews heb|james jas|1 peter 1 pet|2 peter 2 pet|1 john|2 john|3 john|jude|revelation rev'''.split('|')
NAME={}
for _i,_a in enumerate(ALIAS):
    w=_a.split(); num=w[0] if w[0].isdigit() else ''
    if num: names=re.split(rf'(?:^| ){num} ',' '+_a)[1:]; names=[f'{num} {x.strip()}' for x in names]
    elif 'solomon' in _a: names=['song of solomon','song of songs','canticles','cant','s of sol','s of s','song','solomon’s song']
    else: names=w
    for x in names: NAME[x]=_i
_rx='|'.join(sorted((re.escape(x).replace(r'\ ',r'\.?\s+').replace('’',"['’]") for x in NAME),key=len,reverse=True))
BOOK=rf'(?<![A-Za-z])(?:(?:the\s+)?(?:{_rx}))\b\.?'
BOOK=BOOK.replace(r'(?:1\.?\s+','(?:1\\.?\\s+')
def book_of(s):
    s=re.sub(r'\s+',' ',s.lower().replace('.',' ').replace("'",'’')).strip(); s=re.sub(r'^(i{1,3}) ',lambda m:f'{len(m[1])} ',s); return NAME.get(s)
def rng(b,c0,v0,c1=None,v1=None):
    """verse range -> [v0,v1], or None when the Bible has no such place"""
    ch=BOOKS[b][1]; c1=c1 or c0
    if not(1<=c0<=len(ch) and 1<=c1<=len(ch)): return None
    if v0 is None: return [START[b][c0-1],START[b][c1-1]+ch[c1-1]-1]
    v1=v1 or v0
    if not(1<=v0<=ch[c0-1] and 1<=v1<=ch[c1-1]): return None
    r=[START[b][c0-1]+v0-1,START[b][c1-1]+v1-1]; return r if r[0]<=r[1] else None
_R=r'(?-i:(?=[ivxlc])c?(?:x[lc]|l?x{0,3})(?:i[xv]|v?i{0,3}))(?<=[ivxlc])\b(?![’\'\-])' # a chapter in small Roman numerals, as the oldest books print it: “Isa. lxvi, 5”
_old=re.compile(rf'((?-i:(?=[1-3A-Z])){BOOK}(?:(?:,?\s+chaps?\.?)?\s+|,\s+(?={_R}\s*,\s*\d)))({_R})(?:\s*[,.:]\s*(?=\d))?',re.I)
_further=re.compile(rf'([;,]\s*)({_R})\s*[,.:]\s*(?=\d)',re.I)
def roman(x):
    n=[dict(i=1,v=5,x=10,l=50,c=100)[k] for k in x]; return sum(-a if any(b>a for b in n[i+1:]) else a for i,a in enumerate(n))
def arabic(label):
    """“Matt. vii, 6-12, 15; ix, 3” -> “Matt. 7:6-12, 15; 9:3”; a label without such a chapter stays as it is. “Jude v. 5” means the verse"""
    one=lambda b:len(BOOKS[b][1])==1; verse=lambda m:m[2]=='v' and one(book_of(re.sub(r',?\s*chaps?\.?\s*$','',m[1],flags=re.I).strip(' ,')))
    if not _old.search(label): return label
    f=lambda m:(re.sub(r',\s+$',' ',m[1]) if m[0]!=m[1]+m[2] else m[0]) if verse(m) else re.sub(r',\s+$',' ',m[1])+f'{roman(m[2])}'+(':' if m[0]!=m[1]+m[2] else '')
    return _further.sub(lambda m:f'{m[1]}{roman(m[2])}:',_old.sub(f,label))
_tok=re.compile(rf'(?P<book>{BOOK})(?=\s*\d|\s*,?\s*(?:chapters?|chaps?\.?)\s*\d)|(?P<vs>\b(?:verses?|vers?\.|vs\.|vv?\.)\s*(?=\d))|(?P<chap>\b(?:chapters?|chaps?\.?)\s*(?=\d))|(?P<num>\d+)|(?P<sep>[:;,.\-–—])|(?P<and>\band\b)|(?P<junk>[^\s\d:;,.\-–—()\[\]“”]+)',re.I)
def parse(label,ctx=None):
    """“Isa. 53:2; John 1:11, 12” -> (ranges, ctx, junk). ctx = [book, chapter, verse] of the last reference, so that “verse 5” and “28:10” can follow it.
    junk = words that are no part of a reference (R. V., margin, See). An impossible place gives None in ranges, never a guess."""
    label=arabic(label); label=re.sub(r'\b(I{1,3})\s+(?=[A-Z][a-z])',lambda m:f'{len(m[1])} ',label); out=[]; junk=[]; b,c,v=(ctx or [None,None,None]); T=[(m.lastgroup,m.group()) for m in _tok.finditer(label)]; i=0; mode='chap' if b is None else 'any'; fresh=False
    nx=lambda k:T[k] if k<len(T) else ('',''); one=lambda b:b is not None and len(BOOKS[b][1])==1
    while i<len(T):
        k,s=T[i]
        if k=='book': b=book_of(s if not s.lower().startswith('the ') else s[4:]); c=v=None; fresh=True; i+=1; continue
        if k=='vs': mode='verse'; i+=1; continue
        if k=='chap': mode='chapter'; c=None; fresh=True; i+=1; continue
        if k=='num':
            n=int(s); a=nx(i+1); d=nx(i+2)
            if b is None: junk.append(s); i+=1; continue
            if a[1]==':' and d[0]=='num': # chapter:verse
                c,v=n,int(d[1]); i+=3; e=nx(i); f=nx(i+1); g=nx(i+2); h=nx(i+3)
                if e[1] in '-–—' and e[1] and f[0]=='num':
                    if g[1]==':' and h[0]=='num': out.append(rng(b,c,v,int(f[1]),int(h[1]))); c,v=int(f[1]),int(h[1]); i+=4
                    else: x=int(f[1]); x=x if x>=v else int(str(v)[:len(str(v))-len(f[1])]+f[1]); out.append(rng(b,c,v,c,x)); v=x; i+=2
                else: out.append(rng(b,c,v))
                mode='verse'; fresh=False; continue
            if mode=='verse' and c is not None or one(b): # a further verse of the same chapter
                if one(b): c=1
                v=n; i+=1; e=nx(i); f=nx(i+1)
                if e[1] in '-–—' and e[1] and f[0]=='num': x=int(f[1]); x=x if x>=v else int(str(v)[:len(str(v))-len(f[1])]+f[1]); out.append(rng(b,c,v,c,x)); v=x; i+=2
                else: out.append(rng(b,c,v))
                mode='verse'; fresh=False; continue
            c=n; v=None; i+=1; e=nx(i); f=nx(i+1) # a whole chapter
            if e[1] in '-–—' and e[1] and f[0]=='num' and nx(i+2)[1]!=':': out.append(rng(b,c,None,int(f[1]))); c=int(f[1]); i+=2
            else: out.append(rng(b,c,None))
            fresh=False; continue
        if k=='sep' and s==';': mode='any' if mode=='verse' else mode
        if k=='junk': junk.append(s)
        i+=1
    return out,[b,c,v],junk
def clean(s):
    """entities and tags away, one space between words, typographic quotes and dashes as the Bible text of the page has them"""
    s=html.unescape(re.sub(r'<[^>]+>','',s)); s=unicodedata.normalize('NFC',s).replace('\u00a0',' ').replace('\u00ad','').replace('\ufeff','')
    s=re.sub(r'\s*--\s*|\s*—\s*','—',s); s=s.replace("'",'’'); s=re.sub(r'\.(?: \.){2,3}',lambda m:m[0].replace(' ',''),s); return re.sub(r'\s+',' ',s).strip()
_n=r'\d+(?::\s?\d+)?(?:\s*(?:[-–]|to)\s*\d+(?::\d+)?)?'
_cv=r'\d+:\s?\d+(?:\s*(?:[-–]|to)\s*\d+(?::\d+)?)?' # “Chap. 14:1” needs its verse: “Chap. 14” alone may be a chapter of any book
_ed=r'(?:A\.\s?R\.\s?V\.|R\.\s?V\.|A\.\s?V\.|Rev\. Ver\.|(?:American )?Revised Version|marginal reading|margin\b)'
_v=rf'(?:[,;]?\s*(?:{_ed}(?:,? {_ed})?|\({_ed}(?:,? {_ed})?\)))'
_w=r'(?:(?:chapters?|verses?)\s+)?'
_see=r'(?:\b(?:see|compare|read)\s+(?:also\s+)?)?'
LABEL=re.compile(rf'{_see}(?:\b{BOOK}\s*{_w}{_n}|\b{BOOK},?\s+chaps?\.\s+{_cv}|\b(?:Verses?|verses?|Chapters?|chapters?)\s+{_n}|\bchaps?\.\s+{_cv}){_v}*(?:\s*(?:[;,]|,?\s*and\b)\s*(?:see\s+(?:also\s+)?)?(?:{BOOK}\s*)?{_w}{_n}{_v}*)*'
  rf'|{_see}(?-i:(?=[1-3A-Z]))\b{BOOK}(?:(?:,?\s+chaps?\.?)?\s+|,\s+(?={_R}\s*,\s*\d)){_R}(?:\s*[,.:]\s*{_n})?(?:\s*(?:[;,]|,?\s*and\b)\s*(?:(?:{BOOK}\s+)?{_R}\s*[,.:]\s*{_n}|{_n}))*',re.I)
def ranges(label,ctx):
    """common.parse, with “7 to 12” read like “7–12” and the names of versions out of the way"""
    return parse(re.sub(_v,'',re.sub(r'(?<=\d)\s*to\s*(?=\d)','–',label)),ctx)
def detach(t,ctx=None,places={}):
    """The references of one paragraph -> (text, refs, ctx, doubts). One in brackets, or after the end of a sentence or quotation and itself ending like a sentence, is apparatus and comes out (length 0);
    one inside a sentence stays (length > 0). places: printed label -> right places, or None for no Bible reference."""
    out='';at=0;refs=[];doubts=[]
    for m in LABEL.finditer(t):
        a,z=m.span(); lab=m[0]; key=next((k for k in places if t.startswith(k,a)),None)
        if key is not None:
            lab=key; z=a+len(key)
            if places[key][0] is None: continue
        r,c2,_=ranges(places[key][0] if key is not None else lab,ctx)
        if None in r or not r: doubts.append(('no such place',lab,[x and place(x[0]) for x in r])); r=[x for x in r if x]
        if not r: continue
        ctx=c2; pre=t[:a]; rest=t[z:]; b=re.search(r'\s*[(\[]$',pre); shut=re.match(r'\.?[)\]]',rest)
        if b and shut: a0=b.start(); z0=z+shut.end()
        elif (not pre.strip() or re.search(r'[.!?…”’)\]:;,—]\s*$',pre)) and (lab.endswith('.') and re.match(r'\s|$',rest) or re.match(r'\s*\.(?=\s|$)',rest) or not rest):
            a0=len(pre.rstrip()); d=re.match(r'\s*\.',rest); z0=z+(d.end() if d and not lab.endswith('.') else 0)
        else: a0,z0=a,z; out+=t[at:a]; refs.append([len(out),z-a,t[a:z],r]); out+=t[a:z]; at=z; continue
        out+=t[at:a0]; refs.append([len(out),0,t[a0:z0],r]); at=z0
    return out+t[at:],refs,ctx,doubts
_ONE='first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth'.split(); _TEN='twent thirt fort fift sixt sevent eight ninet'.split()
ORDINAL={w:i+1 for i,w in enumerate(_ONE)}|{t+'ieth':20+10*i for i,t in enumerate(_TEN)}|{f'{t}y-{o}':21+10*i+j for i,t in enumerate(_TEN) for j,o in enumerate(_ONE[:9])}
_ORD=r'(?:'+'|'.join(sorted(ORDINAL,key=len,reverse=True))+r'|\d{1,3}(?:st|nd|rd|th))'
_SERIES=rf'{_ORD}(?:, {_ORD})*(?:,? and {_ORD})?'
NAMED=re.compile(rf"(?<![\w-])(?:(one hundred and) )?({_SERIES}) (?:(psalms?)\b|chapters? of (?:the )?(?:(?:book|gospel|prophecy|epistle) (?:of|to|by) )?(?:the )?({BOOK})(?!\s*\d))",re.I)
def named(t,refs):
    """Chapter names in the prose stay visible. A series is one link with several ranges."""
    new=[]
    for m in NAMED.finditer(t):
        if re.search(r'(?:hundred and|and) $',t[:m.start()],re.I) or any(n and p<m.end() and p+n>m.start() for p,n,_,_ in refs): continue
        b=18 if m[3] else book_of(m[4])
        if b is None: continue
        chapters=re.split(r',? and |, ',m[2].lower())
        # "one hundred and twentieth and twenty-first psalms" means 120 and 121.
        if m[1] and (b!=18 or any(x[0].isdigit() for x in chapters)): continue
        nums=[int(x[:-2]) if x[0].isdigit() else ORDINAL[x] for x in chapters]
        ranges=[rng(b,n+(100 if m[1] else 0),None) for n in nums]
        if all(ranges): new.append([m.start(),len(m[0]),m[0],ranges])
    return sorted(refs+new,key=lambda x:x[0])
def attach(t,refs):
    """the source text again: t with every removed label put back"""
    o='';at=0
    for pos,n,label,_ in refs:
        if pos>=0 and not n: o+=t[at:pos]+label; at=pos
    return o+t[at:]
def tidy(t,refs):
    """after detach: no space at either end; positions follow"""
    k=len(t)-len(t.lstrip()); t2=t.strip(); return t2,[[p if p<0 else max(0,min(len(t2),p-k)),n,l.strip() if not n else l,r] for p,n,l,r in refs]
def place(v):
    for b in range(65,-1,-1):
        if START[b][0]<=v:
            for c in range(len(START[b])-1,-1,-1):
                if START[b][c]<=v: return f'{BOOKS[b][0]} {c+1}:{v-START[b][c]+1}'
WORD=re.compile(r'[A-Za-zÀ-ÖØ-öø-ɏ]+(?:[’\-][A-Za-zÀ-ÖØ-öø-ɏ]+)*') # a word of her books; as in the Bible, and with accented letters
def fingerprints(books):
    """Cache identity for the texts, including the order of words and their citations."""
    import hashlib
    return {k:hashlib.sha256(json.dumps(b,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            for k,b in books.items()}
def store(f,t):
    """text into a file, packed if it is a .gz; the old file stays whole until the new one is complete"""
    new=f+'.part'
    try:
        with gzip.open(new,'wt',encoding='utf8',compresslevel=5) if f.endswith('.gz') else open(new,'w',encoding='utf8') as o: o.write(t)
        os.replace(new,f)
    finally:
        if os.path.exists(new): os.remove(new)
def save(book):
    """checks the shape, writes cache/<ID>.json and prints one line of totals"""
    ids=('id','title','short','year','edition','source','chapters'); assert all(k in book for k in ids),[k for k in ids if k not in book]; P=words=cites=0; bad=[]
    if 'parts' in book: X=[i for i,_ in book['parts']]; assert X[0]==0 and X==sorted(set(X)) and X[-1]<len(book['chapters']) and all(x for _,x in book['parts']),book['parts']
    for ch in book['chapters']:
        assert set(ch)=={'no','title','paras'} and ch['paras'],ch.get('title'); last=0
        for p in ch['paras']:
            P+=1; t=p['t']; assert set(p)<={'pg','t','c','n','h'} and p.get('h','x').strip()==p.get('h','x')!='',(ch['title'],t[:60]); words+=len(WORD.findall(t)); assert t and t==re.sub(r'\s+',' ',t).strip(),t[:80]; assert '<' not in t and "'" not in t and '"' not in t,t[:200]; assert len(t)<60000
            if p['pg'] and p['pg']<last: bad.append(('page goes back',ch['title'],p['pg'],last))
            last=p['pg'] or last; q=-1
            for pos,n,label,R in p['c']:
                cites+=1; assert pos>=q or pos==-1,('order',t[:60]); q=pos; assert pos<=len(t) and n>=0; assert not n or t[pos:pos+n]==label,(t[pos:pos+n],label); assert R and all(0<=a<=b<31102 for a,b in R),label
    for x in bad[:20]: print('CHECK',*x)
    os.makedirs(CACHE,exist_ok=True); store(f'{CACHE}/{book["id"]}.json',json.dumps(book,ensure_ascii=False,indent=0))
    print(f'{book["id"]}: {len(book["chapters"])} chapters, {P} paragraphs, {words} words, {cites} references, {len(bad)} page warnings')
if __name__=='__main__':
    T=[('Isa. 53:2; John 1:11','Isaiah 53:2-Isaiah 53:2|John 1:11-John 1:11'),('Gen. 12:2, 3','Genesis 12:2-Genesis 12:2|Genesis 12:3-Genesis 12:3'),('Deut. 26:19; 28:10','Deuteronomy 26:19-Deuteronomy 26:19|Deuteronomy 28:10-Deuteronomy 28:10'),('1 Kings 17','1 Kings 17:1-1 Kings 17:24'),
       ('Ps. 51:1-3, 7','Psalm 51:1-Psalm 51:3|Psalm 51:7-Psalm 51:7'),('Jude 3','Jude 1:3-Jude 1:3'),('Isa. 40:31-41:2','Isaiah 40:31-Isaiah 41:2'),('2 Cor. 4:6; 5:19, R. V.','2 Corinthians 4:6-2 Corinthians 4:6|2 Corinthians 5:19-2 Corinthians 5:19'),('Acts 1 and 2','Acts 1:1-Acts 1:26|Acts 2:1-Acts 2:47'),('III John 2','3 John 1:2-3 John 1:2'),('Rev. 14:6-12','Revelation 14:6-Revelation 14:12'),('1 Samuel 16:14-17, 23','1 Samuel 16:14-1 Samuel 16:17|1 Samuel 16:23-1 Samuel 16:23'),('Daniel 7:9, 10; 8:14','Daniel 7:9-Daniel 7:9|Daniel 7:10-Daniel 7:10|Daniel 8:14-Daniel 8:14'),('Job 43:1','None'),('(Gen. 6:3)','Genesis 6:3-Genesis 6:3'),('from 12 to 14',''),('(Zechariah 3:1, 3)','Zechariah 3:1-Zechariah 3:1|Zechariah 3:3-Zechariah 3:3')]
    for s,w in T:
        r,_,j=parse(s); g='|'.join('None' if x is None else f'{place(x[0])}-{place(x[1])}' for x in r); print('ok ' if g==w else 'BAD',s,'->',g,j or '')
    r,c,_=parse('John 4:14'); print(place(parse('Verse 15',c)[0][0][0]))
