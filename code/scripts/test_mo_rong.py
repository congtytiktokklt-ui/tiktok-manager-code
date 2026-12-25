"""Vong tu mo rong nghien cuu (26/12). 0 luot AI, khong dung so that.   py -X utf8 scripts/test_mo_rong.py"""
import datetime as dt, json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemini_youtube as g, kho_chung, mo_rong as m

NAY = dt.date.today(); LUC = lambda lui: (NAY - dt.timedelta(days=lui)).isoformat() + " 22:30:00"
PH = {"ngach": [{"loai": "ngach", "ten": "nhà cửa/xây dựng › xay nha / cong truong", "tot": 1, "do": "nhanh", "nick": 38, "nhanh": 10},
                {"loai": "ngach", "ten": "hài › a", "tot": -1, "do": "nhanh", "nick": 38, "nhanh": 1}, {"loai": "ngach", "ten": "quân sự › b", "tot": 1, "do": "dung", "nick": 89, "nhanh": 11}],
      "bang": [{"ten": "x › it nick", "nick": 9, "nhanh": 5, "lan_nhanh": 9}], "so_cd": {"thể thao": 3, "hài": 90}}
HOC = {"loai": "chu_de", "noi_dung": "n", "ten_gon": "Nhà", "luc": LUC(1), "xong_luc": LUC(1), "trang_thai": "xong", "bai_hoc": {"ngach_nen_thu": ["Ngách Ranking đồ vật vì tò mò: abc"]}}


class T(unittest.TestCase):
    def test_xoay_vong(self):
        ds, cd = [HOC], ["the thao", "hai"]
        a = m.chon(PH, ds, cd); self.assertEqual((a["kieu"], a["khoa"]), ("dao_sau", PH["ngach"][0]["ten"])); self.assertIn("10/38", a["vi_sao"])
        ds.append({"noi_dung": a["noi_dung"], "luc": LUC(0), "tu_chon": a}); b = m.chon(PH, ds, cd); self.assertEqual((b["kieu"], b["khoa"]), ("chu_de_lon", "the thao")); self.assertIn("3 nick", b["vi_sao"])
        ds.append({"noi_dung": b["noi_dung"], "luc": LUC(-1), "tu_chon": b}); c = m.chon(PH, ds, cd); self.assertEqual((c["kieu"], c["khoa"]), ("ngach_moi", "ranking đồ vật"))
        ds.append({"noi_dung": c["noi_dung"], "luc": LUC(-2), "tu_chon": c}); self.assertEqual(m.chon(PH, ds, cd)["khoa"], "hai")   # dao_sau vua tim → sang kieu sau

    def test_nguoi_dung_da_giao_va_bi_bac(self):
        a = m.chon(PH, [], ["the thao"]); self.assertEqual(m.chon(PH, [{"noi_dung": a["noi_dung"], "luc": LUC(0)}], ["the thao"])["kieu"], "chu_de_lon")
        self.assertFalse(m.ung_vien("ngach_moi", PH, [{**HOC, "phan_bien": {"kq": "bo"}}], [])); self.assertIsNone(m.chon({}, [], ["the thao"]))

    def test_phan_bien_ghi_vao_viec_da_xong(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(g, "HANG_DOI", os.path.join(t, "h.json")):
            g._ghi_json(g.HANG_DOI, {"ds": [HOC]}); k = m.ma(HOC); self.assertEqual(len(m.cho_phan_bien()), 1)
            self.assertEqual(m.phan_bien(k, "thu", "ngắn"), 2); self.assertEqual(m.phan_bien("gm0", "thu", "x" * 20), 1); self.assertEqual(m.phan_bien(k, "bo", "Chỉ 1 kênh thắng trong 9 kênh"), 0)
            self.assertEqual(m._ds()[0]["phan_bien"]["kq"], "bo"); self.assertFalse(m.cho_phan_bien())
            self.assertEqual(kho_chung.gon_viec_gemini([m._ds()[0], HOC])[0]["phan_bien"]["kq"], "bo")   # gop 2 may khong mat phan bien

    def test_giao_1_viec_moi_dem(self):
        import cau_hinh_ai, cum
        with tempfile.TemporaryDirectory() as t, mock.patch.object(g, "HANG_DOI", os.path.join(t, "h.json")), mock.patch.object(cum, "phu_trach", lambda v: True), \
             mock.patch.object(m, "ke_hoach", lambda: {"kieu": "dao_sau", "khoa": "a", "noi_dung": "b", "vi_sao": "c"}), mock.patch.object(cau_hinh_ai, "kiem", lambda **k: {"agy_local": {"han_con": han[0]}}):
            han = [.2]; self.assertFalse(m.giao(True)); han[0] = .8; self.assertFalse(m.giao(False)); self.assertTrue(m.giao(True)); self.assertFalse(m.giao(True)); self.assertEqual(len(m._ds()), 1)


if __name__ == "__main__": unittest.main()
