import json,hashlib
from pathlib import Path
r=Path(__file__).resolve().parents[1]
b=(r/'cache_scan/TM.json').read_bytes()
assert hashlib.sha256(b).hexdigest()=='4b7b73ab6a5e6d1065ec57f123d927a3acaaa108159a23d0a853876c94b4f624'
old=json.loads(b); new=json.loads((r/'cache/TM.json').read_bytes())
ps=old['chapters'][21]['paras']; assert len(ps)==6 and all(p['pg']==183 and ' / ' in p['t'] and not p['c'] for p in ps[4:6])
lead=ps[3]; assert lead['t'].endswith('Let the language of the soul be,—') and not lead.get('n')
lead['n']=[[len(lead['t']),'The printed edition quotes two passages from Charles Wesley’s hymn “Jesus, Lover of My Soul.”']]
del ps[4:6]
p=old['chapters'][54]['paras'][5]
wrong="It would convince of sin. What awork! But the Holy Spirit"
right="It would convince of sin. What a work! But the Holy Spirit"
assert p['pg']==393 and not p['c'] and not p.get('n') and p['t'].count(wrong)==1
p['t']=p['t'].replace(wrong,right)
assert old==new
print('Exact cut: two separately set hymn excerpts excluded, one attribution note added; sole other change is separating the printed “a work” on p. 393.')
