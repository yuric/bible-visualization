"""The Great Controversy (1911), from the TEI edition of Project Gutenberg.   python3 gc.py [--check | --notes]
--check  compares cache/GC.json letter by letter with the plain-text edition and tests notes, pages and quotation marks (with --mends: prints every place mended)
--notes  prints every printed note and what was made of it"""
import re,sys
from common import *
ID='GC'; TEI=f'{SRC}/GC/tei/25833-tei/25833-tei.tei'; TXT=f'{SRC}/GC/25833-0.txt'
META=dict(title='The Great Controversy',short='Great Controversy',year=1888,edition='1911',source='https://www.gutenberg.org/ebooks/25833')
N='\ue000' # stands for a printed note while the text is worked on
# slips of the TEI file without which it can not be read rightly; these are what the plain-text edition differs in (or shares, for the two notes): (as it stands, as it must be, reason)
READ=[('<q>"received not','<q>received not','a second quotation mark'),
      ('and not God,</q> he continued;\n<q>I shall','and not God,</q> he continued;\n<q rend="pre">I shall','the quotation goes on in the next paragraph'),('<q rend="pre">Yet I am but a mere man','<q>Yet I am but a mere man','this one ends here'),
      ('1 Cor. 15: 23','1 Cor. 15:23','a space'),
      ('Rom. 8:38, 39, 87.','Rom. 8:38, 39, 37.','all 5 scans p. 350'),
      ('>Cor. 12:2-4 (margin)','>2 Cor. 12:2-4 (margin)','scans B, G p. 471')]
