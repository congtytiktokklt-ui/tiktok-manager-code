"""24/12: loi thong bao dien thoai (loi_bao.py) + xem lai tin da gui. Khong gui that."""
import os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import loi_bao as l, thong_bao as tb, web_app as wa


class T(unittest.TestCase):
    def test_chat(self):
        x = lambda chu, hoi="câu hỏi", loi=False: l.chat_xong("M1", "c1", hoi, chu, 300, loi)
        t, n, u = x("**Xong rồi**, xem [ở đây](http://x) nick #366 @ten_nick.\n\nCòn 1 việc.\n\nTắt lịch nick #12 nhé?")
        self.assertEqual((t, n, u), ("💬 Claude hỏi bạn", "Xong rồi, xem ở đây nick #366 @ten_nick.\n👉 Còn 1 việc. Tắt lịch nick #12 nhé?", "/may/M1/chat?c=c1"))
        self.assertEqual(x("Đã sửa.\n\n**Rust và ngôn ngữ mới?** Không cần. Máy đang đủ nhanh. Chưa phải đổi. Để sau.")[0], "✅ Claude trả lời xong (5 phút)")
        t, n, _ = x("Xong 2 việc.\n\n🔴 Gấp: bản quyền app ở M1 hết hạn trưa mai.\n\n👉 Nhắn \"gỡ kẹt\" để tôi làm.")
        self.assertEqual((t, n), ("🔴 Claude báo việc gấp", "Bản quyền app ở M1 hết hạn trưa mai.\n👉 Nhắn \"gỡ kẹt\" để tôi làm."))
        self.assertEqual(x("Đã đổi xong.", "Người dùng vừa bấm ĐỒNG Ý việc x")[:2], ("✅ Đã làm việc bạn duyệt", "Đã đổi xong."))
        self.assertIn("nhắn “tiếp”", x("⚠ Quá 30 phút", loi=True)[1]); self.assertIn("hết lượt", x("⏳ Claude tạm hết lượt dùng.", loi=True)[0])
        self.assertEqual(x("Xong rồi, chạy tốt.\n\nLàm tiếp không?")[1], "Xong rồi, chạy tốt.\n👉 Làm tiếp không?")
        self.assertTrue(x("")[1]); self.assertTrue(x("| a | b |\n|---|---|")[1])

    def test_gon(self):
        """Tieu de va noi dung khong bi cat cut o may chu (80 / 400 chu)."""
        dai = "Một câu rất dài không có dấu chấm nào " * 30
        ds = [l.chat_xong("M1", "c", dai, dai + "\n\n" + dai + "?", 99999), l.can_quyet("M1", [dai] * 9), l.can_quyet("M1", [dai]), l.gemini_xong(dai, 2, 0),
              l.nick_ngon("M1", [(i, k, {"fl": 99999, "qua": 199999}) for i, k in enumerate(list(l.NICK) * 3)]), l.ngung_dang("M1", 99999, "23:59 ngày 31/12", "Lỗi tải video", True),
              l.mat_lien_lac("M1"), l.bat_lai("M1", 9999, "23:59 ngày 31/12"), l.app_hong("M1", True), l.dang_nhap_xong("M1", 200, 100, 50), l.tin_thu(),
              l.tong_ket([(m, dict(tang_fl_1n=9999, ok24=9999, loi24=999, qua_moc_1n={"500": 99, "1000": 99, "2000": 99}, top_1n=dict(pid=1234, tang=9999, fl=99999))) for m in ("M1", "M2")], 5, 12)]
        for t, n, u in ds:
            self.assertLessEqual(len(t), 80, t); self.assertLessEqual(len(n), 400, n); self.assertTrue(u.startswith("/"))

    def test_nhom_loi_co_loi_de_hieu(self):
        from tinh_hinh_dang_bai import NHOM_LOI
        for ten, _ in NHOM_LOI: self.assertNotIn("lỗi lạ", l.ngung_dang("M1", 60, "1:00", ten)[1], ten)

    def test_tin_gan_day(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(tb, "GAN", os.path.join(t, "g.jsonl")):
            self.assertEqual(wa.tin_gan_day(), "")
            tb._nho_gan("Tin <1>", "a\nb", "/app"); tb._nho_gan("Tin 2", "c", "//xau.com")
            tb._ghi({"dc": [{"t": "Tin M2", "n": "", "u": "/app", "luc": 1}]}, tb.GAN + ".may_khac")
            self.assertEqual([x["t"] for x in tb.gan_day()], ["Tin 2", "Tin <1>", "Tin M2"])
            h = wa.tin_gan_day(); self.assertIn("Tin &lt;1&gt;", h); self.assertNotIn("xau.com", h)


if __name__ == "__main__": unittest.main()
