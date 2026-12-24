"""24/12: tin bao iPhone hong vi thieu chung chi goc; do luot xem 0/1006 nick van ghi 'do xong'."""
import json, os, ssl, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import do_luot_xem as d, thong_bao as tb

BAN = {"result": {"content": [{"type": "text", "text": "posts: ⚠️ Máy chủ kiểm tra đang bận hoặc gặp sự cố."}], "isError": True}}


class T(unittest.TestCase):
    def test_tls_van_kiem_chung_chi_va_co_goc_apple(self):
        c = tb._tls()
        self.assertEqual(c.verify_mode, ssl.CERT_REQUIRED); self.assertTrue(c.check_hostname)
        self.assertTrue(any("COMODO ECC Certification Authority" in str(x["subject"]) for x in c.get_ca_certs()))

    def test_may_chu_ban_thi_doc_du_phong(self):
        hoi = []
        def goi(*a, **k): hoi.append(1); return BAN
        with tempfile.TemporaryDirectory() as t, mock.patch.object(d, "TEP", os.path.join(t, "x.jsonl")), mock.patch.object(d, "call", goi), \
             mock.patch.object(d, "NHIP", 0), mock.patch.object(d, "view_da_tung_doc", dict), mock.patch.object(d, "nhom_theo_proxy", lambda p: [p]), \
             mock.patch.object(d, "doc_ytdlp", lambda p: {"pid": p, "ok": True, "video": [], "loi": ""}):
            d._reader_hong.clear()
            try: self.assertTrue(d.do(list(range(12))))
            finally: d._reader_hong.clear()
            ds = d.dong_da_do(os.path.join(t, "x.jsonl"))
        self.assertEqual(sum(x["ok"] for x in ds.values()), 12)
        self.assertEqual(len(hoi), d.BAN_TOI_DA)   # du 5 nick ban lien → thoi hoi app

    def test_du_so(self):
        self.assertFalse(d.du_so({i: {"ok": False} for i in range(10)}, list(range(10))))
        self.assertTrue(d.du_so({i: {"ok": i < 5} for i in range(10)}, list(range(10))))


if __name__ == "__main__": unittest.main()
