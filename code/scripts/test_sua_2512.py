# -*- coding: utf-8 -*-
"""Test 5 loi sua 25/12/2026: ket luan thi nghiem, diem chu de thap, Gemini ghi kho, chia viec khi mat lien lac, tong khi quet do."""
import contextlib, io, json, os, sys, tempfile, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cap_nhat_trong_so as ts
import cum
import gemini_youtube as gy
import khoa_viec
import kho_kenh as kk
import so_thi_nghiem as s
import web_app


class ThiNghiem(unittest.TestCase):
    def test_hon_san_khong_phai_thang(self):
        self.assertEqual(s.soat_ket_luan("thang", 23.2, 0.0, []), "lech_san")
        self.assertEqual(s.soat_ket_luan("som_thang", 1.5, -0.1, []), "lech_san")   # lech chua ro nhung khong tang them

    def test_thang_that_van_giu(self):
        self.assertEqual(s.soat_ket_luan("thang", 0.3, 0.8, []), "thang")
        self.assertEqual(s.soat_ket_luan("thang", None, None, []), "thang")   # nick moi khong co so truoc
        self.assertEqual(s.soat_ket_luan("ngang", 5, 1, ["x"]), "ngang")

    def test_dinh_cheo(self):
        t = {"ma": "a", "T": [1, 2, 3, 4], "C": [5, 6, 7, 8]}
        lech, deu = {"ma": "b", "T": [1, 2, 3]}, {"ma": "c", "T": [1, 2, 5, 6]}
        self.assertEqual(s.lech_cheo(t, [t, lech, deu]), ["b"])
        self.assertEqual(s.soat_ket_luan("thang", 0, 1, ["b"]), "dinh_cheo")

    def test_web_co_nhan(self):
        for k in ("lech_san:[", "dinh_cheo:["): self.assertIn(k, open(web_app.__file__, encoding="utf-8").read())


class ChuDe(unittest.TestCase):
    def _chay(self, cu, diem):
        with tempfile.TemporaryDirectory() as g:
            tep = os.path.join(g, "data", "d.json"); os.makedirs(os.path.dirname(tep))
            lon, nhan = next((k, v) for k, v in ts.cdl.LON_SANG_NHAN.items() if k in ts.cdl.TEN_VN)
            with open(tep, "w", encoding="utf-8") as f: json.dump({"trong_so": {nhan: cu}}, f)
            kq = {"may": ["M1"], "thieu": [], "chu_de": [{"cd": ts.cdl.TEN_VN[lon], "diem": diem, "mau": 50, "tang": 30, "nhanh": 5}]}
            import toc_do
            with patch.object(ts, "TEP", tep), patch.object(ts, "DA", g), patch.object(cum, "phu_trach", lambda *a: True), \
                    patch.object(toc_do, "ca_cum", lambda: kq), contextlib.redirect_stdout(io.StringIO()): ts.main(True)
            with open(tep, encoding="utf-8") as f: return json.load(f)["trong_so"][nhan]

    def test_diem_thap_len_lai_duoc(self):
        self.assertEqual(self._chay(0.3, 5), 0.35); self.assertEqual(self._chay(0.35, 5), 0.4)

    def test_buoc_cu_va_san(self):
        self.assertEqual(self._chay(1.0, 5), 1.1); self.assertEqual(self._chay(0.3, -9), 0.3)


class Gemini(unittest.TestCase):
    def test_khoa_ban_thi_ghi_bu(self):
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, "data")); f = os.path.join(g, "data", "kho_kenh_duyet.json")
            gy._ghi_json(f, {"ok": ["a", "b"], "bo": {}})
            with patch.object(gy, "DA", g), patch.object(gy, "CHO_GHI", os.path.join(g, "no.json")), patch.object(kk, "KHO_DUYET", f), \
                    patch.object(gy.time, "sleep", lambda x: None), patch.object(khoa_viec, "tha", lambda *a: 1):
                with patch.object(khoa_viec, "giu", lambda *a, **k: False):
                    self.assertFalse(gy._ghi_quyet_dinh({"a": "xau"}, {}))
                self.assertEqual(kk.doc_duyet()["ok"], ["a", "b"])
                with patch.object(khoa_viec, "giu", lambda *a, **k: True):
                    self.assertTrue(gy._ghi_quyet_dinh({}, {}))
                self.assertEqual(kk.doc_duyet(), {"ok": ["b"], "bo": {"a": "xau"}})
                self.assertEqual(gy._doc_json(gy.CHO_GHI, None), {})


class ChiaViec(unittest.TestCase):
    def _ai(self, github, can=None):
        with patch.object(cum, "may_nay", lambda: {"ma_may": "M2"}), patch.object(cum, "hoi_may", lambda *a: None), \
                patch.object(cum, "ds_may", lambda ca_may_nay=False: [{"ma": "M1", "dia_chi": "x"}, {"ma": "M2", "dia_chi": "y"}]), \
                patch.object(cum, "_json", lambda f, m: m), patch.object(cum, "tong_quan_may_nay", lambda: {"web": True}), \
                patch.object(cum, "con_day_github", lambda ma: github): return cum.ai_phu_trach("bao_cao_tuan", can)

    def test_mat_lien_lac(self):
        self.assertEqual(self._ai(True), "M1"); self.assertEqual(self._ai(False), "M2")
        self.assertEqual(self._ai(True, "web"), "M2")   # viec can web: may kia khong tra loi thi van lam thay


class QuetDo(unittest.TestCase):
    def test_bieu_do_de_trong(self):
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, "data", "cong_ty"))
            with open(os.path.join(g, "data", "cong_ty", "chi_so.jsonl"), "w") as f:
                for x in ({"ngay": "2026-12-23", "tong_fl": 9}, {"ngay": "2026-12-24", "tong_fl": 9, "ok24": 5, "du_doc": True}, {"ngay": "2026-12-25", "tong_fl": 1, "ok24": 5, "du_doc": False}):
                    f.write(json.dumps(x) + "\n")
            with patch.object(web_app, "DA", g): r = web_app.chuoi_do()
        self.assertEqual([x["tong_fl"] for x in r], [9, 9, None]); self.assertEqual(r[2]["ok24"], 5)


if __name__ == "__main__":
    unittest.main()
