"""Kiem thu kenh_con_video: khong mang, khong ghi app."""
import datetime as dt, subprocess, unittest
from unittest.mock import patch
import kenh_con_video as k

BAY = dt.datetime.now(dt.timezone.utc)
def ra(*ngay): return [(f"v{i}", BAY - dt.timedelta(days=n)) for i, n in enumerate(ngay)]
def ket(rc, out="", err=""): return subprocess.CompletedProcess([], rc, out, err)


class Thu(unittest.TestCase):
    def test_con_video_chua_nap_thi_giu(self):
        self.assertFalse(k.ket_luan(8, 2, [f"d{i}" for i in range(588)], set(), [])["het"])

    def test_con_nhieu_video_cho_thi_giu(self):
        self.assertFalse(k.ket_luan(117, 1, ["a"], {"a"}, [])["het"])

    def test_het_that(self):
        ids = [f"v{i}" for i in range(50)]
        self.assertTrue(k.ket_luan(0, 3, ids, set(ids), ra(100, 200))["het"])
        self.assertTrue(k.ket_luan(4, 2, ids, set(ids), ra(4, 12, 20, 28))["het"])   # nhu #114: 4 bai/thang

    def test_kenh_ra_deu_thi_giu(self):
        ids = [f"v{i}" for i in range(50)]
        self.assertFalse(k.ket_luan(0, 2, ids, set(ids), ra(*range(15)))["het"])

    def test_khong_doc_duoc_ngay_thi_giu(self):
        self.assertFalse(k.ket_luan(0, 2, ["a"], {"a"}, None)["het"])

    def test_nhip_bo_loai_khac(self):
        self.assertEqual(k.nhip(ra(1, 2, 3), set()), 0.0)

    def test_doc_tab(self):
        for r, mong in ((ket(1, "", "ERROR: not a bot"), None), (ket(1, "", "This channel does not have a shorts tab"), []),
                        (ket(1, "a UC1\n", "HTTP Error 404"), None), (ket(0, "a UC1\nb UC1\n"), ["a", "b"])):
            with patch.object(k.subprocess, "run", return_value=r): self.assertEqual(k.doc_tab("x", "shorts")[0], mong)

    def test_doc_hai_lan_gop(self):
        with patch.object(k, "doc_tab", side_effect=[(["a"], "UC1"), (["a", "b"], "UC1")]), patch.object(k.time, "sleep"):
            self.assertEqual(k.doc_kenh("x", ("shorts",)), (["a", "b"], "UC1"))
        with patch.object(k, "doc_tab", side_effect=[(["a"], "UC1"), (None, None)]), patch.object(k.time, "sleep"):
            self.assertIsNone(k.doc_kenh("x", ("shorts",))[0])

    def test_loi_mang_khong_doi_kenh(self):
        with patch.object(k.subprocess, "run", side_effect=subprocess.TimeoutExpired("x", 1)): self.assertIsNone(k.doc_tab("x", "shorts")[0])


if __name__ == "__main__": unittest.main()