# The whole text was compared word by word with five scans of archive.org, all of the 1911 edition (“Copyright 1888, 1907, 1911”; none prints the year it was printed in):
#   A controversychrist00whit, B greatcontroversy00whit (1917 or later: its title page names “Prophets and Kings”), C greatcontrovers00whitgoog (names no later book, the oldest of them), D greatcontroversy0000elle_a7z8, E greatcontroversy0000elle_i9x0 (as B)
#   G: the page pictures from which Gutenberg made its text (gutenberg.org/files/25833/25833-page-images), also 1911, seen for the places named
# Gutenberg follows the older state of these plates (“Ben-Israel” p. 363 with A, C, D, where B and E have “Ben-Ezra”; “Rev. 16:17, 18” p. 636, where A, B, D, E have only 17). It has no wording of a later edition, so there is no table EARLY here.
PB=lambda n:f'<pb n="{n}"/><anchor id="Pg{n}"/>'
JOIN=lambda a,n,b:(f'{a}\n</p>\n\n{PB(n)}\n\n<p>\n{b}',f'{a}\n{PB(n)}\n{b}',f'no new paragraph: no indent at the top of p. {int(n)}, last line before it is full; scans A, B, C'+(', G' if n=='044' else ''))
SPLIT=lambda a,n,b:(f'{a}\n{PB(n)}\n{b}',f'{a}\n</p>\n\n{PB(n)}\n\n<p>\n{b}',f'new paragraph: indent at the top of p. {int(n)}; scans A, B, C')
NOTE=lambda a,n,b,p:(a+b,f'{a}<note place="foot">{n}</note>{b}',f'the note mark is printed a second time, left out by Gutenberg; scans {p}')
MEND=[ # (as it stands, as it must be, reason); each fits exactly once
      # words
      ('once endeavoured to form','once endeavored to form','all 5 scans p. 50; so everywhere else in the book'),
      ('They were at last determined to seek','Some at last determined to seek','all 5 scans and G p. 290'),
      ('Their view\nfound place','Their views\nfound place','scans A, B, D, E, G p. 441'),
      ('science and of religious worship','and of religious worship','“con-/science” divided between two pages and typed twice; all 5 scans p. 564, 565'),
      ('in anticipation\nthat in reality','in anticipation\nthan in reality','misprint of the older printings (A, C, D, G p. 622), put right in the later ones (B, E) and right in the edition of 1888'),
      ('declares: <q>Thou are','declares: <q>Thou art','misprint of A, B, D, G p. 627, put right in E and right in the edition of 1888; Rev. 16:5'),
      ('judge\nangel?</q>','judge\nangels?</q>','scans A, B, C, E p. 661; 1 Cor. 6:3'),
      # capitals
      ('These reformers were, however','These Reformers were, however','all 5 scans p. 242'),
      ('reproach.... <emph>apostasy, apostasy','reproach.... <emph>Apostasy, apostasy','all 5 scans p. 388'),
      ('in a\nState.</q> The same pope','in a\nstate.</q> The same pope','all 5 scans p. 564'),
      # signs
      ('with approval, A voice','with approval. A voice','all 5 scans p. 41'),
      ('Now, the work of corruption','Now the work of corruption','all 5 scans p. 49'),
      ('and persecution, I have retired','and persecution. I have retired','all 5 scans p. 101'),
      ('my face at Prague:','my face at Prague;','all 5 scans p. 105'),
      ('of their persecution; in the darkest','of their persecution, in the darkest','all 5 scans p. 119'),
      ('assurance of divine favor,</q>','assurance of divine favor.</q>','all 5 scans p. 123'),
      ('but a sword,</q><note','but a sword.</q><note','all 5 scans p. 126'),
      ('tell it to you.... God','tell it to you:... God','all 5 scans p. 152'),
      ('efforts failed; Luther','efforts failed. Luther','all 5 scans p. 153'),
      ('present in that council\nimpressing','present in that council,\nimpressing','all 5 scans p. 161'),
      ('he proposed, to adopt','he proposed to adopt','all 5 scans p. 177'),
      ('<q>I thank God, no,</q>','<q>I thank God, no.</q>','all 5 scans p. 255'),
      ('</emph> to be saved;','</emph> to be saved,','all 5 scans p. 261'),
      ('and the effect <q>quietness','and the effect, <q>quietness','all 5 scans p. 278'),
      ('fall from heaven</q><note','fall from heaven.</q><note','all 5 scans p. 333'),
      ('Said the Saviour: <q>By','Said the Saviour, <q>By','all 5 scans p. 481'),
      ('Christ in the Revelation\nlooking','Christ in the Revelation,\nlooking','all 5 scans p. 490'),
      ('of the law,</q> it is the outworking','of the law;</q> it is the outworking','all 5 scans p. 493'),
      ('secret chambers,</q><note','secret chambers;</q><note','4 scans p. 525'),
      ('and benevolence:\nand since','and benevolence;\nand since','all 5 scans p. 525'),
      ('dejected: but as','dejected; but as','all 5 scans p. 663'),
      ('to war against God:\nthe purity','to war against God;\nthe purity','all 5 scans p. 670'),
      ('fruit of them, They','fruit of them. They','all 5 scans p. 675'),
      # paragraphs
      JOIN('a traitor.','044','Judas was accepted'),JOIN('as a Reformer.','081','Men of learning'),JOIN('of scorn.','274','The law of God'),
      JOIN('rather than life.','404','Those who had based'),JOIN('words like these.','607','In amazement they hear'),
      SPLIT('upon his mission.','359','While Wolff accepted'),SPLIT('of her characteristics.','384','A Roman Catholic work'),
      # notes
      ('>Gen. 3:2.<','>Gen. 3:2-5.<','all 5 scans and the book’s own index p. 532; in G the 5 is a blot'),
      ('>Isa.\n51.11-16.','>Isa.\n51:11-16.','all 5 scans p. 633'),
      ('>Isa. 9.5.','>Isa. 9:5.','scans A, B, E p. 642'),
      NOTE('father of the\nfaithful.','Gen. 22:9, 16-18.',' There, the flames','A, C, D, E p. 18'),
      NOTE('gospel to the poor.','Acts 10:38; Luke 4:18; Matt. 11:5.',' To all classes','A, C, D, E p. 20'),
      NOTE('and so shall we ever be with the Lord.</q>','1 Thess. 4:16, 17.','\n</p>','A, B, D, E, G p. 322'),
      NOTE('from the foundation\nof the world.</q>','Matt. 25:31-34.',' We have seen by','A, B, D, E, G p. 322')]
# “Ibid.” that does not mean the note just before it but an earlier note of the same page (or one next to it): end of her sentence -> the verse she quotes there
IBID=[('on His people, and on His dwelling-place.”','2 Chron. 36:15'),('they shall gather together His elect.”','Matt. 24:31'),('shall be forgiven their iniquity.”','Isa. 33:24'),
      ('a royal diadem in the hand of thy God.”','Isa. 62:3'),('and joy in My people.”','Isa. 65:19')]
