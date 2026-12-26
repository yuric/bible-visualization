from pathlib import Path
import json, hashlib
import argparse
parser = argparse.ArgumentParser(description='Regenerate the audited T4 print-faithful scanner cache from the exact reviewed baseline.')
parser.add_argument('source', type=Path)
parser.add_argument('output', type=Path)
args = parser.parse_args()
if args.source.resolve() == args.output.resolve(): parser.error('input and output must differ')
raw=args.source.read_bytes()
assert hashlib.sha256(raw).hexdigest()=='bf4166576a094aa9e25da0ec9f6a21ab6be04949cd0db641e94776db4af85774'
book=json.loads(raw)
edits=[
 (6,9,46,'Thou hast been','Thou has been'),
 (7,33,65,'of religious faith whose','of religous faith whose'),
 (18,4,145,'seeing thou hast not withheld','seeing thou has not withheld'),
 (18,11,146,'Because thou hast rejected','Because thou has rejected'),
 (67,15,436,'being thus led away','being thus lead away'),
 (73,15,495,'thou shalt eat the labor','thou shalt meet the labor'),
 (77,2,512,'generally, but God marks','generally, but god marks'),
 (89,12,595,'upon superstition and','upon superstitition and'),
]
count=0
for ch,ix,pg,old,new in edits:
 c=book['chapters'][ch-1]; assert c['no']==str(ch)
 p=c['paras'][ix-1]; assert p['pg']==pg and not p['c'] and 'n' not in p and p['t'].count(old)==1
 p['t']=p['t'].replace(old,new)
 count+=1
assert count==8
prepared=json.dumps(book,ensure_ascii=False,indent=0).encode('utf-8')
assert hashlib.sha256(prepared).hexdigest()=='1a44055145915c501c72603ab1d74bbbcd0eb3a2b72734ab2e44b94745465b92'
args.output.write_bytes(prepared)
