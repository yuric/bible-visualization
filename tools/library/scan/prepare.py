"""Prepare local scan inputs from pinned upstream assets. Run via scan.py prepare ID."""
import gzip
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
BOOKS = {'SG1','SG2','WES','BCC','T1','T2','T3','T4','LP'}
FACSIMILE = 'spiritualgiftsgr0000vari'
BOUND = 'testimoniesforch341whit'
SLICES = {'SG1':(FACSIMILE,23,225),'SG2':(FACSIMILE,229,526),
          'T3':(BOUND,1,580),'T4':(BOUND,599,1275)}
CROP = {'T1':((3366,4561),(656,484,2696,4160)),
        'T2':((3399,4554),(752,496,2648,4040))}
def digest(path):
    with (gzip.open(path,'rb') if path.suffix=='.gz' else path.open('rb')) as f:
        return hashlib.file_digest(f,'sha256').hexdigest()

def packed(path, data):
    path.write_bytes(gzip.compress(data,compresslevel=6,mtime=0))
    return path

def require(path, allowed):
    if digest(path) not in allowed:
        raise ValueError(f'Unexpected SHA-256 for {path}')

def install(src, dst, allowed):
    require(src,allowed)
    dst.parent.mkdir(parents=True,exist_ok=True)
    if dst.exists():
        require(dst,allowed)
        return
    # Both paths are on the book's filesystem. Link atomically without
    # replacing another process's completed output.
    try: os.link(src,dst)
    except FileExistsError: require(dst,allowed)

def raw_inputs(book, root, records, pins, tmp, offline):
    import pages
    raw=root/'upstream'
    found={}
    for item,rec in records.items():
        for ext, key, urlkey in [('.pdf','pdf','pdf'),('_djvu.xml.gz','xml','xml')]:
            if urlkey not in rec: continue
            name=item+ext
            sha=pins['pdf'][item] if key=='pdf' else rec['sha256']
            cached=raw/name
            original=(root/'pdf' if key=='pdf' else root)/name
            src=next((p for p in (cached,original) if p.exists()),None)
            if src is None:
                if offline: raise FileNotFoundError(f'Provide {name} in {raw}')
                fetched=tmp/name
                pages.fetch_input(fetched,rec[urlkey],rec if key=='xml' else None)
                install(fetched,cached,{sha})
                src=cached
            require(src,{sha})
            found[item,key]=src
    return found

def sliced(pdf, bounds, path):
    from pypdf import PdfReader,PdfWriter
    reader=PdfReader(pdf); writer=PdfWriter()
    first,last=bounds
    for i in range(first-1,last): writer.add_page(reader.pages[i])
    writer.write(path)

def resized(book,pdf,path):
    from pypdf import PdfReader,PdfWriter,Transformation
    reader=PdfReader(pdf); writer=PdfWriter()
    for i,page in enumerate(reader.pages):
        if i in (0,len(reader.pages)-1):
            if book=='WES': page.scale_by(.4)
            else:
                # The two single covers occupy the left of the first and
                # last two-page spread. The unused half stays white.
                W,H=float(page.mediabox.width),float(page.mediabox.height)
                spread=writer.add_blank_page(width=W,height=H/2)
                spread.merge_transformed_page(page,Transformation().scale(.5))
                continue
        writer.add_page(page)
    writer.write(path)

def block_xml(path,full,box):
    import pages
    rows=[]; x,y,right,bottom=box; w,h=right-x,bottom-y
    for W,H,lines in pages.archive_pages(str(path)):
        rows.append(f'<OBJECT width="{w}" height="{h}">\n')
        for line in lines:
            words=[]
            for word,a,b,c,d,conf in line:
                a,c=round(a*full[0]/W)-x,round(c*full[0]/W)-x
                b,d=round(b*full[1]/H)-y,round(d*full[1]/H)-y
                if 0<=(a+c)/2<=w and 0<=(b+d)/2<=h:
                    words.append(f'<WORD coords="{a},{d},{c},{b}" x-confidence="{round(conf*100)}">{html.escape(word)}</WORD>')
            if words: rows.append('<LINE>'+' '.join(words)+'</LINE>\n')
    return ''.join(rows).encode()

