"""What each line of a page is, and which lines make a paragraph. Works on the merged readings; the settings file can overrule every line.

Kinds of lines
B body · V poetry (joined with " / ") · T subheading · N note at the foot of the page
out: H running head, title, page number, large type in pictures · M motto under a chapter title · C caption of a picture · J marks and junk"""
import re,collections,difflib
from vote import median
from common import BOOK
def rough(s):
    c=collections.Counter()
    for e,t in s['r'].items(): c[t]+=1 if e in 'at' else .9 if e=='v' else .5
    return c.most_common(1)[0][0] if c else ''
def key(t): return re.sub(r'[^a-z]','',t.lower().replace('1','l').replace('0','o'))
def alike(a,b,k=.72): a,b=key(a),key(b); return bool(a and b) and difflib.SequenceMatcher(None,a,b,False).ratio()>k
_font=_known=None
def _words():
    global _known
    if _known is None: import lexicon; _known=lexicon.Lexicon().known
    return _known
def units(w):
    """width of a word in a common book type of size 100"""
    global _font
    if _font is None:
        from PIL import ImageFont; _font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Times New Roman.ttf',100)
    return _font.getlength(w)
class L:
    """t rough text · x0 x1 y (middle) · xh x-height · slant · c size of the type from the width of the words · kind, why"""
    def __init__(s,d,p,manual_names=False):
        s.d=d; s.page=p; s.s=d['s']; s.e=d.get('e'); s.t=' '.join(rough(x) for x in s.s if len(x['r'])>1 or len(s.s)<3) or ' '.join(rough(x) for x in s.s); s.x0,s.y0,s.x1,s.y1=d['b']; s.y=d['a'][0]+d['a'][1]*(s.x0+s.x1)/2; s.kind='B'; s.why=''; s.own=' '.join(rough(x) for x in s.s if not x.get('only2')); i=d.get('i') or dict(x=0,i=0); s.xh=i['x']; s.slant=i['i']; s.hand=0
        s.k=None if manual_names else d.get('k')
        g=[(b[2]-b[0],units(t)) for x in s.s if not x.get('only2') for t in [rough(x)] for b in [x['b']] if len(re.sub(r'\W','',t))>1]; s.c=100*sum(a for a,_ in g)/sum(b for _,b in g) if g else 0
        s.engines={e for x in s.s for e in x['r'] if e in 'atvu'}; w=[x['b'] for x in s.s if not x.get('only2') and re.search(r'\w',rough(x))]; s.x0=min((b[0] for b in w),default=s.x0); s.x1=max((b[2] for b in w),default=s.x1)
        first=next((x for x in s.s if not x.get('only2') and re.search(r'\w',rough(x))),None); s.in0=s.x0
        if first is not None and len(s.s)>2 and s.xh:
            if s.x0+.7*s.xh<i.get('l',0)<first['b'][2]: s.x0=i['l'] # the picture has no ink so far left: an engine's box took in the line above
            t=re.sub(r'^[^\w"\'(]+','',rough(first)); wide=units(t)*s.c/100; w=lambda v:re.sub(r'\W','',v)
            spots=sum(bool(re.match(r'[^\w"\'(]',v) or len(v.split())>1 and w(v.split()[-1])==w(t)!='') for v in first['r'].values()); over=first['b'][2]-s.x0-wide
            if spots and over>(.8 if spots>1 and 2*spots>=len(first['r']) else 1.3)*s.xh and (len(w(t))>2 or 2*spots>=len(first['r'])): s.x0=round(first['b'][2]-wide) # a speck stands before the word
            q=s.s[0]
            if q is not first and sum(bool(re.fullmatch(r'\W*"\W*',v)) for v in q['r'].values())>=.6*len(q['r']) and 0<first['b'][0]-q['b'][0]<3*s.xh: s.x0=q['b'][0] # the line begins with a quotation mark
        for e in (s.e or [])+(s.k or []): n=e if e in (s.e or []) else e[:2]; s.x0=min(s.x0,n[0]-4); s.x1=max(s.x1,n[-1]+4) # dots and strokes are part of the line
    def __repr__(s): return f'{s.kind} {s.x0}-{s.x1} y{round(s.y)} x{s.xh} i{s.slant} {s.t}'+(f'  | {s.why}' if s.why else '')
