"""Run with python3 -I scan/test_prepare.py in tools/library."""
import hashlib
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import prepare,prepare_lp,pages,scan

class Preparation(unittest.TestCase):
    def test_pin_before_install(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            tmp=root/'work'; tmp.mkdir()
            records={'item':{'pdf':'https://archive.org/download/item/item.pdf'}}
            content=b'%PDF-1.5\n'
            pins={'pdf':{'item':hashlib.sha256(content).hexdigest()}}
            with patch.object(pages,'fetch_input') as download:
                download.side_effect=lambda p,*args:p.write_bytes(b'error')
                with self.assertRaises(ValueError): prepare.raw_inputs('X',root,records,pins,tmp,False)
                self.assertFalse((root/'upstream/item.pdf').exists())
                download.side_effect=lambda p,*args:p.write_bytes(content)
                inputs=prepare.raw_inputs('X',root,records,pins,tmp,False)
                download.reset_mock()
                self.assertEqual(inputs,prepare.raw_inputs('X',root,records,pins,tmp,True))
                download.assert_not_called()
                self.assertEqual(inputs['item','pdf'].read_bytes(),content)

    def test_conflicting_output_is_preserved(self):
        with tempfile.TemporaryDirectory() as folder:
            src=Path(folder)/'generated'; dst=Path(folder)/'installed'
            src.write_bytes(b'new');dst.write_bytes(b'old')
            with self.assertRaises(ValueError): prepare.install(src,dst,{prepare.digest(src)})
            self.assertEqual(dst.read_bytes(),b'old')

    def test_margin_coordinates(self):
        xml=b'<OBJECT width="2010" height="4000"><WORD coords="1,2,3,4,5">'
        self.assertEqual(prepare.margin_xml(xml),b'<OBJECT width="2850" height="4300"><WORD coords="421,152,423,154,155">')
        self.assertEqual(prepare.margin_xml(b'<OBJECT width="2000" height="3000">'),b'<OBJECT width="2000" height="3000">')

    def test_lp_box_mapping_and_guard(self):
        data=dict(h=264,on=[dict(b=[1,149,5,159],w=[[1,149,5,159]])],off=[])
        mapped=prepare_lp.map_back(data,[100],220)
        self.assertEqual(mapped['on'][0]['b'],[1,105,5,115])
        self.assertEqual(mapped['on'][0]['w'],[[1,105,5,115]])
        record={'item':{'index':0,'leaves':{'1':prepare_lp.signature(mapped)}}}
        with tempfile.TemporaryDirectory() as folder, patch.object(prepare_lp,'inventory',return_value=record), patch.object(pages,'SRC',folder):
            path=prepare_lp.path('item',1)
            with self.assertRaises(FileNotFoundError): prepare_lp.verify()
            path.parent.mkdir(parents=True)
            path.write_text(json.dumps(mapped))
            prepare_lp.verify()
            mapped['h']=221
            path.write_text(json.dumps(mapped))
            with self.assertRaises(ValueError): prepare_lp.verify()

    def test_read_restores_prepared_crops(self):
        config=dict(scans=[dict(item='T1-block'),dict(item='T1-again')])
        with patch.object(scan,'settings',return_value=config), patch.object(sys,'argv',['scan.py','read','T1','1']), patch.object(scan.os,'nice'), patch.object(prepare,'run') as prepare_book:
            with patch.object(pages,'vision') as vision, patch.object(pages,'tesseract'), patch.object(pages,'repair'), patch.object(pages,'again'):
                scan.main()
        prepare_book.assert_called_once_with('T1',config,offline=True,indices=[1])
        vision.assert_called_once_with('T1',config['scans'][1])

    def test_crop_hashes(self):
        for book,n in [('T1',725),('T2',730)]:
            pins=prepare.png_hashes(book)
            self.assertEqual(len(pins),n)
            for row in pins:
                self.assertEqual(len(row),2)
                for pin in row: self.assertRegex(pin,r'^[0-9a-f]{64}$')

if __name__=='__main__': unittest.main()
