"""python3 -I scan/test_scan.py   what must never happen to good data: no PDF, no Vision and no network needed"""
import sys,os,json,gzip,tempfile,types,unittest,io,contextlib
from unittest import mock
HERE=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[HERE,os.path.dirname(HERE)]
from PIL import Image
from pathlib import Path
import hashlib,subprocess
import common,pages,merge,layout,finish,work,accept,scan,lexicon,pack
def put(f,x):
    os.makedirs(os.path.dirname(f),exist_ok=True)
    with open(f,'w',encoding='utf8') as o: json.dump(x,o)
def get(f):
    with open(f,encoding='utf8') as o: return o.read()
class Case(unittest.TestCase):
    def setUp(s):
        t=tempfile.TemporaryDirectory(); s.addCleanup(t.cleanup); s.t=t.name; os.makedirs(s.t+'/scan'); s.d=s.t+'/X/pdf/item'; os.makedirs(s.d); s.calls=[]
        for m in (pages,merge): s.patch(m,'SRC',s.t)
        for m in (scan,accept,work): s.patch(m,'HERE',s.t+'/scan')
        q=contextlib.redirect_stdout(io.StringIO()); s.said=q.__enter__(); s.addCleanup(q.__exit__,None,None,None)
    def patch(s,o,name,new): p=mock.patch.object(o,name,new); p.start(); s.addCleanup(p.stop)
class Bootstrap(Case):
    def setUp(s):
        super().setUp()
        s.patch(pages, 'HERE', s.t+'/scan')
        s.patch(pages.time, 'sleep', lambda n: None)
        s.xml = b'<DjVuXML/>'
        s.record = dict(pdf='https://archive.org/download/item/item.pdf',
                        xml='https://archive.org/download/item/item_djvu.xml',
                        bytes=len(s.xml), sha256=hashlib.sha256(s.xml).hexdigest())
        put(s.t+'/scan/archive-inputs.json', {'X': {'item': s.record}})
        s.inputs = {s.record['pdf']: b'%PDF-1.5', s.record['xml']: s.xml}
        def curl(args, check):
            url = args[-1]
            s.calls.append(url)
            Path(args[args.index('-o')+1]).write_bytes(s.inputs[url])
        s.patch(pages.subprocess, 'run', curl)
        s.xml_path = Path(s.t)/'X/item_djvu.xml.gz'

    def fetch(s):
        pages.fetch('X', {'scans': [{'item': 'item'}]})

    def test_fetch_and_resume(s):
        s.fetch()
        s.assertEqual(gzip.decompress(s.xml_path.read_bytes()), s.xml)
        s.assertEqual(s.calls, [s.record['pdf'], s.record['xml']])
        s.fetch()
        s.assertEqual(len(s.calls), 2)
        s.xml_path.unlink()
        s.fetch()
        s.assertEqual(s.calls[2:], [s.record['xml']])
        s.xml_path.write_bytes(gzip.compress(b'wrong'))
        with s.assertRaises(ValueError): s.fetch()
        s.assertEqual(s.xml_path.read_bytes()[:2], b'\x1f\x8b')

    def test_selected_fetch_from_cli(s):
        put(s.t+'/scans/X.json', {'id': 'X', 'scans': [{'item':'unused'}, {'item':'item'}]})
        s.patch(sys, 'argv', ['scan.py','fetch','X','1'])
        scan.main()
        s.assertEqual(s.calls, [s.record['pdf'],s.record['xml']])

    def test_legacy_pdf(s):
        # Other IDs can still supply their own PDF filename and URL.
        path = Path(s.t)/'Y/pdf/custom.pdf'
        path.parent.mkdir(parents=True)
        path.write_bytes(b'legacy existing file')
        pages.fetch('Y', {'scans':[{'item':'item','pdf':'custom.pdf','xml':False}]})
        s.assertEqual(s.calls, [])
        s.assertEqual(path.read_bytes(), b'legacy existing file')

    def test_rejected_downloads(s):
        s.inputs[s.record['pdf']] = b'<html>'
        with s.assertRaises(ValueError): s.fetch()
        s.assertFalse(Path(s.t+'/X/pdf/item.pdf').exists())
        s.inputs[s.record['pdf']] = b'%PDF-1.5'
        for bad in [b'', b'x'*len(s.xml), s.xml+b' ']:
            s.inputs[s.record['xml']] = bad
            with s.assertRaises(ValueError): s.fetch()
            s.assertFalse(s.xml_path.exists())
        def denied(args, check):
            raise subprocess.CalledProcessError(22, args)
        s.patch(pages.subprocess, 'run', denied)
        with s.assertRaises(subprocess.CalledProcessError): s.fetch()
        s.assertFalse(s.xml_path.exists())

    def test_hyphens(s):
        s.patch(common, 'HERE', s.t)
        put(s.t+'/scan/hyphens.json', {'some-thing': [6, 1]})
        s.assertEqual(lexicon.hyphens(), {'some-thing': [6, 1]})
        with s.assertRaises(FileNotFoundError): lexicon.rebuild_hyphens()
        src = Path(s.t)/'sources/X'
        src.mkdir(parents=True)
        (src/'one_djvu.txt').write_text('new-born new-born newborn')
        s.patch(sys, 'argv', ['scan.py', 'hyphens'])
        scan.main()
        s.assertEqual(lexicon.hyphens(), {'new-born': [2, 1]})
        s.assertEqual(json.loads(get(s.t+'/scan/hyphens.json')), {'some-thing': [6, 1]})