def prepare(D,S=None):
    """pages with their lines; words inside a picture (settings "pictures": [[page, x0, y0, x1, y1, what], …]) are taken out first"""
    P=D['pages']; areas=collections.defaultdict(list)
    manual_names=bool(S and S.get('manual_name_blanks'))
    if S and S.get('pictures'):
        no,_=printed([dict(p,L=[L(l,p,manual_names) for l in p['lines'] if l['s']]) for p in P],S); leaf={v:k for k,v in no.items() if v}
        for page,x0,y0,x1,y1,*_ in S['pictures']: areas[leaf.get(page)].append((x0,y0,x1,y1))
    for p in P:
        for a in areas[p['n']]:
            for l in p['lines']:
                inside=lambda x:a[0]<=(x['b'][0]+x['b'][2])/2<=a[2] and a[1]<=(x['b'][1]+x['b'][3])/2<=a[3]
                for x in l['s']:
                    if inside(x) and (x['b'][0]<a[0]-25 or x['b'][2]>a[2]+25) and re.search('[A-Za-z]{2}',rough(x)): print(f'CHECK picture at {a[:2]}, leaf {p["n"]}: its edge cuts “{rough(x)}”; run “merge ID pictures”, or move the edge')
                k=len(l['s']); l['s']=[x for x in l['s'] if not inside(x)]
                if len(l['s'])<k: l['cut']=1
                if not [x for x in l['s'] if not x.get('only2')]: l['s']=[]
    for p in P: p['L']=sorted((L(l,p,manual_names) for l in p['lines'] if l['s']),key=lambda l:l.y); p['blank']=len(p['L'])<4
    return P
def printed(P,S):
    """leaf -> printed page number, from the numbers in the first and last lines; settings "page_of_leaf" {leaf: page} fixes a leaf and those after it"""
    see=collections.defaultdict(set)
    for p in P:
        for l in p['L'][:3]+p['L'][-3:]:
            for x in l.s:
                for t in x['r'].values():
                    m=re.fullmatch(r'\W*(\d{1,3})\W*',t.replace('O','0').replace('o','0').replace('I','1').replace('l','1'))
                    if m: see[p['n']].add(int(m[1]))
    fixed={int(k):v for k,v in S.get('page_of_leaf',{}).items()}; out={}; ns=[p['n'] for p in P]; votes=collections.defaultdict(list)
    for n in ns:
        for x in see[n]: votes[n-x].append(n)
    for n in ns:
        best=max(votes,key=lambda o:(sum(1/(1+abs(n-m)/3) for m in votes[o]),-abs(o)),default=None); out[n]=n-best if best is not None and n-best>0 else 0
    for n in sorted(fixed):
        for k in ns:
            if k>=n and not any(n<q<=k for q in fixed): out[k]=fixed[n]+k-n if fixed[n] else 0
    return out,see
def body(P):
    """x-height, line distance, paragraph indent and letter size of the ordinary text of the book"""
    G=[l for p in P for l in p['L'] if len(l.s)>6]; xh=median([l.xh for l in G],20); D=[]; I=[]
    for p in P:
        g=[l for l in p['L'] if len(l.s)>6 and abs(l.xh-xh)<.2*xh]
        for a,b in zip(g,g[1:]):
            D.append(b.y-a.y)
            if 1.2*xh<a.x0-b.x0<7*xh and b.y-a.y<3*xh and a.x1>b.x1-xh: I.append(a.x0-b.x0)
    return xh,median(D,2.6*xh),median(I,3*xh),median([l.c for l in G],60)
CAPS=lambda t:(lambda w:len(w)>3 and sum(c.isupper() for c in w)>.8*len(w))(re.sub(r'[^A-Za-z]','',t))
END=re.compile(r"""[.?!:;…—]['"”’)\]]*(?:\s*[^\sA-Za-z]{1,3}|\s*\b(?!(?i:he|i|a|in|it|if|as|at|by|we|so|no|to|is|on|or|my|do|an|of|be|go|oh|o|us|me|up|am)\b)\w{1,2}\b){0,2}\W*$|['"”’]\s*(?:[^\sA-Za-z]{1,3}\s*){0,2}$""") # a sentence ends here, perhaps with the number of a note
def role_lines(lines,selector):
    # A short line such as "Elder" can also appear inside another line.
    if selector.startswith('='):
        return [l for l in lines if l.t==selector[1:]]
    return [l for l in lines if selector in l.t]
