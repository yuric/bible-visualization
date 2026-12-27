"""Check the approved Mount of Blessing cache and exact acceptance delta."""
import hashlib, json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
raw = (root / 'cache_scan/MB.json').read_bytes()
out = (root / 'cache/MB.json').read_bytes()
assert hashlib.sha256(raw).hexdigest() == '6c11d70288995866698114cc6301da01f28fec6007eb0234f7eae6a5aeac62ae'
assert hashlib.sha256(out).hexdigest() == 'dd06b67a1ee4390792402cc814acfdbc9cb49a52ad396ff13de7fe3422136bb8'
b = json.loads(raw)
assert b['year'] == 1896 and '1928' in b['edition']
ch, = [ch for ch in b['chapters'] if ch['no'] == '3']
refs = ch['paras'][35]['c']
assert refs == [[119, 0, 'Jude 9.', [[30681, 30681]]], [289, 0, 'Jude 9.', [[30681, 30681]]], [384, 0, 'Revelation 12:10.', [[30901, 30901]]]]
refs[1][3], refs[2][3] = refs[2][3], refs[1][3]
assert b == json.loads(out)
print('Only the two exact destinations in MB 3.36 were swapped; no displayed author text, labels, or other match changed.')
