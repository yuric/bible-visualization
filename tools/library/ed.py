"""Education (1903), from Project Gutenberg's page 62102.   python3 ed.py            writes cache/ED.json
                                                            python3 ed.py --check    compares it with the .txt file, the printed contents and the printed Scriptural Index (with --mends: prints every place mended)
Left out: part titles and their mottoes, the motto under each chapter title, margin headings, note marks. Notes stand at the end of the source; each goes back to its mark."""
import re,sys,difflib
from common import *
D=SRC+'/ED/'
META=dict(id='ED',title='Education',short='Education',year=1903,edition='1903',source='https://www.gutenberg.org/ebooks/62102')
NO_REF={81,96,193,211,240,253,404}  # “R. V.”, “Margin.”, “Rotherham’s translation.”: they name a translation, no verse
WORDS={337:' Leeser’s Translation.'} # words beside a reference, dropped from the label
MISPRINT={79:'Prov. 8:18.'} # a misprint of the book itself, on p. 69 and in its index (8:8): where the words quoted stand; the label stays as printed
# The whole text was compared word by word with two scans of archive.org, both of the first printing (title page “Oakland … 1903”, “Copyright 1903”): education00whit (Library of Congress) and education00whitrich (University of California).
MENDS=[ # slips of Gutenberg's text: (as it stands, as it must be, reason); each fits exactly once
       ('be completed in his life, but','be completed in this life, but','both scans p. 19'),
       ('education for life in his world','education for life in this world','both scans p. 30'),
       ('</a> In not small degree they','</a> In no small degree they','both scans p. 47'),
       ('With Him “is not variableness,','With Him “is no variableness,','both scans p. 50; James 1:17'),
       ('teacher that his world has known','teacher that this world has known','both scans p. 51'),
       ('upside down, and scattered\nabroad','upside down, and scattereth\nabroad','both scans p. 180; Isa. 24:1'),
       ('And when he also had smitten the waters','and when he also had smitten the waters','both scans p. 60'),
       ('of the priesthood:\nand Moses','of the priesthood;\nand Moses','both scans p. 62'),
       ('think of God; he saw Him','think of God, he saw Him','both scans p. 63'),
       ("'>5</a>. Job 23:21.","'>5</a>. Job 22:21.",'both scans p. 14, and the index'),
       ("'>77</a>. Tim. 4:7.","'>77</a>. 2 Tim. 4:7.",'both scans p. 68, and the index'),
       ("'>83</a>. Thess. 2:19, 20.","'>83</a>. 1 Thess. 2:19, 20.",'scan education00whitrich p. 70, and the index'),
       ("'>415</a>. Cor. 2:9.","'>415</a>. 1 Cor. 2:9.",'both scans p. 301, and the index')]
MARK=r"(?:<a id='r\d+' />)?<a href='#f(\d+)' class='c015'><sup>\[\1\]</sup></a>"; PAGE=r"<span class='pageno' id='Page_(\d+)'>\1</span>"
SNI=r"\s*<span class='sni'><span class='hidev'>\|</span>.*?<span class='hidev'>\|</span></span>"
BLOCK=re.compile(rf"""<div\ class='sidenote'>(?P<side>.*?)</div>|<p\ class='(?P<cls>c014|c018|drop-capa0_0_6\ c013)'>(?P<p>.*?)</p>|<div\ class='lg-container-b\ c016'>(?P<poem>.*?)\n</div>|<div\ class='lg-container-r\ c005'>(?P<motto>.*?)\n</div>|<hr\ class='c017'\ />""",re.S|re.X)
def source(mended=True):
    """Gutenberg's page; mended=False: as it is, only for the comparison with the .txt file"""
    s=open(D+'62102-h.htm',encoding='utf8').read()
    for a,b,_ in MENDS*mended: assert s.count(a)==1,('a mend must fit exactly once',s.count(a),a); s=s.replace(a,b)
    return s
