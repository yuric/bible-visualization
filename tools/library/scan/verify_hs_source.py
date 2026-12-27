"""Check exact pinned Historical Sketches source and author-only boundaries."""
from pathlib import Path
import hashlib
import json

scan=Path(__file__).resolve().parent
root=scan.parent
pins=json.loads((scan/'hs-source.json').read_bytes())
assert pins['book']=='HS'
before=(root/'cache_scan/HS.json').read_bytes()
after=(root/'cache/HS.json').read_bytes()
assert hashlib.sha256(before).hexdigest()==pins['reviewed_raw_sha256']
assert hashlib.sha256(after).hexdigest()==pins['accepted_sha256']
assert hashlib.sha256((root/'scans/HS.json').read_bytes()).hexdigest()=='2e872200086662a9605ddfcfec7e8ab49173d483388bf7c1a06c86fcfe8eae64'
b=json.loads(after)
assert b['id']=='HS' and b['year']==1886 and b['source']==pins['pdf_url']
ch=b['chapters']
p=[p for c in ch for p in c['paras']]
assert (len(ch),len(p))==(26,625)
assert all(119<=v['pg']<=249 or 280<=v['pg']<=294 for v in p)
assert not set(pins['plates_excluded']) & {v['pg'] for v in p}
assert p[0]['pg']==119 and p[-1]['pg']==294 and p[-1]['t'].endswith('the faith of martyrs.')
notes=[(v['pg'],v['t'],pos,note) for v in p for pos,note in v.get('n',[])]
assert len(notes)==12 and all(0<pos<=len(t) and note not in t for _,t,pos,note in notes)
assert sum('omitted here.' in note for _,_,_,note in notes)==11
author,=[(page,t,pos,note) for page,t,pos,note in notes if 'omitted here.' not in note]
assert author[0]==235 and author[1][:author[2]].endswith('both French and English.')
ref=[r for v in p for r in v['c']]
assert len(ref)==13 and sum(len(r[3]) for r in ref)==14
assert sum('h' in v for v in p)==35
print('Exact HS digests and boundaries: 625 paragraphs, 35 headings, 12 uncounted disclosures/notes, 13 anchors and 14 ranges.')
