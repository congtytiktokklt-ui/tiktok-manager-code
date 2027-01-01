"""DB01: dong bo 2 may khong ghi de tep vua sua. Git that, kho gia, khong dung ma that.   py -X utf8 scripts/test_dong_bo_2612.py"""
import contextlib, datetime as dt, io, json, os, re, sqlite3, subprocess, sys, tempfile, threading, time, unittest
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


class MotLuot(unittest.TestCase):
    """01/01: hai luot kho_chung goi cung luc → luot sau cho, khong chay chong."""
    def hai_luot(self, cho):
        moc = []; kq = []
        def than(that):
            moc.append("vao"); time.sleep(2); moc.append("ra"); return 0
        with tempfile.TemporaryDirectory() as t, mock.patch.multiple(kc, THU_MUC=t, _chay=than, CHO_LUOT_TRUOC=cho), contextlib.redirect_stdout(io.StringIO()):
            ds = [threading.Thread(target=lambda: kq.append(kc.chay(True))) for _ in range(2)]
            for x in ds: x.start()
            for x in ds: x.join()
        return moc, sorted(kq)

    def test_luot_sau_cho(self): self.assertEqual(self.hai_luot(30), (["vao", "ra", "vao", "ra"], [0, 0]))

    def test_cho_qua_lau_thi_bo(self): self.assertEqual(self.hai_luot(0), (["vao", "ra"], [0, 1]))

    def test_khac_tien_trinh(self):   # nhu task Windows va phien chat: 2 tien trinh rieng; tien trinh bi tat giua chung khong de lai khoa
        with tempfile.TemporaryDirectory() as t:
            ma = f"import sys,time; sys.path.insert(0,{S!r}); import kho_chung as k; k.THU_MUC={t!r}; k._chay=lambda that: (print('vao', flush=True), time.sleep(60), 0)[2]; k.chay(True)"
            p = subprocess.Popen([sys.executable, "-X", "utf8", "-c", ma], stdout=subprocess.PIPE, text=True)
            try:
                self.assertEqual(p.stdout.readline().strip(), "vao")
                with mock.patch.multiple(kc, THU_MUC=t, CHO_LUOT_TRUOC=0):
                    with kc._mot_luot() as duoc: self.assertFalse(duoc)
                    p.kill(); p.wait()
                    kc.CHO_LUOT_TRUOC = 10
                    with kc._mot_luot() as duoc: self.assertTrue(duoc)
            finally:
                p.kill(); p.wait(); p.stdout.close()


if __name__ == "__main__": unittest.main()
