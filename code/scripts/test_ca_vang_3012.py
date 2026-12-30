"""30/12: cac loi do luot soi "ca vang" tim ra."""
import contextlib, datetime as dt, io, json, os, tempfile, time, unittest
from unittest.mock import patch
import chay_test, kho_chung as kc, web_chat, web_nay, web_quyen as wq


class CaVang(unittest.TestCase):
    def test_link_la_khong_tu_gui(self):
        js = web_chat.trang(True).decode("utf-8")
        self.assertNotIn("get('gui')", js); self.assertNotIn("gui=1", js); self.assertIn("sessionStorage.getItem('guiNgay')", js)

    def test_cot_hom_nay_dung_so_tu_0_gio(self):
        nay, qua = f"{dt.date.today()}", f"{dt.date.today() - dt.timedelta(days=1)}"; d = {"ngay14": [[qua, 1, 2, 900], [nay, 3, 4, 1704]]}
        self.assertEqual(web_nay.bai_hom_nay(d, 1261)["ngay14"], [[qua, 1, 2, 900], [nay, 3, 4, 1261]])
        self.assertEqual(d["ngay14"][1][3], 1704); self.assertIsNone(web_nay.bai_hom_nay(d, None)["ngay14"][1][3]); self.assertEqual(web_nay.bai_hom_nay({}, 5), {})

    def test_loi_doc_khong_thanh_so_0(self):
        self.assertIn("dem?.can!=null", web_nay.JS); self.assertIn("chưa kiểm", web_nay.JS)

    def test_yeu_cau_cho_co_tran(self):
        with tempfile.TemporaryDirectory() as g, patch.object(wq, "TEP", os.path.join(g, "q.json")), patch.object(wq, "_day_sang_may_khac"), patch.object(wq, "co_admin", return_value=True):
            wq.hop_nhat({"chu": {"trang_thai": "duyet", "vai": "chu", "sua": 1}, **{f"h{i:03}": {"trang_thai": "cho", "xin_luc": i, "sua": 1} for i in range(200)}})
            d = wq._doc(); self.assertEqual(wq.so_cho(), 30); self.assertIn("chu", d); self.assertIn("h199", d); self.assertNotIn("h100", d)
            for i in range(9): wq.xin(f"la {i}", "9.9.9.9", "x")
            d = wq._doc(); self.assertEqual(sum(x.get("ip") == "9.9.9.9" for x in d.values()), 3); self.assertEqual(wq.so_cho(), 30)
            h, x = next((h, x) for h, x in d.items() if x.get("ip")); ma = x["ma"]
            self.assertIn(ma, wq.trang_cho(x).decode()); q = wq.trang_quyen().decode(); self.assertIn(f">{ma}</b>", q); self.assertIn("return confirm(", q)

    def test_tep_khong_chay_bai_nao_la_hong(self):
        with tempfile.TemporaryDirectory() as g:
            t = os.path.join(g, "t.py")
            with open(t, "w") as f: f.write("class A(unittest.TestCase): pass")
            self.assertTrue(chay_test.rong(t, "")); self.assertFalse(chay_test.rong(t, "Ran 2 tests in 0.1s"))

    def test_code_hong_thi_giu_lai(self):
        with tempfile.TemporaryDirectory() as g, patch.object(kc, "GIT_DIR", os.path.join(g, "git")), patch.object(kc, "THU_MUC", g), patch.dict(os.environ, {"TTM_TU_DONG": ""}), contextlib.redirect_stdout(io.StringIO()):
            f = os.path.join(g, "a.py"); bao = os.path.join(g, "code_giu_lai.txt"); ds = {"code/scripts/a.py": f, "tri_thuc/M1/x.json": f}
            with open(f, "w") as x: x.write("a = (")
            self.assertEqual(kc.giu_code_hong(ds), ["code/scripts/a.py"]); self.assertTrue(os.path.exists(bao))
            with open(f, "w") as x: x.write("a = 1")
            with patch.object(chay_test, "lien_quan", return_value=["t"]), patch.object(chay_test, "chay", return_value={"t": "sai"}): self.assertEqual(kc.giu_code_hong(ds), ["code/scripts/a.py"])
            with patch.object(chay_test, "lien_quan", return_value=["t"]), patch.object(chay_test, "chay", return_value={}): self.assertEqual(kc.giu_code_hong(ds), [])
            self.assertFalse(os.path.exists(bao))
        with patch.dict(os.environ, {"TTM_TU_DONG": "nhap"}): self.assertRaises(RuntimeError, chay_test.chay, ["t"])


if __name__ == "__main__": unittest.main()
