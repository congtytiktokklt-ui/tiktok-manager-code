import os,sys,unittest,tempfile,sqlite3,json,types
from pathlib import Path
from unittest.mock import patch
from concurrent.futures import ThreadPoolExecutor
import key_beta as k, web_key

class GhiSo(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        p=Path(tmp.name)
        doi=patch.multiple(k,KHO=tmp.name,KEY=p/"key.json",TEST=p/"test.json",KQ=p/"kq.json",CACH=p/"cach.json",GIONG=p/"giong.json")
        doi.start()
        self.addCleanup(doi.stop)
        def db():
            c=sqlite3.connect(":memory:")
            c.execute("create table profiles(id,deleted_at)")
            c.execute("insert into profiles values (13,null)")
            return c
        from threading import Lock
        self.cache=types.SimpleNamespace(_nho={},_khoa=Lock())
        def nho(ten,giay,ham):
            if ten not in self.cache._nho:self.cache._nho[ten]=ham()
            return self.cache._nho[ten]
        self.cache._nho_tam=nho
        thay=patch.dict(sys.modules,{"db_app":types.SimpleNamespace(ket_noi=db),"web_do":self.cache})
        thay.start()
        self.addCleanup(thay.stop)

    def test_trung(self):
        with ThreadPoolExecutor(8) as ex:
            ds=list(ex.map(lambda _:web_key.luu(dict(viec="test",pid="13",ma="abc")),range(8)))
        self.assertEqual(sum(x["ok"] for x in ds),1)
        self.assertEqual(len(k.doc(k.TEST,[])),1)
        self.assertFalse(web_key.luu(dict(viec="bo",pid="13",ma="khac"))["ok"])
        self.assertTrue(web_key.luu(dict(viec="bo",pid="13",ma="abc"))["ok"])
        self.assertEqual(k.doc(k.TEST,None),[])

    def test_khac(self):
        with ThreadPoolExecutor(8) as ex:
            ds=list(ex.map(lambda i:k.sua_test("abc",i,True),range(1,9)))
        self.assertFalse(any(ds))
        self.assertEqual({x["pid"] for x in k.doc(k.TEST,[])},set(range(1,9)))

    def test_key(self):
        with ThreadPoolExecutor(5) as ex:
            ds=list(ex.map(lambda i:k.them_key("Thử", "fake test "+str(i%2)),range(5)))
        self.assertEqual(ds.count(""),2)
        self.assertEqual(len(k.doc(k.KEY,[])),2)

    def test_hong(self):
        for tep, viec in ((k.KEY,"them"),(k.TEST,"test")):
            for goc in ("{","{}", "[null]"):
                tep.write_text(goc,encoding="utf8")
                self.assertFalse(web_key.luu(dict(viec=viec,pid="13",ma="a",ten="abc",q="abc"))["ok"])
                self.assertEqual(tep.read_text(encoding="utf8"),goc)

    def test_cu(self):
        with patch.object(k,"_tu_lam",return_value=None),patch.object(k,"cham_test",side_effect=lambda _:k.doc(k.TEST,[])):
            self.assertEqual(k.cho_web()["test"],[])
            self.cache._nho["key_beta"]["tinh_luc"]-=300
            self.assertGreaterEqual(k.cho_web()["tuoi_giay"],300)
            k.sua_test("xyz",1,True)
            self.assertEqual(k.cho_web()["test"][0]["pid"],1)
            self.assertLess(k.cho_web()["tuoi_giay"],120)

if __name__=="__main__":unittest.main()
