"""Bai thu fl_24h: quy ve 24 gio, dem ngay giam lien, chuoi_do va so dau trang dung cung so."""
import json, os, sys, tempfile, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fl_24h, loi_bao, web_app, web_nay

NGAY = lambda *v: [{"ngay": f"2026-12-{28 + i}", "tang_fl_tb_nick": x} for i, x in enumerate(v)]


class Thu(unittest.TestCase):
    def test_quy(self):
        self.assertEqual(fl_24h.quy({"tang_fl_1n": 4211, "gio_quet_tb": 28.2}), 3584)
        self.assertEqual(fl_24h.quy({"tang_fl_1n": -10, "gio_quet_tb": 20}), -12)
        self.assertEqual(fl_24h.quy({"tang_fl_1n": 3550, "tang_fl_tho": 4211, "gio_quet_tb": 28.2}), 3550)   # da quy san
        self.assertEqual(fl_24h.quy({"tang_fl_1n": 50}), 50); self.assertIsNone(fl_24h.quy({"gio_quet_tb": 24}))

    def test_giam_lien(self):
        g = fl_24h.giam_lien
        self.assertEqual([g(NGAY(3.6, 2.7, 2.3, 2.1)), g(NGAY(3, 2, 2)), g(NGAY(5, 1, 2, 1)), g([]), g(NGAY(1))], [3, 0, 1, 0, 0])
        x = NGAY(4, 3, 2, 1); self.assertEqual(g(x[:1] + x[2:]), 1)          # thieu ngay 29 → chi dem 31 so voi 30
        x[2]["du_doc"] = False; self.assertEqual(g(x), 0); self.assertEqual(g(NGAY(4, None, 2, 1)), 1)

    def test_bieu_do_va_so_dau(self):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "data", "cong_ty"))
            with open(os.path.join(t, "data", "cong_ty", "chi_so.jsonl"), "w") as f: f.write(json.dumps({"ngay": "2026-12-28", "tang_fl_1n": 280, "gio_quet_tb": 28}) + "\n")
            with patch.object(web_app, "DA", t): self.assertEqual(web_app.chuoi_do()[0]["tang_fl_1n"], 240)
        d = {"ngay14": [["2026-12-28", 240, 1, 2]]}
        self.assertEqual([web_nay.fl_hom_nay({"ngay_quet": n, "fl": f}, d) for n, f in (("2026-12-28", 280), ("2026-12-29", 7), ("2026-12-28", None))], [240, 7, None])

    def test_tin_sang(self):
        self.assertIn("240", loi_bao.tong_ket([("M1", {"tang_fl_1n": 280, "gio_quet_tb": 28})])[0])


if __name__ == "__main__": unittest.main()
