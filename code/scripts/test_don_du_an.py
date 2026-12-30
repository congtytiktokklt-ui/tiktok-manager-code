import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch
import don_du_an as don


class DonThu(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory()
        self.addCleanup(tam.cleanup)
        self.goc = Path(tam.name).resolve()
        self.d = self.goc / 'data'
        self.d.mkdir()
        self.ds = [self.d / f'kenh_youtube_truoc_doi_{i}_1812_1101.json' for i in range(2)]
        for p in self.ds:
            p.write_bytes(b'{}')

    def test_dung_neu_doi(self):
        ten = don.nen(self.goc)
        self.ds[1].write_bytes(b'[]')
        with self.assertRaises(ValueError):
            don.kiem_goi(self.goc,ten,True)
        self.assertTrue(all(x.exists() for x in self.ds))

    def test_tiep_tuc(self):
        khac = self.d / 'kenh_youtube_truoc_doi_giu.json'
        khac.write_bytes(b'{}')
        ten = don.nen(self.goc)
        self.assertEqual(don.kiem_goi(self.goc,ten)[:2],(2,4))
        self.ds[0].unlink()
        don.kiem_goi(self.goc,ten,True)
        self.assertFalse(self.ds[1].exists())
        self.assertTrue(khac.exists())
        with self.assertRaises(ValueError):
            don.kiem_goi(self.goc,'../'+ten,True)

    def test_giu_db_moi(self):
        db = self.d / 'db_doi_hang_loat' / 'profiles.db'
        db.parent.mkdir()
        db.write_bytes(b'db')
        bo = self.goc / 'scripts' / '__pycache__' / 'a.cpython-312.pyc'
        bo.parent.mkdir(parents=True)
        bo.write_bytes(b'a')
        giu = bo.with_name('giu.pyc')
        giu.write_bytes(b'b')
        self.assertEqual(don.tep_tam(self.goc),dict(pyc=1,db=0,byte=1))
        self.assertTrue(bo.exists())
        don.tep_tam(self.goc,True)
        self.assertTrue(db.exists() and giu.exists())
        self.assertFalse(bo.exists())
        with patch.object(don.time,'time',return_value=db.stat().st_mtime+90000):
            with patch.object(don,'dang_dung',return_value=True):
                self.assertEqual(don.db_cu(self.goc),[])
            with patch.object(don,'dang_dung',return_value=False):
                self.assertEqual(don.db_cu(self.goc),[db])


if __name__ == "__main__": unittest.main()