def crop_leaf(pdf,n,full,box,tmp):
    from PIL import Image
    stem=tmp/'leaf'
    subprocess.run(['pdftoppm','-gray','-png','-singlefile','-r','600','-f',str(n),'-l',str(n),str(pdf),str(stem)],check=True)
    with Image.open(stem.with_suffix('.png')) as im:
        if max(abs(a-b) for a,b in zip(im.size,full))>2:
            raise ValueError(f'Unexpected geometry on PDF leaf {n}: {im.size}')
        large=im.convert('L').crop(box)
    small=large.resize((round(large.width*.75),round(large.height*.75)),Image.Resampling.LANCZOS)
    return small,large

def margin_xml(data):
    pieces=data.decode().split('<OBJECT ')
    for i,obj in enumerate(pieces[1:],1):
        head,sep,body=obj.partition('>')
        w,h=[int(re.search(k+r'="(\d+)"',head)[1]) for k in ('width','height')]
        if w<=2000: continue
        dx,dy=(2850-w)//2,(4300-h)//2
        head=re.sub(r'width="\d+"','width="2850"',head)
        head=re.sub(r'height="\d+"','height="4300"',head)
        def move(m):
            vals=list(map(int,m[1].split(',')))
            return 'coords="'+','.join(str(v+(dx if j in (0,2) else dy)) for j,v in enumerate(vals))+'"'
        pieces[i]=head+sep+re.sub(r'coords="([\d,\-]+)"',move,body)
    return '<OBJECT '.join(pieces).encode()

def derive(book,settings,raw,tmp,selected=None):
    result={}
    scans=settings['scans']
    if selected is None: selected=scans
    items={s['item'] for s in selected}
    if book in SLICES and SLICES[book][0] in items:
        item,first,last=SLICES[book]
        dst=next(s['pdf'] for s in scans if s['item']==item)
        path=tmp/dst
        sliced(raw[item,'pdf'],(first,last),path)
        result['pdf/'+dst]=path
    if book=='SG2' and scans[0] in selected:
        from prepare_sg2 import whole
        scan=scans[0]; item=scan['item']; pdf=tmp/scan['pdf']
        xml=whole(raw[item,'pdf'],gzip.decompress(raw[item,'xml'].read_bytes()),
                  raw[FACSIMILE,'pdf'],gzip.decompress(raw[FACSIMILE,'xml'].read_bytes()),tmp,pdf)
        result['pdf/'+scan['pdf']]=pdf
        result[scan['xml']]=packed(tmp/scan['xml'],xml)
    if book in ('WES','BCC'):
        scan=scans[0]; item=scan['item']; pdf=tmp/scan['pdf']
        resized(book,raw[item,'pdf'],pdf)
        result['pdf/'+scan['pdf']]=pdf
        if book=='BCC':
            parts=gzip.decompress(raw[item,'xml'].read_bytes()).split(b'<OBJECT ')
            for i in (1,len(parts)-1): parts[i]=parts[i].replace(b'width="4200"',b'width="8400"',1)
            result[scan['xml']]=packed(tmp/scan['xml'],b'<OBJECT '.join(parts))
    if book in CROP and scans[0] in selected:
        scan=scans[0]; item=Path(scan['pdf']).stem
        result[scan['xml']]=packed(tmp/scan['xml'],block_xml(raw[item,'xml'],*CROP[book]))
    if book=='LP' and scans[1] in selected:
        scan=scans[1]; data=gzip.decompress(raw[scan['item'],'xml'].read_bytes())
        result[scan['xml']]=packed(tmp/scan['xml'],margin_xml(data))
    return result

