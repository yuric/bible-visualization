"""Books, English text and verse links from the public sources.
usage: python3 -I base.py          reads sources/bsb.txt and sources/cross_references.txt, writes ../../data/{data.json,text.gz,xref.gz}
xref binary (little endian): u32 links | u32 offsets[31103] | u16 target[links] | u16 votes[links]
Each linked pair is stored once, on the earlier verse; the page mirrors it on load.
"""
import re,json,gzip,struct,collections,os
HERE=os.path.dirname(os.path.abspath(__file__)); DATA=HERE+'/../../data'; bsb,xr=HERE+'/sources/bsb.txt',HERE+'/sources/cross_references.txt'
OSIS='Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thess 2Thess 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev'.split()
SHORT='Gen Exod Lev Num Deut Josh Judg Ruth 1Sam 2Sam 1Kgs 2Kgs 1Chr 2Chr Ezra Neh Esth Job Ps Prov Eccl Song Isa Jer Lam Ezek Dan Hos Joel Amos Obad Jonah Mic Nah Hab Zeph Hag Zech Mal Matt Mark Luke John Acts Rom 1Cor 2Cor Gal Eph Phil Col 1Thes 2Thes 1Tim 2Tim Titus Phlm Heb Jas 1Pet 2Pet 1John 2John 3John Jude Rev'.split()
SECT=[('Law',0,5),('History',5,17),('Poetry',17,22),('Prophets',22,39),('Gospels',39,43),('Acts to Revelation',43,66)]
V=[];ref=[];idx={};names=[]
for ln in open(bsb,encoding='utf-8-sig'):
    m=re.match(r'^((?:[123] )?[A-Z][A-Za-z ]+?) (\d+):(\d+)\t(.*)$',ln.rstrip('\n'))
    if not m: continue
    if m[1] not in names: names.append(m[1])
    k=(names.index(m[1]),int(m[2]),int(m[3])); idx[k]=len(V); ref.append(k); V.append(re.sub(r'\s+',' ',m[4]).strip())
assert len(V)==31102 and len(names)==66, (len(V),len(names))
OT=next(i for i,r in enumerate(ref) if r[0]==39); assert OT==23145
books=[]
for b,n in enumerate(names):
    ch=collections.Counter(c for bb,c,_ in ref if bb==b)
    assert sorted(ch)==list(range(1,len(ch)+1))
    # verse numbers must be contiguous for index arithmetic in the page
    for c in ch: assert [v for bb,cc,v in ref if bb==b and cc==c]==list(range(1,ch[c]+1)),(n,c)
    books.append(dict(n='Psalms' if n=='Psalm' else n,r=n,s=SHORT[b],c=[ch[c] for c in range(1,len(ch)+1)]))
R=lambda i:f'{names[ref[i][0]]} {ref[i][1]}:{ref[i][2]}'
at=lambda s:idx[(names.index(re.match(r'(.*) (\d+):(\d+)$',s)[1]),)+tuple(map(int,re.match(r'(.*) (\d+):(\d+)$',s).groups()[1:]))]
# ---------- cross references
O={b:i for i,b in enumerate(OSIS)}
def p(s):
    b,c,v=s.split('.'); return idx.get((O[b],int(c),int(v)))
pair={}; raw=drop=0
for ln in open(xr,encoding='utf8'):
    if ln.startswith('From'): continue
    f,t,v=ln.rstrip('\n').split('\t')[:3]; v=int(v); raw+=1
    r=t.split('-'); a,b,e=p(f),p(r[0]),p(r[1] if len(r)>1 else r[0])
    if e is None: e=b  # a range can end on a verse number the BSB does not have
    if v<=0 or None in(a,b,e) or a==b: drop+=1; continue
    ln_=max(0,min(255,e-b)); k=(a,b)
    if k not in pair or pair[k][0]<v: pair[k]=(v,ln_)
