"""Video nhieu view dang truoc cho nick moi + 100 nick M2 (31/12). Khong ghi gi that."""
import datetime as dt, os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hot_truoc as h, tai_san as t, video_hot_lon as vl

HOM = f"{dt.date.today()}"


class ThuHot(unittest.TestCase):
    def setUp(self):
        self.so = {"nick": {}, "bo": {}, "dung": {}}; self.ghi = []
        self.tn = {"nick": [{"pid": 1, "url": "k1", "giu": ["g"]}]}
        self.L = {1: (["01:00"], "k1", "local", "both"), 2: (["02:00"], "k2", "youtube", "short"), 3: (["03:00"], "k3", "youtube", "short"), 4: (["04:00"], "k4", "local", "both")}
        self.dau = {1: "2999", 3: "2000-01-01"}
        import gemini_youtube as gy
        for m in (patch.object(h, "_so", lambda: self.so), patch.object(h, "ghi", lambda p, d: self.ghi.append(p)), patch.object(h, "lich", lambda: self.L),
                  patch.object(h, "dau_tien", lambda: self.dau), patch.object(h, "cam_chung", lambda: set()), patch.object(gy, "yt_quota_con", lambda: {"con": 5000}),
                  patch.object(h, "muc_tai_san", lambda p, l: {"pid": p, "url": l[1], "giu": []}), patch.object(h.subprocess, "run")):
            m.start(); self.addCleanup(m.stop)

    def them(self, kho, that=True):
        with patch.object(h, "nap", side_effect=lambda ds, giu: {x[0]: kho.get(x[0]) for x in ds}) as nap: n = h.them(that, self.tn)
        return n, nap

    def test_chi_nick_moi(self):
        v = [["v", "t", 50000]] * 8
        n, nap = self.them({1: v, 2: v, 3: v, 4: v})
        self.assertEqual(n, 2); self.assertEqual(set(self.so["nick"]), {"1", "2"})   # 3 da cu; 4 nguon tep cua script khac
        self.assertEqual([x["pid"] for x in self.tn["nick"]], [1, 2])

    def test_it_video_thi_bo_va_khong_hoi_lai(self):
        n, _ = self.them({1: [["v", "t", 50000]], 2: None}); self.assertEqual(n, 0)
        self.assertEqual({p: x["ly"] for p, x in self.so["bo"].items()}, {"1": "it video", "2": "khong doc duoc"})
        _, nap = self.them({}); nap.assert_not_called()   # hom nay khong hoi lai

    def test_thu_khong_ghi(self):
        n, nap = self.them({}, False); self.assertEqual((n, self.ghi), (0, [])); nap.assert_not_called()

    def test_doi_kenh_thi_thoi(self):
        self.so["nick"] = {"1": {"url": "k1", "loai": "moi", "vao": HOM, "ds": [1]}}
        self.assertEqual(h.dang_thu(self.tn), {"1": [1]}); self.tn["nick"][0]["url"] = "moi"; self.assertEqual(h.dang_thu(self.tn), {})

    def test_trung_nhieu_thi_dung_dung_nhom(self):
        self.so["nick"] = {"1": {"url": "k1", "loai": "moi", "vao": HOM, "ds": []}, "2": {"url": "k2", "loai": "m2", "vao": HOM, "ds": []}}
        with patch.object(h, "trung", side_effect=lambda l, d: (6, 100) if l == "moi" else (5, 100)): h.canh(True)
        self.assertEqual(set(self.so["dung"]), {"moi"}); self.assertEqual(set(h.dang_thu(self.tn)), set())
        self.so["dung"] = {}
        with patch.object(h, "trung", return_value=(30, vl.TRUNG_MAU - 1)): h.canh(True)
        self.assertEqual(self.so["dung"], {})

    def test_hai_viec_cung_nick_khong_tai_cung_luc(self):
        v = [(1, "a", "x"), (1, "b", "x"), (2, "c", "y")]
        self.assertEqual(t.lay_dot(v, 2), [(1, "a", "x"), (2, "c", "y")]); self.assertEqual(v, [(1, "b", "x")])

    def test_truot_nhieu_luot_thi_bo(self):
        d = {"x": t.TRUOT_TOI_DA - 2}
        with patch.object(t, "doc", lambda p, md: d), patch.object(t, "ghi"):
            self.assertEqual([t.truot_mai("x", "thoang_qua"), t.truot_mai("x", "thoang_qua"), t.truot_mai("x", "chan"), t.truot_mai("y", "")], ["thoang_qua", "video_hong", "chan", ""])


if __name__ == "__main__": unittest.main()
