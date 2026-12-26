"""Independent geometry and restart tests. No local OCR, private source files or network."""
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
from PIL import Image
import prepare_testimonies as pt
import pages

class TestColumns(unittest.TestCase):
    def test_column_geometry_and_background(self):
        words=[['word',80,y,280,y+15,.9] for y in (48,70,90,100,120,136,155,175)]
        readings={'a':[words],'t':[]}
        im=Image.new('L',(400,500),200)
        rects=pt.rectangles(im,readings)
        self.assertEqual(rects,[(10,3,350,235)])
        im.putpixel((20,13),30)
        sheet=pt.picture(im,rects[0])
        self.assertEqual(sheet.size,(340,292))
        self.assertEqual(sheet.getpixel((10,40)),30)
        self.assertEqual(sheet.getpixel((10,2)),200)
        self.assertEqual(pt.rectangles(im,{'v':[words]}),[])

    def test_split_between_rows(self):
        im=Image.new('L',(320,950),255)
        words=[['abc',80,y,200,y+15,1] for y in [45,55,65,75,85,95,105,850]]
        self.assertEqual(pt.rectangles(im,{'t':[words]}),[(10,0,270,455),(10,455,270,910)])

    def test_positions_and_confidence_are_preserved(self):
        line=dict(t='One',p=.8125,alt=['Once'],b=[0,31,7,36],w=[[1,32,7,35]])
        piece={'w':20,'h':100,'on':[line],'off':[]}
        base={'w':400,'h':600,'on':[],'off':[]}
        result=pt.assemble(base,[(27,99,47,139)],[piece])
        self.assertEqual(result['on'],[dict(line,b=[27,100,34,105],w=[[28,101,34,104]])])
        self.assertEqual(piece['on'][0]['b'],[0,31,7,36])
        self.assertFalse(base['on'])
        with self.assertRaises(ValueError): pt.assemble(base,[(28,99,47,139)],[piece])

    def test_partial_batch_and_tamper(self):
        original={'w':100,'h':200,'on':[],'off':[]}
        repaired=dict(original,on=[{'t':'First'}])
        config={'scans':[{'item':'scan'}]}
        pins={'scan':{'1':pt.signature(repaired),'2':pt.signature(repaired)}}
        with tempfile.TemporaryDirectory() as temp, patch.object(pages,'SRC',temp), patch.object(pt,'inventory',return_value=pins), patch.object(pages,'program',return_value='fixture'):
            base=Path(temp)/'T3/pdf/scan'; base.mkdir(parents=True)
            for n in (1,2): (base/f'{n:04}.json').write_text(json.dumps(original))
            with self.assertRaises(ValueError): pt.verify('T3',config)
            with patch.object(pt,'generate',return_value={1:repaired,2:original}):
                with self.assertRaises(ValueError): pt.reread('T3',config)
            self.assertFalse(pt.destination('T3','scan',1).exists())
            with patch.object(pt,'generate',return_value={1:repaired,2:repaired}) as engine:
                pt.reread('T3',config)
                pt.reread('T3',config)
                engine.assert_called_once()
            self.assertEqual(json.loads((base/'0001.json').read_text()),original)
            self.assertEqual(pt.annotations('T3','scan',1,original),repaired)
            pt.destination('T3','scan',2).write_text(json.dumps(original))
            with self.assertRaises(ValueError): pt.verify('T3',config)
            with self.assertRaises(ValueError): pt.reread('T3',config)

    def test_reviewed_legacy_json_needs_no_second_ocr(self):
        approved=dict(w=40,h=60,on=[],off=[])
        pins={'s':{'7':pt.signature(approved)}}
        cfg={'scans':[{'item':'s'}]}
        with tempfile.TemporaryDirectory() as folder, patch.object(pages,'SRC',folder), patch.object(pt,'inventory',return_value=pins), patch.object(pages,'program') as program:
            f=Path(folder)/'T4/pdf/s/0007.json'
            f.parent.mkdir(parents=True)
            f.write_text(json.dumps(approved))
            pt.verify('T4',cfg)
            pt.reread('T4',cfg)
            program.assert_not_called()
            self.assertFalse(pt.destination('T4','s',7).exists())

    def test_manual_name_blanks_keep_measured_strokes_for_inspection(self):
        import layout
        stroke=[0,10,'','','']
        line={'s':[{'r':{'t':'I'},'b':[15,0,20,5]}],
              'k':[stroke],'b':[15,0,20,5],'a':[2,0]}
        for manual,left,strokes in [(False,-4,[stroke]),(True,15,None)]:
            page={'n':1,'lines':[line]}
            prepared=layout.prepare({'pages':[page]},{'manual_name_blanks':manual})
            reading=prepared[0]['L'][0]
            self.assertEqual(reading.x0,left)
            self.assertEqual(reading.k,strokes)
            self.assertEqual(reading.d['k'],[stroke])

    def test_page_correction_accepts_reviewed_variants_or_reports_conflict(self):
        import finish
        for sample in ('one.','two.','result.','one. two.','other.'):
            with self.subTest(sample=sample):
                book=finish.Finished.__new__(finish.Finished)
                messages=[]; book.log=messages.append
                book.par=[{'kind':'P','t':sample}]
                book.S={'text':[[0,['one.','two.'],'result.','print verified']]}
                book.correct()
                self.assertEqual(book.par[0]['t'],sample if sample in ('one. two.','other.') else 'result.')
                self.assertEqual(bool(messages),sample=='one. two.')
                self.assertEqual(bool(book.later),sample=='other.')

    def test_cli_calls_repair_for_both_books(self):
        import scan
        config={'scans':[{'item':'s'}]}
        for book in ('T3','T4'):
            with patch.object(sys,'argv',['scan.py','reread',book]), patch.object(scan,'settings',return_value=config), patch.object(pt,'reread') as repair:
                scan.main()
                repair.assert_called_once_with(book,config)

if __name__=='__main__': unittest.main()
