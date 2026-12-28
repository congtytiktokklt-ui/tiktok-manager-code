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

    def test_van_nap_moi_khi_khong_reset_duoc(self):
        import buoi_sang, doi_kenh_het_video, nap_dung, mcp
        self.c.execute("alter table channel_videos add column video_type default 'shorts'")
        self.c.execute("create table profile_schedules(profile_id, enabled, content_type, folder_path)")
        self.c.executemany("insert into profile_schedules values(?,1,'short',null)", [(1,), (2,)])
        def ket_noi():
            ban = sqlite3.connect(":memory:")
            self.c.backup(ban)
            return ban
        self.c.commit()
        with patch("db_app.ket_noi", side_effect=ket_noi), \
             patch("chan_reset_video.video_chan", side_effect=lambda c,p: {"mat"} if p==1 else set()), \
             patch.object(mcp.may,"json_tool") as goi, patch.object(buoi_sang,"ghi_bao_cao"), \
             patch.object(nap_dung,"nap",return_value={"cau_hinh_ok":True}) as nap:
            buoi_sang.sua_loi_nhe()
            goi.assert_called_once_with("schedule_videos", {"profile":2,"action":"reset-errored"})
            nap.assert_any_call(1, "short")
            nap.reset_mock()
            goi.reset_mock()
            self.assertIsNone(doi_kenh_het_video.nap_lai(1))
            nap.assert_called_once_with(1, "short")
            goi.assert_not_called()

    def test_tep_sai_khong_tu_reset(self):
        with patch("builtins.open", return_value=io.StringIO('{"1":"mat"}')):
            with self.assertRaises(ValueError):
                video_chan(self.c, 1)


if __name__ == "__main__":
    unittest.main()
