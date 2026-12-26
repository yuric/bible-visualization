"""The commands build, answer, page and picture: work list with sheets of crops, reports, a reader's answers."""
import os,re,json,math,sys,glob
from PIL import Image,ImageDraw
import common,finish,sheet,pages,text as X
from finish import plain,seen
from layout import key
from text import MARK,OPEN,SHUT
HERE=os.path.dirname(os.path.abspath(__file__)); OUT=os.path.normpath(HERE+'/../cache_scan')
def folder(book): d=f'{pages.SRC}/{book}/work'; os.makedirs(d,exist_ok=True); return d
def dump(S):
    """settings file: one entry a line"""
    one=lambda x:json.dumps(x,ensure_ascii=False); t='{\n'+',\n'.join(f' {one(k)}: '+(('[\n  '+',\n  '.join(map(one,v))+'\n ]') if isinstance(v,list) and v and isinstance(v[0],(list,dict)) else one(v)) for k,v in S.items())+'\n}\n'; assert json.loads(t)==S; return t
def words_around(F):
    """gives every open doubt the words it stands in"""
    for p in F.par:
        t,ix=seen(p['t']); back={}
        for k,c in enumerate(p['t']):
            o=ord(c)
            if OPEN<=o<SHUT: back[o-OPEN]=k
            elif SHUT<=o<SHUT+0x6000 and o-SHUT in back:
                d=F.doubts[o-SHUT]; a=len(plain(p['t'][:back[o-SHUT]])); b=len(plain(p['t'][:k]))
                while a<b and t[a] in ' ': a+=1
                d.word=t[a:b]; d.before=t[max(0,a-60):a]; d.after=t[b:b+60]; d.par=p
def build(book,S,*a):
    F=finish.Finished(book,S); F.save(OUT); D=folder(book); words_around(F)
    L=[d for d in F.doubts if d.n==0 and (d.word or getattr(d,'fixed',0) or d.tok is None or d.why.startswith(('word left out','mark','the other scan')))]; L.sort(key=lambda d:(d.page,d.box[1] if d.box else 0,d.box[0] if d.box else 0))
    if S.get('least'): L=[d for d in L if d.weight>=S['least']]
    keys=json.load(open(D+'/numbers.json')) if os.path.exists(D+'/numbers.json') else {}; keys={}
    with open(D+'/list.txt','w',encoding='utf8') as f:
        for i,d in enumerate(L,1): d.n=i; f.write(f'{i} p.{d.page} [{d.why}] …{d.before}«{d.word}»{d.after}…\n      {d.reads}\n'); keys[i]=[d.page,d.before,d.word,d.after,d.why,getattr(d,'line','')]
    json.dump(keys,open(D+'/numbers.json','w',encoding='utf8'),ensure_ascii=False)
    for f in os.listdir(D):
        if f.startswith('sheet'): os.remove(f'{D}/{f}')
    sheet.crops(book,S,[d for d in L if d.box],D)
    with open(D+'/report.txt','w',encoding='utf8') as f:
        f.write('LINES LEFT OUT\n')
        for p in F.P:
            if p['no'] in F.pages:
                for l in p['L']:
                    if l.kind not in 'BVTX' and l.why not in('head','marks','foot') and len(re.sub(r'\W','',l.own))>3: f.write(f'{p["no"]} {l.kind} {l.why}: {l.t[:110]}\n')
        f.write('\nPARAGRAPHS\n'); [f.write(' | '.join(map(str,x[:3]))+'\n') for x in F.pd]
        for k,v in F.report.items(): f.write(f'\n{k.upper()}\n'); [f.write(' | '.join(map(str,x))+'\n') for x in v]
    import collections; c=collections.Counter('note without a mark' if d.why.startswith('note') else 'mark without a note' if d.why.startswith('mark read') else d.why.split(':')[0].split(';')[0] for d in L); print(f'work list: {len(L)}  '+', '.join(f'{k} {v}' for k,v in c.most_common())); print('report: '+', '.join(f'{k} {len(v)}' for k,v in F.report.items())+f', paragraphs {len(F.pd)}'); print(D)
    odd=[(p,w,x) for p,w,x in F.report['balance'] if not(w.startswith('a quotation opens inside') and re.search(r'/ “[^“]*$',x)) and not any(abs(q[0]-p)<2 and q[1] and q[1] in x for q in S.get('seen',[]))] # nearly always an error: a note number or a speck read as a mark, or a mark that did not print
    for p,w,x in odd: print(f'LOOK AT THE PICTURE p.{p} {w}: {x}')
    for k in range(0,len(odd),12): crops(book,S,f'{D}/sheet_quotes{k//12+1:02d}.png',*[f'{p}:{x[14:54]}' for p,w,x in odd[k:k+12]],b=F)
    return F
