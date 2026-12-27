import hashlib, json
from pathlib import Path
root=Path(__file__).resolve().parents[1]
p=root/'cache_scan/T9.json'; b=p.read_bytes()
assert hashlib.sha256(b).hexdigest()=='baa90aef2575942a095ee55113140a1c67f7a74858881ef3eee976040f5ce7be'
raw=json.loads(b); out=json.loads((root/'cache/T9.json').read_bytes())
ref=raw['chapters'][32]['paras'][12]['c'][0]
assert ref==[239,0,'Matt. 11:20-30.',[[23479,23489]]]
ref[3]=[[23487,23489]]
p=raw['chapters'][10]['paras'][3]
old="felt the burden, but is comparison with the great need"
new="felt the burden, but in comparison with the great need"
assert p['t'].count(old)==1 and len(old)==len(new) and not p['c']
p['t']=p['t'].replace(old,new)
assert raw==out
print('Only the linked Matthew target and the one equal-width T9 11.4 damaged-print reading changed; all other content is identical.')
