import datetime as dt
import tempfile
import unittest
import zipfile
import json
import os
from pathlib import Path

import gon_may
import su_co_dang as sc
from tinh_hinh_dang_bai import nhom_loi


class TestSuCo(unittest.TestCase):
    def setUp(self):
        self.luc = dt.datetime.now().astimezone()

    def do(self, ds):
        return sc.tinh([(self.luc-dt.timedelta(minutes=i),p,k) for i,p,k in ds],self.luc)

    def test_tach_loi(self):
        e = "Đăng bài: Service ký web lỗi HTTP 400 Bad Request: missing 'url'"
        self.assertEqual(sc.ma_loi('failed', e),'ky')
        self.assertIn("Lỗi ký web",nhom_loi(e))
        self.assertEqual(sc.ma_loi('failed','Không thể tải video'), 'tai')
        self.assertEqual(sc.ma_loi('failed','HTTP 400'), 'khac')

    def test_ky(self):
        ds = [(12,1,'ky'),(11,2,'ky'),(7,2,'tai'),(3,3,'ky')]
        self.assertEqual(sc.han_muc(self.do(ds)),0)
        self.assertIsNone(sc.han_muc(self.do(ds+[(2,4,'ok')])))
        self.assertEqual(self.do([(1,4,'ky')]*5)['cho'],'')
        self.assertEqual(self.do([(181,p,'ky') for p in range(5)])['cho'],'')

    def test_bai_rieng_khong_mo_bu(self):
        import sqlite3
        from unittest.mock import patch
        c = sqlite3.connect(":memory:")
        self.addCleanup(c.close)
        c.execute("create table post_history(id integer primary key, posted_at, profile_id, result, error, source)")
        def ghi(phut, pid, kq, nguon):
            luc = (self.luc-dt.timedelta(minutes=phut)).astimezone(dt.timezone.utc).isoformat()
            c.execute("insert into post_history values(null,?,?,?,?,?)",
                      (luc, pid, kq, "Service ký web 400 missing 'url'", nguon))
        with patch.object(sc, "acc_da_ban", return_value=set()), patch.object(sc, "hoc_bu", return_value={}):
            for p in range(3):
                ghi(10+p,p,"failed","scheduler")
            ghi(4,4,"success","manual")
            self.assertEqual(sc.doc(c,self.luc)["cho"],"ky")
            ghi(2,5,"success","scheduler")
            self.assertEqual(sc.doc(c,self.luc)["cho"],"")

    def test_tai(self):
        self.assertEqual(sc.han_muc(self.do([(i,i,'tai') for i in range(8)])),0)
        self.assertIsNone(sc.han_muc(self.do([(1,1,'tai')]*2)))
        self.assertEqual(sc.han_muc(self.do([(5,1,'tai')]*9+[(1,2,'ok')])),1)
        self.assertEqual(sc.han_muc(self.do([(80,1,'ok')]*10+[(5,2,'tai')]*3+[(1,3,'ok')]*7)),3)
        self.assertIsNone(sc.han_muc(self.do([(1,2,'ok')]*20)))

    def test_sao_luu(self):
        with tempfile.TemporaryDirectory() as t:
            tep=Path(t)/'kenh.json'
            tep.write_bytes(b'{"abc":true}')
            a=gon_may.sao_kenh(tep,3)
            b=gon_may.sao_code(Path(t)/"sao",[(tep,"data/kenh.json")])
            for dich,ten in [(a,"kenh.json"),(b,"data/kenh.json")]:
                with zipfile.ZipFile(dich) as z:
                    self.assertEqual(z.read(ten),tep.read_bytes())

    def test_hoc_tu_bu(self):
        with tempfile.TemporaryDirectory() as t:
            thu=Path(t)
            for cach,n in [(0,12),(1,36)]:
                luc=self.luc-dt.timedelta(days=cach)
                tep=thu/luc.strftime("%d%m.json")
                d={i:dict(loi="Không thể tải video",ket_qua="success" if cach else "failed",
                          loi_bu="Không thể tải video") for i in range(n)}
                d["khac"]=dict(loi="Không thể tải video",ket_qua="failed",loi_bu="HTTP 400")
                tep.write_text(json.dumps(d),encoding="utf8")
                os.utime(tep,(luc.timestamp(),luc.timestamp()))
            hoc=sc.hoc_bu(self.luc.date(),thu)
            self.assertEqual((hoc["mau"],hoc["mau_cu"]),(12,36))
            self.assertEqual(sc.han_muc(dict(self.do([]),hoc=hoc)),3)
            self.assertEqual(sc.han_muc(dict(self.do([(1,i,'ky') for i in range(4)]),hoc=hoc)),0)


if __name__ == "__main__": unittest.main()
