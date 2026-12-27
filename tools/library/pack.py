"""Writes data/library/ from cache/: index.json (the list of books), <ID>.<sum>.gz (one per book) and words.<sum>.gz (the words the Bible index lacks). Same bytes every time."""
import glob,hashlib
from common import *
GROUPS=[('coa','Conflict of the Ages','PP PK DA AA GC'),('life','Life With Christ','SC MB COL BS'),('health','Health and Education','MH CTBH ED CT FE MYP'),('church','Testimonies and Ministry','T1 T2 T3 T4 T5 T9 TM GW WES BCC'),
        ('story','Her Life and Visions','EW LS CET SG2'),('early','Earlier Tellings','SG1 SG3 SG4 SP1 SP2 SP3 SP4 LP'),
        ('supp','Supplemental Pamphlets','AFU'),('suppear','Supplemental Early Selections','HS'),('suppseries','Supplemental Series B Pamphlets','STB1 STB3')] # the shelf: id, name, volumes in their order
RX=re.compile(r'[A-Za-zÀ-ÖØ-öø-ɏ]+(?:[’\-][A-Za-zÀ-ÖØ-öø-ɏ]+)*'); OUT=DATA+'/library'
def put(name,obj):
    """the name of the file holds a sum of its content: an old page never gets a newer text, and a file once fetched may be kept for good"""
    b=gzip.compress(json.dumps(obj,ensure_ascii=False,separators=(',',':')).encode(),9,mtime=0); f=f'{name}.{hashlib.sha256(b).hexdigest()[:10]}.gz'; open(f'{OUT}/{f}','wb').write(b); return dict(file=f,bytes=len(b))
def verses(R):
    """[[v0,v1],…] -> “Genesis 2:2–3; John 13:35”"""
    out=[]
    for a,z in R:
        p,q=place(a),place(z); out.append(p if a==z else p+'–'+(q.split(':')[1] if p.split(':')[0]==q.split(':')[0] else q.rsplit(' ',1)[1] if p.rsplit(' ',1)[0]==q.rsplit(' ',1)[0] else q))
    return '; '.join(out)
def shown(label):
    """the printed label without the brackets around it and the full stop after it"""
    x=label.strip(); m=re.fullmatch(r'[(\[]([^()\[\]]*(?:\([^()]*\)[^()\[\]]*)*)[)\]]\.?',x); x=(m[1] if m else x).strip(); return x if re.search(r'\b[A-Z]\.$',x) else x.rstrip('.')
def slip(label,R):
    """the right reference where the printed one is a misprint, else None: the label names a book, or should, and says something else than what was found to be meant"""
    if re.match(r'\W*(?:see |compare |read )?(?:ibid|verses?|vers?\.|vv?\.|chapters?|chap\.|\d+:|this chapter|based)',label,re.I): return None
    if not re.search(r'\d',label) or NAMED.fullmatch(label): return None # “the seventy-second psalm”
    # A range can refer to the chapter named just before it (SG4, part II, p. 74).
    m=re.fullmatch(r"from the (\d+)(?:st|nd|rd|th) to the (\d+)(?:st|nd|rd|th) verses?",label,re.I)
    if m and len(R)==1:
        a,z=(place(v).rsplit(':',1) for v in R[0])
        return None if a[0]==z[0] and (a[1],z[1])==m.groups() else verses(R)
    # The digit in “2 Corinthians, the sixth chapter” belongs to the book name.
    m=re.fullmatch(rf"({BOOK}), the ([a-z-]+) chapter",label,re.I)
    if m and (chapter:=ORDINAL.get(m[2].lower())) and (book:=book_of(m[1])) is not None:
        return None if [rng(book,chapter,None)]==R else verses(R)
    r,_,_=parse(label); return None if r==R or [x for x in r if x]==R or len(R)==1 and R[0][1]-R[0][0]>180 else verses(R)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); W=json.load(open(CACHE+'/words.json',encoding='utf8')); vols=[]; slips=[]
    have=[os.path.basename(f)[:-5] for f in glob.glob(CACHE+'/*.json')]
    strange=[x for x in have if x!='words' and not any(x in v.split() for _,_,v in GROUPS)]; assert not strange,('in no group',strange)
    # Check the complete input before writing or retiring any public volume.
    texts={}
    for id in have:
        if id=='words': continue
        with open(f'{CACHE}/{id}.json',encoding='utf8') as src: b=texts[id]=json.load(src)
        if b['id']!=id: raise ValueError(f'Wrong book in {id}.json')
        # Historical Sketches has a single reviewed denomination-archive witness.
        if (id,b['source']) != ('HS','https://documents.adventistarchives.org/books/hsfm1886.pdf') and not re.fullmatch(r"https://(?:www\.gutenberg\.org|www\.ccel\.org|archive\.org)/[-a-zA-Z0-9._%/(),]+",b['source']):
            raise ValueError(f'Check the source URL of {id}')
    if W.get('inputs')!=fingerprints(texts):
        raise SystemExit('The texts have changed. Run words.py before pack.py.')
    for g,id in [(g,x) for g,_,v in GROUPS for x in v.split() if x in have]:
        b=texts[id]; P=[p for ch in b['chapters'] for p in ch['paras']]
        for p in P: p['c']=named(p['t'],p['c'])
        cites=[[i,pos,n,label if n else shown(label),[x for r in R for x in r]]+([s] if (s:=slip(label,R)) else []) for i,p in enumerate(P) for pos,n,label,R in p['c']]; slips+=[(id,P[c[0]]['pg'],c[3],c[5]) for c in cites if len(c)>5]
        f=put(id,dict(id=id,t=[p['t'] for p in P],pg=[p['pg'] for p in P],c=cites,over=W['over'].get(id,[]),**(dict(joins=links) if (links:=W['parts'].get(id)) else {}),**(dict(n=notes) if (notes:=[[i,at,x] for i,p in enumerate(P) for at,x in p.get('n',())]) else {}),**(dict(h=heads) if (heads:=[[i,p['h']] for i,p in enumerate(P) if 'h' in p]) else {})))
        vols.append(dict(id=id,g=g,t=b['title'],s=b['short'],y=b['year'],ed=b['edition']+(', White-only selection from the enlarged issue' if id=='STB3' else ''),**(dict(pn=b['pages']) if 'pages' in b else {}),**(dict(pt=b['parts']) if 'parts' in b else {}),src=b['source'],c=[len(ch['paras']) for ch in b['chapters']],ct=[[ch['no'],ch['title']] for ch in b['chapters']],words=sum(len(RX.findall(p['t'])) for p in P),cites=len(cites),**f))
    f=put('words',{k:W[k] for k in ('fam','add','stop','rel')})
    open(OUT+'/index.json','w',encoding='utf8').write(json.dumps(dict(groups=[dict(id=g,n=n) for g,n,_ in GROUPS if any(v['g']==g for v in vols)],vols=vols,words=f),ensure_ascii=False,separators=(',',':')))
    for x in glob.glob(OUT+'/*.gz'):
        if os.path.basename(x) not in {v['file'] for v in vols}|{f['file']}: os.remove(x)
    for v in vols: print(v['id'],v['t'],len(v['c']),'chapters',sum(v['c']),'paragraphs',v['words'],'words',v['cites'],'references',v['bytes']//1000,'kB')
    print('words.gz',f['bytes']//1000,'kB')
    print('misprinted references:',len(slips)); [print('  ',*x,sep=' | ') for x in slips]
