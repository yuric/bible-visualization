"""Pictures for a reader: whole pages side by side, and sheets of numbered crops for the work list."""
import os,re
from PIL import Image,ImageDraw,ImageFont
import pages
def font(n):
    for f in ('/System/Library/Fonts/Supplemental/Arial Unicode.ttf','/System/Library/Fonts/Helvetica.ttc'):
        if os.path.exists(f): return ImageFont.truetype(f,n)
    return ImageFont.load_default()
def picture(book,scan,n): return Image.open(f'{pages.folder(book,scan)}/{n:04d}.png').convert('L')
def contact(book,scan,leaves,out,tall=1100,across=3):
    """several whole pages in one picture"""
    P=[picture(book,scan,n) for n in leaves]; P=[p.resize((round(p.width*tall/p.height),tall)) for p in P]; rows=[P[i:i+across] for i in range(0,len(P),across)]; w=max(sum(p.width+10 for p in r) for r in rows); im=Image.new('L',(w,len(rows)*(tall+30)),255); d=ImageDraw.Draw(im); k=0
    for y,r in enumerate(rows):
        x=0
        for p in r: im.paste(p,(x,y*(tall+30)+30)); d.text((x+5,y*(tall+30)+4),f'leaf {leaves[k]}',0,font(20)); x+=p.width+10; k+=1
    im.save(out)
def crops(book,S,D,out,wide=930,tall=118,rows=15):
    """numbered crops, two across, for the work list: the line with a little of its neighbours, the doubtful word underlined"""
    para=[x for x in D if x.why.startswith('paragraph')]; D=[x for x in D if x not in para]; paras(book,S,para,out,wide)
    per=rows*2; cache={}; F=font(24)
    for k in range(0,len(D),per):
        part=D[k:k+per]; im=Image.new('L',(2*(wide+10),(tall+34)*((len(part)+1)//2)),255); d=ImageDraw.Draw(im)
        for i,x in enumerate(part):
            if x.leaf not in cache: cache={x.leaf:picture(book,S['scans'][0],x.leaf)}
            p=cache[x.leaf]; a,b,c,e=x.box; mx,my=(a+c)/2,(b+e)/2; big=e-b>tall-20; h=max(tall,min(e-b+60,3*tall)) if big else tall; w=wide*h/tall; l=max(0,min(p.width-w,mx-w/2)) if p.width>w else 0
            q=Image.new('L',(int(w),int(h)),255); q.paste(p.crop((int(l),max(0,int(my-h/2)),int(min(l+w,p.width)),int(min(my+h/2,p.height)))),(0,max(0,-int(my-h/2)))); s=tall/h; q=q.resize((wide,tall)) if q.size!=(wide,tall) else q; X=(i%2)*(wide+10); Y=(i//2)*(tall+34); im.paste(q,(X,Y+32)); d.line((X+(a-l)*s,Y+32+min(tall-2,(e-my+h/2)*s+5),X+(c-l)*s,Y+32+min(tall-2,(e-my+h/2)*s+5)),0,3)
            d.text((X+4,Y+2),f'{x.n}  p.{x.page}  «{x.word}»  {x.why}',0,F); d.line((X,Y,X+wide,Y),0,1)
        im.save(f'{out}/sheet{k//per+1:02d}.png')

def paras(book,S,D,out,wide=930,tall=230,rows=9):
    """does a paragraph begin here? three lines before and after, over the whole width of the page; the line is marked at both sides"""
    F=font(24)
    for k in range(0,len(D),rows*2):
        part=D[k:k+rows*2]; im=Image.new('L',(2*(wide+10),(tall+34)*((len(part)+1)//2)),255); d=ImageDraw.Draw(im)
        for i,x in enumerate(part):
            p=picture(book,S['scans'][0],x.leaf); my=(x.box[1]+x.box[3])/2; h=p.width*tall/wide; q=Image.new('L',(p.width,int(h)),255); y0=int(my-h/2); q.paste(p.crop((0,max(0,y0),p.width,min(p.height,y0+int(h)))),(0,max(0,-y0))); q=q.resize((wide,tall)); X=(i%2)*(wide+10); Y=(i//2)*(tall+34); im.paste(q,(X,Y+32))
            for z in (X+3,X+wide-23): d.rectangle((z,Y+32+tall//2-4,z+20,Y+32+tall//2+4),fill=0)
            d.text((X+4,Y+2),f'{x.n}  p.{x.page}  {x.why[11:]}  «{x.word[:30]}»',0,F); d.line((X,Y,X+wide,Y),0,1)
        im.save(f'{out}/sheet_paragraphs{k//(rows*2)+1:02d}.png')
