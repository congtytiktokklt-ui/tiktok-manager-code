"""Kiem xoa_sao_luu_cu: chi xoa ban cu co ban du phong; mat khau, DB, video, ban moi, thu muc ngoai thang phai con."""
import os, sys, tempfile, time, unittest, zipfile
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xoa_sao_luu_cu as x


class TestXoa(unittest.TestCase):
    def setUp(self):
        self.tm = tempfile.TemporaryDirectory(); self.g = self.tm.name; self.addCleanup(self.tm.cleanup)
        self.data = os.path.join(self.g, "data"); self.dem = os.path.join(self.g, "dem"); os.makedirs(self.dem)
        p = mock.patch.multiple(x, DA=self.g, DATA=self.data, DEM=self.dem); p.start(); self.addCleanup(p.stop)

    def tao(self, r, ngay, nd="x"):
        p = os.path.join(self.g, r); os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w") as f: f.write(nd)
        t = time.time() - ngay * 86400; os.utime(p, (t, t)); return p

    def nen(self, ds, ten="du_an_2026-12-29.zip"):
        with zipfile.ZipFile(os.path.join(self.dem, ten), "w") as z:
            for r in ds: z.write(os.path.join(self.g, r), r)

    def test_chi_xoa_dung_thu(self):
        L = "data/luu_tru/2026-12/"
        xoa = [L + "nhat_ky/a/1.log", L + "sao_luu/cu/2.py"]
        giu_zip = [L + "sao_luu/lo_1.json", L + "sao_luu/0612_mail/a.txt", L + "a.db", L + "a.mp4", "data/luu_tru/tai_lieu/b.md", "data/sao_luu/c.txt"]
        for r in xoa + giu_zip: self.tao(r, 30)
        moi = self.tao(L + "moi.log", 3); khong_co = self.tao(L + "khong_co_trong_zip.log", 30); khac = self.tao(L + "da_sua.log", 30, "cu")
        self.nen(xoa + giu_zip + [L + "moi.log", L + "da_sua.log"])
        self.tao(L + "da_sua.log", 30, "MO")   # cung kich co, khac noi dung
        code_cu = self.tao("data/sao_luu_code/kho_1.zip", 9); code_moi = self.tao("data/sao_luu_code/kho_2.zip", 2)
        self.tao("data/sao_luu_code/ai_1/a.md", 9); nua_moi = self.tao("data/sao_luu_code/ai_1/b.md", 1)
        x.chay(False); self.assertTrue(all(os.path.exists(os.path.join(self.g, r)) for r in xoa) and os.path.exists(code_cu))   # chay thu khong xoa
        x.chay(True)
        for r in xoa: self.assertFalse(os.path.exists(os.path.join(self.g, r)), r)
        self.assertFalse(os.path.exists(code_cu)); self.assertFalse(os.path.exists(os.path.join(self.g, L + "nhat_ky")))
        for p in [os.path.join(self.g, r) for r in giu_zip] + [moi, khong_co, khac, code_moi, nua_moi]: self.assertTrue(os.path.exists(p), p)

    def test_khong_co_ban_dem_moi_thi_khong_xoa(self):
        r = "data/luu_tru/2026-12/a.log"; self.tao(r, 30); self.nen([r]); p = os.path.join(self.dem, "du_an_2026-12-29.zip")
        t = time.time() - 5 * 86400; os.utime(p, (t, t)); x.chay(True); self.assertTrue(os.path.exists(os.path.join(self.g, r)))

    def test_tep_chi_doc_van_xoa_duoc(self):
        r = "data/luu_tru/2026-12/bak/.git/objects/00/ab"; p = self.tao(r, 30); self.nen([r]); os.chmod(p, 0o444)
        x.chay(True); self.assertFalse(os.path.exists(p))

    def test_giu_7_ban_dem(self):
        for i in range(10, 20): self.nen([], f"du_an_2026-12-{i}.zip")
        la = os.path.join(self.dem, "ffmpeg_goc_702.exe"); open(la, "w").close()
        x.chay(True); self.assertEqual([os.path.basename(p) for p in x.ban_dem()], [f"du_an_2026-12-{i}.zip" for i in range(13, 20)]); self.assertTrue(os.path.exists(la))


if __name__ == "__main__": unittest.main()