def notes(s):
    """number -> (label, ranges); a note that names no verse must be in NO_REF"""
    N={}
    for m in re.finditer(r"<div class='footnote' id='f(\d+)'>\s*<p class='c014'><a href='#r\1'>\1</a>\. (.*?)</p>\s*</div>",s,re.S):
        n=int(m[1]); label=clean(m[2])
        if n in NO_REF: assert not re.search(r'\d',label),label; continue
        if n in WORDS: assert label.endswith(','+WORDS[n]); label=label[:-len(WORDS[n])-1]+'.'
        r,_,junk=parse(MISPRINT.get(n,label)); assert r and None not in r,(n,label); left=[x for x in junk if x not in('R','V','margin','See')]; assert not left,(n,label,left); N[n]=(label,r)
    assert len(N)+len(NO_REF)==s.count("<div class='footnote'")==max(N); return N
def chapters(s):
    a=s.index("<h2 class='c006'><span class='sc'><i>First Principles"); z=s.index("Scriptural Index</span></h2>"); H=list(re.finditer(rf"<div>\s*{PAGE}\s*<h3 class='c012'><i>(.*?)</i></h3>\s*</div>",s[a:z])); assert len(H)==s[a:z].count('<h3')
    for i,h in enumerate(H):
        body=s[a+h.end():a+H[i+1].start() if i+1<len(H) else z]; yield clean(h[2]),int(h[1]),re.split(r"<div class='chapter'>",body)[0]
def flat(x):
    """text of a piece with marks and page numbers as single signs of the private area, so that they keep their place while the text is cleaned"""
    x=re.sub(SNI,'',x,flags=re.S); x=re.sub(MARK,lambda m:chr(0xE000+int(m[1])),x); x=re.sub(PAGE,lambda m:chr(0xF000+int(m[1])),x); return re.sub(r'(?<=[;:,])\.\.\.',' ...',clean(x)).replace('æ','ae')
def build(s,N=None):
    N=N or notes(s); chs=[]; left=[]; seen=[]; intext=[]
    for no,(title,page,body) in enumerate(chapters(s),1):
        gaps=BLOCK.sub('',body); assert not gaps.strip(),(title,gaps.strip()[:200]); raw=[]; glue=False
        for m in BLOCK.finditer(body):
            if m['motto'] is not None: assert not raw; left.append((title,clean(re.sub(r'</div>',' ',m['motto'])))); continue
            if m['side'] is not None: assert 'pageno' not in m['side'] and 'sup' not in m['side']; continue
            if m['p'] is not None:
                t=flat(m['p'])
                if m['cls']=='c018': raw[-1]+=' '+t # no indent: the paragraph goes on after its verse
                else: raw.append(t)
            elif m['poem'] is not None:
                L=re.findall(r"<div class='line(?: in\d)?'>(.*?)</div>",m['poem']); assert len(L)==len(re.findall(r"class='line\b",m['poem'])); t=' / '.join(flat(x) for x in L)
                if re.search(r'[:,—]$',raw[-1]): raw[-1]+=('' if raw[-1].endswith('—') else ' ')+t # “David sang:—” and the psalm are one sentence
                else: raw.append(t)
        paras=[]
        for x in raw:
            start=page; c=[]; t=''
            for ch in x:
                o=ord(ch)
                if 0xF000<=o<0xF800:
                    page=o-0xF000
                    if not t: start=page
                elif 0xE000<=o<0xF000:
                    n=o-0xE000; seen.append((n,page))
                    if n in N: c.append([len(t),0,*N[n]])
                else: t+=ch
            t2,c2,_,q=detach(t); assert t2==t and not q,(title,c2,q) # no reference is printed in the running text outside the notes
            intext+=[(title,*x) for x in c2]; t,c=tidy(t,sorted(c+c2,key=lambda x:x[0])); paras.append(dict(pg=start,t=t,c=c))
        chs.append(dict(no=str(no),title=title,paras=paras))
    return dict(**META,chapters=chs),dict(notes=N,left=left,seen=seen,intext=intext)
