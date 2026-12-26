"""The Story of Patriarchs and Prophets, from the Project Gutenberg edition 79498 (printing of 1913).
python3 pp.py            writes cache/PP.json
python3 pp.py --check    also holds it against the plain-text file, the printed table of contents and a second reading of every note
python3 pp.py --refs     prints every reference whose verses share no telling word with the sentence before it"""
import re,sys,difflib,gzip
from common import *
HTM=f'{SRC}/PP/79498-h.htm'; TXT=f'{SRC}/PP/79498-0.txt'
META=dict(id='PP',title='Patriarchs and Prophets',short='Patriarchs and Prophets',year=1890,edition='1913',source='https://www.gutenberg.org/ebooks/79498')
A,Z,LINE='\ue000','\ue001','\ue002' # a note mark while the text is being cleaned: A number Z; LINE = end of a line of poetry
_mark=re.compile(f'{A}(\\d+){Z}')
_words=re.compile(r'^The glory of God was revealed .*? worship\. (?=See Ex\.)|[;,]?\s*see Appendix, Note \d+\.?$',re.I) # words in a note that are no part of a Bible reference
# Notes the book itself has wrong: the printed label stays, the verses are those she quotes word for word; the 1925 printing cites the same ones. (number of the note, its how-manieth mark) -> verses
RIGHT={(26,1):'Genesis 1:31-2:1', # one note, “Gen. 2:1-3; 1:31”, marked twice on page 47: here after “The heavens and the earth were finished …” “And God saw everything that he had made …”
       (28,1):'Genesis 2:2-3',    # and here after “rested on the seventh day … And God blessed the seventh day …”
       (917,2):'John 13:35'}      # printed John 17:20 a second time after “By this shall all men know that ye are my disciples …”
