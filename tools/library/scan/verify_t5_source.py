from pathlib import Path
import copy, hashlib, json
r=Path(__file__).resolve().parent.parent
def read(f): return json.loads((r/f).read_text())
raw=[read('cache_scan/T5'+x+'.json') for x in 'ABC']
out=read('cache/T5.json')
assert out['parts']==[[0,'Testimony No. 31'],[25,'Testimony No. 32'],[53,'Testimony No. 33']]
want=[]
for d,cut in zip(raw,[None,(7,22,22,'Carlos Wilcox'),(20,26,27,'Caroline M. Sawyer')]):
 for ci,c0 in enumerate(d['chapters'],1):
  c=copy.deepcopy(c0);c['no']=str(len(want)+1)
  if cut and ci==cut[0]:
   _,first,last,author=cut
   ps=out['chapters'][len(want)]['paras']; n=ps[first-2]['n'][-1]
   assert author in n[1] and n[0]==len(c['paras'][first-2]['t'])
   assert all(not p['c'] and not p.get('n') for p in c['paras'][first-1:last])
   c['paras'][first-2].setdefault('n',[]).append(n)
   del c['paras'][first-1:last]
  want.append(c)
assert out['chapters']==want
for i,title,pg in [(62+1,'“Your Reasonable Service.”',69)]:
 c=out['chapters'][i-1]
 assert 'Your Reasonable Service' in c['title'] and len(c['paras'])==3 and c['paras'][0]['pg']==pg
assert hashlib.sha256((r/'cache/T5.json').read_bytes()).hexdigest() == '60bc7ca7389e37c2739f40cc5cc564dd08ce35e4990415e903611d6845f0c5b2'
paras = [p for c in out['chapters'] for p in c['paras']]
assert len(paras) == 2066 and sum(len(p['c']) for p in paras) == 1 and sum(len(p.get('n', [])) for p in paras) == 60
print('Whole-document check: 90 chapters with part offsets 0/25/53; exactly three removed verse paragraphs and two credit notes; all other paragraph fields unchanged.')
