"""Kiem tra so lieu trang Hom nay va Nghien cuu bang du lieu gia."""
import importlib
import sys
import unittest
from unittest.mock import patch

import moc_1k
import web_app
import web_do


class KiemTraTangTruong(unittest.TestCase):
    def test_chay_ngam_khong_co_cua_so(self):
        with patch.object(sys, "stdout", None):
            mod = importlib.import_module("tinh_hinh_dang_bai")
            importlib.reload(mod)
            self.assertTrue(callable(mod.acc_da_ban))

    def test_moc_loi_van_co_quet(self):
        with patch("db_app.ket_noi", side_effect=SystemExit("khong mo duoc")), patch(
                "chat_luong_quet.so", return_value={"fl": {"doc": 5}}):
            ra = web_app.so_tang_truong()
        self.assertEqual(ra["quet"]["fl"]["doc"], 5)
        self.assertIsNone(ra["moc_1k"])
        self.assertEqual(ra["loi_so"], {"moc_1k": "SystemExit"})

    def test_quet_loi_van_co_moc(self):
        with patch("db_app.ket_noi"), patch("chat_luong_quet.so", side_effect=OSError), patch(
                "moc_1k.do_moc", return_value={"tren": 6}):
            ra = web_app.so_tang_truong()
        self.assertEqual(ra["moc_1k"]["tren"], 6)
        self.assertIsNone(ra["quet"])

    def test_so_hai_lan(self):
        x = moc_1k.so_hai_lan({1: 5, 2: 0, 3: 30, 4: 500}, {1: 5, 2: 2, 3: 0, 6: 50})
        self.assertEqual(x, dict(mau=3, tang=1, dung=1, giam=1, rong=28, dau=30, duong=30))
        self.assertIsNone(moc_1k.so_hai_lan({1: 8}, {2: 1}))

    def test_ba_ngay_khong_lay_nham_lan_thu_ba(self):
        ds = {"2026-12-03": {1: 1}, "2026-12-07": {1: 4}}
        self.assertEqual(web_do.tang_ba_ngay(ds, "2026-12-07"), {})
        ds["2026-12-04"] = {1: 1, 2: 20}
        self.assertEqual(web_do.tang_ba_ngay(ds, "2026-12-07"), {1: 1})

    def test_nhom_tuoi_va_toc_do(self):
        tuoi = {1: 6, 2: 7, 3: 14, 4: 15, 5: 2}
        fl = {1: 1, 2: 0, 3: 10, 4: -1, 5: 100}
        kq = web_do._theo_tuoi(tuoi, tuoi, fl)
        self.assertEqual([(x["mau"], x["tang"], x["nhanh"]) for x in kq],
                         [(1, 1, 0), (2, 1, 1), (1, 0, 0)])

    def test_toc_do_khong_tinh_thieu_ngay(self):
        import datetime as dt
        dau = dt.date(2026, 12, 1)
        ds = {(dau + dt.timedelta(days=i)).isoformat(): {1: i * 10} for i in range(1, 16)}
        self.assertEqual(moc_1k.ngay_dat(ds, dau, 1), {10: 1, 100: 10, 1000: None})
        del ds["2026-12-05"]
        self.assertIsNone(moc_1k.ngay_dat(ds, dau, 1))

    def test_canh_bao_phan_biet_studio_bang_khong_va_thieu(self):
        import datetime as dt
        from unittest.mock import Mock
        c = Mock()
        c.execute.return_value = [(i,) for i in range(1, 5)]
        gio = {i: ["2026-12-01T05:00:00+00:00"] for i in range(1, 5)}
        bai = {"ngay": "2026-12-03", "view_48h": 300, "kenh": "a", "tao": "2026-12-03T08:00"}
        kv = {1: [bai]*3, 2: [dict(bai, st_follow_moi=0, st_view=300)]*3,
              3: [dict(bai, view_48h=0)]*3, 4: [bai]*2}
        with patch("db_app.luot_dang_thanh_cong", return_value=gio), patch(
                "web_do.kho_video", return_value=kv), patch("hieu_qua_kenh.phan_cong",
                return_value=dict.fromkeys(gio, ("a", dt.datetime(2026,12,1).astimezone()))):
            k = moc_1k.nhom_15(c, {}, dt.date(2026, 12, 10), dict.fromkeys(gio, 3))
        self.assertEqual((k["som"], k["co_studio"], k["som_it"], k["som_thieu"]), (2, 1, 1, 1))

    def test_bo_nho_chu_de(self):
        web_do._nhan_tieu_de.cache_clear()
        with patch.object(web_do._cdl, "phan_loai", return_value=("?", "?", 0)) as ham:
            for ten in ("a", "a", "b"):
                web_do._nhan_tieu_de((ten,))
            self.assertEqual(ham.call_count, 2)
        web_do._nhan_tieu_de.cache_clear()

    def test_du_mau(self):
        a = dict(nick_co_bai=15, n_fl=15, bai=30)
        self.assertTrue(web_do.du_mau(a, a, "fl"))
        self.assertFalse(web_do.du_mau(a, dict(a, n_fl=14), "fl"))
        self.assertFalse(web_do.du_mau(a, dict(a, bai=29), "view"))
        self.assertIsNone(web_do._welch([1]*20, [3]*20)[1])


if __name__ == "__main__":
    unittest.main()