def printed_contents(s):
    t=s[s.index("summary='Contents'"):s.index("<i>Scriptural Index</i>")]; return [(clean(a),int(p)) for a,p in re.findall(r"<td class='c008'><i>(.*?)</i></td>\s*<td class='c009'><i><a href='#Page_(\d+)'>\2</a>",t,re.S)]
def printed_index(s):
    """the book's own index of texts -> {(verse range): pages}"""
    t=s[s.index("summary='Scriptural Index'"):s.index('<i>General Index</i></h2>')]; t=re.sub(PAGE,'',t); book=chap=None; I=[]; odd=[]
    for r in re.findall(r'<tr>(.*?)</tr>',t,re.S):
        c=[clean(x) for x in re.findall(r'<td[^>]*>(.*?)</td>',r,re.S)]
        if len(c)==1:
            if c[0]: book=c[0]; chap='1'
            continue
        pages=[int(x) for x in re.findall(r'\d+',c[-1])]; ref=c[0] or c[1]; m=re.match(r'(\d+):',ref)
        if m: chap=m[1]
        r2,_,_=parse(f'{book} {ref if m else chap+":"+ref}'); last=re.findall(r'(\d+):',ref); chap=last[-1] if last else chap
        if None in r2 or not r2: odd.append((book,ref,pages))
        I.append((f'{book} {ref if m else chap+":"+ref}',[x for x in r2 if x],pages))
    return I,odd
def txt_chapters(titles):
    """the same chapters out of the .txt file, by its own marks: [Sidenote: …], [12], ruled lines, the motto in capitals under the title"""
    T=open(D+'62102-0.txt',encoding='utf8').read().replace('\r',''); at=T.index('_FIRST PRINCIPLES_',T.index('_GENERAL INDEX_')); end=T.index('SCRIPTURAL INDEX',at); H=[]
    for t in titles: m=re.compile(rf'\n +_{re.escape(t)}_\n').search(T,at,end); assert m,t; H.append(m); at=m.end()
    for i,m in enumerate(H):
        x=T[m.end():H[i+1].start() if i+1<len(H) else end]; x=re.split(r'\n{5}(?= +\S)',x)[0]; motto=re.match(r'\s*\n((?: {20,}[^a-z\n]+\n)+)',x); assert motto; x=x[motto.end():]
        x=re.sub(r'\s*\[Sidenote:.*?\](?=\s)',lambda n:'\n\n' if n[0].startswith('\n\n') else '',x,flags=re.S); x=re.sub(r'\[\d+\]','',x); x=re.sub(r'\n +(?:\* +){4}\*\n','\n',x); yield x.replace('_','').replace('æ','ae')