# Copying slips of the web edition, found by laying its text word by word against four scans of the printed book (archive.org), and looked at in the page picture:
# 1913a storyofpatriarch0001elle and 1913b storyofpatriarch0000elle_z8g9 (Pacific Press, copyright 1890 and 1913, the pages of our edition; two later copies from the same plates),
# 1925 storyofpatriarch0000elle_n2v7 (Review and Herald, new setting), 1890 patriarchsprophe00whituoft (Toronto, “entered … in the year 1890”).
# (as it stands, as it must be, reason; p. = page of 1913). “\j” joins a paragraph to the one before it. Each must fit exactly once, here and in the plain-text file, or the run stops.
MENDS=[
 # words
 ('we looked not for, thou earnest down','we looked not for, thou camest down','scans 1913, 1890, 1925, p. 109; Isa. 64:3'),
 ('Had no light shown upon','Had no light shone upon','all four scans, p. 269'),
 ('Sabbath is the sigh of','Sabbath is the sign of','all four scans, p. 307'),
 ('To Joshua the Soldier,','To Joshua the soldier,','all four scans, p. 319'),
 ('more severe then when','more severe than when','scans 1913 and 1925, p. 437; the 1890 printing has the slip'),
 ('“Because thou has mocked','“Because thou hast mocked','all four scans, p. 442; Num. 22:29'),
 ('Ho made no grand feast','He made no grand feast','all four scans, p. 529'),
 ('path of transgression Leads to misery','path of transgression leads to misery','all four scans, p. 600'),
 ('so long nested upon him','so long rested upon him','all four scans, p. 731'),
 ('Whereas thou earnest but','Whereas thou camest but','scans 1913, 1890, 1925, p. 732; 2 Sam. 15:20'),
 ('only shame and war, but','only shame and woe, but','all four scans, p. 754'),
 ('share the adoption or the','share the adoption of the','all four scans, p. 754'),
 # a misprint of the printed 1913 book itself
 ('And Abraham “give him','And Abraham “gave him','misprint of 1913, p. 136; scans 1890 and 1925 have it right; Gen. 14:20'),
 # paragraphs
 ('The news of the spies’ return','\\jThe news of the spies’ return','one paragraph in all four scans, p. 387; the line before it is only full'),
 # stops and commas
 ('sentence will declare. “Just','sentence will declare, “Just','all four scans, p. 79'),
 ('became more ardent with','became more ardent, with','all four scans, p. 85'),
 ('seductive influences, surrounding','seductive influences surrounding','all four scans, p. 125'),
 ('expected soon to die, yet','expected soon to die; yet','scans 1913 and 1890, p. 171'),
 ('above temporal blessings. Jacob','above temporal blessings, Jacob','all four scans, p. 178; “while …” opens the sentence'),
 ('in man’s behalf then this','in man’s behalf, then this','all four scans, p. 201'),
 ('His people, were permitted','His people were permitted','all four scans, p. 268'),
 ('but, above the law was','but above the law was','all four scans, p. 349'),
 ('invasion of Canaan encamped','invasion of Canaan, encamped','scans 1890 and 1925, p. 438; the comma is worn in 1913'),
 ('and vines and fig-trees','and vines, and fig-trees','scans 1890 and 1925, p. 465; faint in 1913a; Deut. 8:8'),
 ('silent in darkness / For','silent in darkness; / For','scans 1913 and 1925, p. 571; 1 Sam. 2:9'),
 ('law of the offerings which','law of the offerings, which','all four scans, p. 576'),
 ('result of the conflict “for','result of the conflict; “for','all four scans, p. 585'),
 ('to set him aside, He','to set him aside. He','all four scans, p. 605'),
 ('by his Spirit; who when he','by his Spirit; who, when he','scans 1890 and 1925, p. 636; lost at the end of the line in 1913'),
 ('to make, them dissatisfied','to make them dissatisfied','all four scans, p. 687'),
 ('swifter than eagles. / They','swifter than eagles, / They','scans 1913 and 1925, p. 696; 2 Sam. 1:23'),
 ('were not bound. / Nor','were not bound, / Nor','all four scans, p. 700; 2 Sam. 3:34'),
 ('among the nations. / And','among the nations, / And','all four scans, p. 716; Ps. 18:49'),
 ('next to Christ’s was first','next to Christ’s, was first','scans 1890 and 1925, p. 36; the comma is missing in 1913'),
 ('bringeth up / The Lord maketh','bringeth up. / The Lord maketh','scan 1925, p. 571; the stop is missing in 1890 and 1913; 1 Sam. 2:6'),
 ('perverse inclinations Eli and','perverse inclinations. Eli and','scan 1925, p. 579; the stop is missing in 1890 and 1913'),
 ('honorable burial. David sent','honorable burial, David sent','misprint of 1913, p. 697; scans 1890 and 1925 have it right'),
 ('prophet, “Behold. I will','prophet, “Behold, I will','misprint of 1913, p. 739; scans 1890 and 1925 have it right'),
]
# The one note of page 47, “Gen. 2:1-3; 1:31.”, marked twice in print, was cut in two by the web edition: number -> (as it stands, as it must be, reason)
NOTE_MENDS={26:('Gen. 2:1-3.','Gen. 2:1-3; 1:31.','scans 1913a, 1913b and 1890, p. 47'),28:('Gen. 1:31.','Gen. 2:1-3; 1:31.','the same')}
CAPITALS=[('“GOD is love.”','“God is love.”')] # small capitals that open the book, typed as capitals in the plain-text file
done=[] # mends made in this run
def note_mend(n,t):
    if n not in NOTE_MENDS: return t
    a,b,_=NOTE_MENDS[n]; assert t==a,(n,t,a); return b
def notes(s):
    """number -> (label as printed without words that are no reference, ranges, whole printed note)"""
    out={}
    for n,b in re.findall(r"<div class='footnote' id='f(\d+)'>(.*?)</div>",s,re.S):
        full=re.sub(r'^(\d+)\.\s*','',clean(b)); full=re.sub(r'(\d:) (?=\d)',r'\1',full); full=re.sub(r'(\d,)(?=\d)',r'\1 ',full)
        full=note_mend(int(n),full); label=_words.sub('',full).strip(); r,_,_=parse(label)
        assert None not in r,(n,label)
        out[int(n)]=(label,r,full)
    return out
