"""Reconstruct SG2's missing leaves and split the two uses of the original leaf 146."""
import re
import subprocess
from PIL import Image
from pypdf import PdfReader, PdfWriter

def picture(pdf, leaf, dpi, tmp):
    stem = tmp/'render'
    subprocess.run(['pdftoppm','-gray','-png','-singlefile','-r',str(dpi),
                    '-f',str(leaf),'-l',str(leaf),str(pdf),str(stem)], check=True)
    with Image.open(stem.with_suffix('.png')) as im:
        return im.convert('L')

def size(obj):
    header = obj.partition('>')[0]
    return tuple(int(re.search(key+r'="(\d+)"',header)[1]) for key in ('width','height'))

def insert(left, facsimile, objects, tmp):
    # The missing spreads use 950-pixel columns in the 300-dpi first witness.
    spread = Image.new('L',(2495,1968),255)
    lines = []
    for side, printed in enumerate((left,left+1)):
        leaf = printed+226
        obj = objects[leaf]
        width,_ = size(obj)
        im = picture(facsimile,leaf,360,tmp)
        im = im.point([max(0,min(255,round((v-40)*255/160))) for v in range(256)])
        boxes = [tuple(map(int,c.split(',')[:4])) for c in re.findall(r'<WORD coords="([\d,]+)"',obj)]
        lo = sorted(min(a,c) for a,b,c,d in boxes)[len(boxes)//20]
        hi = sorted(max(a,c) for a,b,c,d in boxes)[-len(boxes)//20]
        scale = 950/((hi-lo)*im.width/width)
        im = im.resize((round(im.width*scale),round(im.height*scale)),Image.Resampling.LANCZOS)
        k = im.width/width
        x,y = round((1370 if side else 150)-lo*k),60
        crop = im.crop((max(0,-x),0,im.width,min(im.height,spread.height-y)))
        right = spread.width if side else 1230
        crop = crop.crop((0,0,min(crop.width,right-max(0,x)),crop.height))
        spread.paste(crop,(max(0,x),y))
        def transform(m):
            a,b,c,d = map(int,m[1].split(',')[:4])
            return f'coords="{round(a*k+x)},{round(b*k+y)},{round(c*k+x)},{round(d*k+y)}"'
        for line in re.findall(r'<LINE>(.*?)</LINE>',obj,re.S):
            lines.append('<LINE>'+re.sub(r'coords="([\d,]+)"',transform,line)+'</LINE>')
    return spread, 'width="2495" height="1968">\n'+'\n'.join(lines)+'\n</OBJECT>\n'

def split_object(obj, upper):
    width,height=size(obj)
    lines=[]
    for line in re.findall(r'<LINE>(.*?)</LINE>',obj,re.S):
        kept=[]
        for m in re.finditer(r'<WORD [^>]*>.*?</WORD>',line,re.S):
            x,y=map(int,re.search(r'coords="([\d,\-]+)"',m[0])[1].split(',')[:2])
            if (x/width<.5 and .085<y/height<.375)==upper:
                kept.append(m[0])
        if kept: lines.append('<LINE>'+'\n'.join(kept)+'</LINE>')
    return f'width="{width}" height="{height}">\n'+'\n'.join(lines)+'\n</OBJECT>\n'

def whole(original, archive_xml, facsimile, facsimile_xml, tmp, output):
    fac = facsimile_xml.decode().split('<OBJECT ')
    header,*objects = archive_xml.decode().split('<OBJECT ')
    originals = PdfReader(original).pages
    if len(originals)!=152 or len(objects)!=152 or len(fac)!=535:
        raise ValueError('Unexpected SG2 page sequence')
    pages=list(originals)
    def add_image(im,name):
        path=tmp/(name+'.pdf')
        im.save(path,resolution=300.0,quality=95)
        return PdfReader(path).pages[0]
    for left, pos in ((210,104),(124,62)):
        im,obj=insert(left,facsimile,fac,tmp)
        pages.insert(pos,add_image(im,str(left)))
        objects.insert(pos,obj)
    im=picture(original,146,300,tmp)
    middle=im.width//2
    band=(0,round(im.height*.085),middle,round(im.height*.375))
    upper=Image.new('L',im.size,255)
    upper.paste(im.crop(band),band[:2])
    lower=im.copy()
    lower.paste(255,band)
    # Two inserted spreads move original leaf 146 to index 147.
    obj=objects[147]
    pages[147]=add_image(upper,'upper')
    pages.append(add_image(lower,'lower'))
    objects[147]=split_object(obj,True)
    objects.append(split_object(obj,False))
    writer=PdfWriter()
    for page in pages: writer.add_page(page)
    writer.write(output)
    return '<OBJECT '.join([header,*objects]).encode()
