"""DB01: dong bo 2 may khong ghi de tep vua sua. Git that, kho gia, khong dung ma that.   py -X utf8 scripts/test_dong_bo_2612.py"""
import contextlib, datetime as dt, io, json, os, re, sqlite3, subprocess, sys, tempfile, time, unittest
from unittest import mock
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path[:0] = [S, DA]
import cum, gon_may, kho_chung as kc


def ghi(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f: f.write(s.encode() if isinstance(s, str) else s)


def doc(p):
    with open(p, "rb") as f: return f.read().decode().replace("\r\n", "\n")


class DongBo(unittest.TestCase):
    """DB01: chay that voi git tren 2 may gia, sua tep DUNG LUC dang dong bo."""
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.g = self.t.name; self.kho = os.path.join(self.g, "kho.git")
        subprocess.run(["git", "init", "-q", "--bare", self.kho], check=True)
        self.goc = "".join(f"d{i} = {i}\n" for i in range(12))
        for m in ("M1", "M2"): ghi(self.tep(m), self.goc)
        for m in ("M1", "M2", "M1"): self.chay(m)
    def tearDown(self): self.t.cleanup()
    def tep(self, m): return os.path.join(self.g, m, "scripts", "a.py")
    def chay(self, m, giua=None):
        da = os.path.join(self.g, m); git = os.path.join(da, "git"); os.makedirs(os.path.join(da, "data", "kho_chung"), exist_ok=True)
        if not os.path.isdir(git):
            subprocess.run(["git", "clone", "-q", self.kho, git], check=True, capture_output=True)
            for k, v in (("user.name", m), ("user.email", "a@b"), ("core.autocrlf", "false")): subprocess.run(["git", "config", k, v], cwd=git, check=True)
        that = kc._gop_vao_chung
        def gop(*a):
            r = that(*a)
            if giua: giua()
            return r
        dat = dict(DA=da, GIT_DIR=git, KHO=self.kho, THU_MUC=os.path.join(da, "data", "kho_chung"), TEP_XUNG_DOT=os.path.join(da, "xd.txt"), BO_NHO=os.path.join(da, "bn"), ma_may=lambda: m,
                   tep_may_nay=lambda: {"code/scripts/a.py": self.tep(m)}, ds_luu_tru=lambda: set(), luu_tru_cuc_bo=lambda t: [], ai_nhap=lambda t: [], ai_thieu=lambda: [], muc_luc_bo_nho=lambda: [], _gop_vao_chung=gop)
        ra = io.StringIO()
        with mock.patch.multiple(kc, **dat), mock.patch.object(cum, "la_ban_nhap", lambda: False), mock.patch.object(cum, "hop_ds_may", lambda t: None), mock.patch.dict(sys.modules, {"gon_so": None, "antigravity": None}), contextlib.redirect_stdout(ra):
            kq = kc.chay(True)
        self.assertEqual(kq, 0, ra.getvalue()); return ra.getvalue()

    def test_dong_bo(self):   # 1 kho gia, 3 canh noi tiep (dung kho lau)
        # 1. chi may nay sua giua chung
        moi = self.goc + "vua_sua = 1\n"; ra = self.chay("M1", lambda: ghi(self.tep("M1"), moi)); self.assertIn("Giu ban vua sua", ra); self.assertEqual(doc(self.tep("M1")), moi)
        self.chay("M1"); self.chay("M2"); self.assertEqual(doc(self.tep("M2")), moi)

        # 2. ca 2 may cung sua, khac dong
        self.goc = moi
        ghi(self.tep("M2"), self.goc.replace("d1 = 1\n", "d1 = 'M2'\n")); self.chay("M2")
        self.chay("M1", lambda: ghi(self.tep("M1"), self.goc.replace("d10 = 10\n", "d10 = 'M1'\n")))
        self.assertIn("'M1'", doc(self.tep("M1"))); self.chay("M1"); self.chay("M2"); self.chay("M1")
        for m in ("M1", "M2"): self.assertIn("'M1'", doc(self.tep(m))); self.assertIn("'M2'", doc(self.tep(m)))

        # 3. binh thuong
        ghi(self.tep("M2"), doc(self.tep("M2")) + "x = 2\n"); self.chay("M2"); self.chay("M1"); self.assertIn("x = 2", doc(self.tep("M1")))

        # 4. sua dung luc dang nen ban sao luu (sau buoc so tep)
        self.chay("M2"); goc = doc(self.tep("M2")); that = gon_may.sao_code
        ghi(self.tep("M2"), goc.replace("d3 = 3\n", "d3 = 'M2'\n")); self.chay("M2")
        def sao(*a):
            r = that(*a); ghi(self.tep("M1"), goc.replace("d8 = 8\n", "d8 = 'M1'\n")); return r
        with mock.patch.object(gon_may, "sao_code", sao): self.assertIn("Giu ban vua sua", self.chay("M1"))
        self.assertIn("d8 = 'M1'", doc(self.tep("M1"))); self.chay("M1"); self.chay("M2")
        for m in ("M1", "M2"): self.assertIn("d8 = 'M1'", doc(self.tep(m))); self.assertIn("d3 = 'M2'", doc(self.tep(m)))


if __name__ == "__main__": unittest.main()
