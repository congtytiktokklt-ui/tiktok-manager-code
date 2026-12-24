"""24/12: tin bao iPhone hong vi thieu chung chi goc; do luot xem 0/1006 nick van ghi 'do xong'."""
import datetime as dt, json, os, ssl, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canh_dang as cg, cho_duyet as cd, do_luot_xem as d, thong_bao as tb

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

    def test_can_quyet(self):
        gui, nhan = [], [True]
        class TB:
            @staticmethod
            def gui(t, n, u): gui.append((t, n, u)); return int(nhan[0]), 1
        with tempfile.TemporaryDirectory() as t, mock.patch.object(cd, "TEP", os.path.join(t, "c.json")):
            def ghi(*ma):
                with open(cd.TEP, "w", encoding="utf-8") as f: json.dump({**{m: {"viec": "Việc " + m, "loai": "quyet"} for m in ma}, "td": {"viec": "x", "loai": "theo_doi"}}, f)
            nho = {}; gio = lambda h, p=0: dt.datetime(2026, 12, 24, h, p)
            def chay(luc): n = len(gui); cg.canh_can_quyet(nho, "M1", TB, luc); return len(gui) - n
            ghi("a", "b"); nhan[0] = False
            self.assertEqual(chay(gio(8)), 1); nhan[0] = True      # gui hong → thu lai
            self.assertEqual(chay(gio(8, 5)), 1); self.assertIn("2 việc", gui[-1][0]); self.assertEqual(gui[-1][2], "/can-quyet")
            self.assertEqual(chay(gio(8, 10)), 0)                  # da bao → im
            ghi("a"); self.assertEqual(chay(gio(8, 15)), 0)
            ghi("a", "b"); self.assertEqual(chay(gio(8, 20)), 0)   # chap chon duoi 1 gio
            self.assertEqual(chay(gio(9, 10)), 1)
            ghi("a", "b", "c"); self.assertEqual(chay(gio(23, 30)), 0); self.assertEqual(chay(gio(3)), 0)
            self.assertEqual(chay(dt.datetime(2026, 12, 25, 7, 0)), 1); self.assertTrue(gui[-1][1].startswith("Việc c\n"))
            with open(cd.TEP, "w") as f: f.write("{")
            with self.assertRaises(ValueError): chay(gio(10))
            self.assertTrue(nho["quyet"]["a"][1])                  # tep hong → khong quen viec da bao


if __name__ == "__main__": unittest.main()