def check(s,b,info):
    bad=0; raw,_=build(source(mended=False),info['notes']); C=raw['chapters']; close=lambda x:re.sub(r'\s+|(?<=\s)/(?=\s)','',x); W=lambda x:re.findall(r'[A-Za-z]+(?:[’\-][A-Za-z]+)*',x); words=0
    for ch,x in zip(C,txt_chapters([c['title'] for c in C])):
        mine=' '.join(p['t'] for p in ch['paras']); words+=len(W(x)); a,z=close(mine),close(x)
        if a!=z or W(mine)!=W(x):
            for op,i,j,k,l in difflib.SequenceMatcher(None,W(mine),W(x),False).get_opcodes():
                if op!='equal': bad+=1; print('  WORDS',ch['title'],op,W(mine)[max(0,i-3):j+3],'<>',W(x)[max(0,k-3):l+3])
            k=next((k for k,(p,q) in enumerate(zip(a,z)) if p!=q),min(len(a),len(z)))
            if a!=z: bad+=1; print('  SIGNS',ch['title'],a[max(0,k-30):k+30],'<>',z[max(0,k-30):k+30])
        prose=[y for y in re.split(r'\n\n+',x.strip('\n')) if not y.startswith(' ')]; heads=[close(p['t'])[:25] for p in ch['paras']]; lost=[y[:60] for y in prose if close(y)[:25] not in heads]
        if lost: print('  goes on without a paragraph of its own:',ch['title'],lost)
    print(f'  text: {words} words in the .txt file, {bad} differences'); k=0
    for x,y in zip(C,b['chapters']): # the finished text against that one: nothing may differ but the places of MENDS, one difference for each
        assert [(p['pg'],[r[2:] for r in p['c']]) for p in x['paras']]==[(p['pg'],[r[2:] for r in p['c']]) for p in y['paras']]; x,y=(' ¶ '.join(p['t'] for p in c['paras']).split() for c in (x,y))
        for op,i,j,l,m in difflib.SequenceMatcher(None,x,y,False).get_opcodes():
            if op!='equal': k+=1; '--mends' in sys.argv and print('   ',' '.join(x[max(0,i-3):j+3]),' => ',' '.join(y[max(0,l-3):m+3]))
    names={int(n):clean(t) for n,t in re.findall(r"<a href='#r(\d+)'>\1</a>\. (.*?)</p>",source(mended=False),re.S)}
    for n,(label,_) in info['notes'].items():
        if n not in WORDS and names[n]!=label: k+=1; '--mends' in sys.argv and print('   ',names[n],' => ',label)
    print(f'  {k} places mended after the scans, {len(MENDS)} in the table'); bad+=k!=len(MENDS); C=b['chapters']
    toc=printed_contents(s); mine=[(c['title'],next(iter(p for t,p,_ in chapters(s) if t==c['title']))) for c in C]; print(f'  contents: {len(toc)} titles, all titles and first pages',toc==mine,'| first paragraph on the first page',all(c['paras'][0]['pg']==p for c,(_,p) in zip(C,mine)))
    all_pages=[int(x) for x in re.findall(r"id='Page_(\d+)'",s)]; pg=[p['pg'] for c in C for p in c['paras']]; none=sorted(set(range(pg[0],pg[-1]+1))-set(pg)); print('  pages in order',pg==sorted(pg),'| pages missing in the source',[x for x in range(pg[0],311) if x not in all_pages],'| pages on which no paragraph begins',none)
    print(f'  mottoes under chapter titles, left out: {len(info["left"])}')
    N=info['notes']; marks=[n for n,_ in info['seen']]; first=[]; [first.append(n) for n in marks if n not in first]; print(f'  notes: {len(N)} with verses, {len(NO_REF)} without, {len(marks)} marks, all used in order',first==list(range(1,max(N)+1)))
    I,odd=printed_index(s); print(f'  printed index: {len(I)} entries, impossible places in it',odd); have={}
    for n,p in info['seen']:
        if n in N:
            for a,z in N[n][1]:
                for v in range(a,z+1): have.setdefault(p,set()).add(v)
    idx={}
    for l,R,P in I:
        for p in P:
            for a,z in R:
                for v in range(a,z+1): idx.setdefault(p,{})[v]=l
            miss=[place(v) for a,z in R for v in range(a,z+1) if v not in have.get(p,())]
            if miss: print('   in the index, not on the page:',p,l,'| missing',miss[0],'…' if len(miss)>1 else '','| near by on',[q for q in have if abs(q-p)<4 and any(a in have[q] for a,_ in R)])
    for n,p in dict.fromkeys(info['seen']):
        if n in N:
            miss=[place(v) for a,z in N[n][1] for v in range(a,z+1) if v not in idx.get(p,{})]
            if miss: print('   on the page, not in the index:',p,n,N[n][0],'| missing',miss[0],'…' if len(miss)>1 else '')
    return bad
if __name__=='__main__':
    s=source(); b,info=build(s); save(b)
    if '--check' in sys.argv: sys.exit(1 if check(s,b,info) else 0)
