"""python3 -I scan.py <command> <ID> …   (see README.md)
start ID "Title" "Short title" YEAR   a first scans/<ID>.json from sources/<ID>/sources.json
hyphens           regenerate local compound counts from sources/<ID>/*_djvu.txt
reread ID         use local Vision for the selected lines in LP or type columns in T3 and T4 after read
prepare ID [n] [--offline]   stage and verify the inputs of a book with a special scan recipe
fetch ID          the page pictures (PDF) and the archive's own reading of every scan named in scans/<ID>.json
read ID [n]       Apple's Vision and Tesseract read every page (n = only this scan, 0, 1 …)
merge ID [p,q-r]  all readings side by side, word by word -> sources/<ID>/pdf/merged.json.gz (or only these printed pages again;
                  `merge ID pictures`: the pages named under "pictures" in the settings, after those have been changed)
build ID          the finished book -> cache_scan/<ID>.json, the work list and the reports -> sources/<ID>/work/
answer ID FILE    a reader's answers become entries of scans/<ID>.json
page ID p[,q-r]   the text of these pages of the finished book, to lay beside the picture
picture ID p OUT.png  the picture of a printed page
rulers ID p[,q-r] OUT.png [height] [across]  pages side by side with rulers in pixels, to measure pictures
crops ID OUT.png "p:words" …   lines as pictures, first and second scan side by side
feet ID   the notes at the foot of all pages on a few sheets, to be typed off into "foot_notes"
check ID   questions about the built book that need no picture: references, shared quotations, look-alike words
whole ID [n]   is everything there? the finished book against every engine's own reading of every page and the ink: words, marks (the n likeliest, 400),
           paragraphs, and every line left out, with its reason -> sources/<ID>/work/whole.txt and whole/sheet01.png …; `answer ID FILE whole`
alone ID   the book from the first scan alone against the finished one: what the second scan has changed
lines ID p[,q-r]  how the tool sees the lines of a page: kind, place, text, why
sample ID N [seed]   random pages for measuring; compare ID: the typed pages against the book (see measure.py)
clean ID          throw the page pictures away (they come back with `read`)"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)] # python3 -I leaves the script's own folder out
import json,pages
def settings(book):
    with open(f'{HERE}/../scans/{book}.json',encoding='utf8') as f: S=json.load(f)
    assert S.get('id')==book,f'scans/{book}.json has the id {S.get("id")}'
    return S
def main():
    if sys.argv[1:] == ['hyphens']:
        import lexicon
        print(len(lexicon.rebuild_hyphens()), 'compound counts written to cache_scan/hyphens.json')
        return
    if len(sys.argv)<3: print(__doc__); return
    cmd,book=sys.argv[1:3]
    if cmd in('read','merge','build','whole'): os.nice(10) # whoever works at this computer comes first
    if cmd=='start': import work; work.start(book,*sys.argv[3:]); return
    import prepare
    if cmd=='prepare' or (cmd=='fetch' and book in prepare.BOOKS):
        args=sys.argv[3:]
        indices=[int(a) for a in args if a!='--offline']
        prepare.run(book,settings(book),offline='--offline' in args,indices=indices)
        return
    if cmd=='reread':
        if book=='LP':
            import prepare_lp
            prepare_lp.reread(settings(book))
        elif book in ('T3','T4'):
            import prepare_testimonies
            prepare_testimonies.reread(book,settings(book))
        else: raise SystemExit('reread applies to LP, T3 and T4')
        return
    S=settings(book); rest=sys.argv[3:]; which=[S['scans'][int(x)] for x in rest] if cmd in('fetch','read') and rest else S['scans']
    if cmd=='fetch': pages.fetch(book,dict(S,scans=which))
    if cmd=='read':
        if book in prepare.CROP:
            # clean removes the images, including the book-specific crops.
            # Restore them from verified originals before Vision sees the PDF.
            prepare.run(book,S,offline=True,indices=[int(n) for n in rest])
        for s in which: pages.vision(book,s); pages.tesseract(book,s); pages.repair(book,s); pages.again(book,s)
    if cmd=='merge': import merge; merge.run(book,S,*rest)
    if cmd=='clean': pages.clean(book,S)
    if cmd in('build','answer','page','picture','rulers','lines','crops','feet','check','alone'): import work; getattr(work,cmd)(book,S,*rest)
    if cmd=='whole': import whole; whole.whole(book,S,*rest)
    if cmd in('sample','compare'): import measure; getattr(measure,cmd)(book,S,*rest)
if __name__=='__main__': main()
