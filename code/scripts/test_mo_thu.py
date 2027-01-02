"""Kiem offline: gioi han nguoi dung duyet 30/12 cho AI tu mo thu nghiem, tra ve cu, va trang xem video."""
import datetime as dt, json, os, random, sys, tempfile, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mo_thu as m, gui_video as g, so_thi_nghiem as so

DE = {"ma": "moi_truoc_0701", "ten": "x", "trang_thai": "cho_cho", "doi": {"postOrder": "newest"}, "chinh": "view", "so_ngay": 10, "vi_sao": "số " * 20}


class De(unittest.TestCase):
    def loi(self, chay=(), tu=(), **k):
        with patch.object(so, "doc", return_value=([{"ma": c, "da_chot": None} for c in chay], [])), patch.object(m, "tu_mo", return_value=list(tu)): return m.kiem_de({**DE, **k})
    def test_hop_le(self): self.assertIsNone(self.loi())
    def test_cam(self):
        for d in ({"youtubeUrl": "x"}, {"enabled": False}, {"timeSlots": []}, {"postOrder": "newest", "minViews": 1}, {"postOrder": "la"}, {"minViews": -1}, {"minViews": True}, {}):
            self.assertTrue(self.loi(doi=d), d)
        for k in ({"so_ngay": 30}, {"chinh": "la"}, {"vi_sao": ""}, {"ma": "../x"}, {"trang_thai": "bo"}): self.assertTrue(self.loi(**k), k)
    def test_tran(self):
        self.assertTrue(self.loi(chay=["a", "b"])); self.assertIsNone(self.loi(chay=["a"])); self.assertTrue(self.loi(tu=[("p", {})]))


class Chay(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); d = self.t.name; self.addCleanup(self.t.cleanup)
        self.app = {i: "popular" for i in range(260)}; self.hong = set(); self.uv = [{"pid": i, "slot": 1 + i % 2, "cu": "popular", "fl": 5, "view": i} for i in range(260)]
        def dat(p, k, v, chi=None):
            if p in self.hong: return "lỗi"
            if chi is not None and self.app[p] != chi: return "bo"
            self.app[p] = v; return "ok"
        os.makedirs(os.path.join(d, "data", "thi_nghiem")); m.ghi(os.path.join(d, "hang.json"), {"ds": [dict(DE)]})
        for x in (patch.object(m, "DA", d), patch.object(m, "HANG", os.path.join(d, "hang.json")), patch.object(m, "dat", dat), patch.object(m, "ung_vien", lambda *a: self.uv), patch.object(m.time, "sleep"),
                  patch.object(so, "doc", return_value=([], [])), patch("khoa_viec.giu", return_value=True), patch("khoa_viec.tha")): x.start(); self.addCleanup(x.stop)
    def tep(self): return m.doc(m.tep(DE["ma"]), {})
    def moi(self): return {p for p, v in self.app.items() if v == "newest"}
    def test_thu_khong_doi(self): self.assertTrue(m.mo(DE["ma"], False)); self.assertFalse(self.moi()); self.assertFalse(self.tep())
    def test_mo_roi_dung(self):
        self.assertTrue(m.mo(DE["ma"], True)); d = self.tep(); T = {x["pid"] for x in d["nick"] if x["nhom"] == "T"}
        self.assertEqual((len(d["nick"]), len(T), self.moi()), (200, 100, T)); self.assertTrue(m.tu_mo())
        self.app[min(T)] = "oldest"   # phien khac da doi → de yen
        m.dung(DE["ma"], "xấu", "da_chot_bo", True); self.assertFalse(self.moi()); self.assertEqual(self.app[min(T)], "oldest"); self.assertFalse(m.tu_mo())
    def test_thieu_nick(self): self.uv = self.uv[:150]; self.assertFalse(m.mo(DE["ma"], True)); self.assertFalse(self.moi())
    def test_nick_hong_bo_ca_cap(self):
        self.hong = set(range(0, 260, 13)); m.mo(DE["ma"], True); d = self.tep()
        self.assertFalse(self.hong & {x["pid"] for x in d["nick"] if x["nhom"] == "T"}); self.assertEqual(sum(x["nhom"] == "T" for x in d["nick"]), sum(x["nhom"] == "C" for x in d["nick"]))
        self.hong = set(); m._tra(m.tep(DE["ma"]), d, "x", "da_chot_bo"); self.assertFalse(self.moi()); self.assertFalse(m.tu_mo())
    def test_con_no_tra_lai_sau(self):
        m.mo(DE["ma"], True); self.hong = {min(self.moi())}; m.dung(DE["ma"], "x", "da_chot_bo", True); self.assertEqual(self.moi(), self.hong); self.assertTrue(m.tu_mo())
        self.hong = set(); m.dung(DE["ma"], "", "", True); self.assertFalse(self.moi()); self.assertFalse(m.tu_mo()); self.assertEqual(self.tep()["trang_thai"], "da_chot_bo")
    def test_thang_giu_cach_moi(self):
        m.mo(DE["ma"],True)
        r={"ma":DE["ma"],"den_han":False,"ket_luan":"thang"}
        with patch.object(so,"bang",return_value={"ds":[r]}):
            self.assertFalse(m.dung(DE["ma"],"hơn 10%","da_chot_thang",True))
            self.assertTrue(m.tu_mo())
            r["den_han"]=True
            m.dung(DE["ma"],"hơn 10%","da_chot_thang",True)
        self.assertEqual(len(self.moi()),100)
        self.assertFalse(m.tu_mo())
    def test_xau(self):
        d = {"so_ket_qua": f"{dt.date.today()}"}; o = {"T": (0, 0), "C": (0, 0)}
        self.assertIsNone(m.xau(d, None, o)); self.assertIsNone(m.xau(d, {"view": {"pt": -10, "thap": -30, "cao": 5}}, o)); self.assertTrue(m.xau(d, {"view": {"pt": -30, "thap": -50, "cao": -5}}, o))
        self.assertTrue(m.xau(d, None, {"T": (10, 100), "C": (2, 100)})); self.assertIsNone(m.xau(d, None, {"T": (5, 20), "C": (0, 20)}))
        self.assertTrue(m.xau({"so_ket_qua": f"{dt.date.today() - dt.timedelta(days=4)}"}, None, o))
    def test_trang_video(self):
        with tempfile.TemporaryDirectory() as t, patch.object(g, "KHO", t):
            open(os.path.join(t, "a" * 12 + ".mp4"), "wb").write(b"x"); json.dump({"ten": "<b>"}, open(os.path.join(t, "a" * 12 + ".json"), "w"))
            self.assertEqual(os.path.getsize(g.duong("a" * 12)), 1); self.assertIn("&lt;b&gt;".encode(), g.trang("a" * 12))
            for x in ("../../CLAUDE", "", None, "b" * 12): self.assertIsNone(g.duong(x)); self.assertIsNone(g.trang(x))


if __name__ == "__main__": unittest.main()
