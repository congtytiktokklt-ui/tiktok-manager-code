"""Kiem thu canh bao bang du lieu gia, khong goi mang hay DB app."""
import sqlite3
import unittest
import urllib.error
from unittest.mock import patch

import canh_ket


class KiemThuCanhKet(unittest.TestCase):
    def test_canh_truoc_chi_tinh_hang_cho_dang_bat(self):
        c = sqlite3.connect(":memory:")
        c.execute("create table channel_videos(id,profile_id,video_id,auto,status,sort_seq,published_at)")
        c.executemany("insert into channel_videos values(?,1,?,0,'pending',?,0)",
                      [(i,str(i),i) for i in range(11,0,-1)])
        c.execute("update channel_videos set status='posted' where id=1")
        c.execute("update channel_videos set auto=1 where id=2")
        self.assertEqual(canh_ket.sap_gap_video_loi(c,{1},{1:{"1","2","11"}}),
                         [{"pid":1,"video":"11","vi_tri":9}])
        self.assertEqual(canh_ket.sap_gap_video_loi(c,{}, {1:{"3"}}), [])
        c.execute("update channel_videos set auto=0 where id=2")
        self.assertEqual(canh_ket.sap_gap_video_loi(c,{1},{1:{"11"}}), [])
        c.close()

    def test_loi_http_chua_ro(self):
        for ma in (401, 403, 429, 500):
            with self.subTest(ma=ma), patch.object(
                canh_ket.urllib.request, "urlopen",
                side_effect=urllib.error.HTTPError("gia", ma, "loi", {}, None),
            ):
                self.assertIsNone(canh_ket.video_chet("abcdefghijk"))

    def test_timeout_va_id_sai(self):
        with patch.object(canh_ket.urllib.request, "urlopen", side_effect=TimeoutError) as goi:
            self.assertIsNone(canh_ket.video_chet("abcdefghijk"))
            self.assertIsNone(canh_ket.video_chet(""))
            self.assertEqual(goi.call_count, 1)

    def test_404_va_200(self):
        with patch.object(canh_ket.urllib.request, "urlopen",
                          side_effect=urllib.error.HTTPError("gia", 404, "loi", {}, None)):
            self.assertIs(canh_ket.video_chet("abcdefghijk"), True)
        with patch.object(canh_ket.urllib.request, "urlopen"):
            self.assertIs(canh_ket.video_chet("abcdefghijk"), False)

    def test_mau_thieu_va_chua_ro(self):
        with sqlite3.connect(":memory:") as c:
            c.execute("create table channel_videos(profile_id, video_id, auto, status)")
            c.executemany("insert into channel_videos values(1, ?, 0, 'pending')",
                          [(str(i),) for i in range(5)] + [("0",)])
            with patch.object(
                canh_ket, "video_chet", side_effect=[True, True, None, None, None]
            ):
                chet, mau = canh_ket.nguon_chet(c, 1)
                self.assertEqual((chet, mau), (2, 5))
                self.assertFalse(canh_ket.du_bang_chung_nguon_chet(chet, mau))
        self.assertFalse(canh_ket.du_bang_chung_nguon_chet(4, 4))
        self.assertFalse(canh_ket.du_bang_chung_nguon_chet(0, 0))
        self.assertTrue(canh_ket.du_bang_chung_nguon_chet(4, 5))


if __name__ == "__main__":
    unittest.main()