def targets(book,settings,raw,derivatives):
    """Pass unmodified sources through under the filenames expected by scan.py."""
    result=dict(derivatives)
    for scan in settings['scans']:
        item=scan['item']
        source=Path(scan['pdf']).stem if book in CROP else item
        pdf='pdf/'+scan.get('pdf',item+'.pdf')
        if pdf not in result: result[pdf]=raw[source,'pdf']
        xml=scan.get('xml',item+'_djvu.xml.gz')
        if xml and xml not in result: result[xml]=raw[source,'xml']
    return result

def png_hashes(book):
    """Read pixel hashes for every prepared image from the compact per-book index."""
    path=HERE/'preparation-pages'/f'{book}.sha256'
    return [line.split() for line in path.read_text().splitlines()]

def pixels(path,size=None):
    from PIL import Image
    with Image.open(path) as im:
        if im.mode!='L' or (size is not None and im.size!=size): raise ValueError(f'Unexpected image geometry: {path}')
        return hashlib.sha256(im.tobytes()).hexdigest()

def crops(book,pdf,root,tmp,items):
    import pages
    records=png_hashes(book)
    if len(records)!=pages.count(str(pdf)): raise ValueError(f'{book}: wrong PDF page count')
    for n,hashes in enumerate(records,1):
        dest=[root/'pdf'/(book+'-'+s)/f'{n:04}.png' for s in ('block','again')]
        left,top,right,bottom=CROP[book][1]
        full=(right-left,bottom-top)
        sizes=(tuple(round(v*.75) for v in full),full)
        wanted=[i for i,path in enumerate(dest) if path.parent.name in items]
        for i in wanted:
            path,sha,size=dest[i],hashes[i],sizes[i]
            if path.exists() and pixels(path,size)!=sha: raise ValueError(f'Unexpected crop: {path}')
        if all(dest[i].exists() for i in wanted): continue
        images=crop_leaf(pdf,n,*CROP[book],tmp)
        for i in wanted:
            path,im,sha=dest[i],images[i],hashes[i]
            if hashlib.sha256(im.tobytes()).hexdigest()!=sha:
                raise ValueError(f'Renderer produced different pixels for {path}')
            if path.exists(): continue
            generated=tmp/(path.parent.name+'.png')
            im.save(generated)
            path.parent.mkdir(parents=True,exist_ok=True)
            try: os.link(generated,path)
            except FileExistsError:
                if pixels(path,im.size)!=sha: raise ValueError(f'Unexpected crop: {path}')
            finally: generated.unlink()

def run(book,settings,offline=False,indices=()):
    import pages
    if book not in BOOKS: raise ValueError(f'No input preparation for {book}')
    pins=json.loads((HERE/'preparation-hashes.json').read_text())[book]
    records=json.loads((HERE/'archive-inputs.json').read_text())[book]
    scans=settings['scans']
    selected=[scans[i] for i in indices] if indices else scans
    items={scan['item'] for scan in selected}
    needed={Path(scan['pdf']).stem for scan in selected} if book in CROP else set(items)
    if book=='SG2' and scans[0] in selected: needed.add(FACSIMILE)
    records={key:records[key] for key in sorted(needed)}
    root=Path(pages.SRC)/book
    root.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.prepare-',dir=root) as folder:
        tmp=Path(folder)
        raw=raw_inputs(book,root,records,pins,tmp,offline)
        derivatives=derive(book,settings,raw,tmp,selected)
        for rel,path in targets(book,dict(scans=selected),raw,derivatives).items():
            dst=root/rel
            if rel in derivatives:
                expected={pins['expected'][rel]}
                if rel in pins.get('generated',{}): expected.add(pins['generated'][rel])
            else:
                expected={digest(path)} # raw_inputs already checked the upstream pin
            if rel not in derivatives and not dst.exists():
                # The scanner may replace its working files. Keep a distinct
                # inode for the immutable upstream copy.
                separate=tmp/('copy-'+dst.name)
                shutil.copyfile(path,separate)
                path=separate
            install(path,dst,expected)
        if book in CROP: crops(book,raw[next(iter(records)),'pdf'],root,tmp,items)
    print(book,'scan inputs verified')
