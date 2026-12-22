"""Kiem trang lich tu dong 22/12. Du lieu gia, khong goi Windows."""
import datetime as dt, unittest
import web_lich as w, web_tong_quan as t

NAY = dt.datetime(2026, 12, 22, 22, 0)


class Kiem(unittest.TestCase):
    def test_gio(self):
        self.assertEqual(w.gio_chay({"kieu": "ngay", "gio": ["10:40", "14:40"]}, 1), ("sang", "10:40\n14:40", "10:40"))
        self.assertEqual(w.gio_chay({"kieu": "ngay", "gio": "04:00", "lech_may": 10}, 2)[1], "04:10")
        self.assertEqual(w.gio_chay({"kieu": "lap", "gio": "08:00", "moi_phut": 60, "trong_gio": 14, "lech_may": 20}, 2)[:2], ("lap", "mỗi giờ\n8–22h"))
        self.assertEqual(w.gio_chay({"kieu": "tuan", "gio": "00:30"}, 1)[0], "tuan")

    def test_trang_thai(self):
        def m(kq, tt="Ready", cuoi="2026-12-22 10:00", kieu="ngay"): return w.trang_thai({"kq": kq, "tt": tt, "cuoi": cuoi}, kieu, NAY)[0]
        self.assertEqual([m(0), m(w.BI_CAT), m(1), m(w.CHUA_CHAY), m(w.BO_LUOT, "Running"), m(w.BO_LUOT), m(w.NHUONG), m(0, "Disabled")],
                         ["ok", "canh", "loi", "cho", "chay", "ok", "ok", "cho"])
        self.assertEqual(m(0, cuoi="2026-12-20 10:00"), "canh")       # viec hang ngay ma 2 ngay khong chay
        self.assertEqual(m(0, cuoi="2026-12-20 10:00", kieu="tuan"), "ok")

    def test_moi_task_co_ten_de_doc(self):
        for ten, x in w.mau_task().items(): self.assertTrue(x.get("hien") and x.get("mo_ta"), ten)

    def test_ve(self):
        ds = w.gom([{"ten": "TiktokManager - buoi sang 7h", "kq": 0, "tt": "Ready", "cuoi": "2026-12-22 07:00", "toi": "2026-12-23 07:00"}], 1, NAY)
        h = w.ve(ds, [], 0, NAY, str)
        self.assertIn("Quét buổi sáng", h); self.assertIn("chưa cài", h)
        self.assertIn("Chưa đọc được", w.ve(w.gom([], 1, NAY), [], 0, NAY, str))   # khong doc duoc Windows → khong bao dong gia

    def test_loi_va_chu_de(self):
        g = dict(t.gom_loi([("Khác: Kiểm tra phiên: connect error: client error (Connect): tunne", 12), ("Proxy die 407", 3), ("Khác: timeout", 1)]))
        self.assertEqual(g["Proxy của nick từ chối kết nối (lỗi 407)"], 15); self.assertEqual(len(g), 2)
        self.assertEqual(t.chu_de_dep("meo vat - DIY (thử: dang_thu)"), "mẹo vặt, DIY (đang thử)"); self.assertEqual(t.chu_de_dep("la hoac"), "la hoac")

    def test_nhap_nick_va_dang_bu(self):
        m = w.mau_task(); self.assertEqual(w.gio_chay(m["nick moi moi gio"], 1)[1], "08:00\n20:00")   # nguoi dung chot 22/12
        self.assertIn("--viec-nhe", m["dang bu bai loi"]["lenh"])

    def test_hen_khong_mat_khi_ghi_xen(self):
        """Luot nhap nick them hen moi trong luc hen_bat_lich dang bat → hen moi khong bi ghi de."""
        import os, sys, tempfile, hen_bat_lich as hb
        from unittest import mock
        a = {"thu_muc": "a", "pids": [1], "bat_tu": "2026-01-01T00:00", "tao_luc": "1", "da_bat": [], "can_xem": {}, "xong": False}
        with tempfile.TemporaryDirectory() as d, mock.patch.object(hb, "TEP", os.path.join(d, "h.json")), mock.patch.object(hb, "ghi", print), \
                mock.patch.object(sys, "argv", ["x", "--that"]):
            hb.luu([a])
            def chen(pids): hb.luu([a, {**a, "tao_luc": "2", "bat_tu": "2099-01-01T00:00"}]); return {1: "mất đăng nhập"}
            with mock.patch.object(hb, "con_hop_le", chen): hb.main()
            self.assertEqual([(h["tao_luc"], h["xong"]) for h in hb.doc()], [("1", True), ("2", False)])


if __name__ == "__main__": unittest.main()