def join(left,new,right):
    """the words as printed between their neighbours: a blank where a word is put in, no mark twice"""
    if left and re.search(r'\w$',left) and re.match(r'\w',new): left+=' '
    if re.match(r'[,.;:?!”’)]',new) and not new.startswith('...'): left=left.rstrip()
    if right and re.search(r'[\w,.;:?!”’]$',new) and re.match(r'[\w“‘]',right): new+=' '
    if left.endswith(new[:1]) and new[:1] in '“‘"(—': left=left[:-1]
    m=re.search(r'[.,;:?!”’—]+$',new); k=re.match(r'[.,;:?!”’—]+',right)
    if m and k and m[0].endswith(k[0]): right=right[len(k[0]):] # the answer repeats the mark that stands behind the words
    return left+new+right
def placed(F,page,b,w,z,only):
    """the words of a question with as many neighbours as it takes to find them once on the page, but never over the end of a paragraph, a heading or a page -> (page, before, after) or None"""
    B=re.split(r'(?<=\s)',re.split(r'¶|\n',b)[-1]); Z=re.split(r'(?=\s)',re.split(r'¶|\n',z)[0]); hits=lambda p,x,y:len(F.find(p,x+w+y)) if (x+w+y).strip() else 0; best=None; shy=lambda n,m:abs(n-2)+abs(m-2)
    for p in (page,page-1,page+1):
        for n,m in sorted(((n,m) for n in range(9) for m in range(9)),key=lambda q:(shy(*q),q)):
            if n>len(B) or m>len(Z): continue
            x=''.join(B[len(B)-n:]) if n else ''; y=''.join(Z[:m])
            if not only and not w and not(x.strip() and y.strip()): continue
            h=hits(p,x,y)
            if h==1: return p,x,y
            if h and best is None: best=(p,x,y)
        if best: return None if only else best
    return None
def answer(book,S,file,what='numbers',*a):
    """lines “12 ok” or “12 = the words as printed” (“12 =” alone: the words are not in the book); for a paragraph question “12 new” or “12 same”; for a note without a mark “12 at the words before the mark”. “answer ID FILE whole”: the answers belong to the numbers of whole.txt"""
    import io,contextlib
    with contextlib.redirect_stdout(io.StringIO()): F=finish.Finished(book,S)
    with open(f'{folder(book)}/{what}.json',encoding='utf8') as src: K=json.load(src)
    f=f'{HERE}/../scans/{book}.json'
    with open(f,encoding='utf8') as src: S=json.load(src)
    with open(file,encoding='utf8') as src: answers=src.readlines()
    n=0
    for l in answers:
        m=re.match(r'\s*(\d+)\s*(ok|new|same|at|=)\s?(.*?)\s*(?:#\s*(.*))?$',l.rstrip('\n'))
        if not m:
            if l.strip() and not l.startswith('#'): print('NOT UNDERSTOOD',l.strip())
            continue
        page,b,w,z,why,line,part=(K[m[1]]+[0])[:7]
        if part in(1,6): # a line or a piece of print that is no text
            if m[2]!='ok': print('put it right in "roles", "text" or "cuts":',m[0])
            else: S.setdefault('checked',[]).append([page,w[:60] or why.split(', ',1)[-1]]); n+=1
            continue
        if part==5 and m[2]=='ok': S.setdefault('checked',[]).append([page,(w+z)[:40]]); n+=1; continue
        if m[2] in('new','same') and not line.strip(): print('NO QUESTION ABOUT A PARAGRAPH',m[0].strip()); continue
        if m[2] in('new','same') or line and m[2]=='ok': S.setdefault('breaks',[]).append([page,line,m[2]=='new']); n+=1; continue
        if m[2]=='at': no=re.match(r'note (\d+)',why); S.setdefault('marks',[]).append([page,int(no[1]),m[3],m[4] or 'read at the picture']); n+=1; continue
        if why.startswith('note at the foot') or why.startswith('small print'):
            if m[2]!='ok': print('settle in "foot_notes":',m[0])
            else: S.setdefault('seen',[]).append([page,w,why]); n+=1
            continue
        at=placed(F,page,b,w,z,m[2]=='=')
        if at is None: print('THE WORDS DO NOT STAND THERE' if not F.find(page,w) else 'THE WORDS STAND THERE MORE THAN ONCE; write the entry by hand',f'p.{page} …{b[-30:]}«{w}»{z[:30]}…:',m[0].strip()); continue
        page,left,right=at
        if m[2]=='ok': S.setdefault('seen',[]).append([page,left+w+right,why]); n+=1; continue
        new=m[3]; old=left+w+right; new=join(left,new,right) if new else (left.rstrip()+right if right.startswith((' ',',','.')) or not left.strip() else left+right.lstrip()); S.setdefault('text' if new!=old else 'seen',[]).append([page,old,new,m[4] or 'read at the picture'] if new!=old else [page,old,why]); n+=1
    common.store(f,dump(S)); print(n,'answers written to',f)