def paragraph(raw,pg,N,used,doubts,where):
    t=re.sub(rf'\s*{LINE}\s*',' / ',clean(re.sub(r"<a href='#f(\d+)'[^>]*><sup>\[\1\]</sup></a>",rf'{A}\1{Z}',raw)))
    for a,b,_ in MENDS:
        if k:=t.count(a): done.extend([a]*k); t=t.replace(a,b)
    marks=[]
    while m:=_mark.search(t): # marks out, their places kept; no double space where one stood alone
        a,z=m.span()
        if a and t[a-1]==' ' and (z==len(t) or t[z] in ' .,;:?!'): a-=1
        t=t[:a]+t[z:]; marks.append((min(a,m.start()),int(m[1])))
    assert t==t.strip() and not re.search(r'\d\]|\[\d|[\ue000-\ue002]',t),t
    t2,c,_,q=detach(t); assert t2==t and all(n for _,n,_,_ in c),('a reference outside the notes would have to come out',t,c)
    doubts+=[(where,*x) for x in q]
    for at,n in marks:
        label,r,full=N[n]; used.append(n); k=(n,used.count(n)); r=parse(RIGHT[k])[0] if k in RIGHT else r
        if r: c.append([at,0,label,r])
    c.sort(key=lambda x:x[0]); return dict(pg=pg,t=t,c=c)
def join(P):
    """paragraphs that begin with “\\j” go to the end of the one before them"""
    out=[]
    for p in P:
        if not p['t'].startswith('\\j'): out.append(p); continue
        q=out[-1]; k=len(q['t'])+1-2; q['t']+=' '+p['t'][2:]; q['c']+=[[a+k,n,l,r] for a,n,l,r in p['c']]
    return out
def contents(s):
    """printed table of contents: [(title, page)]"""
    return [(clean(a),int(p)) for a,p in re.findall(r"<a href='#chap\d+'><abbr[^>]*>[IVXL]+\.</abbr>\s*(<span class='sc'>.*?</span>)</a>\s*\.+\s*(\d+)</p>",s,re.S)]
def build():
    s=open(HTM,encoding='utf8').read(); N=notes(s); toc=contents(s); used=[]; doubts=[]; chs=[]; page=0; done.clear()
    heads=list(re.finditer(r"<h3 id='chap(\d+)' class='c007'>(.*?)</h3>",s,re.S)); assert len(heads)==len(toc)==73
    for i,h in enumerate(heads):
        no=int(h[1]); assert no==i+1 and re.search(rf'[—-]{no}$',clean(h[2]))
        page=int(re.findall(r"id='Page_(\d+)'",s[:h.start()])[-1]); body=s[h.end():]; body=body[:re.search(r'<h[23] ',body).start()]; blocks=[]; rest=body
        for m in re.finditer(r"<a id='Page_(\d+)'></a>|<div class='ic002'>.*?</div>|<div class='linegroup'>(.*?)</div>\s*</div>\s*</div>|<p class='c0(?:04|06|10)'>(.*?)</p>",body,re.S):
            rest=rest.replace(m[0],'',1)
            if m[1]: page=int(m[1]); continue
            if m[2] is None and m[3] is None: continue # a caption
            raw=m[3] if m[2] is None else LINE.join(re.findall(r"<div class='line[^']*'>(.*?)</div>",m[2]+'</div>',re.S))
            own=re.match(r"\s*<a id='Page_(\d+)'",raw); start=int(own[1]) if own else page
            for x in re.findall(r"id='Page_(\d+)'",raw): page=int(x)
            if m[2] is not None and blocks and re.search(r'[:,]”?—\s*$',blocks[-1][0]): blocks[-1][0]+=raw # “The psalmist says:—” and the poem are one sentence
            else: blocks.append([raw,start])
        assert not clean(rest),('text left over',clean(rest)[:200])
        chs.append(dict(no=str(no),title=toc[i][0],paras=join([paragraph(raw,pg,N,used,doubts,no) for raw,pg in blocks])))
    wrong=[(a,done.count(a)) for a,_,_ in MENDS if done.count(a)!=1]; assert not wrong,('a mend must fit exactly once',wrong)
    return dict(**META,chapters=chs),N,used,doubts,toc,[clean(h[2]) for h in heads]
