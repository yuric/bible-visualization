import hashlib,json
from pathlib import Path
r=Path(__file__).resolve().parents[1]
body=(r/'cache/AFU.json').read_bytes()
assert hashlib.sha256(body).hexdigest()=='ad63b70e4cef66eedd6d0e51c7f2de64c804d05793513230ad7c4db951364f18'
assert body==(r/'cache_scan/AFU.json').read_bytes()
d=json.loads(body);a,b=d['chapters']
assert (d['year'],d['edition'])==(1912,'1912, The College Press, Loma Linda, California')
assert [(a['no'],a['title'],len(a['paras'])),(b['no'],b['title'],len(b['paras']))]==[('1','Growth in Grace Essential',13),('2','An Appeal for Unity and Confidence',22)]
def scope(ch,firstpg,lastpg,opening,closing):
 ps=ch['paras'];assert ps[0]['pg']==firstpg and ps[-1]['pg']==lastpg
 assert ps[0]['t'].startswith(opening) and ps[-1]['t'].endswith(closing)
scope(a,3,8,'As we were coming from Los Angeles,','unto the end of the world.”')
scope(b,8,16,'There are lessons in this chapter that we have not yet learned.','May God bless you every one, is my prayer.')
ps=[p for c in (a,b) for p in c['paras']]
assert not any(any(x in p['t'] for x in ('After reading and commenting briefly','Mrs. White said:','Mrs. E. G. White and her secretary planned')) for p in ps)
assert [c for p in ps for c in p['c']]==[[69,24,'sixth chapter of Matthew',[[23283,23316]]]]
print('Unchanged exact cache, two guarded addresses, attributed prose boundaries, one Matthew 6 link.')