# a note is about a history book or a paper when it begins like this; anything else that is no Bible reference stops the program
HISTORY=re.compile(r'''(?:See Appendix\. )?(?:See (?:also )?)?(?:Idem\b|Milman|Tertullian|Cardinal Wiseman|Wylie|D’Aubigné|Sears|Lewis|Neander|Vaughan|Foxe|Fuller|Bonnechose|Lenfant|Gillett|Gieseler|Hagenbach|Martyn|Brandt|Anderson|Latimer|“Works of Hugh Latimer|Laing|Whitehead|Wesley’s Works|McClintock|Scott|Blackwood|White, (?:Henry|J\.)|Lacretelle|Thiers|Alison|Journal of Paris|Félice|Bancroft|Palfrey|Brown|Neal|Congressional Documents|Taylor|Baxter|Lyell|Encyclopaedia|Devens|“The Essex Antiquarian|Gordon|Thomas|Letter by Dr|Bliss|Reed|“The Old Countryman|Litch|“Travels and Adventures|Wolff|“Journal of the Rev|Adams|Gaussen|Congregational Journal|Dr\. Challoner|Hopkins|Guthrie|Robinson|Gavezzi|“The Healthy Christian|Second Advent Library|The Advent Herald|Sermon on “The Bible|Andrews|Townsend|The Dublin Nation|Speech delivered|Elliott|Waffle|Tuberville|“Plain Talk|Tyndale|Commentary on the New Testament|Petavel|Luther’s “Exposition|Mosheim|Strong|Cox|West|Morer|Heylyn|Roger de Hoveden|“?Church History of Ethiopia|Dowling)''')
SMALL={'Of','The','In','And','A','An'}
LIGATURE=str.maketrans({'æ':'ae','œ':'oe','Æ':'Ae','Œ':'Oe'}) # Cæsarea, Œcolampadius: letters joined by the printer
def heading(h):
    m=re.match(r'(?:(\d+)\. )?(.*?)(\.?)(”?)$',h); w=m[2].split(' '); return m[1] or '',' '.join(x.lower() if i and x in SMALL else x for i,x in enumerate(w))+m[4]
def quotes(p):
    """<q> -> typographic marks: double outside, single inside; rend="pre" is a quotation that goes on in the next paragraph and has no mark at its end"""
    st=[]
    def f(m):
        if m[0]=='</q>': return st.pop()
        k=len(st)%2; st.append('' if 'pre' in m[0] else '”’'[k]); return '“‘'[k]
    p=re.sub(r'<q\b[^>]*>|</q>',f,p); assert not st; return p
def read_note(n,ctx,ibid,before):
    """one printed note -> (kind, label, ranges, ctx, words dropped); kinds: bible, ibid, history, appendix"""
    if n=='Ibid.':
        own=[v for e,v in IBID if before.endswith(e)]
        if own: return 'ibid',n,parse(own[0])[0],ctx,''
        assert ibid,'Ibid. without a note before it'
        return ('ibid',n,ibid[1],ibid[2],'') if ibid[0]=='bible' else ('history',n,None,ctx,'')
    if re.fullmatch(r'(?:A\.D\. 321; s|S)ee Appendix\.',n): return 'appendix',n,None,ctx,''
    if HISTORY.match(n): return 'history',n,None,ctx,''
    s=re.sub(r'(?<=\d)\.(?=\d)',':',n) # “Isa. 51.11-16”: a point printed for the colon
    first=re.match(r'\d+:\d+',s); runs=[(0,first.end())] if first else []; runs=[m.span() for m in LABEL.finditer(s)] if not first else [(0,len(s))]
    if not runs: raise SystemExit(f'note not understood: {n}')
    R=[]
    for a,z in runs:
        r,ctx,_=parse(s[a:z],ctx)
        if not r or None in r: raise SystemExit(f'no such place: {n}')
        R+=r
    label='; '.join(n[a:z] for a,z in runs); rest=(n[:runs[0][0]]+' … '.join(n[runs[i][1]:runs[i+1][0]] for i in range(len(runs)-1))+n[runs[-1][1]:]).strip()
    if len(runs)==1 and rest=='.': label=n; rest=''
    return 'bible',label,R,ctx,rest