def classify(P,S,titles,starts):
    """gives every line its kind. titles: running heads to expect; starts: pages on which a chapter begins"""
    X,pitch,ind,C=body(P)
    for p in P:
        for l in p['L']:
            if l.d.get('cut'): l.xh=X; l.slant=0; l.c=C
    S['_body']=dict(x=X,pitch=round(pitch,1),indent=ind,c=round(C,1)); heads=collections.Counter(); names=[t for t in titles if key(t)]; roles=collections.defaultdict(list)
    for r in S.get('roles',[]): roles[r[0]].append(r[1:])
    for p in P:
        for l in p['L'][:3]: heads[key(re.sub(r'\d','',l.t))]+=1
    common=[k for k,n in heads.items() if n>2 and len(k)>4]
    # A facsimile can contain several leaves bearing one printed page number.
    # A title (or a passage to omit) need only be found on one of those leaves.
    missing={}; found=set()
    for p in P:
        G=p['L']; H=p['h']
        for l in G:
            w=re.sub(r'\W','',l.own); two=len(l.engines&{'a','t'})+bool(l.engines&{'v','u'})
            if len(w)>5 and l.x1-l.x0<.25*X*len(w): l.kind='J'; l.why='far too narrow for its words'
            elif len(w)<2 and not re.fullmatch(r'\W*\d\W*',l.own) or two<2 and (len(w)<12 or p['blank'] or sum(_words()(x)==2 and len(x)>2 for x in re.findall('[A-Za-z]+',l.own))<.4*len(l.s)): l.kind='J'; l.why='read by one engine only' if len(w)>1 else 'marks'
            elif l.xh>1.3*X and l.c>(1.12 if len(l.s)<7 else 1.6)*C: l.kind='H'; l.why='large type'
            elif two<2 and any(m is not l and abs(m.y-l.y)<.66*pitch and len(m.engines&{'a','t'})+bool(m.engines&{'v','u'})>1 and min(l.x1,m.x1)-max(l.x0,m.x0)>.6*(l.x1-l.x0) for m in G): l.kind='J'; l.why='seen by one engine only, where another line stands'
        def rescue(kinds):
            """letters that touch a picture look large or small, and one engine may miss a line: a line that stands in the column of the text (left or right edge, line distance) belongs to it"""
            known=lambda l:sum(len(w)>3 and _words()(w)==2 for w in re.findall(r"[A-Za-z]+",l.own)); grown=True
            while grown:
                grown=False
                for l in G:
                    if l.kind not in kinds or l.slant>=10 or l.hand or l.why.endswith('where another line stands') or not(known(l) or len(re.sub(r'\W','',l.own))>(5 if l.kind=='H' else 2) and l.kind in 'HV'): continue
                    n=sum(m.kind=='B' and .9*pitch<abs(l.y-m.y)<1.1*pitch and (abs(l.x0-m.x0)<.35*ind or abs(l.x1-m.x1)<.25*ind) and (len(m.s)>1 or l.kind=='V') for m in G)
                    if n>(1 if l.kind=='J' else 0): l.kind='B'; l.why='in the column of the text'; grown=True
        rescue('HJ'); again=True
        while again: # a word or two that look large because of a speck, or that one engine only has read: the end of a line of text, or the short last line of a paragraph
            again=False; B=[m for m in G if m.kind=='B' and len(m.s)>3]
            for l in G:
                if l.kind not in 'HJ' or l.hand or l.slant>=10 or l.why.endswith('where another line stands') or len(l.s)>4 or not any(_words()(w) and (len(w)>1 or w in 'aIO') for w in re.findall('[A-Za-z]+',l.own)): continue
                both={('v' if e in 'vuVU' else e.lower())+('2' if e in 'ATVU' else '') for x in l.s for e in x['r'] if re.search('[A-Za-z]',x['r'][e])}
                if l.kind=='J' and len(both)<2 or len(re.sub(r'[^A-Za-z]','',l.own))<(1 if l.kind=='H' else 2): continue
                row=[m for m in B if abs(m.y-l.y)<.3*pitch and -.2*pitch<max(m.x0-l.x1,l.x0-m.x1)<1.6*pitch and m.c<1.12*C]
                up=max((m for m in B if m.y<l.y-.5*pitch),key=lambda m:m.y,default=None)
                last=up is not None and .85*pitch<l.y-up.y<1.15*pitch and up.x0-1.3*ind<l.x0<up.x0+.4*ind and up.x1-up.x0>.8*(max(m.x1 for m in B)-min(m.x0 for m in B)) and not END.search(up.t) and not CAPS(l.t)
                if row or last: l.kind='B'; l.why='the end of a line of text' if row else 'the short last line of a paragraph'; l.xh=X; l.c=C; again=True
        if S.get('notes') and S['notes']!='numbered through the chapter': # the last row of the page holds nothing but references: notes at the foot
            for _ in 1,2,3:
                g=[l for l in G if l.kind in 'BVCJH' and l.why!='head' and len(key(l.t))+len(re.sub(r'\D','',l.t))]; r=[l for l in g if l.y>g[-1].y-.45*pitch] if g else []; t=' '.join(l.own for l in sorted(r,key=lambda l:l.x0))
                left=[w for w in re.findall(r'[A-Za-z]{3,}',re.sub(r'(?i)based|margin|(?:[1-3IiLl]\s?)?'+BOOK,' ',re.sub(r'(?<=[\dIi])(?=[A-Z][a-z])',' ',t))) if w.lower() not in('and','see')]
                above=g[-len(r)-1] if len(g)>len(r) else None
                if not r or r[0].y<.5*H and not (above and r[0].y-above.y>1.25*pitch) or not re.search(r'[Bb]ased (?:up)?on|\d\s?[:.]\s?[\dIlO]|R\. ?V|[Mm]argin|^\W*\(?\d+\)?\W*$',t) or len(left)>len(t.split())/6 and not (min(l.xh for l in r)<.82*X and len(g)>len(r) and r[0].y-g[-len(r)-1].y>1.1*pitch and len(left)<5): break
                if re.fullmatch(r'\W*\d+\W*',t):
                    if above and r[0].y-above.y<1.02*pitch and r[0].x0<above.x0+ind and not re.search(r'\d\s?:\s?\d',above.own): break
                for l in r: l.kind='N'; l.why='note'
                if re.search(r'\d\s?:',t) and not (len(g)>len(r) and re.search(r'\d\s?:\s?\d',g[-len(r)-1].own) and len(g[-len(r)-1].s)<9): break
        g=[l for l in G if l.kind=='B']; no=p['no'] or 0
        if len(g)>3 and not g[-1].hand and len(g[-1].s)>1: # the number of the sheet, read as the last word of the page's last line
            l=g[-1]; a,z=l.s[-2:]; v=collections.Counter(re.sub(r'\W','',x) for x in z['r'].values()).most_common(1)[0][0]
            if re.fullmatch(r'\d{1,2}',v) and int(v)>1 and (no-1)/(int(v)-1) in(8,12,16,24,32) and z['b'][0]-a['b'][2]>1.6*X and re.search(r'[.?!]\W*$',rough(a)) and not z.get('only2'):
                n=L(dict(l.d,s=[z],b=z['b'],e=None,k=None),p); n.kind='H'; n.why='number of the sheet'; i=G.index(l); G[i]=L(dict(l.d,s=l.s[:-1],b=l.d['b'][:2]+[a['b'][2],l.d['b'][3]]),p); G.insert(i+1,n); g=[l for l in G if l.kind=='B']
        while g: # foot: page number, signature mark
            r=[l for l in g if l.y>g[-1].y-.45*pitch]; t=' '.join(l.own for l in r); above=g[-len(r)-1] if len(g)>len(r) else None
            sig=re.sub(r'\D','',t.replace('I','1').replace('l','1')); sheet=(p['no'] or 0)-1
            apart=re.fullmatch(r'\W?\d{1,2}\W?',t) and int(sig)>1 and above is not None and r[0].x0>min(m.x0 for m in g)+.8*ind and r[0].y-above.y>.85*pitch
            if g[-1].y>.7*H and (apart or re.fullmatch(rf'(?:[\dIl]{{1,3}}\W+)?[\[(]\W?{no}\W?[\])](?:\W+(?:No|Vol)\W+\d+\W?)?|(?:\d+\W+)?(?:No|Vol)\. ?\d+\W?',t)) or g[-1].y>.55*H and len(t)<5 and sig and sheet>0 and int(sig)>1 and sheet/(int(sig)-1) in(8,12,16,24,32) or g[-1].y>.7*H and re.fullmatch(r'\w{1,3}',t) and sheet>0 and sheet%16==0 or g[-1].y>.55*H and len(t)<24 and re.search(r'\d',t) and len(re.sub(r'[^a-z]','',t))<5 and not re.search(r'\d\s?:\s?\d',t) and (above is None or r[0].y-above.y>1.05*pitch or r[0].x0>.3*p['w']) and not re.search(r'[.”"\']\s*\d{0,2}$',t):
                for l in r: l.kind='H'; l.why='foot'
                g=g[:-len(r)]
            else: break
        had=False
        for _ in range(2): # head: the page number, the running title
            r=[l for l in g if l.y<g[0].y+.45*pitch] if g else []
            if not r or r[0].y>.35*H: break
            t=' '.join(l.t for l in sorted(r,key=lambda l:l.x0)); bare=re.sub(r'\d','',t); rest=[l for l in g if l not in r]; gap=rest[0].y-r[0].y if rest else 999; num=str(p['no']) in re.sub(r'\D+',' ',t.replace('I','1').replace('O','0')).split()
            if had and len(key(bare))>2: break # one running title is enough; the next line is a heading of the text
            if sum(len(l.s) for l in r)<18 and (num and (gap>1.1*pitch or len(key(bare))<3) or any(alike(re.sub(r'\d','',y),x) for x in names for y in [bare]+[l.t for l in r]) and gap>1.1*pitch or (key(bare) in common or any(len(key(re.sub(r'\d','',y.t)))>7 and any(alike(re.sub(r'\d','',y.t),c) for c in common) for y in r)) and gap>1.05*pitch or re.fullmatch(r'[\W\d]*',t)):
                for l in r: l.kind='H'; l.why='head'
                g=rest; had=had or len(key(bare))>5
            else: break
        # small print in blocks: captions lean, poems stand upright, mottoes stand between title and text, notes at the foot
        small=[l for l in G if l.kind=='B' and l.xh and l.xh<.84*X and len(key(l.t))>1]; last=max((l.y for l in g if l not in small),default=0); first=min((l.y for l in g if l not in small),default=9**9)
        for l in G:
            if l.kind=='B' and l not in small and l.c<.9*C and any(abs(l.y-m.y)<1.2*pitch and abs(l.x0-m.x0)<1.7*ind for m in small) and len(l.t)>8 and l.slant<18: small.append(l)
        small.sort(key=lambda l:l.y); blocks=[]
        for l in small:
            b=next((b for b in blocks if l.y-b[-1].y<1.35*pitch and min(l.x1,max(m.x1 for m in b))-max(l.x0,min(m.x0 for m in b))>-ind),None)
            if b: b.append(l)
            else: blocks.append([l])
        for b in blocks:
            t=' '.join(l.t for l in b); lean=median([l.slant for l in b if len(key(l.t))>4],b[0].slant)
            if b[0].y>last and (re.match(r'\W*\d{1,2}\W*[A-Z1-3I]|\W*[*†‡]|\W*Bas',t) or re.search(r'\d\s?:\s?\d',t)): k,w='N','note'
            elif not last: k,w='C','page without text'
            elif lean>=8: k,w='C','leaning small print'
            else: k,w='V','small print'
            for l in b: l.kind=k; l.why=w
        rescue('V') if sum(l.kind=='V' for l in G)<3 else None; again=True
        while again: # a few letters beside a picture are measured badly: at the text's own line distance and margin they are text
            again=False
            for l in G:
                if l.kind=='V' and not l.hand and l.slant<8 and (l.xh>=.92*X or len(key(l.t))<9) and not any(m is not l and m.kind in 'BV' and abs(l.y-m.y)<.88*pitch and m.x0<l.x1 and l.x0<m.x1 for m in G) and any(m.kind=='B' and .93*pitch<abs(l.y-m.y)<1.07*pitch and (abs(l.x0-m.x0)<.3*ind or .7*ind<abs(l.x0-m.x0)<1.3*ind) for m in G): l.kind='B'; l.why='among the lines of the text'; again=True
        full=[l for l in G if l.kind in 'BV' and len(l.s)>6]; edge=(median([l.x0 for l in full],0),median([l.x1 for l in full],0))
        run=[] # lines closer together than the text and a little smaller: poetry, or a quotation in small print
        for l in [l for l in G if l.kind in 'BV' and not l.hand]+[None]:
            if l and run and .55*pitch<l.y-run[-1].y<.9*pitch: run.append(l); continue
            wide=[m for m in run if abs(m.x0-edge[0])<1.3*ind and abs(m.x1-edge[1])<.3*ind]
            if len(run)>1 and not(len(wide)>.6*len(run) and median([m.xh for m in run])>.93*X) and (median([m.xh for m in run]) if len(run)>2 else min(m.xh for m in run))<(.94 if len(run)<3 or len(run)<4 and not all(re.match(r'\W*[A-Z]',m.t) for m in run) or (run[-1].y-run[0].y)/(len(run)-1)>.87*pitch else 1.03)*X and median([m.slant for m in run])<8:
                for m in run: m.kind='V'; m.why='small print, close lines'
            run=[l] if l else []
        for a,b in zip(G,G[1:]+[None]):
            if a.kind=='V': run.append(a)
            if run and (a.kind!='V' or b is None or b.y-a.y>1.5*pitch):
                low=sum(bool(re.match(r'\W*[a-z]',m.own)) for m in run[1:])
                if len(run)>2 and low>.4*(len(run)-1):
                    for m in run: m.kind='B'; m.why='quotation in small print'
                run=[]
        margin=median([l.x0 for l in G if l.kind=='B' and len(l.s)>6],0); grown=True
        while grown: # a line of a caption that looks larger than it is: it stands under or over the others, away from the margin
            grown=False; cap=[l for l in G if l.kind=='C']
            for l in G:
                if l.kind=='B' and not l.hand and l.slant>=8 and len(l.s)<7 and l.x0>margin+2*ind and any(abs(l.y-m.y)<1.35*pitch and l.x0>m.x0-1.5*ind and l.x1<m.x1+2*ind for m in cap): l.kind='C'; l.why='belongs to the caption'; grown=True
        for nr,title in starts.get(p['no'],[]): # the chapter's title, in one to four lines; it begins the chapter where it stands
            for l in G:
                if l.kind not in 'JNX' and NUMBER.match(l.t) and key(l.t)!=key(title): l.kind='H'; l.why='number of the chapter'
            g=[l for l in G if l.kind not in 'JNX' and l.why!='number of the chapter']; best=(0,None)
            for i in range(len(g)):
                for j in range(i,min(i+4,len(g))):
                    r=max(difflib.SequenceMatcher(None,key(' '.join(x)),key(title),False).ratio() for x in ([l.t for l in g[i:j+1]],[l.own for l in g[i:j+1]]))-.05*(g[i].why=='head') # the running head may say the same
                    if r>best[0]: best=(r,(i,j))
            if best[0]>.7:
                found.add((p['no'],nr,title))
                for l in g[best[1][0]:best[1][1]+1]: l.kind='X'; l.why='chapter title'; l.nr=nr
                y=g[best[1][1]].y
                for l in g:
                    if l.kind=='V' and l.y>y and not any(m.kind=='B' and y<m.y<l.y for m in g): l.kind='M'; l.why='motto'
            else:
                near=[q['no'] for q in P if q['no'] and 0<abs(q['no']-p['no'])<8 and any(l.kind not in 'JN' and l.why!='head' and difflib.SequenceMatcher(None,key(l.t),key(title),False).ratio()>.8 for l in q['L'][1:])]
                missing[p['no'],nr,title]=(f'CHECK title: page {p["no"]}: “{title}” not found ({best[0]:.2f})'+(f'; the words stand on page {", ".join(map(str,near[:4]))} (as title or running head)' if near else ''))
        for start,why in S.get('drop',[]): # a list in small type after the chapter, known by its first words ("For further study"): out, down to the next line of ordinary type
            on=False
            for l in G:
                if key(l.t).startswith(key(start)): on=True
                elif on and (l.kind=='X' or l.c>.88*C and len(l.s)>3): on=False
                if on and l.kind not in 'HJ': l.kind='J'; l.why='dropped: '+why; l.hand=1
        for n,a,b,why in S.get('out',[]): # a stretch of lines that is no text of the book: music, words in a picture, a table
            if n!=p['no']: continue
            i,j=(next((l for l in (G if k==a else G[::-1]) if k in l.t),None) for k in (a,b))
            if i is None or j is None: missing[n,a,b]=(f'CHECK out: page {n}: "{a if i is None else b}" not found'); continue
            found.add((n,a,b))
            for l in G:
                if i.y-1<=l.y<=j.y+1: l.kind='J'; l.why='by hand: '+why; l.hand=1
        for k,kind,why in roles[p['no']]:
            hit=role_lines(G,k)
            if len(hit)!=1: print(f'CHECK roles: page {p["no"]}: "{k}" is on {len(hit)} lines'); continue
            hit[0].kind=kind; hit[0].why='by hand: '+why; hit[0].hand=1
            if kind=='X': hit[0].nr=max(starts.get(p['no'],[(0,'')]),key=lambda c:difflib.SequenceMatcher(None,key(hit[0].t),key(c[1]),False).ratio())[0]
        flow=[l for l in G if l.kind in 'BV']; row=lambda l:l.y; right=median([l.x1 for l in G if l.kind=='B' and len(l.s)>6],0)
        for i,l in enumerate(flow): # subheadings: apart from the lines around them, leaning or in capitals, before a new paragraph
            if l.kind!='B' or l.hand: continue
            up=l.y-flow[i-1].y if i else 999; j=i
            while j+1<len(flow) and flow[j+1].y-flow[j].y<1.12*pitch and flow[j+1].kind=='B' and flow[j+1].slant>=18: j+=1
            down=flow[j+1].y-flow[j].y if j+1<len(flow) else 999; g=flow[i:j+1]; t=' '.join(x.t for x in g)
            n=len(re.sub(r'\W','',t)); lean=all(x.slant>=(18 if n>16 else 14 if n>9 else 8) for x in g) # the slant of a short line is measured less surely
            new=j+2<len(flow) and flow[j+1].x0-flow[j+2].x0>.6*ind and l.x0-flow[j+2].x0<.4*ind # an indented line follows
            mid=abs((l.x0+l.x1)/2-(margin+right)/2)<.8*ind and l.x0>margin+2*ind and CAPS(t) and len(t)>3 # capitals in the middle of the line
            if len(t)<110 and (mid and up>.95*pitch and down>.95*pitch or lean and up>1.1*pitch and down>.95*pitch or lean and new and not re.search(r'[.,;:]$',t) or up>1.15*pitch and down>1.12*pitch and (lean or CAPS(t))):
                for x in g: x.kind='T'; x.why='subheading'
    for k,message in missing.items():
        if k not in found: print(message)
    return X,pitch,ind
