"""Kiem thu offline, khong goi Gemini, YouTube hay app."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gemini_youtube as g
import tim_99_link as m
import web_app


def video(**sua):
    return {**dict(dat=True, da_xem_duoc=True, dung_chu_de=True, bang_chung="Tay sửa ghế",
                   diem_tiem_nang_fl=8, kieu_noi_dung="faceless_visual", vi_pham=[],
                   co_watermark=False, ngach_nho="DIY", ly_do="Đúng đề"), **sua}


def kenh(cid):
    return dict(cid=cid, handle="@"+cid, ten=cid, video_mau=[
        dict(url=cid+str(i), view=i) for i in (1, 2)])


class ThuGemini(unittest.TestCase):
    def setUp(self):
        thu = tempfile.TemporaryDirectory()
        self.addCleanup(thu.cleanup)
        self.goc = Path(thu.name)
        (self.goc / "data").mkdir()
        self.kho = self.goc / "danh_gia.jsonl"
        self.xem = self.goc / "da_xem.json"
        self.chan(g, "DA_XEM", str(self.xem))
        self.chan(g, "HANG_DOI", str(self.goc / "hang_doi.json"))
        self.chan(m.t, "DANH_GIA", self.kho)
        self.chan(web_app, "DA", str(self.goc))
        self.chan(g, "gemini4_con_luot", lambda: False)
        self.chan(m.t, "bo_tranh", lambda: {})
        self.chan(m.t, "danh_gia", lambda k, _: dict(k, dat=True))
        self.chan(g, "yt_api_tim_kenh", lambda kw, **_: [kenh(kw), kenh(kw+"2")])
        self.chan(g, "xem_video", lambda url, *a, **k: video(url=url))

    def chan(self, obj, ten, gia_tri):
        p = patch.object(obj, ten, gia_tri)
        p.start()
        self.addCleanup(p.stop)

    def tim(self, hop=True, so=1):
        return g.nghien_cuu_chu_de("sửa chữa / tự làm", {"tu_khoa": ["A", "B"], "hop_luat": hop}, so, True)

    def test_dung_de_cho_chon_va_khong_trung(self):
        import khoa_viec
        import kho_kenh
        self.chan(khoa_viec, "giu", lambda *a, **k: True)
        self.chan(khoa_viec, "tha", lambda *a: None)
        self.chan(kho_kenh, "kenh_trong_app", lambda: set())
        r = self.tim(so=2)
        self.assertEqual([k["cid"] for k in r["kenh_dat"]], ["A", "B"])
        self.assertFalse(self.kho.exists())
        self.assertFalse(web_app.gemini_duyet("X", "ok")["ok"])
        for _ in range(2):
            self.assertTrue(web_app.gemini_duyet("A", "ok")["ok"])
        self.assertEqual(len(self.kho.read_text(encoding="utf8").splitlines()), 1)
        self.assertTrue(web_app.gemini_duyet("B", "bo")["ok"])
        self.assertFalse(web_app.gemini_duyet("B", "ok")["ok"])

    def test_diem_cao_van_lech(self):
        self.chan(g, "xem_video", lambda url, *a, **k: video(
            dung_chu_de=url.endswith("2"), diem_tiem_nang_fl=10, bang_chung="Review đồ chơi"))
        self.assertEqual(self.tim()["thong_ke"]["lech"], 1)
        self.assertFalse(self.xem.exists())

    def test_chi_tham_khao(self):
        self.assertEqual(self.tim(False)["thong_ke"]["tham_khao"], 1)
        self.chan(g, "xem_video", lambda *a, **k: video(kieu_noi_dung="talking_head"))
        self.assertEqual(self.tim()["thong_ke"]["tham_khao"], 1)
        self.chan(g, "xem_video", lambda *a, **k: video(co_watermark=True))
        self.assertIn("logo", self.tim()["tham_khao"][0]["ly_do"])
        self.assertFalse(self.xem.exists())
        self.assertFalse(self.kho.exists())

    def test_thieu_bang_chung(self):
        for loi in [video(da_xem_duoc=False), video(dung_chu_de="false"), video(bang_chung=""), {"dat": None}]:
            self.chan(g, "xem_video", lambda *a, **k: loi)
            self.assertEqual(self.tim()["thong_ke"]["gemini_loi"], 1)
        self.assertFalse(self.xem.exists())

    def test_xem_lai_va_loc_nguon(self):
        self.chan(g, "gemini4_con_luot", lambda: True)
        self.chan(g, "xem_video", lambda *a, **k: video(dung_chu_de=not k.get("viec_rieng")))
        self.assertEqual(self.tim()["thong_ke"]["lech"], 1)
        self.chan(g, "gemini4_con_luot", lambda: False)
        self.chan(m.t, "danh_gia", lambda *a: {"bo": "ít Shorts"})
        self.assertEqual(self.tim()["tham_khao"][0]["ly_do"], "ít Shorts")
        self.assertFalse(self.xem.exists())

    def test_tu_khoa_va_hang_doi(self):
        self.chan(g, "gemini_goi", lambda *a, **k: ({"tu_khoa": ["VFX", "Marvel movie review", "Marvel movie review"],
                                                   "hop_luat": "false"}, "", "thu"))
        h = g.hieu_chu_de("review phim Marvel")
        self.assertEqual(h["tu_khoa"], ["Marvel movie review"])
        self.assertFalse(h["hop_luat"])
        viec = dict(noi_dung="review phim Marvel", trang_thai="cho", luc="12:00")
        g._ghi_json(g.HANG_DOI, {"ds": [viec, viec]})
        self.assertEqual(g._xu_ly_hang_doi(True), 1)
        for v in json.loads(Path(g.HANG_DOI).read_text(encoding="utf8"))["ds"]:
            self.assertEqual(v["trang_thai"], "xong")
            self.assertFalse(v["kenh_dat"])
            self.assertTrue(v["tham_khao"])


if __name__ == "__main__":
    unittest.main()