adj=[{} for _ in V]
for (a,b),(v,l) in pair.items():
    if b not in adj[a] or adj[a][b][0]<v: adj[a][b]=(v,l)
    if a not in adj[b] or adj[b][a][0]<v: adj[b][a]=(max(v,adj[b].get(a,(0,0))[0]),adj[b].get(a,(0,0))[1])
und={}
for a,m in enumerate(adj):
    for b,(v,l) in m.items(): k=(min(a,b),max(a,b)); und[k]=max(und.get(k,0),v)
off=[0];T=[];W=[]
for a_ in range(len(V)):
    for b in sorted(k for k in adj[a_] if k>a_): T.append(b);W.append(min(65535,und[(a_,b)]))
    off.append(len(T))
blob=struct.pack('<I',len(T))+struct.pack(f'<{len(off)}I',*off)+struct.pack(f'<{len(T)}H',*T)+struct.pack(f'<{len(W)}H',*W)
# ---------- passages that Christians read as foretelling Jesus: Old Testament verse, New Testament verse, caption
FORETOLD=[l.split('|') for l in """Genesis 3:15|Romans 16:20|The serpent crushed
Numbers 24:17|Revelation 22:16|A star from Jacob
Deuteronomy 18:15|John 1:45|The prophet like Moses
2 Samuel 7:16|Luke 1:33|A throne without end
Psalm 2:7|Acts 13:33|You are My Son
Psalm 16:10|Acts 2:31|Not left to decay
Psalm 22:1|Matthew 27:46|Forsaken
Psalm 22:18|John 19:24|Lots cast for His clothes
Psalm 34:20|John 19:36|No bone broken
Psalm 41:9|John 13:18|Betrayed by a friend
Psalm 69:21|John 19:28|I am thirsty
Psalm 110:1|Matthew 22:44|At the right hand
Psalm 118:22|Matthew 21:42|The rejected stone
Isaiah 7:14|Matthew 1:23|Immanuel
Isaiah 9:6|Luke 2:11|A child is born
Isaiah 11:1|Revelation 22:16|A branch from Jesse
Isaiah 40:3|Matthew 3:3|A voice in the wilderness
Isaiah 53:4|Matthew 8:17|He carried our sorrows
Isaiah 53:5|1 Peter 2:24|Healed by His wounds
Isaiah 53:7|Matthew 26:63|Silent before His accusers
Isaiah 61:1|Luke 4:18|Good news to the poor
Jeremiah 31:31|Luke 22:20|A new covenant
Daniel 7:13|Matthew 26:64|The Son of Man
Daniel 9:25|John 1:41|The Messiah
Hosea 11:1|Matthew 2:15|Out of Egypt
Jonah 1:17|Matthew 12:40|Three days and nights
Micah 5:2|Matthew 2:1|Born in Bethlehem
Zechariah 9:9|Matthew 21:5|A king on a donkey
Zechariah 11:12|Matthew 26:15|Thirty pieces of silver
Zechariah 12:10|John 19:37|The one they pierced
Zechariah 13:7|Matthew 26:31|The shepherd struck
Malachi 3:1|Mark 1:2|The messenger sent ahead""".split('\n')]
fore=[]
for a_,b_,cap in FORETOLD:
    k=(at(a_),at(b_)); assert k in und,(a_,b_); fore.append([k[0],k[1],cap])
os.makedirs(DATA,exist_ok=True)
open(DATA+'/data.json','w',encoding='utf8').write(json.dumps(dict(books=books,sections=[dict(n=n,a=a,b=b) for n,a,b in SECT],otVerses=OT,stats=dict(pairs=len(und),cross=sum(a<OT<=b for a,b in und)),foretold=fore),ensure_ascii=False,separators=(',',':')))
open(DATA+'/text.gz','wb').write(gzip.compress('\n'.join(V).encode(),9,mtime=0)); open(DATA+'/xref.gz','wb').write(gzip.compress(blob,9,mtime=0))
print(len(V),'verses |',raw,'cross-references read,',drop,'dropped |',len(und),'linked pairs |',len(fore),'foretold pairs, all present in the cross-reference data')
