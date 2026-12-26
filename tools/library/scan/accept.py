"""python3 -I scan/accept.py ID …   takes finished books from cache_scan/ into cache/, where words.py and pack.py find them.
words.py takes every book it finds there: take a book in only when its words are to be mapped next.
A volume made of booklets that each have their own page numbers has a settings file with "parts": [["T5A", "Testimony No. 31"], …]; its parts are joined here.
The page finds a paragraph by the number of its chapter, so no number may stand twice in a volume: "renumber": true counts the chapters of a joined volume through where the booklets print no numbers."""
import sys,os,json
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[os.path.dirname(HERE)]
import common
def book(id):
    with open(f'{HERE}/../cache_scan/{id}.json',encoding='utf8') as f: b=json.load(f)
    assert b.get('id')==id,f'cache_scan/{id}.json has the id {b.get("id")}'
    with open(f'{HERE}/../scans/{id}.json',encoding='utf8') as f: S=json.load(f)
    # A misprinted reference can occur correctly elsewhere, even on the same page.
    for chapter,k,j,printed,target in S.get('citation_fixes',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        cite=ch['paras'][k-1]['c'][j-1]
        ranges,_,junk=common.parse(target)
        assert k>0 and j>0 and cite[2]==printed and ranges and all(ranges) and not junk,(id,chapter,k,j,printed,target)
        cite[3]=ranges
    # A reference may use a spelled-out chapter or depend on the preceding paragraph.
    # Keep the printed phrase visible and require a unique, unlinked location.
    for chapter,k,phrase,target in S.get('prose_links',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        p=ch['paras'][k-1]
        ranges,_,junk=common.parse(target)
        assert k>0 and phrase and p['t'].count(phrase)==1 and ranges and all(ranges) and not junk,(id,chapter,k,phrase,target)
        a=p['t'].index(phrase); z=a+len(phrase)
        assert all(pos+n<=a or pos>=z for pos,n,*_ in p['c']),(id,chapter,k,phrase,'overlap')
        p['c'].append([a,len(phrase),phrase,ranges])
        p['c'].sort(key=lambda r:r[0])
    # Exclude a standalone closing contribution by a different writer.
    # Check both ends so a later OCR or paragraph change cannot drop author text.
    for chapter,start,end in S.get('omit_closing',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        text=ch['paras'][-1]['t']
        assert start and end and text.startswith(start) and text.endswith(end),(id,chapter,start,end)
        ch['paras'].pop()
    # A publisher's credit is still readable at its paragraph, outside the word map.
    for chapter,k,suffix,*source in S.get('credits',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        p=ch['paras'][k-1]
        text,mark,note=p['t'].rpartition('—')
        assert k>0 and text and mark and note==suffix,(id,chapter,k,suffix)
        assert all(a+n<=len(text) for a,n,*_ in p['c']),(id,chapter,k,'reference inside credit')
        p['t']=text
        p.setdefault('n',[]).append([len(text),note+(f' ({source[0]})' if source else '')])
    return b
def save(b):
    N=[c['no'] for c in b['chapters'] if c['no']]; twice=sorted({x for x in N if N.count(x)>1}); assert not twice,(b['id'],'chapter numbers standing twice',twice)
    bare=[i for i,c in enumerate(b['chapters']) if not c['no']]; assert bare in ([],[0]),(b['id'],'only the first chapter, an introduction, may stand without a number',bare)
    common.save(b)
def accept(id):
    with open(f'{HERE}/../scans/{id}.json',encoding='utf8') as f: S=json.load(f)
    assert S.get('id')==id,f'scans/{id}.json has the id {S.get("id")}'
    if 'parts' not in S: save(book(id)); return
    chapters=[]; parts=[]
    for sub,label in S['parts']: parts.append([len(chapters),label]); chapters+=book(sub)['chapters']
    if S.get('renumber'):
        for i,c in enumerate(chapters): c['no']=str(i+1)
    save({**{k:S[k] for k in ('id','title','short','year','edition','source')},'parts':parts,'chapters':chapters})
if __name__=='__main__':
    if len(sys.argv)<2: print(__doc__)
    for id in sys.argv[1:]: accept(id)
