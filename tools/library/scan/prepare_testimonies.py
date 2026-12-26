"""Read the narrow type columns of T3 and T4, restoring crop coordinates before use."""
from functools import lru_cache
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

from PIL import Image
import pages

BOOKS = ('T3','T4')
BORDER = 30

def signature(data):
    encoded = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(',',':'), allow_nan=False)
    return hashlib.sha256(encoded.encode()).hexdigest()

@lru_cache(maxsize=2)
def inventory(book):
    return json.loads((Path(__file__).parent/'preparation-pages'/f'{book}-vision.json').read_text())

def expected(book,item,leaf):
    return inventory(book)[item].get(str(leaf))

def destination(book,item,leaf):
    return Path(pages.SRC)/book/'work'/'column-readings'/item/f'{leaf:04}.json'

def annotations(book,item,leaf,base):
    """Return a verified replacement when it exists; leave ordinary read-stage input available."""
    path = destination(book,item,leaf)
    if not path.exists(): return base
    record = json.loads(path.read_text())
    if ((record['w'],record['h'])!=(base['w'],base['h']) or
            signature(record)!=expected(book,item,leaf)):
        raise ValueError(f'Invalid column reading for {book} {item} leaf {leaf}')
    return record

def verify(book,settings):
    for scan in settings['scans']:
        item=scan['item']
        for key,pin in inventory(book)[item].items():
            leaf=int(key); path=destination(book,item,leaf)
            if not path.exists(): path=Path(pages.folder(book,scan))/f'{leaf:04}.json'
            if not path.exists() or signature(json.loads(path.read_text()))!=pin:
                raise ValueError(f'{book} {item} leaf {leaf} needs its verified column reading; run scan.py reread {book}')

def rectangles(im, readings):
    """The archive and Tesseract boxes determine the column. Split it between ink rows."""
    words=[w for engine in ('a','t') for line in readings.get(engine,[]) for w in line
           if re.search(r'\w{3}',w[0]) and w[4]-w[2]<90]
    if len(words)<8: return []
    left,top,right,bottom=(sorted(w[i] for w in words) for i in (1,2,3,4))
    trim=len(words)//200
    x0=max(0,left[trim]-70); x1=min(im.width,right[-1-trim]+70)
    y0=max(0,top[0]-45); y1=min(im.height,bottom[-1]+45)
    intervals=[y0,y1]
    if y1-y0>700:
        crop=im.crop((x0,y0,x1,y1))
        reduced=crop.resize((max(1,crop.width//4),crop.height))
        pixels=reduced.tobytes()
        middle=crop.height//2
        counts={r:sum(v<120 for v in pixels[r*reduced.width:(r+1)*reduced.width])
                for r in range(middle-92,middle+93)}
        cut=min(range(middle-90,middle+90),key=lambda r:(sum(counts[s] for s in range(r-2,r+3)),abs(r-middle)))
        intervals.insert(1,y0+cut)
    return [(x0,a,x1,b) for a,b in zip(intervals,intervals[1:])]

def picture(im, rect):
    crop=im.crop(rect)
    bg=sorted(crop.resize((50,50)).tobytes())[1800]
    sheet=Image.new('L',(crop.width,crop.height+2*BORDER),bg)
    sheet.paste(crop,(0,BORDER))
    return sheet

def assemble(base, rects, pieces):
    """Move all line and word boxes back to the page while retaining alternates and scores."""
    out=dict(base,on=[],off=[])
    for (x,y,right,bottom),part in zip(rects,pieces,strict=True):
        if (part['w'],part['h'])!=(right-x,bottom-y+2*BORDER):
            raise ValueError('Column reading and crop have different dimensions')
        def shift(box):
            a,b,c,d=box
            return [a+x,b+y-BORDER,c+x,d+y-BORDER]
        for kind in ('on','off'):
            for line in part[kind]:
                out[kind].append(dict(line,b=shift(line['b']),w=[shift(box) for box in line['w']]))
    return out

def generate(book,scan,requests,exe,tmp):
    """Use one model invocation for at most twelve crop images."""
    specs=[]; next_crop=1
    for n,base in requests:
        full=Path(pages.folder(book,scan))/f'{n:04}.png'
        with Image.open(full) as page: im=page.convert('L')
        if (base['w'],base['h'])!=im.size: raise ValueError(f'Wrong image size: {full}')
        rects=rectangles(im,pages.readings(book,scan,n)[2])
        if not rects: raise ValueError(f'No column found for {book} {scan["item"]} leaf {n}')
        ids=range(next_crop,next_crop+len(rects))
        for i,r in zip(ids,rects): picture(im,r).save(tmp/f'{i:04}.png')
        next_crop+=len(rects)
        specs.append((n,base,rects,ids))
    subprocess.run([exe,pages.pdf(book,scan),str(tmp),'300','1',str(next_crop-1)],check=True)
    return {n:assemble(base,rects,[json.loads((tmp/f'{i:04}.json').read_text()) for i in ids])
            for n,base,rects,ids in specs}

def read_one(book,scan,n,base,exe,tmp):
    return generate(book,scan,[(n,base)],exe,tmp)[n]

def pending(book,scan):
    item=scan['item']
    for key,pin in inventory(book)[item].items():
        leaf=int(key)
        base=json.loads((Path(pages.folder(book,scan))/f'{leaf:04}.json').read_text())
        if destination(book,item,leaf).exists():
            annotations(book,item,leaf,base)
        elif signature(base)!=pin:
            yield leaf,base

def reread(book,settings):
    from itertools import islice
    exe=None
    for scan in settings['scans']:
        item=scan['item']; todo=pending(book,scan)
        while batch:=list(islice(todo,6)):
            if exe is None: exe=pages.program()
            directory=destination(book,item,batch[0][0]).parent
            directory.mkdir(parents=True,exist_ok=True)
            with tempfile.TemporaryDirectory(dir=directory) as folder:
                tmp=Path(folder)
                results=generate(book,scan,batch,exe,tmp)
                for leaf,data in results.items():
                    if signature(data)!=expected(book,item,leaf):
                        raise ValueError(f'Vision output differs from the reviewed {book} reading: {item} leaf {leaf}')
                for leaf,data in results.items():
                    ready=tmp/f'column-{leaf}.json'
                    ready.write_text(json.dumps(data,ensure_ascii=False))
                    try: os.link(ready,destination(book,item,leaf))
                    except FileExistsError: annotations(book,item,leaf,data)
    verify(book,settings)
