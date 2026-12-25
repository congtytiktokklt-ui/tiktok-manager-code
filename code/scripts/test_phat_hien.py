"""Kiem thu 25/12: phat hien khong bi tuoi nick / 1 nick no / 1 may danh lua; hieu ung that thi bat duoc."""
import json, os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import phat_hien as p


def nick(pid, fl, ngach="b", tuoi=20, **k):
    return [{**dict(pid=pid, fl=fl, chu_de="x", ngach=ngach, tuoi_nick=tuoi, bai_ngay=2, dang="video", giay=20, sub=5000, chrome="158", pt_ht3=1, pt_yt=0, pt_emoji=1, pt_ai=1, so_chu=200, kenh=f"@{pid}"), **k}[c] for c in p.COT]


def may(ma, ds): return {"ma": ma, "ngay": "2026-12-25", "nay": ds, "truoc": ds, "studio": []}


def lo(n, dat, **k): return [nick(i, 20 if i < dat else 1, **k) for i in range(n)]


class PhatHien(unittest.TestCase):
    def test_that_thi_thay(self):
        g = p.gop([may(m, lo(30, 12, ngach="a") + lo(200, 10)) for m in ("M1", "M2")])
        a = next(x for x in g["ngach"] if x["ten"] == "x › a")
        self.assertEqual((a["muc"], a["tot"], a["so"], a["k"]), ("ro", 1, 60, 24)); self.assertGreater(a["lan"], 5); self.assertEqual(a["nen"], 5.0)

    def test_tuoi_khong_danh_lua(self):   # ngach a toan nick gia: tho 30% vs 5%, cung tuoi thi ngang nhau
        g = p.gop([may("M1", lo(60, 18, ngach="a") + lo(60, 18) + lo(300, 0, tuoi=3))])
        self.assertFalse([x for x in g["ngach"] if x["ten"] == "x › a"])

    def test_mot_nick_no(self):
        g = p.gop([may("M1", [nick(1, 5000, ngach="a")] + lo(40, 2, ngach="a") + lo(200, 10))])
        self.assertFalse([x for x in g["ngach"] if x["ten"] == "x › a"])

    def test_chi_mot_may_thay(self):
        g = p.gop([may("M1", lo(60, 30, ngach="a") + lo(300, 15)), may("M2", lo(60, 6, ngach="a") + lo(300, 30))])
        a = next(x for x in g["ngach"] if x["ten"] == "x › a"); self.assertEqual((a["muc"], a["chua_thay"]), ("dau_hieu", ["M2"]))

    def test_tuan_truoc_nguoc(self):
        m = may("M1", lo(60, 25, ngach="a") + lo(300, 15)); m["truoc"] = lo(60, 0, ngach="a") + lo(300, 60)
        self.assertFalse([x for x in p.gop([m])["ngach"] if x["ten"] == "x › a"])

    def test_it_nick_va_rong(self):
        self.assertFalse(p.gop([may("M1", lo(10, 10, ngach="a") + lo(200, 5))])["ngach"])
        g = p.gop([]); self.assertEqual((g["nick"], g["ngach"], g["bang"]), (0, [], []))

    def test_dac_diem(self):   # muc tot va muc kem cung 1 dac diem khong triet nhau
        g = p.gop([may(m, lo(150, 45, giay=20) + lo(150, 6, giay=45)) for m in ("M1", "M2")])
        d = next(x for x in g["dac_diem"] if x["nhom"] == "Độ dài video"); self.assertEqual({x["ten"]: x["tot"] for x in d["ds"]}, {"dưới 30 giây": 1, "31–60 giây": -1})

    def test_may_kia_tat(self):
        import duong_noi
        with patch.object(duong_noi, "lay", side_effect=OSError): self.assertIsNone(p._kia({"ma": "KHONG_CO", "dia_chi": "x"}))


if __name__ == "__main__": unittest.main()
