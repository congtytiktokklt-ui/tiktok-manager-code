# -*- coding: utf-8 -*-
"""Test so thi nghiem chung (22/12/2026)."""
import datetime as dt, json, os, sys, tempfile, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import so_thi_nghiem as s
import web_do as w

HOM = dt.date.today()
N = lambda n: (HOM - dt.timedelta(days=n)).isoformat()  # noqa: E731


class T(unittest.TestCase):
    def _doc(self, tep, so=None):
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, "thi_nghiem"))
            for ten, d in tep.items():
                with open(os.path.join(g, ten), "w", encoding="utf-8") as f: json.dump(d, f)
            with open(os.path.join(g, "thi_nghiem", "so_50_50.json"), "w", encoding="utf-8") as f: json.dump({"thi_nghiem": so or {}}, f)
            return s.doc(g)

    def test_hai_danh_sach_khong_bi_an(self):
        ds, hong = self._doc({"thi_nghiem_ten.json": {"bat_dau": N(1), "so_ket_qua": N(-6), "trang_thai": "dang_chay",
                                                       "thu_id_le": [1, 3], "doi_chung_id_chan": [2, 4]}})
        self.assertEqual([(t["T"], t["C"], t["da_chot"]) for t in ds], [([1, 3], [2, 4], False)]); self.assertEqual(hong, [])

    def test_khong_doc_duoc_thi_bao(self):
        ds, hong = self._doc({"thi_nghiem_la.json": {"bat_dau": N(1), "so_ket_qua": N(-6), "trang_thai": "dang_chay", "x": 1}})
        self.assertEqual((ds, hong), ([], ["thi_nghiem_la.json"]))

    def test_khong_nick_thi_bo_qua(self):
        self.assertEqual(self._doc({"thi_nghiem_r.json": {"bat_dau": N(9), "so_ket_qua": N(3), "nick": []}}), ([], []))

    def test_da_chot(self):
        nick = [{"pid": 1, "nhom": "T"}, {"pid": 2, "nhom": "C"}]
        ds, _ = self._doc({"thi_nghiem_a.json": {"bat_dau": N(12), "so_ket_qua": N(5), "trang_thai": "xong_chua_ro", "nick": nick},
                           "thi_nghiem_b.json": {"bat_dau": N(60), "so_ket_qua": N(40), "trang_thai": "da_chot_bo", "nick": nick},
                           "thi_nghiem_c.json": {"bat_dau": N(9), "so_ket_qua": N(3), "nick": nick}},
                          {"d": {"bat_dau": N(9), "ngay_so": N(2), "trang_thai": "da_chot_thang_fl", "T": [1], "C": [2]}})
        self.assertEqual({t["ma"]: t["chot"] for t in ds}, {"a": "Không khác rõ, giữ như cũ", "c": None, "d": "Thắng, đã áp dụng"})
        self.assertEqual([t["ma"] for t in s.qua_han(ds, 2)], ["c"])

    def test_tinh_tu_ngay_vao(self):
        t = {"T": [1], "C": [2], "bat_dau": "2026-12-01", "ngay_so": "2026-12-05", "vao": {1: "2026-12-03"}}
        fl = {"2026-12-01": {1: 0}, "2026-12-03": {1: 100}, "2026-12-05": {1: 104}}
        kv = {1: [{"ngay": "2026-12-03", "tuoi_video_h": 60, "view_48h": 9000}, {"ngay": "2026-12-04", "tuoi_video_h": 60, "view_48h": 10}]}
        r = s._nhom(w, t, "T", kv, fl)
        self.assertEqual((r["fl_ngay"], r["bai"], r["view_tv"]), (2.0, 1, 10))   # khong tinh +100 va bai kenh cu

    def test_cau_hoi_hai_kieu(self):
        muc = {"trang_thai": "cho"}
        for d in ({"q": {"a": muc}}, {"q": [muc]}, [muc]): self.assertEqual(s._ds(d, "q"), [muc])
        for d in (None, {}, {"q": None}, {"q": "x"}): self.assertEqual(s._ds(d, "q"), [])

    def test_goi_so_chi_dem_dang_chay(self):
        import inspect, goi_so_ai
        self.assertIn('not x.get("da_chot")', inspect.getsource(goi_so_ai))


if __name__ == "__main__":
    unittest.main()