class TesseractOutput(Case):
    def test_incomplete_and_retry(s):
        d = Path(s.d)
        (d/'0001.png').touch()
        final = d/'0001.tsv'
        stale = d/'0001.part.tsv'
        header = '\t'.join(pages.TSV_HEADER)+'\n'
        blank = header+'1\t1\t0\t0\t0\t0\t0\t0\t10\t10\t-1\t\n'
        scan = {'item':'item'}
        for code, data, error in [(1,blank,RuntimeError),(0,None,FileNotFoundError),
                                  (0,header,ValueError),(0,blank+'5\t1',ValueError),
                                  (0,blank,None)]:
            stale.write_text(blank)
            def run(args, **kwargs):
                if data is not None:
                    Path(args[2]+'.tsv').write_text(data)
                return types.SimpleNamespace(returncode=code, stderr='fixture')
            with mock.patch.object(pages.subprocess, 'run', run):
                if error:
                    with s.assertRaises(error): pages.tesseract('X', scan, jobs=1)
                    s.assertFalse(final.exists())
                else:
                    pages.tesseract('X', scan, jobs=1)
                    s.assertEqual(final.read_text(), blank)
            s.assertFalse(stale.exists())
            s.assertEqual(set(p.name for p in d.iterdir()), {'0001.png'} | ({'0001.tsv'} if not error else set()))

class Chapters(Case):
    def test_named(s):
        for label,book,numbers in [
            ('twenty-eighth, twenty-ninth, and seventy-eighth psalms',18,[28,29,78]),
            ('one hundred and twentieth and twenty-first psalms',18,[120,121]),
            ('101st psalm',18,[101]),
            ('seventh and fourteenth chapters of Revelation',65,[7,14]),
            ('third, fourth and fifth chapters of Acts',43,[3,4,5]),
            ('eighth chapter of Daniel',26,[8])]:
            t='the '+label+' here'
            r=common.named(t,[])
            s.assertEqual(r,[[4,len(label),label,[common.rng(book,i,None) for i in numbers]]])
            s.assertEqual(common.named(t,r),r)
        for bad in ['151st psalm','one hundred and fifty-first psalm','twelfth chapter of Jude','hundred and first psalm','second chapter of Daniel 8']:
            s.assertEqual(common.named(bad,[]),[])

