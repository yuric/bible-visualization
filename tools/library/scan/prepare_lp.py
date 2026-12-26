"""LP's close-set lines: reproduce the local Vision pass and map boxes back to the printed page."""
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import tempfile
from functools import lru_cache
from PIL import Image
import pages

GAP=44
@lru_cache(maxsize=1)
def inventory():
    return json.loads((Path(__file__).parent/'preparation-pages'/'LP.json').read_text())

def signature(data):
    return hashlib.sha256(json.dumps(data,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()

def path(item,leaf):
    return Path(pages.SRC)/'LP'/'work'/'apart'/str(inventory()[item]['index'])/f'{leaf:04}.back.json'

def checked(item,leaf):
    f=path(item,leaf)
    if not f.is_file():
        raise FileNotFoundError(f'Missing LP reading at {item} leaf {leaf}; run scan.py reread LP after read LP')
    data=json.loads(f.read_text())
    if signature(data)!=inventory()[item]['leaves'][str(leaf)]:
        raise ValueError(f'LP separated reading differs for {item} leaf {leaf}')
    return data

def verify():
    for item,record in inventory().items():
        for leaf in record['leaves']: checked(item,int(leaf))

def gaps(im,readings):
    rows=[]
    for engine in ('t','a'):
        for line in readings.get(engine,[]):
            if sum(len(w[0]) for w in line)<3: continue
            center=statistics.median((w[2]+w[4])/2 for w in line)
            height=statistics.median(w[4]-w[2] for w in line)
            if height<70 and all(abs(center-y)>24 for y in rows): rows.append(center)
    rows.sort()
    w,h=im.size
    density=im.crop((int(w*.12),0,int(w*.9),h)).point(lambda v:255 if v<128 else 0).resize((1,h),Image.Resampling.BOX)
    ink=density.load(); cuts=[]
    for a,b in zip(rows,rows[1:]):
        if b-a<30: continue
        lo,hi=int(a+(b-a)*.35),int(b-(b-a)*.3)
        cuts.append(min(range(lo,hi+1),key=lambda y:(ink[0,y],abs(y-(a+b)/2))))
    return cuts

def separated(im,cuts):
    w,h=im.size
    out=Image.new('L',(w,h+GAP*len(cuts)),255)
    start=0
    for i,end in enumerate(cuts+[h]):
        out.paste(im.crop((0,start,w,end)),(0,start+GAP*i))
        start=end
    return out

def map_back(data,cuts,height):
    def original(y):
        shift=0
        for i,c in enumerate(cuts):
            pos=c+GAP*i
            if y>=pos+GAP: shift=GAP*(i+1)
            elif y>pos: return c
        return y-shift
    for name in ('on','off'):
        for line in data[name]:
            for b in [line['b'],*line['w']]:
                h=b[3]-b[1]; middle=original((b[1]+b[3])/2)
                b[1],b[3]=round(middle-h/2),round(middle+h/2)
    data['h']=height
    return data

def reread(settings):
    exe=None
    for scan in settings['scans']:
        item=scan['item']
        for key,expected in inventory()[item]['leaves'].items():
            n=int(key); dest=path(item,n)
            if dest.exists():
                checked(item,n)
                continue
            dest.parent.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
                stem=Path(tmp)/f'{n:04}'
                with Image.open(Path(pages.folder('LP',scan))/(stem.name+'.png')) as src:
                    im=src.convert('L')
                cuts=gaps(im,pages.readings('LP',scan,n)[2])
                separated(im,cuts).save(stem.with_suffix('.png'))
                if exe is None: exe=pages.program()
                subprocess.run([exe,pages.pdf('LP',scan),tmp,'72',str(n),str(n)],check=True)
                data=map_back(json.loads(stem.with_suffix('.json').read_text()),cuts,im.height)
                if signature(data)!=expected:
                    raise ValueError(f'Vision output differs from the reviewed LP reading: {item} leaf {n}')
                completed=stem.with_suffix('.back.json')
                completed.write_text(json.dumps(data))
                try: os.link(completed,dest)
                except FileExistsError: checked(item,n)
    verify()

def for_merge(scan,leaf,R):
    item=scan['item']
    if str(leaf) in inventory()[item]['leaves']:
        data=checked(item,leaf)
        R['v'],R['u']=pages.seen(data['on']),pages.seen(data['off'])
    for engine in ('v','u'):
        hs=[statistics.median(w[4]-w[2] for w in line) for line in R.get(engine,[]) if len(line)>3]
        if len(hs)>8:
            limit=1.45*statistics.median(hs)
            R[engine]=[line for line in R[engine] if statistics.median(w[4]-w[2] for w in line)<limit or
                       not any(c.islower() for w in line for c in w[0])]
    return R