NUMBER=re.compile(r'\W*(?:CHAPTER|Chapter|CHAP|Chap)\W*(?:[IVXLCivxlc\d]+|[A-Z][a-zA-Z]+)\W*$')
def steady(G,i,margin,ind):
    """the lines around stand at the usual margin, so an indent means something"""
    n=[m for m in G[max(0,i-3):i]+G[i+1:i+4] if m.kind=='B']; return len(n)>3 and sum(abs(m.x0-margin)<.4*ind for m in n)>=len(n)-1
def flow(P,S,pages):
    """lines of the wanted pages -> paragraphs [{kind P or T, lines:[…], first:page}] and doubts about where paragraphs begin"""
    X,pitch,ind=S['_body']['x'],S['_body']['pitch'],S['_body']['indent']; out=[]; doubts=[]; prev=None; force={(r[0],r[1]):r[2] for r in S.get('breaks',[])}; bare=[n for n,k in force if not k.strip()]; assert not bare,f'"breaks" without the words of a line, pages {bare}: they would hold for every line'
    for p in P:
        if p['no'] not in pages: continue
        G=[l for l in p['L'] if l.kind in 'BVTX']; G.sort(key=lambda l:l.y); rows=[]
        for l in G: # two pieces of one line (a picture between them) read from left to right
            if rows and l.kind==rows[-1][0].kind and l.y-rows[-1][0].y<.35*pitch: rows[-1].append(l)
            else: rows.append([l])
        tails={id(l) for r in rows for l in sorted(r,key=lambda l:l.x0)[1:] if l.kind=='B'}; G=[l for r in rows for l in sorted(r,key=lambda l:l.x0)]; B=[l for l in G if l.kind=='B']; wide=[l.x0 for l in B if l.x1-l.x0>.8*max(m.x1-m.x0 for m in B)]; margin=median(wide if len(wide)>3 else [l.x0 for l in B])
        for i,l in enumerate(G):
            new=None; hand=next((v for (n,k),v in force.items() if n==p['no'] and k in l.t),None); nx=next((m for m in G[i+1:i+2] if m.kind=='B'),None); cur=out[-1] if out else None
            if l.kind=='X':
                if not(cur and cur['kind']=='X' and cur['nr']==l.nr): out.append(dict(kind='X',lines=[],first=p['no'],nr=l.nr))
                out[-1]['lines'].append(l); prev=l; continue
            if l.kind=='T':
                if cur and cur['kind']=='T' and prev and prev.page is p and l.y-prev.y<1.2*pitch: cur['lines'].append(l)
                else: out.append(dict(kind='T',lines=[l],first=p['no']))
                prev=l; continue
            if l.kind=='V' and not l.hand and prev and prev.kind=='B' and cur and cur['kind']=='P' and not END.search(prev.t) and not re.search(r"[:,;—]['\"]?\W*$",prev.t) and not re.match(r'\W*["“]\s?[A-Z]',l.t): l.kind='B'; l.why='goes on with the sentence before'
            if cur is None or cur['kind'] in 'TX': new=True
            elif l.kind=='V':
                new=False if prev.kind=='V' else not re.search(r"[:,;—\-]['\"]?\W*$",prev.t);
                if prev.kind=='V' and re.match(r'\W*["“]|\W*\'(?!t(?:was|is|were|will)\b)',l.t,re.I) and not re.search(r'[,;—]\W*$',prev.t) and (l.y-prev.y>1.02*pitch if prev.page is p else re.search(r'["”\']\W*\w{0,2}\W*$',prev.t)): new=True
            else:
                same=[m for m in G[max(0,i-3):i+4] if m.kind=='B' and m is not l]; a=l.x0-prev.x0 if prev.page is p and prev.kind=='B' else None; b=l.x0-nx.x0 if nx else None; full=prev.x1>max([m.x1 for m in same if m.y<l.y] or [prev.x1])-1.2*ind if prev.page is p else True
                far=lambda m:m is not None and m.x0-margin>1.6*ind; n2=next((m for m in G[i+2:i+3] if m.kind=='B'),None)
                if far(nx) and not far(l): b=None # the next line stands beside a picture
                if a is not None and far(prev) and not far(l): a=None
                slant=far(l) and nx is not None and far(nx) and not(n2 is not None and abs(n2.x0-nx.x0)<.3*ind) # the lines follow the slanting edge of a picture
                left=min([m.x0 for m in same] or [margin]); d=l.x0-left; near=lambda v:v is not None and .55*ind<v<1.5*ind
                indented=near(b) or near(a) and not(b is not None and b<-.55*ind) or b is None and near(l.x0-margin); done=bool(END.search(prev.t) or END.search(prev.own) or sum(bool(END.search(v)) for v in prev.s[-1]['r'].values())>1)
                if (re.match(r'\W*[a-z]|\s*[.…•·]\s?[.…•·]',l.t) or l.e and l.e[0][0]<l.x0+20) and prev.kind=='B': new=False # goes on in the middle of a sentence, or with three dots
                elif prev.kind=='V' and not indented: new=False
                elif far(l) and prev.page is p and done and l.x0<prev.x1<median([m.x1 for m in G if m.kind=='B' and far(m)] if far(prev) else [m.x1 for m in B])-.25*ind and not(b is not None and near(b) and steady(G,i,margin,ind)): new=True; doubts.append((p['no'],'beside a picture: new',f'{prev.t[-30:]} | {l.t[:40]}',l,not near(b)))
                elif slant and done and indented: new=False; doubts.append((p['no'],'beside a picture: joined',f'{prev.t[-30:]} | {l.t[:40]}',l,True))
                elif indented and done and len(out)>1 and out[-2]['kind']=='X' and len(cur['lines'])<3 and re.match(r"\W*(?:[A-Z]\s?)?[A-Z]{2,}|\W*\w{0,2}\W*[A-Z]{2,}",cur['lines'][0].t): new=False # beside the large initial of a chapter
                elif indented and done: new=True
                elif indented and not full and near(b) and (near(a) or a is None or prev.kind=='V') and re.match(r'\W*[A-Z]',l.t) and not re.search(r'[,;—-]\W*$',prev.t): new=True; doubts.append((p['no'],'indented after a short line, but no stop is seen: new',f'{prev.t[-30:]} | {l.t[:40]}',l,True))
                elif indented: new=False; doubts.append((p['no'],'indented, but the line before does not end a sentence: joined',f'{prev.t[-30:]} | {l.t[:40]}',l,steady(G,i,margin,ind)))
                elif done and not full and re.match(r"\W*[A-Z]",l.t): new=False; doubts.append((p['no'],'line before ends short, no indent: joined',f'{prev.t[-30:]} | {l.t[:40]}',l,steady(G,i,margin,ind)))
                else: new=False
            if id(l) in tails and hand is None: # the second piece of one line
                new=False; doubts[:]=[d for d in doubts if d[3] is not l]
            if hand is not None: new=hand; l.hand=2
            if new: out.append(dict(kind='P',lines=[l],first=p['no']))
            else: out[-1]['lines'].append(l)
            prev=l
    return out,doubts
