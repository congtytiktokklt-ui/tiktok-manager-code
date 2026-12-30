"""py -X utf8 scripts/test_gemini_noi_viec.py — 30/12: viec Gemini bi ngat (mat dien) tu chay lai, khong dung mang."""
import json, os, sys, tempfile, time, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemini_youtube as g


class T(unittest.TestCase):
    def chay(self, ts, pid, item):
        with tempfile.TemporaryDirectory() as t:
            hd, lk = os.path.join(t, "hd.json"), os.path.join(t, "lk.json")
            json.dump({"ds": [item]}, open(hd, "w", encoding="utf-8"))
            if ts is not None: json.dump({"ts": ts, "pid": pid}, open(lk, "w"))
            with mock.patch.object(g, "HANG_DOI", hd), mock.patch.object(g, "CHAY_LOCK", lk), mock.patch.object(g, "chay_hang_doi_nen") as nen:
                r = g.noi_viec_dut(True)
            return r, json.load(open(hd, encoding="utf-8"))["ds"][0], nen.called, os.path.exists(lk)

    def test_noi(self):
        dang = {"noi_dung": "a", "luc": "1", "trang_thai": "dang_chay"}
        r, x, goi, lk = self.chay(time.time() - 60, 999999, dang)   # tien trinh chet
        self.assertEqual((x["trang_thai"], x["lan_dut"], goi, lk), ("cho", 1, True, False))
        r, x, goi, lk = self.chay(1.0, os.getpid(), dang)           # ma trung nhung khoa co tu truoc khi bat may
        self.assertTrue(goi)
        self.assertEqual(self.chay(time.time(), os.getpid(), dang)[:3], ("", dang, False))   # dang chay that
        self.assertEqual(self.chay(None, 0, dang)[:3], ("", dang, False))                     # viec cua may kia
        self.assertEqual(self.chay(1.0, 1, {**dang, "lan_dut": 2})[1]["trang_thai"], "xong")  # dut 3 lan: thoi


if __name__ == "__main__": unittest.main()
