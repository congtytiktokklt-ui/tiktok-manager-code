"""Kiem thu doc lap, khong goi dich vu that."""
import json
import os
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch

import dong_kiem as d
import gemini_youtube as g
import mo_rong as m
import nang_cap as n
import tu_xu_ly as t


class Thu(unittest.TestCase):
    def setUp(self):
        thu = tempfile.TemporaryDirectory()
        self.addCleanup(thu.cleanup)
        self.p = Path(thu.name)
        for v in [patch.object(d, "THU", self.p), patch.object(d, "codex", return_value="codex.exe"),
                  patch.dict(os.environ, {"TTM_TU_DONG": "", "TTM_TAT_GPT": "", "OPENAI_API_KEY": "khong_gui"})]:
            v.start()
            self.addCleanup(v.stop)

    def test_rieng_tu_va_han_muc(self):
        x = {"ten_gon": "Sửa xe", "tu_khoa": ["@nick", "cookie=abc", "a@example.com", "xe"],
             "thong_ke": {"dat": 1, "mat_khau": "mat"}, "kenh_dat": [{"handle": "@abc"}]}
        def goi(cmd, **k):
            self.assertNotIn("OPENAI_API_KEY", k["env"])
            self.assertIn("read-only", cmd)
            self.assertNotIn("@", k["input"].decode())
            self.assertNotIn("cookie=", k["input"].decode())
            self.assertNotIn("mat_khau", k["input"].decode())
            Path(cmd[-2]).write_text(json.dumps({"y": "Chỉ có một kênh, cần mẫu khác", "tu": "xe"}), encoding="utf8")
        with patch.object(d.subprocess, "run", goi):
            self.assertIn("y", d.hoi("tim", x))
            self.assertIsNone(d.dat_cho("de_tai"))
            self.assertIn("bo", d.hoi("tim", x))

    def test_khong_goi_gpt_cho_su_co_van_hanh(self):
        import gpt_chu_dong as cd
        with patch.object(cd, "san_sang") as kiem:
            self.assertEqual(cd.soan("loi", {"ten": "Đăng bài: 3 giờ gần nhất"}), {})
            self.assertEqual(cd.soan("loi", {"ten": "Quét: Follower"}), {})
            kiem.assert_not_called()
        self.assertTrue(d.dat_cho("loi"))
        self.assertIsNone(d.dat_cho("loi"))

    def test_loi_van_giao_claude(self):
        v = {"ten": "Quét: Follower", "dem": 2, "ct": "thiếu", "nen": ""}
        with patch.object(d.subprocess, "run", side_effect=OSError()):
            v["gpt"] = d.hoi("loi", v)
        self.assertIn("Chưa có phản biện", t.loi_giao("ma", v, "M1"))
        with patch.dict(os.environ, {"TTM_TU_DONG": "nhap"}):
            self.assertIn("bo", d.hoi("tim", {}))

    def test_kiem_lai_dung_moc(self):
        v = {"tt": "da_sua", "khoa": "Quét|Follower", "xong": time.time()}
        moc = t.dt.datetime.fromtimestamp(v["xong"] + 60).isoformat()
        p = self.p / "kiem.json"
        with patch.object(t, "TU_KIEM", p):
            for ten, tt, kq in [("khác", "ok", None), ("Follower", "loi", "loi"), ("Follower", "ok", "ok")]:
                p.write_text(json.dumps({"luc": moc, "muc": [{"nhom": "Quét", "ten": ten, "trang_thai": tt}]}), encoding="utf8")
                t.kiem_lai({"viec": [v]}, moc)
                self.assertEqual(v.get("do_lai"), kq)
            v["xong"] += 120
            v.pop("do_lai")
            t.kiem_lai({"viec": [v]}, moc)
            self.assertNotIn("do_lai", v)

    def test_tieu_de_gop_nhieu_lo(self):
        ds = [{"cid": str(i)} for i in range(21)]
        def cham(parts, **k):
            return {"diem": [{"i": 0, "d": 10 if '"i": 1,' not in parts[0]["text"] else 7}]}, "", ""
        with patch.object(g, "gemini_goi", cham):
            self.assertEqual(g.loc_tieu_de("x", ds)[0]["cid"], "20")

    def test_thieu_so_khong_phai_it_view(self):
        a, b = {"cid": "a"}, {"cid": "b"}
        with patch.object(g, "_do_kenh", side_effect=lambda k: None if k is a else {"video_mau": [1], "trung_vi_chung": 2}):
            self.assertEqual(g.do_nhieu_kenh([a, b], 10, 1), [])
        self.assertTrue(a["_loi_do"])
        self.assertNotIn("_loi_do", b)

    def test_loc_do_dai(self):
        self.assertTrue(g.can_short_dai("Short trên 1 phút"))
        self.assertFalse(g.can_short_dai("trên 1 giây"))
        with patch.object(g, "yt_quota_con", return_value={"con": 800}), patch.object(g, "_yt_api_videos_cua_kenh",
              return_value=[{"giay": j} for j in (0, 60, 61, 180, 181)]):
            self.assertEqual([v["giay"] for v in g.mau_tren_phut({"cid": "UCx"})], [61, 180])

    def test_khong_bai_hoc_van_phan_bien(self):
        x = {"trang_thai": "xong", "luc": "2026-12-12 12:00:00", "xong_luc": m.dt.date.today().isoformat(),
             "noi_dung": "n", "thong_ke": {"dat": 0}, "gpt": {"y": "Chưa đủ kênh"}}
        with patch.object(g, "HANG_DOI", str(self.p / "hang.json")):
            g._ghi_json(g.HANG_DOI, {"ds": [x]})
            self.assertEqual(m.cho_phan_bien(), [x])
            self.assertEqual(m.phan_bien(m.ma(x), "chua_ro", "Chưa đủ số liệu để đánh giá"), 0)
            self.assertFalse(m.cho_phan_bien())

    def test_thieu_bai_thu(self):
        with patch.object(n, "khac", return_value=(["scripts/a.py"], [], 1)):
            loi = n.thieu_bang_chung("ma", "", {"ten": "a"})
            self.assertEqual(len(loi), 3)
            self.assertTrue(any("đo lại" in x for x in loi))
        self.assertTrue(n.cam("scripts/dong_kiem.py"))

    def test_nguon_khong_lan_nhau(self):
        import luot_youtube
        so = luot_youtube.So()
        so.them([dict(id=str(i), cid=str(i), view=20000) for i in range(120)])
        so.them([dict(id="them", cid="91", view=9000)])
        so.hay = [so.cid["115"]]
        ds = so.ung_vien() + [dict(cid="tu_khoa"), dict(cid="v", tu_vidiq=True)]
        ra = g.xen_nguon(ds, so)
        self.assertEqual([k["cid"] for k in ra[:4]], ["115", "91", "tu_khoa", "v"])
        self.assertEqual(len({k["cid"] for k in ra}), len(ds))

    def test_hai_de_cung_luc(self):
        a = {"luc": "2026-12-28 18:16:59", "noi_dung": "A", "trang_thai": "xong", "thong_ke": {"dat": 0}}
        b = dict(a, noi_dung="B")
        with patch.object(g, "HANG_DOI", str(self.p / "hang.json")):
            g._ghi_json(g.HANG_DOI, {"ds": [a, b]})
            self.assertEqual(m.phan_bien("gm261228181659", "bo", "Chưa đủ số liệu để đánh giá"), 2)
            self.assertEqual(m.phan_bien(m.ma(b), "chua_ro", "Chưa đủ số liệu để đánh giá"), 0)
            self.assertNotIn("phan_bien", m._ds()[0])


if __name__ == "__main__": unittest.main()
