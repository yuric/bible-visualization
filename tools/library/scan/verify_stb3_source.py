"""Verify the enlarged 1905 author-only selection and guarded Isaiah anchor."""
from pathlib import Path
from hashlib import sha256
import json
from copy import deepcopy

root=Path(__file__).resolve().parents[1]
pin=json.loads((root/'scan/stb3-source.json').read_bytes())
def exact(path,key):
    v=(root/path).read_bytes()
    assert sha256(v).hexdigest()==pin[key],path
    return json.loads(v)
exact('scans/STB3.json','settings_sha256')
b=exact('cache/STB3.json','accepted_sha256')
raw=exact('cache_scan/STB3.json','reviewed_prepared_sha256')
assert b['id']=='STB3' and b['year']==1905 and b['source']==pin['source']
c=b['chapters']
p=[v for C in c for v in C['paras']]
assert (len(c),len(p),sum('h' in v for v in p),sum(len(v['c']) for v in p))==(6,188,2,2)
assert [C['paras'][0]['pg'] for C in c]==[2,3,16,25,30,39]
assert len({v['pg'] for v in p})==39 and all(2<=v['pg']<=44 for v in p)
assert not {23,24}&{v['pg'] for v in p}
assert p[-1]['pg']==44 and p[-1]['t']=='Ellen G. White.'
old=deepcopy(raw)
r=old['chapters'][4]['paras'][22]
assert r['pg']==36 and r['c']==[[276,46,'fifty-fifth and sixty-sixth chapters of Isaiah',[[18741,18753],[18923,18946]]]]
r['c'][0][3]=[[18741,18765]]
assert old==b
proof=root/'sources/STB3/raw-inputs.json'
if proof.exists(): exact('sources/STB3/raw-inputs.json','raw_input_manifest_sha256')
print('STB3 exact source and omission boundaries; only p.36 target becomes Isaiah 55–56, printed label and body unchanged.')