class Pictures(Case):
    def setUp(s):
        super().setUp(); s.patch(pages.subprocess,'run',s.program); s.patch(pages,'program',lambda:'ocr'); s.patch(pages,'dpi',lambda *a:72)
    def program(s,c,**k):
        """Apple's program makes 100x150 and refuses page 3, pdftoppm makes 101x150 or what it is told"""
        s.calls.append(c)
        if c[0]=='ocr':
            assert c[-1]=='pictures','a page was read again'
            if c[4]!='3': Image.new('L',(100,150)).save(f'{c[2]}/{int(c[4]):04d}.png')
        else: Image.new('L',(int(c[c.index('-scale-to-x')+1]),int(c[c.index('-scale-to-y')+1])) if '-scale-to-x' in c else (101,150)).save(c[-1]+'.png')
        return types.SimpleNamespace(returncode=0,stdout='',stderr='')
    def size(s,n):
        with Image.open(f'{s.d}/{n:04d}.png') as im: return im.size
    def test_ordinary(s):
        s.patch(pages,'leaves',lambda *a:3); S=[(100,150),(90,140),(101,150)]
        for n,(w,h) in enumerate(S,1): put(f'{s.d}/{n:04d}.json',dict(w=w,h=h,on=[],off=[],mine=n)); Image.new('L',(w,h)).save(f'{s.d}/{n:04d}.png')
        open(s.d+'/0002.again','w').close(); old=[get(f'{s.d}/{n:04d}.json') for n in (1,2,3)]
        pages.clean('X',dict(scans=[dict(item='item')])); s.assertFalse([f for f in os.listdir(s.d) if f.endswith('.png')])
        pages.vision('X',dict(item='item')); s.assertEqual([s.size(n) for n in (1,2,3)],S); s.assertEqual([get(f'{s.d}/{n:04d}.json') for n in (1,2,3)],old)
        by={n:[c[0] for c in s.calls if (c[4] if c[0]=='ocr' else c[c.index('-f')+1])==str(n)] for n in (1,2,3)}; s.assertEqual(by,{1:['ocr'],2:['pdftoppm'],3:['ocr','pdftoppm']})
        s.calls.clear(); pages.vision('X',dict(item='item')); s.assertEqual(s.calls,[])
    def test_other_size(s):
        s.patch(pages,'leaves',lambda *a:1); put(s.d+'/0001.json',dict(w=10,h=10,on=[],off=[]))
        with s.assertRaises(AssertionError): pages.vision('X',dict(item='item'))
        s.assertFalse(os.path.exists(s.d+'/0001.png'))
    def test_half(s):
        s.patch(pages,'count',lambda f:1); put(s.d+'/halves.json',{'1':[40,101,150]}); old=get(s.d+'/halves.json')
        pages.halves('X',dict(item='item',half=True,cuts={'1':.5})); s.assertEqual([s.size(1),s.size(2)],[(40,150),(61,150)]); s.assertEqual(get(s.d+'/halves.json'),old); s.assertEqual(sorted(os.listdir(s.d)),['0001.png','0002.png','halves.json'])
    def test_half_new(s):
        s.patch(pages,'count',lambda f:1); pages.halves('X',dict(item='item',half=True,cuts={'1':.5})); s.assertEqual(json.loads(get(s.d+'/halves.json')),{'1':[50,101,150]}); s.assertEqual(s.size(1),(50,150))