DOUBT='example of my ancestors,”' # an “Ibid.” after two notes, which by its words belongs to the first of them: it stays as it is, without the book written out
def meant(n,last):
    """“Ibid.” and “Idem, p. 5.” written out: last = the note before, already written out. “Idem, ch. 7.” after “D’Aubigné, b. 7, ch. 6.” is D’Aubigné, b. 7, ch. 7"""
    if n=='Ibid.': return last
    m=re.fullmatch(r'(?:See )?Idem, ((?:Vol|b|ch|pp?|par)\.).*',n); assert m,n
    k=m[1].replace('pp','p'); at=re.search(r',[”’]? (?='+re.escape(k).replace('p\\.',r'pp?\.')+')',last); assert at,(n,last)
    return last[:at.end()]+n[m.start(1):]
def build(mended=True):
    """the whole book; mended=False: as Gutenberg has it, only for the comparison with the plain text"""
    s=open(TEI,encoding='utf8').read().translate(LIGATURE)
    for a,b,_ in READ+MEND*mended: assert s.count(a)==1,('a mend must fit exactly once',s.count(a),a); s=s.replace(a,b)
    s=s[s.index('<head>Introduction.</head>'):s.index('<head>Appendix.</head>')]; s=re.sub(r'<figure\b.*?</figure>','',s,flags=re.S)
    chs=[]; log=[]; page=0; ctx=None; ibid=None; book=None
    for m in re.finditer(r'<head>(.*?)</head>|<pb n="([^"]+)"\s*/>|<p\b[^>]*>(.*?)</p>|<ab>(.*?)</ab>',s,re.S):
        if m[1] is not None: no,title=heading(clean(quotes(m[1]))); chs.append(dict(no=no,title=title,paras=[])); ctx=None; continue
        if m[2]: page=int(m[2]) if m[2].isdigit() else 0; continue
        P=chs[-1]['paras']
        if m[4]: # her initials under the introduction close its last paragraph
            P[-1]['t']+=' '+clean(m[4]); continue
        raw=m[3]; own=re.match(r'\s*<pb n="([^"]+)"',raw); start=page
        for x in re.finditer(r'<pb n="([^"]+)"',raw):
            page=int(x[1]) if x[1].isdigit() else 0
            if own: start=page; own=None
        notes=[]; at=start
        for x in re.finditer(r'<pb n="([^"]+)"|<note\b[^>]*>(.*?)</note>',raw,re.S):
            if x[1]: at=int(x[1]) if x[1].isdigit() else 0
            else: notes.append((clean(quotes(x[2])),at))
        t=clean(quotes(re.sub(r'\s*<note\b[^>]*>.*?</note>',N,raw,flags=re.S)))
        if not t: continue
        assert t.count(N)==len(notes)
        t,refs,_,doubts=detach(t,ctx); t,refs=tidy(t,refs); keep=[]
        assert all(w.startswith('rom ') for _,w in doubts),doubts # “from 1840” is read as Romans by common.py
        hist=[]; items=sorted([(r[0],1,r) for r in refs]+[(x.start(),0,None) for x in re.finditer(N,t)],key=lambda x:x[:2]); k=0
        for pos,_,r in items:
            p=pos-t.count(N,0,pos)
            if r: 
                assert not(r[1] and pos and t[pos-1].isalpha()),r; a,ctx,_=parse(r[2].strip(' ()'),ctx); assert a==r[3],r; keep.append([p,*r[1:]]); log.append(dict(ch=len(chs)-1,p=len(P),pos=p,kind='text',note=r[2],label=r[2],len=r[1],R=a,rest='')); continue
            n,at=notes[k]; k+=1; kind,label,R,ctx,rest=read_note(n,ctx,ibid,t[:pos].replace(N,''))
            log.append(dict(ch=len(chs)-1,p=len(P),pos=p,kind=kind,note=n,label=label,len=0,R=R,rest=rest,pg=at))
            if R: keep.append([p,0,label,R])
            if kind=='bible': ibid=('bible',R,ctx)
            elif kind=='history':
                ibid=('history',); own=re.sub(r'^See Appendix\. | See also Appendix\.$','',n); again=re.match(r'Ibid|(?:See )?Idem',own)
                book=meant(own,book) if again else re.sub(r'^See (?:also )?','',own); hist.append([p,f'{own} ({book.rstrip(".")})' if again and not t[:pos].replace(N,'').endswith(DOUBT) else own])
        P.append(dict(pg=start,t=t.replace(N,''),c=keep,**(dict(n=hist) if hist else {}))) # n: the notes that name a book of history or a paper
    return dict(id=ID,**META,chapters=chs),log

