"""Kiem thu chan reset bang SQLite va JSON gia."""
import io
import sqlite3
import unittest
from unittest.mock import patch

from chan_reset_video import video_chan


class KiemThuChanReset(unittest.TestCase):
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.execute("create table channel_videos(profile_id, video_id, auto, status)")
        self.c.executemany("insert into channel_videos values(?,?,?,?)", [
            (1, "mat", 0, "error"), (1, "tot", 0, "error"),
            (1, "cho", 0, "pending"), (1, "tu_dong", 1, "error"),
            (2, "mat", 0, "error"),
        ])

    def tearDown(self):
        self.c.close()

    def test_dung_nick_id_va_trang_thai(self):
        def doc(*args, **kwargs):
            return io.StringIO('{"1":["mat","cho","tu_dong"]}')
        with patch("builtins.open", side_effect=doc):
            self.assertEqual(video_chan(self.c, 1), {"mat"})
            self.assertEqual(video_chan(self.c, 2), set())

    def test_chua_co_tep(self):
        with patch("builtins.open", side_effect=FileNotFoundError):
            self.assertEqual(video_chan(self.c, 1), set())

    def test_tep_sai_khong_tu_reset(self):
        with patch("builtins.open", return_value=io.StringIO('{"1":"mat"}')):
            with self.assertRaises(ValueError):
                video_chan(self.c, 1)


if __name__ == "__main__":
    unittest.main()