def page(book,S,what,*a):
    """the finished text of printed pages, paragraph by paragraph, notes in brackets"""
    B=json.load(open(f'{OUT}/{book}.json',encoding='utf8')); W=set()
    for x in what.split(','): p,_,q=x.partition('-'); W|=set(range(int(p),int(q or p)+1))
    flat=[(c,p) for c in B['chapters'] for p in c['paras']]
    for i,(c,p) in enumerate(flat):
        end=flat[i+1][1]['pg'] if i+1<len(flat) else p['pg']
        if any(p['pg']<=w<=end for w in W):
            t=p['t']
            for pos,n,label,_ in reversed(p['c']):
                if not n and pos>=0: t=t[:pos]+f'[{label}]'+t[pos:]
            if p is c['paras'][0]: print(f'\n## {c["no"]} {c["title"]}')
            print((f'### {p["h"]}\n' if 'h' in p else '')+f'(p. {p["pg"]}) {t}\n')
def leaf(book,S,no):
    import layout,merge,gzip; P=layout.prepare(json.load(gzip.open(merge.merged(book),'rt',encoding='utf8'))); num,_=layout.printed(P,S); return next(n for n,p in num.items() if p==int(no))
def picture(book,S,no,out,*a): im=sheet.picture(book,S['scans'][0],leaf(book,S,no)); im.save(out); print(out,im.size)
def start(book,title,short,year):
    f=f'{HERE}/../scans/{book}.json'; assert not os.path.exists(f),'there already: '+f
    j=json.load(open(f'{pages.SRC}/{book}/sources.json',encoding='utf8')); items=list(dict.fromkeys(v['item'].rsplit('/',1)[1] for v in j.values()))
    S=dict(id=book,title=title,short=short,year=int(year),edition=str(year),source='https://archive.org/details/'+items[0],scans=[dict(item=i) for i in items],chapters=[],pages=[1,9999]); open(f,'w',encoding='utf8').write(dump(S)); print(open(f).read())
def rulers(book,S,what,out,tall='1240',across='3',*a):
    """whole pages side by side with rulers in pixels of the page picture (every 100), for "pictures" and for looking at the structure"""
    from sheet import picture as pic,font
    nos=[]; tall=int(tall); across=int(across)
    for x in what.split(','): p,_,q=x.partition('-'); nos+=range(int(p),int(q or p)+1)
    import layout,merge,gzip; P=layout.prepare(json.load(gzip.open(merge.merged(book),'rt',encoding='utf8'))); num,_=layout.printed(P,S); leaf={v:k for k,v in num.items()}; im=[]
    for n in nos:
        p=pic(book,S['scans'][0],leaf[n]); k=tall/p.height; q=Image.new('L',(round(p.width*k)+44,tall+44),255); q.paste(p.resize((round(p.width*k),tall)),(44,44)); d=ImageDraw.Draw(q); F=font(15); d.text((2,2),f'p. {n}',0,font(20))
        for x in range(0,p.width,100): d.line((44+x*k,34 if x%500 else 24,44+x*k,44),0,1); x%200 or d.text((44+x*k-10,18),str(x),0,F)
        for y in range(0,p.height,100): d.line((34 if y%500 else 24,44+y*k,44,44+y*k),0,1); y%200 or d.text((1,44+y*k-8),str(y),0,F)
        im.append(q)
    rows=[im[i:i+across] for i in range(0,len(im),across)]; o=Image.new('L',(max(sum(q.width+8 for q in r) for r in rows),sum(max(q.height for q in r) for r in rows)),255); y=0
    for r in rows:
        x=0
        for q in r: o.paste(q,(x,y)); x+=q.width+8
        y+=max(q.height for q in r)
    o.save(out); print(out,o.size)
def lines(book,S,what,*a):
    """how the tool sees the lines of printed pages: kind, place, text, why"""
    import build as B; b=B.Book(book,S,words=False); want=set()
    for x in what.split(','): p,_,q=x.partition('-'); want|=set(range(int(p),int(q or p)+1))
    for p in b.P:
        if p['no'] in want: print('== page',p['no'],'leaf',p['n']); [print('  ',l) for l in p['L']]