def plain():
    """the plain-text edition: {chapter number: [paragraph]} with its footnote marks “(12)”, and the footnotes; pictures and captions left out"""
    s=open(TXT,encoding='utf8').read().translate(LIGATURE).replace('\ufeff','').replace('\r',''); a=s.index('\nINTRODUCTION.\n'); z=s.index('\nAPPENDIX.\n'); f=s[s.index('\nFOOTNOTES\n'):s.index('***END OF')].replace('_','')
    notes={int(m[1]):re.sub(r'\s+',' ',m[2]).strip() for m in re.finditer(r'(?ms)^ {1,4}(\d+) (.*?)(?=\n\n|\Z)',f)}; out={}; no=None
    for b in re.split(r'\n\s*\n',s[a:z]):
        b=b.strip('\n')
        if not b.strip(): continue
        h=re.fullmatch(r'(?:(\d+)\. )?[“”A-Z’ ,.?]+',b)
        if h and (h[1] or b=='INTRODUCTION.'): no=h[1] or ''; out[no]=[]; continue
        if b.lstrip().startswith('[') or all(l.startswith('  ') for l in b.split('\n')) or b.startswith('Luther at the Wartburg.  “'): continue
        b=re.sub(r'\s+',' ',b).strip().replace('_',''); b=re.sub(r'([“‘’”]) (?=[“‘’”])',lambda m:m[1] if m.string[m.end()] in ('“‘' if m[1] in '“‘' else '’”') else m[0],b); b=re.sub(r'\s*—\s*','—',b)
        if b=='E. G. W.': out[no][-1]+=' '+b
        else: out[no].append(b)
    return out,notes
def pieces(ch,by,i):
    """a chapter as a row of words, notes and paragraph signs"""
    out=[]
    for j,p in enumerate(ch['paras']):
        out.append('¶'); at=0
        for x in by.get((i,j),[]):
            if x['kind']!='text': out+=p['t'][at:x['pos']].split()+[f'[{x["note"]}]']; at=x['pos']
        out+=p['t'][at:].split()
    return out
def index(log):
    by={}
    for x in log: by.setdefault((x['ch'],x['p']),[]).append(x)
    return by