# ---- checks
def plain():
    """the plain-text file by itself: chapter -> text with each note put back at its mark (as ⟦note⟧), pictures and note lists gone"""
    s=open(TXT,encoding='utf8').read(); s=s[:s.index('\n                                APPENDIX')]
    H=list(re.finditer(r'^ +(\S.*(?:\n +\S.*)?)[—-](\d+)\n',s,re.M)); H=[h for h in H if h[1].upper()==h[1]]; assert [int(h[2]) for h in H]==list(range(1,74)),[h[2] for h in H]
    out=[]
    for i,h in enumerate(H):
        b=s[h.end():H[i+1].start() if i<72 else len(s)]; b=re.sub(r'\[Illustration.*?\]','',b,flags=re.S)
        t,*tail=re.split(r'\n(?=Footnote \d+:\n)',b,maxsplit=1); assert tail # the notes of a chapter stand at its end; what follows them is the title page of the next section
        foot={int(n):re.sub(r'\s+',' ',x).strip() for n,x in re.findall(r'^Footnote (\d+):\n\n((?:  \S.*\n)+)',tail[0],re.M)}
        out.append((re.sub(r'(?<!\w)_|_(?!\w)|=','',t),{n:note_mend(n,x) for n,x in foot.items()}))
    for a,b in CAPITALS+[m[:2] for m in MENDS]: # the same mends, each once, whatever the line breaks and the marks of notes between the words
        rx=re.compile((r'\s+' if b.startswith('\\j') else '')+r'\s+'.join(re.escape(w).replace('’',"['’]") for w in a.split() if w!='/')); n=[len(rx.findall(t)) for t,_ in out]; assert sum(n)==1,('a mend must fit the plain text exactly once',a,n)
        k=n.index(1); new=' '+b[2:] if b.startswith('\\j') else b.replace(' / ','\n'); out[k]=(rx.sub(lambda m:new,out[k][0]),out[k][1])
    return out
def second(label):
    """a second, separate reading of a reference: set of verses"""
    V=set(); b=c=None
    label=re.sub(r'\(margin\)|,? ?Rev\. Ver\.|, R\. V\.|^See ','',label).strip(' .')
    for part in re.split(r';|(?<=\d)\. (?=\d+:)',label):
        part=part.strip(' .'); m=re.match(r'((?:[123] )?[A-Z][a-z]+)\.? (?=\d)',part)
        if m: b=book_of(m[1]); part=part[m.end():]; assert b is not None,label
        elif not part: continue
        part=re.sub(r'^chapters? ','',part); ch=BOOKS[b][1]
        if len(ch)==1: part='1:'+part
        if ':' not in part:
            for x in part.split(', '):
                a,*z=map(int,x.split('-')); 
                for q in range(a,(z or [a])[0]+1): V|=set(range(START[b][q-1],START[b][q-1]+ch[q-1]))
        else:
            c,vs=part.split(':'); c=int(c)
            for x in vs.split(','):
                a,*z=map(int,x.strip().split('-')); e=(z or [a])[0]; assert a<=e<=ch[c-1],label
                V|=set(range(START[b][c-1]+a-1,START[b][c-1]+e))
    return V
