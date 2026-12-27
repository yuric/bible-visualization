"""Verify the approved MYP source and every original printed credit."""
import hashlib
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
raw = (root / 'cache_scan/MYP.json').read_bytes()
out = (root / 'cache/MYP.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == '4cab842831110862e8473d9da50e36ec718bf8912fa2be5a6a4509188f672f5f'
assert hashlib.sha256(out).hexdigest() == '8e8ba998136581cf260999af9b3e26f8cf353829f070fe81825f79ca1dbb517b'
b = json.loads(out)
assert b['year'] == 1930 and 'undated printing' in b['edition']
credits = json.loads((root / 'scans/MYP.json').read_bytes())['credits']
assert len(credits) == 272 and len({(c,k) for c,k,*_ in credits}) == 272
for c,k,suffix,*extra in credits:
    ch, = [ch for ch in b['chapters'] if ch['no']==c]
    p=ch['paras'][k-1]
    note = suffix + (f' ({extra[0]})' if extra else '')
    assert k > 0 and p['t'] and p['n'] == [[len(p['t']),note]]
    p['t'] += '—' + suffix
    del p['n']
assert b == json.loads(raw)
print('All 272 reader notes restore the exact original credit suffixes; every other field is identical.')
