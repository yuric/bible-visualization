"""Writes data/library/ from cache/: index.json (the list of books), <ID>.<sum>.gz (one per book) and words.<sum>.gz (the words the Bible index lacks). Same bytes every time."""
import glob,hashlib
from common import *
ORDER='PP PK DA AA GC SC ED MH COL MB EW GW LS CT TM FE CET CH CS MYP SG1 SG2 SG3 SG4 SP1 SP2 SP3 SP4 T1 T2 T3 T4 T5 T6 T7 T8 T9'.split()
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
    if re.match(r'\W*(?:see |compare )?(?:ibid|verses?|vers?\.|vv?\.|chapters?|chap\.|\d+:|this chapter|based)',label,re.I): return None
    if not re.search(r'\d',label): return None # “the seventy-second psalm”
    r,_,_=parse(label); return None if r==R or [x for x in r if x]==R or len(R)==1 and R[0][1]-R[0][0]>180 else verses(R)
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True); W=json.load(open(CACHE+'/words.json',encoding='utf8')); vols=[]; slips=[]
    have=[os.path.basename(f)[:-5] for f in glob.glob(CACHE+'/*.json')]
    for id in [x for x in ORDER if x in have]:
        b=json.load(open(f'{CACHE}/{id}.json',encoding='utf8')); P=[p for ch in b['chapters'] for p in ch['paras']]
        for p in P: p['c']=named(p['t'],p['c'])
        cites=[[i,pos,n,label if n else shown(label),[x for r in R for x in r]]+([s] if (s:=slip(label,R)) else []) for i,p in enumerate(P) for pos,n,label,R in p['c']]; slips+=[(id,P[c[0]]['pg'],c[3],c[5]) for c in cites if len(c)>5]
        f=put(id,dict(id=id,t=[p['t'] for p in P],pg=[p['pg'] for p in P],c=cites,over=W['over'].get(id,[]),**(dict(n=notes) if (notes:=[[i,at,x] for i,p in enumerate(P) for at,x in p.get('n',())]) else {})))
        vols.append(dict(id=id,t=b['title'],s=b['short'],y=b['year'],ed=b['edition'],**(dict(pn=b['pages']) if 'pages' in b else {}),src=b['source'],c=[len(ch['paras']) for ch in b['chapters']],ct=[[ch['no'],ch['title']] for ch in b['chapters']],words=sum(len(RX.findall(p['t'])) for p in P),cites=len(cites),**f))
    f=put('words',{k:W[k] for k in ('fam','add','stop','rel')})
    open(OUT+'/index.json','w',encoding='utf8').write(json.dumps(dict(vols=vols,words=f),ensure_ascii=False,separators=(',',':')))
    for x in glob.glob(OUT+'/*.gz'):
        if os.path.basename(x) not in {v['file'] for v in vols}|{f['file']}: os.remove(x)
    for v in vols: print(v['id'],v['t'],len(v['c']),'chapters',sum(v['c']),'paragraphs',v['words'],'words',v['cites'],'references',v['bytes']//1000,'kB')
    print('words.gz',f['bytes']//1000,'kB')
    print('misprinted references:',len(slips)); [print('  ',*x,sep=' | ') for x in slips]