class Merge(Case):
    def test_missing(s):
        s.patch(pages,'leaves',lambda *a:1); common.store(merge.merged('X'),'{"pages":[{"n":1,"m":0,"lines":[]}]}')
        for what in (None,'dots'):
            with s.assertRaises(AssertionError): merge.run('X',dict(scans=[dict(item='item')]),what)
        with gzip.open(merge.merged('X'),'rt',encoding='utf8') as o: s.assertEqual(json.load(o)['pages'][0]['n'],1)
    def test_missing_second(s):
        os.makedirs(s.t+'/X/pdf/two'); Image.new('L',(9,9)).save(s.d+'/0001.png'); s.patch(pages,'leaves',lambda *a:1); s.patch(merge,'partners',lambda *a:{1:1})
        with s.assertRaisesRegex(AssertionError,'^two:'): merge.run('X',dict(scans=[dict(item='item'),dict(item='two')]))
        s.assertFalse(os.path.exists(merge.merged('X')))
    def test_tie(s):
        s.patch(pages,'leaves',lambda b,q:1 if q=='a' else 3); s.patch(merge,'plain',lambda b,q,n:'nothing like it' if (q,n)==('b',1) else 'one two three four five six seven eight'); s.assertEqual(merge.partners('X',dict(scans=['a','b'])),{1:2})
