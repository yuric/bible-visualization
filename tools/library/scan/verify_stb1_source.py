"""Verify pinned prepared and accepted STB1 files, without OCR or networking."""
from pathlib import Path
from hashlib import sha256
import json

root=Path(__file__).resolve().parents[1]
pin=json.loads((root/'scan/stb1-source.json').read_bytes())
def exact(path,key):
    v=(root/path).read_bytes()
    assert sha256(v).hexdigest()==pin[key],path
    return json.loads(v)
exact('scans/STB1.json','settings_sha256')
raw=exact('cache_scan/STB1.json','reviewed_prepared_and_accepted_sha256')
b=exact('cache/STB1.json','reviewed_prepared_and_accepted_sha256')
assert b==raw and b['id']=='STB1' and b['year']==1903 and b['source']==pin['source']
c=b['chapters']
p=[v for C in c for v in C['paras']]
assert (len(c),len(p),sum('h' in v for v in p),sum(len(v['c']) for v in p))==(6,92,13,24)
assert [C['paras'][0]['pg'] for C in c]==[3,9,13,16,22,28]
assert min(v['pg'] for v in p)==3 and max(v['pg'] for v in p)==32
assert p[-1]['pg']==32 and 'aim high' in p[-1]['t']
assert not any(v.get('n') for v in p)
r,=[r for v in p for r in v['c'] if r[2]=='Rev. 14:16.']
assert r[3]==[[30932,30932]]
proof=root/'sources/STB1/raw-inputs.json'
if proof.exists(): exact('sources/STB1/raw-inputs.json','raw_input_manifest_sha256')
print('Exact STB1 source: six 1903 communications, 92 paragraphs, 13 subheads, 24 anchor labels, printed pp. 3–32.')
