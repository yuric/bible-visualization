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
    # Replace an exact damaged-print transcription with an equal-width,
    # source-reviewed reading, keeping citation and note offsets intact.
    for chapter,k,before,after in S.get('witness_readings',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        assert 0<k<=len(ch['paras']) and before!=after and len(before)==len(after),(id,chapter,k,'review reading')
        p=ch['paras'][k-1]
        assert p['t'].count(before)==1,(id,chapter,k,before,'review reading shifted')
        pos=p['t'].index(before)
        assert not p.get('n') and all(a+n<=pos or a>=pos+len(before) for a,n,*_ in p['c']),(id,chapter,k,'review reading offsets')
        p['t']=p['t'].replace(before,after)
    # Correct spacing witnessed on the physical page without changing any
    # letters. Unequal width is safe only in a paragraph with no anchors.
    for chapter,k,before,after in S.get('witness_spacing',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        assert 0<k<=len(ch['paras']) and before!=after and before.replace(' ','')==after.replace(' ',''),(id,chapter,k,'review spacing')
        p=ch['paras'][k-1]
        assert not p.get('n') and not p['c'] and p['t'].count(before)==1,(id,chapter,k,before,'review spacing or anchor shifted')
        p['t']=p['t'].replace(before,after)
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
    # A letter or poem may follow her introduction in the same paragraph.
    for chapter,k,opening,closing,note in S.get('omit_tail',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        p=ch['paras'][k-1]
        marker=': '+opening
        assert k>0 and opening and closing and p['t'].count(marker)==1,(id,chapter,k,opening)
        before,_,after=p['t'].partition(marker)
        text=before+':'
        assert before and after.endswith(closing),(id,chapter,k,closing)
        assert not p.get('n') and all(a+n<=len(text) for a,n,*_ in p['c']),(id,chapter,k,'review removed passage')
        p['t']=text
        if note: p['n']=[[len(text),note]]
    # A separately printed footnote from another work may be embedded in
    # brackets. Preserve the text on both sides of its original marker.
    for chapter,k,opening,closing,note in S.get('omit_footnote',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        p=ch['paras'][k-1]
        left,mark,rest=p['t'].partition(' [')
        body,end,right=rest.partition(']')
        assert k>0 and mark and end and left and right and '[' not in body and note,(id,chapter,k)
        assert opening and closing and body.startswith(opening) and body.endswith(closing),(id,chapter,k,'footnote shifted')
        assert not p.get('n') and all(a+n<=len(left) for a,n,*_ in p['c']),(id,chapter,k,'review footnote offsets')
        p['t']=left+right
        p['n']=[[len(left),note]]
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
    # Move a printed editorial gloss or label outside the author's words.
    for chapter,k,phrase,note,*placement in S.get('edition_notes',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        p=ch['paras'][k-1]
        assert k>0 and phrase and note and p['t'].count(phrase)==1,(id,chapter,k,phrase,'gloss shifted')
        left,_,right=p['t'].partition(phrase)
        assert left and not p.get('n') and all(a+n<=len(left) for a,n,*_ in p['c']),(id,chapter,k,'check offset')
        p['t']=left+right
        assert placement in ([], ['before-space']), (id, chapter, k, 'unknown edition-note placement')
        at=len(left.rstrip()) if placement else len(left)
        assert at>0, (id, chapter, k, 'missing edition-note anchor')
        p['n']=[[at,note]]
    # Note a visible break in the witness without altering words or their offsets.
    for chapter,k,anchor,note in S.get('source_break_notes',[]):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        assert 0<k<=len(ch['paras']) and anchor and note,(id,chapter,k)
        p=ch['paras'][k-1]
        assert p['t'].count(anchor)==1,(id,chapter,k,anchor,'break anchor shifted')
        offset=p['t'].index(anchor)+len(anchor)
        assert 0<offset<len(p['t']) and p['t'][offset].isspace(),(id,chapter,k,offset)
        p.setdefault('n',[]).append([offset,note])
        p['n'].sort(key=lambda item:item[0])
    # Remove only complete, separately attributed contributions. Coordinates
    # refer to the unabridged chapter, so process the last passage first.
    starts={}
    for chapter,first,last,opening,closing,note in sorted(S.get('omit_passages',[]),reverse=True):
        ch,=[c for c in b['chapters'] if c['no']==chapter]
        ps=ch['paras']
        assert 1<first<=last<=len(ps) and last<starts.get(chapter,len(ps)+1),(id,chapter,first,last)
        assert opening and closing and ps[first-1]['t'].startswith(opening) and ps[last-1]['t'].endswith(closing),(id,chapter,first,last,'passage shifted')
        if note:
            prev=ps[first-2]
            prev.setdefault('n',[]).append([len(prev['t']),note])
        del ps[first-1:last]
        starts[chapter]=first
    # One scan may contain two printings with overlapping page numbers.
    if 'page_sections' in S:
        parts=[]
        for no,label in S['page_sections']:
            i,=[i for i,c in enumerate(b['chapters']) if c['no']==no]
            assert label and (i>parts[-1][0] if parts else i==0),(id,no,label)
            parts.append([i,label])
        assert len(parts)>1 and 'parts' not in b,id
        b['parts']=parts
    if id=='HS':
        from hs_sections import select_sections
        return select_sections(b,S['hs_sections'])
    if id=='SG4B':
        from sg4_restore import restore_sg4b
        return restore_sg4b(b)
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