class Decisions(Case):
    def test_exact_line_role(s):
        lines=[types.SimpleNamespace(t=t) for t in ['Elder','and Elders','Nashville.','ville.']]
        s.assertEqual(layout.role_lines(lines,'Elder'),lines[:2])
        s.assertEqual(layout.role_lines(lines,'=Elder'),[lines[0]])
        s.assertEqual(layout.role_lines(lines,'=ville.'),[lines[-1]])
        s.assertEqual(layout.role_lines(lines,'=Elders'),[])
        s.assertEqual(len(layout.role_lines(lines+lines,'=Elder')),2)
    def test_title_words(s):
        F=object.__new__(finish.Finished)
        F.S={}; F.stops=lambda:{}; F.holes=lambda:{}; F.opening={}
        # A title line can carry tentative marks, but is never used as paragraph text.
        F.pars=[dict(kind='X',first=1,T=[types.SimpleNamespace(kind='w',t='Heading')])]
        F.suspect()
    def test_reference_swap(s):
        # The same printed label appears twice. Change the second destination only.
        jude=common.parse('Jude 9')[0]; rev=common.parse('Revelation 12:10')[0]
        row=[0,0,'Jude 9.',jude]
        put(s.t+'/cache_scan/X.json',dict(id='X',chapters=[dict(no='3',paras=[dict(c=[row,row])])]))
        cfg=s.t+'/scans/X.json'
        put(cfg,dict(id='X',citation_fixes=[['3',1,2,'Jude 9.','Revelation 12:10']]))
        c=accept.book('X')['chapters'][0]['paras'][0]['c']
        s.assertEqual(c,[row,[0,0,'Jude 9.',rev]])
        put(cfg,dict(id='X',citation_fixes=[['3',1,2,'Jude 8.','Revelation 12:10']]))
        s.assertRaises(AssertionError,accept.book,'X')
    def test_reference_inherits_chapter(s):
        target=common.parse('Isaiah 3:25')[0]
        s.assertIsNone(pack.slip('Read verse 25',target))
        s.assertEqual(pack.slip('Isa. 3:24',target),'Isaiah 3:25')
    def test_range_inherits_chapter(s):
        label='from the 6th to the 15th verse'
        s.assertIsNone(pack.slip(label,common.parse('1 Corinthians 10:6-15')[0]))
        s.assertEqual(pack.slip(label,common.parse('1 Corinthians 10:6-16')[0]),'1 Corinthians 10:6–16')
    def test_named_numbered_book(s):
        label='2 Corinthians, the sixth chapter'
        s.assertIsNone(pack.slip(label,common.parse('2 Corinthians 6')[0]))
        s.assertEqual(pack.slip(label,common.parse('2 Corinthians 7')[0]),'2 Corinthians 7:1–16')
    def test_witness_spacing_changes_only_unanchored_spaces(s):
        cfg=s.t+'/scans/X.json'
        src=s.t+'/cache_scan/X.json'
        old='There it is, aword in print.'
        new='There it is, a word in print.'
        for text, replacement, anchors, valid in [
            (old, new, {}, True),
            (old+old, new, {}, False),
            ('no match', new, {}, False),
            (old, new.replace('word','words'), {}, False),
            (old, new, {'c': [[0,0,'Jude 9.',[[1,1]]]]}, False),
            (old, new, {'n': [[1,'A note']]}, False),
        ]:
            para=dict(t=text,c=[]) | anchors
            put(src,dict(id='X',chapters=[dict(no='1',paras=[para])]))
            put(cfg,dict(id='X',witness_spacing=[['1',1,old,replacement]]))
            if valid:
                s.assertEqual(accept.book('X')['chapters'][0]['paras'][0]['t'],new)
            else:
                s.assertRaises(AssertionError,accept.book,'X')
    def test_prose_links(s):
        cfg=s.t+'/scans/X.json'
        p=dict(t='Read the seventh chapter.',c=[])
        a='the seventh chapter'
        row=['4',1,a,'2 Corinthians 7']
        put(s.t+'/cache_scan/X.json',dict(id='X',chapters=[dict(no='4',paras=[p])]))
        put(cfg,dict(id='X',prose_links=[row]))
        para=accept.book('X')['chapters'][0]['paras'][0]
        s.assertEqual(para['t'],p['t'])
        s.assertEqual(para['c'],[[5,len(a),a,common.parse('2 Corinthians 7')[0]]])
        for links in [[row,row],[['4',1,'sixth chapter','2 Corinthians 7']],[['4',1,a,'2 Corinthians 109']]]:
            put(cfg,dict(id='X',prose_links=links))
            s.assertRaises(AssertionError,accept.book,'X')
    def test_prose_reference_crossing_chapters(s):
        label='John in chapters fifteen, sixteen, and seventeen'
        text='As recorded by '+label+'.'
        term=[len(text),0,'Luke 1:1.',common.parse('Luke 1:1')[0]]
        put(s.t+'/cache_scan/X.json',dict(id='X',chapters=[dict(no='6',paras=[dict(t=text,c=[term])])]))
        put(s.t+'/scans/X.json',dict(id='X',prose_links=[['6',1,label,'John 15-17']]))
        v=accept.book('X')['chapters'][0]['paras'][0]
        s.assertEqual(v['t'],text)
        s.assertEqual(v['c'],[[text.index(label),len(label),label,common.parse('John 15:1-17:26')[0]],term])
    def test_poem_boundaries(s):
        line='The author says: The first line / The last line.'
        put(s.t+'/cache_scan/X.json',dict(id='X',chapters=[dict(no='2',paras=[dict(t=line,c=[])])]))
        cfg=s.t+'/scans/X.json'
        put(cfg,dict(id='X',omit_tail=[['2',1,'The first line','The last line.','Omitted.']]))
        para=accept.book('X')['chapters'][0]['paras'][0]
        s.assertEqual(para['t'],'The author says:')
        s.assertEqual(para['n'][0][0],len(para['t']))
        put(cfg,dict(id='X',omit_tail=[['2',1,'The first line','The last line!','Omitted.']]))
        s.assertRaises(AssertionError,accept.book,'X')
    def test_footnote_boundaries(s):
        cfg=s.t+'/scans/X.json'
        src=s.t+'/cache_scan/X.json'
        def read(text,cites=None):
            put(src,dict(id='X',chapters=[dict(no='2',paras=[dict(t=text,c=cites or [])])]))
            put(cfg,dict(id='X',omit_footnote=[['2',1,'A quote','p. 3.','Source note.']]))
            return accept.book('X')['chapters'][0]['paras'][0]
        text='Here. [A quote from p. 3.] And here.'
        s.assertEqual(read(text),dict(t='Here. And here.',n=[[5,'Source note.']],c=[]))
        for bad in ('Here.', 'Here. [A quote] And here.', 'Here. [B, p. 3.] And here.', 'Here. [A quote [p. 3.] And here.'):
            s.assertRaises(AssertionError,read,bad)
        s.assertRaises(AssertionError,read,text,[[30,2,'An',[[0,1]]]])
    def test_edition_notes(s):
        cfg=s.t+'/scans/X.json'
        ps=[dict(t='Near [here] and far.',c=[])]
        src=s.t+'/cache_scan/X.json'
        put(src,dict(id='X',chapters=[dict(no='1',paras=ps)]))
        def read(phrase):
            put(cfg,dict(id='X',edition_notes=[['1',1,phrase,'Here.']]))
            return accept.book('X')['chapters'][0]['paras'][0]
        s.assertEqual(read(' [here]'),dict(t='Near and far.',c=[],n=[[4,'Here.']]))
        for phrase in ('[then]','e','','Near'):
            s.assertRaises(AssertionError,read,phrase)
        ps[0]['c']=[[16,1,'X',[[0,1]]]]
        put(src,dict(id='X',chapters=[dict(no='1',paras=ps)]))
        s.assertRaises(AssertionError,read,' [here]')
    def test_other_contributors(s):
        cfg=s.t+'/scans/X.json'
        ps=[dict(t=v,c=[]) for v in ['A note.', 'Poem.', 'Another note.', 'A letter', 'Signature.', 'End.']]
        put(s.t+'/cache_scan/X.json',dict(id='X',chapters=[dict(no='1',paras=ps)]))
        a=['1',2,2,'Poem','Poem.','']
        b=['1',4,5,'A letter','Signature.','Letter omitted.']
        for cuts in [[a,b],[b,a]]:
            put(cfg,dict(id='X',omit_passages=cuts))
            out=accept.book('X')['chapters'][0]['paras']
            s.assertEqual([p['t'] for p in out],['A note.','Another note.','End.'])
            s.assertEqual(out[1]['n'],[[13,'Letter omitted.']])
        for cuts in [[a,a],[b,['1',3,4,'Another','letter','']],[['1',4,5,'Other','Signature.','']],[['1',4,6,'A letter','Signature.','']]]:
            put(cfg,dict(id='X',omit_passages=cuts))
            s.assertRaises(AssertionError,accept.book,'X')
    def test_letter_after_introduction(s):
        prompts=['An introduction: “The letter begins', 'Another line.', 'The letter ends.”', 'Narrative.']
        ps=[dict(t=t,c=[]) for t in prompts]
        put(s.t+'/cache_scan/X.json',dict(id='X',chapters=[dict(no='2',paras=ps)]))
        tail=['2',1,'“The letter','begins','']
        cut=['2',2,3,'Another','ends.”','Letter omitted.']
        def read():
            put(s.t+'/scans/X.json',dict(id='X',omit_tail=[tail],omit_passages=[cut]))
            return accept.book('X')['chapters'][0]['paras']
        s.assertEqual(read(),[dict(t='An introduction:',c=[],n=[[16,'Letter omitted.']]),ps[-1]])
        tail[2]='“Another letter'
        s.assertRaises(AssertionError,read)

    def test_page_sections(s):
        cfg=s.t+'/scans/X.json'
        ch=[dict(no=n,paras=[dict(t='Text.',pg=pg,c=[])]) for n,pg in [('',3),('37',300),('38',294)]]
        put(s.t+'/cache_scan/X.json',dict(id='X',chapters=ch))
        a=['','Autobiography']
        z=['38','First printing appeal']
        put(cfg,dict(id='X',page_sections=[a,z]))
        s.assertEqual(accept.book('X'),dict(id='X',chapters=ch,parts=[[0,a[1]],[2,z[1]]]))
        for parts in [[a],[z,a],[a,z,z],[a,['9','Missing']]]:
            put(cfg,dict(id='X',page_sections=parts))
            s.assertRaises((AssertionError,ValueError),accept.book,'X')
    def test_restored_leaves(s):
        from sg4_restore import restore_sg4b
        def ch(no,title,page,t): return dict(no=no,title=title,paras=[dict(pg=page,t=t,c=[])])
        def book():
            return dict(id='SG4B',chapters=[
                ch('44','Prayer and Faith',11,'possess is vain, and un-'),
                ch('45','The Two Ways',14,'his anger, yet ye offend him daily.'),
                ch('50','Parables',40,'and get into his ranks what'),
                ch('51','Surety, Oath-taking, etc.',42,'text, “Bear ye one another’s burdens.”')])
        fixed=restore_sg4b(book())
        a,b,c,d=[v['paras'] for v in fixed['chapters']]
        s.assertEqual([[p['pg'] for p in ps] for ps in [a,b,c,d]],[[11,12,12,13,13],[13],[40],[41,41,41]])
        s.assertTrue(a[0]['t'].startswith('possess is vain, and unless '))
        s.assertIn('terrible in his anger',b[0]['t'])
        s.assertIn('his ranks what belongs to,',c[0]['t'])
        s.assertIn('directed to this text,',d[2]['t'])
        s.assertEqual([common.place(r[3][0][0]) for r in d[0]['c']],['Proverbs 22:26','Proverbs 11:15'])
        s.assertRaises(ValueError,restore_sg4b,fixed)
        for i in range(4):
            changed=book()
            changed['chapters'][i]['paras'][0]['pg']+=1
            s.assertRaises(ValueError,restore_sg4b,changed)
    def test_ids(s):
        put(s.t+'/scans/T5B.json',dict(id='T5A')); s.assertRaises(AssertionError,scan.settings,'T5B'); s.assertRaises(AssertionError,accept.accept,'T5B')
        put(s.t+'/scans/T5.json',dict(id='T5',parts=[['T5B','x']])); put(s.t+'/cache_scan/T5B.json',dict(id='T5A',chapters=[])); s.assertEqual(scan.settings('T5')['id'],'T5')
        with mock.patch.object(accept,'save') as save: s.assertRaises(AssertionError,accept.accept,'T5'); save.assert_not_called()
        F=object.__new__(finish.Finished); F.id='T5B'; F.S=dict(id='T5A')
        with mock.patch.object(common,'save') as save: s.assertRaises(AssertionError,F.save,s.t); save.assert_not_called()
    def test_answer(s):
        f=s.t+'/scans/X.json'; put(f,dict(id='X')); put(s.t+'/work/numbers.json',{'1':[5,'a ','word',' b','unknown word',''],'2':[5,'','The line','','paragraph? x','The line'],'3':[5,'','The end','','paragraph? x','The end']})
        s.patch(finish,'Finished',mock.Mock()); s.patch(work,'folder',lambda b:s.t+'/work')
        with open(s.t+'/a.txt','w') as o: o.write('1 new\n1 same\n2 new\n3 same\n')
        work.answer('X',{},s.t+'/a.txt'); s.assertEqual(json.loads(get(f)),dict(id='X',breaks=[[5,'The line',True],[5,'The end',False]])); s.assertEqual(s.said.getvalue().count('NO QUESTION ABOUT A PARAGRAPH'),2)
    def test_empty_key(s):
        for k in ('',' '): s.assertRaises(AssertionError,layout.flow,[],dict(_body=dict(x=1,pitch=1,indent=1),breaks=[[5,k,True]]),set())
        s.assertEqual(layout.flow([],dict(_body=dict(x=1,pitch=1,indent=1),breaks=[[5,'The',True]]),set()),([],[]))
    def test_store(s):
        for f in (s.t+'/a.json',s.t+'/a.json.gz'):
            read=lambda:(gzip.open if f.endswith('.gz') else open)(f,'rt',encoding='utf8')
            common.store(f,'good “text”'); s.assertRaises(UnicodeEncodeError,common.store,f,'\ud800'); s.assertFalse(os.path.exists(f+'.part'))
            with read() as o: s.assertEqual(o.read(),'good “text”')
if __name__=='__main__': unittest.main()
