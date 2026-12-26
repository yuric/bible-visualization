"""Paragraph text that carries invisible marks: where a page begins, where a note number stood, where a doubtful word begins and ends.
The marks are private characters, so that corrections, quotation marks and references can be worked out on the text and every mark keeps its place."""
import re,bisect
PAGE,NOTE,OPEN,SHUT=0xE000,0x100000,0x104000,0x10A000
MARKS='\ue000-\uf8ff\U00100000-\U0010fffd'; MARK=re.compile(f'[{MARKS}]')
def page(n): return chr(PAGE+n)
def plain(t): return MARK.sub('',t)
def seen(t):
    """text without marks and the place of every character in t (one more for the end)"""
    ix=[i for i,c in enumerate(t) if not MARK.match(c)]; return ''.join(t[i] for i in ix),ix+[len(t)]
def pages(t):
    """[(place in the plain text, page)…]"""
    out=[]; k=0
    for c in t:
        o=ord(c)
        if PAGE<=o<0xF900: out.append((k,o-PAGE))
        elif not MARK.match(c): k+=1
    return out
def page_at(P,k): i=bisect.bisect_right([a for a,_ in P],k)-1; return P[max(0,i)][1] if P else 0
def swap(t,ix,a,b,new):
    """plain characters a…b become new; marks between them stay as near as they can to where they were"""
    old=''.join(t[i] for i in ix[a:b]); i=0
    while i<min(len(old),len(new)) and old[i]==new[i]: i+=1
    j=0
    while j<min(len(old),len(new))-i and old[-1-j]==new[-1-j]: j+=1
    x,y=ix[a+i],ix[b-j];
    if i==len(old): x=y=ix[b] if not j else ix[b-j] # something is only added
    return t[:x]+new[i:len(new)-j]+''.join(MARK.findall(t[x:y]))+t[y:]
def direct(s):
    """straight quotation marks -> typographic ones, by what stands on both sides; returns (text, [places that are not sure])"""
    o=list(s); doubt=[]; deep=0; n=len(s)
    for i,c in enumerate(s):
        if c not in '"\'': continue
        p=o[i-1] if i else ' '; q=s[i+1] if i+1<n else ' '; k=i+1
        while k<n and s[k] in '"\'': k+=1
        after=s[k] if k<n else ' '
        if c=="'" and p.isalpha() and q.isalpha(): o[i]='’'; continue
        if c=="'" and re.match(r"'(?:tis|twas|twere|twill|tween|neath|gainst|mid|round|em)\b|'\d\d\b",s[i:],re.I) and not p.isalpha(): o[i]='’'; continue
        if c=="'" and q=='s' and s[max(0,i-2):i]=='——': o[i]='’'; continue # Bro. ——’s
        before=p in ' —([/“‘'
        if before and after not in ' .,;:!?)' : up=True
        elif not before: up=False
        elif p in '“‘': up=False; doubt.append(i)
        else: up=deep<=0; doubt.append(i)
        if not before and after.isalnum() and not(c=="'"): doubt.append(i)
        o[i]=('“' if up else '”') if c=='"' else ('‘' if up else '’')
        if c=='"': deep+=1 if up else -1
    deep=0
    for i,c in enumerate(o): # He” went -> He “went: the engines set an opening mark at the end of the word before
        if c=='“': deep=1
        elif c=='”':
            if not deep and '‘' not in o[max(0,i-60):i] and i and o[i-1].isalnum() and i+2<n and o[i+1]==' ' and o[i+2].isalpha(): o[i],o[i+1]=' ','“'; deep=1
            else: deep=0
    Q=[i for i,c in enumerate(o) if c in '“”']; deep=0
    for a,i in enumerate(Q): # God! “And … “: a mark that closes was hung on the next word, or one that opens on the word before; the next mark must agree
        nx=o[Q[a+1]] if a+1<len(Q) else ''
        if o[i]=='“' and deep and nx=='“' and i>1 and o[i-1]==' ' and o[i-2] in '.?!': o[i-1],o[i]='”',' '; deep=0
        elif o[i]=='”' and not deep and nx=='”' and '‘' not in o[i:Q[a+1]] and i and o[i-1] in '.,:;?!' and i+2<n and o[i+1]==' ' and o[i+2].isupper(): o[i],o[i+1]=' ','“'; deep=1
        else: deep=int(o[i]=='“')
    even(o); return ''.join(o),doubt
EVEN=[]
def even(o):
    """a pair of marks of which the engines read one as single, the other as double (‘Education,”), becomes a double pair"""
    n=len(o); two=one=0; apart=lambda i:o[i]=='’' and (i+1<n and o[i+1].isalpha() or o[i-1:i] and o[i-1] in 'sS' and not two and not one)
    for i,c in enumerate(o):
        if c=='“': two=1; one=0
        elif c=='”': two=one=0
        elif c=='‘' and two: one=1
        elif c=='‘':
            k=next((k for k in range(i+1,n) if o[k] in '“”‘' or o[k]=='’' and not apart(k) and o[k-1] in '.,;:?!'),None)
            if k is not None and o[k]=='”': o[i]='“'; two=1; EVEN.append(''.join(o[max(0,i-25):i+25]))
        elif c=='’' and not apart(i):
            if one: one=0
            elif two and i and o[i-1] in '.,;:?!' and next((o[k] for k in range(i+1,n) if o[k] in '“”'),'“')=='“': o[i]='”'; two=0; EVEN.append(''.join(o[max(0,i-25):i+25]))
def balance(t,following=''):
    """complaints about quotation marks of one paragraph; a quotation that goes on into the next paragraph may stay open"""
    bad=[]; open2=open1=0
    for i,c in enumerate(t):
        if c=='“':
            if open2: bad.append((i,'a quotation opens inside a quotation'))
            open2=1
        elif c=='”':
            if not open2: bad.append((i,'closes without opening'))
            open2=0; open1=0
        elif c=='‘':
            if open1: bad.append((i,'single quotation opens twice'))
            open1=1
            if not open2: bad.append((i,'single quotation outside a double one'))
        elif c=='’' and not (i+1<len(t) and t[i+1].isalpha()):
            if open1: open1=0
            elif not(i and t[i-1] in 'sS') and not(i+1<len(t) and t[i+1]=='”'): bad.append((i,'single mark closes without opening'))
            elif i+1<len(t) and t[i+1]=='”' : bad.append((i,'single mark closes without opening'))
    if t.count('(')!=t.count(')') and not re.search(r'(?:^|\s)(?:\d+|[a-z])\)',t): bad.append((max(t.rfind('('),t.rfind(')')),'a bracket without its partner'))
    if open2 and not re.match(r'[“‘]',following): bad.append((len(t),'quotation is not closed'))
    return bad
