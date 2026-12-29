"""24/12: app het ban quyen → bao dung ly do + tu bam "Kiểm tra lại". Khong gui that, khong bam that."""
import os, sys, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ban_quyen as bq, canh_app, loi_bao as l

HET = "=== App khởi động v3.5.5 · windows ===\n[License] Cached license expired — rejecting.\n[License] HWID (native): 8ECD034A3AA2\n"
TOT = "=== App khởi động v3.5.6 · windows ===\n[License] HWID (native): 8ECD034A3AA2\n[MCP] Server AI đang chạy\n"


class T(unittest.TestCase):
    def test_xet(self):
        self.assertEqual(bq.xet(HET), (True, "8ECD034A3AA2"))
        self.assertEqual(bq.xet(HET + TOT), (False, "8ECD034A3AA2"))   # chi xet lan chay moi nhat
        self.assertEqual(bq.xet(TOT + HET), (True, "8ECD034A3AA2"))
        self.assertEqual(bq.xet("Login expired\n"), (False, ""))       # loi nick, khong phai ban quyen

    def test_cong_mo_theo_loi_app(self):
        # 29/12: app 3.6.1 mat ban quyen giua chung, cong VAN mo. Nhat ky co 'expired' ca luc chay tot → chi tin loi app
        for tra, mong in (("het", (True, "8ECD034A3AA2")), ("ok", (False, "")), ("khong_ro", (False, ""))):
            with mock.patch.object(bq, "cong_song", return_value=True), mock.patch.object(bq, "hoi_app", return_value=tra), \
                 mock.patch.object(bq, "doc_nhat_ky", return_value=HET): self.assertEqual(bq.het_han(), mong)

    def test_cong_dong_doc_nhat_ky(self):
        with mock.patch.object(bq, "cong_song", return_value=False), mock.patch.object(bq, "doc_nhat_ky", return_value=HET):
            self.assertEqual(bq.het_han(), (True, "8ECD034A3AA2"))

    def test_hoi_app(self):
        import mcp
        loi = {"result": {"isError": True, "content": [{"type": "text", "text": "LICENSE_REQUIRED — TiktokManager chưa kích hoạt license"}]}}
        for tra, mong in ((loi, "het"), ({"error": {"message": "LICENSE_REQUIRED — x"}}, "het"), ({"result": {"content": [{"text": "{}"}]}}, "ok"),
                          ({"result": {"isError": True, "content": []}}, "khong_ro"), ({"error": {"message": "x"}}, "khong_ro")):
            with mock.patch.object(mcp, "rpc", return_value=tra): self.assertEqual(bq.hoi_app(), mong)
        with mock.patch.object(mcp, "rpc", side_effect=OSError): self.assertEqual(bq.hoi_app(), "khong_ro")

    def test_bam_xong_van_bi_tu_choi(self):
        # cong mo nhung app van tu choi → KHONG duoc coi la da gia han
        for tra, mong in (("het", False), ("ok", True)):
            with mock.patch.object(bq.subprocess, "run", return_value=mock.Mock(stdout="DA_BAM")), mock.patch.object(bq.time, "sleep"), \
                 mock.patch.object(bq, "cong_song", return_value=True), mock.patch.object(bq, "hoi_app", return_value=tra):
                self.assertEqual(bq.bam_lai(), mong)

    def chay(self, d, het, duoc, song):
        tb = mock.Mock()
        with mock.patch.object(bq, "het_han", return_value=(het, "8ECD034A3AA2" if het else "")), \
             mock.patch.object(bq, "bam_lai", return_value=duoc) as bam, mock.patch.object(bq, "cong_song", return_value=song), \
             mock.patch.object(bq, "hoi_app", return_value="ok"):
            return bq.canh(d, "M1", tb, 1000), tb, bam

    def test_chua_gia_han(self):
        d = {}; ra, tb, _ = self.chay(d, True, False, False)
        self.assertTrue(ra); self.assertTrue(d["cho_ban_quyen"])
        self.assertIn("hết bản quyền", tb.bao.call_args[0][1]); self.assertIn("8ECD034A3AA2", tb.bao.call_args[0][2])
        tb.tin.assert_not_called()

    def test_bam_duoc(self):
        d = {"cho_ban_quyen": True}; ra, tb, _ = self.chay(d, True, True, True)
        self.assertFalse(ra); self.assertNotIn("cho_ban_quyen", d); self.assertEqual(d["im_den"], 2800)
        tb.tin.assert_called_once(); tb.bao.assert_not_called()

    def test_nguoi_dung_tu_bam(self):
        d = {"cho_ban_quyen": True}; ra, tb, bam = self.chay(d, False, False, True)
        self.assertFalse(ra); tb.tin.assert_called_once(); bam.assert_not_called(); self.assertNotIn("cho_ban_quyen", d)

    def test_binh_thuong_im(self):
        d = {}; ra, tb, bam = self.chay(d, False, False, True)
        self.assertFalse(ra); self.assertEqual(d, {}); tb.tin.assert_not_called(); tb.bao.assert_not_called(); bam.assert_not_called()

    def test_canh_app(self):
        for het, bao_treo in ((True, 0), (False, 1)):
            with mock.patch.object(canh_app, "lam_moi_dang_chay", return_value=False), mock.patch.object(canh_app, "co_tien_trinh", return_value=True), \
                 mock.patch.object(canh_app, "api_song", return_value=False), mock.patch.object(canh_app, "ghi") as ghi, \
                 mock.patch.object(canh_app, "bao_dt") as bao, mock.patch.object(bq, "het_han", return_value=(het, "")):
                canh_app.main()
            self.assertEqual(bao.call_count, bao_treo); self.assertEqual("bản quyền" in ghi.call_args[0][0], het)

    def test_loi_gon(self):
        for t, n, u in (l.het_ban_quyen("M1", "8ECD034A3AA2"), l.het_ban_quyen("M1", ""), l.ban_quyen_lai("M1")):
            self.assertLessEqual(len(t), 80); self.assertLessEqual(len(n), 400); self.assertTrue(u.startswith("/"))


if __name__ == "__main__": unittest.main()