def crops(book,S,out,*what,b=None):
    """lines of the book as pictures, first scan and (if there is one) second scan side by side: crops ID OUT.png "154:every gospel worker" …"""
    import build as B,difflib; from sheet import picture as pic,font
    b=b or B.Book(book,S,words=False); rows=[]; F=font(20); key=lambda t:re.sub(r'\W','',t).lower()
    def runs(l,n): return [[x['r'].get(e,'') for x in l.s[i:i+n]] for i in range(len(l.s)-n+1) for e in 'atvuATVU'] # what a single engine read
    for w in what:
        p,_,t=w.partition(':'); L=[l for q in b.P if q['no']==int(p) for l in q['L']]
        l=max(L,key=lambda l:(key(t) in key(l.t) or any(key(t)==key(' '.join(v)) for v in runs(l,len(t.split()))),max((m.size for m in difflib.SequenceMatcher(None,key(l.t),key(t),False).get_matching_blocks()),default=0))); im=Image.new('L',(1880,150),255); d=ImageDraw.Draw(im); d.text((4,2),f'p.{p}  {t}',0,F); d.line((0,0,1880,0),0)
        def put(scan,leaf,x0,x1,y0,y1,X):
            q=pic(book,scan,leaf); m=(x0+x1)/2; k=q.crop((int(max(0,x0-15)),int(y0-40),int(x1+15),int(y1+40))); s=min(930/k.width,118/k.height); im.paste(k.resize((int(k.width*s),int(k.height*s))),(X,30))
        x=[s for s in l.s if key(t)[:4] and any(key(v) and key(v) in key(t) for v in s['r'].values())] or l.s; a,c=min(s['b'][0] for s in x),max(s['b'][2] for s in x); a=max(l.x0,a-250); c=min(l.x1+80,c+250); put(S['scans'][0],l.page['n'],a,c,l.y0,l.y1,0)
        q=[s['q'] for s in x if s.get('q')]
        if q: n=q[-1][4]; q=[v for v in q if v[4]==n]; put(S['scans'][1],n,min(v[0] for v in q)-250,max(v[2] for v in q)+250,q[-1][1],q[-1][3],940)
        rows.append(im)
    o=Image.new('L',(1880,150*len(rows)),255); [o.paste(r,(0,150*i)) for i,r in enumerate(rows)]; o.save(out); print(out,o.size)
def check(book,S,*a): import check as C; C.run(book,S,*a)
def alone(book,S,*a): import check as C; C.alone(book,S,*a)
def feet(book,S,what='',*a):
    """the notes at the foot of all pages on a few sheets, to be typed off into "foot_notes": feet ID [p,q-r]  -> work/feet01.png …"""
    import build as B; from sheet import picture as pic,font
    b=B.Book(book,S,words=False); F=font(22); rows=[]; pitch=S['_body']['pitch']; want=set()
    for x in what.split(',') if what else []: u=x.split('-'); want|=set(range(int(u[0]),int(u[-1])+1))
    for p in b.P:
        if p['no'] not in b.pages or want and p['no'] not in want: continue
        m=B.vote.median([l.x0 for l in p['L'] if l.kind=='B' and len(l.s)>6],0); ind=S['_body']['indent']; ref=re.compile(r'\d\s?:\s?[\dIl]|Based on|\bR\. ?V|[Mm]argin')
        T=[l for l in p['L'] if l.kind in 'BVTX' and not(len(l.s)<14 and l.x0>m+1.4*ind and ref.search(l.own)) and not re.fullmatch(r'\W*\w{0,3}\W*',l.own) and (l.x0<m+1.4*ind or len(l.s)>3)]; N=[l for l in p['L'] if l not in T and l.kind!='C' and l.why!='head' and (l.slant<9 or l.kind=='N') and re.search(r'\d|R\. ?V|Bas|[Mm]argin',l.t+l.own) and (not T or l.y>max(t.y for t in T if t.kind!='X' or 1))]
        if not N: continue
        im=pic(book,S['scans'][0],p['n']); y0=max([l.y1 for l in T if l.y1<min(n.y0 for n in N)+pitch*.4]+[int(min(n.y0 for n in N)-pitch*.3)]); y0=min(y0,min(n.y0 for n in N)-4); y1=max(n.y1 for n in N)+12; x0=max(0,min([l.x0 for l in N]+[m])-20); x1=min(im.width,max([l.x1 for l in N]+[l.x1 for l in T if len(l.s)>6])+20)
        k=im.crop((int(x0),int(y0),int(x1),int(y1))); s=min(1,830/k.width); k=k.resize((int(k.width*s),int(k.height*s))); r=Image.new('L',(925,k.height+6),255); ImageDraw.Draw(r).text((3,3),str(p['no']),0,F); r.paste(k,(65,3)); ImageDraw.Draw(r).line((0,k.height+5,925,k.height+5),0); rows.append(r)
    for f in glob.glob(folder(book)+'/feet*.png'): os.remove(f)
    n=0
    while rows:
        o=Image.new('L',(1860,2000),255)
        for x in (0,935):
            y=0
            while rows and y+rows[0].height<2000: o.paste(rows[0],(x,y)); y+=rows[0].height; rows.pop(0)
        n+=1; o.save(f'{folder(book)}/feet{n:02d}.png')
    print(n,'sheets',folder(book)+'/feet01.png …')
