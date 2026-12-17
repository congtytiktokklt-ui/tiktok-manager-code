"""Du lieu gia, khong truy cap app."""
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import kiem_cum
import soi_chi_so_studio as studio
import toc_do
import web_do


class TocDo(unittest.TestCase):
    def test_cung_mau(self):
        ds = {"2026-12-15": {1: 3}, "2026-12-16": {1: 3, 2: 999}}
        k = toc_do.tien_do(ds, date(2026,12,17), {1:10, 2:1000, 3:1500}, {1:7, 2:15})
        self.assertEqual(k["so_sanh"], dict(mau=1, nay=1, truoc=0))
        self.assertEqual([v["dat"] for v in k["qua_moc"]], [1,0,1])
        self.assertEqual([v["tuoi"] for v in k["tuoi"]], ["7–14","15+"])

    def test_nhom_khac_cung_tuoi(self):
        ds = range(61)
        kv = {p:[dict(ngay=n,kenh="a") for n in ("2026-12-13","2026-12-15")] for p in ds}
        kv[0].append(dict(ngay="2026-12-16", kenh="b"))
        fl = {"2026-12-14":dict.fromkeys(ds,0),"2026-12-17":{p: int(p<20)*31 for p in ds}}
        k = toc_do.so_ngach(kv, {p:"A" if p<20 else "B" for p in ds}, {},
                         dict.fromkeys(ds,"a"), {p:8 if p<40 else 17 for p in ds}, fl,"2026-12-17")
        self.assertEqual([(x["cd"],x["mau"],x["nhanh"],x["nen"]) for x in k],
                         [("A",19,19,20), ("B",20,0,19)])

    def test_hai_ky(self):
        a = dict(cd="a",ngach="",cach=0,mau=30,tang=20,nhanh=4,nen=30,tang_nen=12,nhanh_nen=2)
        def diem(*ds):
            return toc_do.xep({"M1":[a,*ds]})[0]["diem"]
        self.assertIsNone(diem())
        self.assertIsNone(diem(dict(a,cach=3,tang=1)))
        self.assertIsNone(diem(dict(a,cach=3,tang=11,nhanh=11,nhanh_nen=0)))
        self.assertIsNone(diem(dict(a,cach=3,mau=14,tang=13)))
        self.assertGreater(diem(dict(a,cach=3)),0)
        self.assertEqual(diem(dict(a,cach=3)),diem(dict(a,cach=3),dict(a,ngach="b")))

    def test_thieu_ngay_khong_noi_tat(self):
        fl = {"2026-12-01":{1:10},"2026-12-02":{1:12},"2026-12-04":{1:14}}
        with patch.object(web_do,"HOM_NAY",return_value=date(2026,12,5)):
            self.assertEqual(web_do._nhom_so([1],"2026-12-01","2026-12-03",{},fl)["n_fl"],0)

    def test_nhuong_phai_co_log_khop(self):
        with tempfile.TemporaryDirectory() as tm:
            tep = Path(tm,"log")
            tep.write_text("KHONG — việc abc: máy M1 phụ trách, máy này (M2) bỏ qua\n",encoding="utf8")
            t = dict(ket_qua="LỖI 1",lan_cuoi=datetime.now().strftime("%Y-%m-%d %H:%M"))
            m = dict(may="mot",viec="abc",log="log")
            self.assertTrue(kiem_cum.nhuong(t,m,Path(tm)))
            self.assertFalse(kiem_cum.nhuong(t,dict(m,viec="xyz"),Path(tm)))
            self.assertFalse(kiem_cum.nhuong(dict(t,lan_cuoi="2000-01-01"),m,Path(tm)))
            tep.write_text("Traceback")
            self.assertFalse(kiem_cum.nhuong(t,m,Path(tm)))

    def test_chon_studio(self):
        luc = (datetime.now(timezone.utc)-timedelta(days=3)).isoformat()
        ds = [dict(pid=p,tao=luc,aweme=str(p),play=200,view_48h=p,rieng_tu=False,da_xoa=False) for p in range(30)]
        chon,_ = studio.chon_video(ds+[dict(ds[2],view_48h=None, pid=100)],5,{29},{0})
        self.assertEqual(len(set(x["pid"] for x in chon)),10)
        self.assertTrue({1,14,15,28}.issubset(x["pid"] for x in chon))
        self.assertFalse(studio.tham_so([]).that)

    def test_so_nick_tang(self):
        fl = {"2026-12-01":{1:10,2:12,3:9},"2026-12-02":{1:10,2:32,4:1000}}
        k = web_do._nhom_so([1,2,3,4],"2026-12-01","2026-12-02",{},fl)
        self.assertEqual((k["n_fl"],k["tang"],k["nhanh"],k["ty_le_tang"]),(2,1,1,50.0))

    def test_task_dang_chay(self):
        import cong_ty
        from unittest.mock import Mock
        kq = Mock(stdout="TiktokManager - a|Running|2026-12-17 15:20|2147946720\nTiktokManager - b|Ready|2026-12-17 15:20|1", returncode=0)
        with patch.object(cong_ty.subprocess, "run",return_value=kq):
            ds = cong_ty.task_windows()
        self.assertEqual(kiem_cum.so_tac_vu(ds,[])["loi"],["b"])
        self.assertIn("2147946720",ds[0]["ket_qua"])


if __name__ == "__main__":
    unittest.main()