def check(book,N,used,toc,heads):
    sq=lambda x:re.sub(r'\s+','',x.replace("'",'’').replace('--','—').replace(' / ',''))
    P=plain(); bad=0; W=0; extra=set()
    for ch,(t,foot) in zip(book['chapters'],P):
        mine=sq(''.join(p['t'] for p in ch['paras'])); theirs=sq(re.sub(r'\[\d+\]','',t)); W+=len(mine)
        for op,a,b,c,d in difflib.SequenceMatcher(None,mine,theirs,False).get_opcodes() if mine!=theirs else ():
            if op!='equal': bad+=1; print('  text differs, chapter',ch['no'],repr(mine[max(0,a-30):b+15]),'<>',repr(theirs[max(0,c-30):d+15]))
        cut=lambda L:{sum(map(len,L[:i])) for i in range(len(L))}; mp=cut([sq(p['t']) for p in ch['paras']]); tp=cut([x for x in (sq(re.sub(r'\[\d+\]','',x)) for x in re.split(r'\n\s*\n',t)) if x]); extra|={(ch['no'],theirs[x:x+24]) for x in tp-mp}
        if mp-tp: bad+=1; print('  paragraph begins where the plain text has none, chapter',ch['no'],[mine[x:x+30] for x in mp-tp])
        m2=sq(''.join(attach(p['t'],[[a,n,f'⟦{l}⟧',r] for a,n,l,r in p['c']]) for p in ch['paras'])); r=set()
        def put(m):
            f=_words.sub('',foot[int(m[1])]).strip(); r.add(int(m[1])); return f'⟦{f}⟧' if parse(f)[0] else ''
        t2=sq(re.sub(r'\[(\d+)\]',put,t))
        if m2.lower()!=t2.lower(): bad+=1; k=next((i for i,(x,y) in enumerate(zip(m2.lower(),t2.lower())) if x!=y),0); print('  notes differ, chapter',ch['no'],m2[max(0,k-60):k+60],'<>',t2[max(0,k-60):k+60])
        if set(foot)!=r: print('  notes without a mark, chapter',ch['no'],set(foot)-r)
    print(f'1. text with {len(MENDS)} mends and {len(NOTE_MENDS)} mended notes, made on both sides, against {TXT.split("/")[-1]}: {W} characters without spaces, {bad} differences; {len(extra)} blocks of poetry stand inside a paragraph',sorted(extra,key=lambda x:int(x[0])))
    seen=[p['pg'] for c in book['chapters'] for p in c['paras']]; s=open(HTM,encoding='utf8').read(); a=[int(x) for x in re.findall(r"id='Page_(\d+)'",s)]
    off=[(c['title'],c['paras'][0]['pg'],p) for c,(_,p) in zip(book['chapters'],toc) if c['paras'][0]['pg']!=p]
    print('2. pages never go back:',seen==sorted(seen),'| first page unlike the table of contents:',off,'| pages without a number in the source:',[x for x in range(33,757) if x not in a],'| pages on which no paragraph begins:',[x for x in range(33,757) if x in a and x not in seen])
    print('   title unlike heading:',[(t,h) for (t,_),h in zip(toc,heads) if t.upper()!=re.sub(r'[—-]\d+$','',h).upper()])
    diff=[(n,l) for n,(l,r,_) in N.items() if r and second(l)!={v for a,b in r for v in range(a,b+1)}]
    print(f'3. second reading of {sum(bool(r) for _,r,_ in N.values())} notes: {len(diff)} differences',diff)
    print('   notes with words:',*[f'\n     {n}. {f}  ->  {l if r else "(dropped)"}' for n,(l,r,f) in N.items() if not r or l!=f])
    assert not bad and not diff,'the text and the plain-text file must agree but for the listed mends'
    print('   marks',len(used),'of notes',len(set(used)),'| notes never marked',sorted(set(N)-set(used)))
STOP=set('the and of to that in he shall unto for his a they be is him not them it with all i my thou thy was which me but as have from thee will when are this their ye who you your had on were by upon so then there out up lord god said came come went also into her she if or no before made one now man men may did do our we us an at what hath am let these those behold things every more than after own saying say saith'.split())
def refs(book):
    B=gzip.open(DATA+'/text.gz','rt',encoding='utf8').read().split('\n'); st=lambda x:{re.sub(r'(ings?|eth|est|ed|es|s|ly|e)$','',w) for w in re.findall(r'[a-z]+',x.lower().replace('’s','')) if w not in STOP and len(w)>2}
    out=[]
    for ch in book['chapters']:
        for p in ch['paras']:
            for at,n,label,r in p['c']:
                verse=' '.join(B[v] for a,b in r for v in range(a,b+1)); before=p['t'][:at] if not n else p['t'][:at+n]; m=re.findall(r'.*?(?:[.!?][”’]*(?=\s|$)|$)',before); m=[x for x in m if x.strip()]; sent=' '.join(m[-1:]) or p['t'][:200]
                out.append((ch['no'],p['pg'],label,r,sent.strip(),p['t'][at+n:at+n+120],B[r[0][0]],len(st(sent)&st(verse)),n))
    return out
if __name__=='__main__':
    book,N,used,doubts,toc,heads=build(); save(book)
    if doubts: print('  doubts',*doubts,sep='\n    ')
    if '--check' in sys.argv: check(book,N,used,toc,heads)
    if '--refs' in sys.argv:
        for c,pg,l,r,sent,after,v,k,n in refs(book):
            if not k: print(f'[{c} p{pg}] {l} | …{sent[-230:]} ^ {after[:60]} || {place(r[0][0])}: {v[:170]}')
