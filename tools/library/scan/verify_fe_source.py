"""Verify exact approved FE source and its six visible phrase anchors."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
raw = (root / 'cache_scan/FE.json').read_bytes()
out = (root / 'cache/FE.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == 'eb3cfd47c5437d9ace80b52485f0f282dde7ccdf92bf6f4397c9a150f3e63868'
assert hashlib.sha256(out).hexdigest() == '3e7a81555f1317fb0e53327c2fed45e79f16f03f0555bc2c618b1e859935fc75'
b = json.loads(raw)
assert b['year'] == 1923 and 'two undated printings' in b['edition']
for c,k,at,phrase,ranges in [
    ('59',21,195,'verse five',[[30404,30404]]),
    ('66',23,187,'the eleventh chapter',[[5209,5240]]),
    ('72',1,12,'2 Corinthians, the sixth chapter',[[28899,28916]]),
    ('72',4,22,'the seventh chapter',[[28917,28932]]),
    ('72',6,172,'sixth chapter of Second Corinthians',[[28899,28916]]),
    ('72',6,583,'sixth and seventh chapters of Second Corinthians',[[28899,28916],[28917,28932]]),
]:
    ch, = [ch for ch in b['chapters'] if ch['no']==c]
    p=ch['paras'][k-1]
    assert p['t'].count(phrase)==1 and p['t'][at:at+len(phrase)]==phrase
    p['c'].append([at,len(phrase),phrase,ranges])
    p['c'].sort(key=lambda ref:ref[0])
p=b['chapters'][18]['paras'][31]
old="bring them upas they ought to go."
new="bring them up as they ought to go."
assert p['pg']==160 and not p['c'] and not p.get('n') and p['t'].count(old)==1
p['t']=p['t'].replace(old,new)
assert b == json.loads(out)
print('Verified all six exact phrase links; the sole text change restores the verified “up as” spacing.')