def check():
    import difflib
    B,log=build(); J=json.load(open(f'{CACHE}/{ID}.json',encoding='utf8')); assert json.loads(json.dumps(B))==J,'cache/GC.json is not what gc.py makes now'
    raw,rawlog=build(mended=False); by=index(rawlog)
    P,F=plain(); n=0; bad=0; W=lambda t:re.findall(r'\w+(?:[’-]\w+)*',t)
    total=0
    for i,ch in enumerate(raw['chapters']):
        a=[]
        for j,p in enumerate(ch['paras']): # the paragraph as the plain text prints it: her own printed references back in their places, a number for every note
            t='';at=0
            for x in by.get((i,j),[]):
                t+=p['t'][at:x['pos']]; at=x['pos']
                if x['kind']!='text': n+=1; t+=f'({n})'; bad+=F.get(n)!=x['note'] and (print('NOTE',n,F.get(n),'|',x['note']) or 1)
                elif not x['len']: t+=' '+x['note']
            a.append(t+p['t'][at:])
        b=P[ch['no']]; total+=sum(len(W(t)) for t in b)
        if len(a)!=len(b): bad+=1; print('PARAGRAPHS',ch['title'],len(a),len(b))
        for j,(x,y) in enumerate(zip(a,b)):
            x=x.replace('’ ’','’’')
            if x!=y:
                for o,q,r,s,u in difflib.SequenceMatcher(None,x,y,False).get_opcodes():
                    if o!='equal': bad+=1; print(f'DIFFERS {ch["no"]}:{j+1} here …{x[max(0,q-30):r+30]!r} plain text …{y[max(0,s-30):u+30]!r}')
    print(f'{len(J["chapters"])} chapters, {total} words and {n} notes of the plain text compared, {bad} differences ({len(READ)} are expected: what READ mends)')
    k=0; mine=index(log) # the finished text against that one: nothing may differ but the places of MEND, one difference for each
    for i,(x,y) in enumerate(zip(raw['chapters'],J['chapters'])):
        x=pieces(x,by,i); y=pieces(y,mine,i)
        for o,q,r,s,u in difflib.SequenceMatcher(None,x,y,False).get_opcodes():
            if o!='equal': k+=1; '--mends' in sys.argv and print(f'  {J["chapters"][i]["no"]}: {" ".join(x[max(0,q-2):r+2])}  =>  {" ".join(y[max(0,s-2):u+2])}')
    print(f'{k} places mended after the scans, {len(MEND)} in the table'); wrong=bad!=len(READ) or k!=len(MEND)
    for ch in J['chapters']: # quotation marks: pairs close, single stand inside double, an open quotation goes on in the next paragraph
        T=[p['t'] for p in ch['paras']]
        for j,t in enumerate(T):
            st=[]
            for m in re.finditer(r'[“”]|‘|’(?!\w)',t):
                c=m[0]
                if c in '“‘':
                    if (c=='‘')!=(len(st)%2==1): print('QUOTES nested',ch['no'],j+1,t[max(0,m.start()-40):m.end()+30])
                    st.append(c)
                elif c=='”':
                    if st[-1:]==['“']: st.pop()
                    else: print('QUOTES closing',ch['no'],j+1,t[max(0,m.start()-40):m.end()+30])
                elif st[-1:]==['‘']: st.pop()
            if st and (st!=['“'] or j+1==len(T) or T[j+1][0]!='“'): print('QUOTES open',ch['no'],j+1,t[:60],'…',t[-40:])
    seen={x['pg'] for x in log if x['kind']!='text'}; s=open(TEI,encoding='utf8').read(); pb=[int(x) for x in re.findall(r'<pb n="(\d+)"',s[:s.index('<head>Appendix.</head>')])]
    print('page marks',pb[0],'to',pb[-1],'none missing' if pb==list(range(pb[0],pb[-1]+1)) else ('MISSING OR TWICE',sorted(set(range(pb[0],pb[-1]+1))-set(pb))))
    # the editors' own index of Scripture references: reference and page, a witness that knows nothing of this program
    I=s[s.index('<head>Index of Scripture References.</head>'):s.index('<head>General Index.</head>')]; idx=set(); book=None; odd=[]
    for t in re.findall(r'<p>(.*?)</p>',I,re.S):
        t=re.sub(r'\s+',' ',re.sub(r'<(?:pb|anchor)[^>]*>|<ref target="Pg\d+">(\d+)</ref>',lambda m:'@'+m[1] if m[1] else '',t)).strip()
        if not t: continue
        if '@' not in t: book=re.sub(r'^(I+) ',lambda m:f'{len(m[1])} ',t).lower(); continue
        for e in filter(str.strip,t.split('<lb/>')):
            e=re.sub(r'; (\d+), (?=@)',r'; @\1, ',e) # “4:18; 20, 327”: 20 is a page too
            m=re.match(r'\s*(.*?);? *((?:@\d+[,; ]*)+)$',e.strip())
            r=parse(f'{book} {m[1]}')[0] if m else []
            if not r or None in r: odd.append((book,e)); continue
            for pg in re.findall(r'@(\d+)',m[2]): idx.add((tuple(v for a in r for v in range(a[0],a[1]+1)),int(pg)))
    mine={}
    for x in log:
        if x['kind']=='bible' and x['pg']:
            g=[]
            for a in x['R']:
                k=place(a[0]).split(':')[0]
                if g and g[-1][0]==k: g[-1][1].extend(range(a[0],a[1]+1))
                else: g.append((k,list(range(a[0],a[1]+1))))
            for k,v in g: mine[tuple(v),x['pg']]=x['note']
    print(f'index of Scripture: {len(idx)} entries, {len(mine)} references of the notes, {len(set(mine)&idx)} the same in verse and page; index lines not read: {odd}')
    for k in sorted(set(mine)-idx): print('  not in the index:',mine[k],'page',k[1])
    for k in sorted(idx-set(mine)): print('  only in the index:',place(k[0][0]),'(+%d)'%(len(k[0])-1),'page',k[1])
    return wrong
def show_notes():
    B,log=build()
    for x in log: print(x['kind'],B['chapters'][x['ch']]['no'] or 'Intro',x['p']+1,x['note'],'->','; '.join(place(a) if a==b else f'{place(a)}-{place(b)}' for a,b in x['R'] or []),sep=' | ')
if __name__=='__main__':
    if '--check' in sys.argv: sys.exit(1 if check() else 0)
    elif '--notes' in sys.argv: show_notes()
    else:
        B,log=build(); save(B); k=lambda *a:sum(x['kind'] in a for x in log); print(f'  notes: {k("bible")} Bible, {k("ibid")} Ibid. of a Bible note, {k("history")} history books, {k("appendix")} appendix; {k("text")} references in her text')
