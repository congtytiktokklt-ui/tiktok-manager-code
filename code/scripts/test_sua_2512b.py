# -*- coding: utf-8 -*-
"""Test 3 loi nho sua 25/12/2026: quet hang ngay bao loi that, mcp_client noi dung ma loi, loc dia chi may."""
import contextlib, io, json, os, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest.mock import patch
S = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [S, os.path.dirname(S)]
import chat_luong_quet, cum
import quet_hang_ngay as q
from tool_profile.mcp_client import LoiMayChu, MayChu


class Quet(unittest.TestCase):
    def _chay(self, ma):
        du = {"fl": dict(doc=10, can=10, loi=0, thieu=0, hong=0, co_tep=True)}
        def gia(*a, **k): return ma.get(os.path.basename(a[0]), 0)
        with tempfile.TemporaryDirectory() as g:
            open(os.path.join(g, "profile_doc.txt"), "w").close()
            with patch.object(q, "TM", g), patch.object(q, "chay", gia), patch.object(chat_luong_quet, "so", lambda: du), \
                    patch.object(sys, "argv", ["x", "--bo-quet"]), contextlib.redirect_stdout(io.StringIO()) as ra:
                try: q.main(); return 0, ra.getvalue()
                except SystemExit as e: return e.code, ra.getvalue()

    def test_xong_that(self):
        ma, chu = self._chay({}); self.assertEqual(ma, 0); self.assertIn("XONG Bước", chu)

    def test_buoc_sau_loi_khong_bao_xong(self):
        for t in ("soi_video_an.py", "tinh_hinh_dang_bai.py"):
            ma, chu = self._chay({t: 1}); self.assertEqual(ma, 3); self.assertNotIn("XONG Bước", chu)

    def test_treo_thi_dung(self):
        with contextlib.redirect_stdout(io.StringIO()): self.assertEqual(q.chay("-c", "import time;time.sleep(30)", phut=0.01), 124)

    def test_buoi_sang_khong_quet_lai(self):
        self.assertIn("if ma and ma != 3:", open(os.path.join(S, "buoi_sang.py"), encoding="utf-8").read())


class Mcp(unittest.TestCase):
    def _goi(self, ma, than=b""):
        class H(BaseHTTPRequestHandler):
            def do_POST(self):
                self.rfile.read(int(self.headers["Content-Length"])); self.send_response(ma)
                self.send_header("Content-Length", str(len(than))); self.end_headers(); self.wfile.write(than)
            def log_message(self, *a): pass
        may = HTTPServer(("127.0.0.1", 0), H); threading.Thread(target=may.serve_forever, daemon=True).start()
        try: return self._loi(may.server_port, than and None)
        finally: may.shutdown(); may.server_close()

    def _loi(self, cong, _=None):
        with tempfile.TemporaryDirectory() as g:
            t = Path(g, "e.json"); t.write_text(json.dumps({"port": cong, "token": "x"}), encoding="utf-8")
            with self.assertRaises(LoiMayChu) as c: MayChu(t)._goi_tho("app_info", {}, timeout=5)
            return str(c.exception)

    def test_app_bao_loi(self):
        chu = self._goi(500, b"loi socks5://ten:matkhau@1.2.3.4:89")
        self.assertIn("HTTP 500", chu); self.assertNotIn("mở app", chu); self.assertNotIn("matkhau", chu)
        self.assertIn("Khoá kết nối", self._goi(401))

    def test_app_tat(self):
        s = HTTPServer(("127.0.0.1", 0), BaseHTTPRequestHandler); cong = s.server_port; s.server_close()
        self.assertIn("Hãy mở app", self._loi(cong))


class DiaChi(unittest.TestCase):
    def test_loc(self):
        for x in ("100.64.1.2:8686", "192.168.1.9:8686"): self.assertTrue(cum.dia_chi_may_hop_le(x), x)
        for x in (None, "", "8.8.8.8:8686", "127.0.0.1:8686", "xau.com:80", "100.64.1.2", "100.64.1.2:0", "100.64.1.2:8686/x", "a@100.64.1.2:1"):
            self.assertFalse(cum.dia_chi_may_hop_le(x), x)

    def test_hop_ds(self):
        kia = {"may": [{"ma": "M3", "dia_chi": "100.64.1.3:8686"}, {"ma": "M4", "dia_chi": "8.8.8.8:80"}, {"ma": "<x>", "dia_chi": "100.64.1.5:8686"}]}
        with patch.object(cum, "_json", lambda f, m: {"may": [{"ma": "M1", "dia_chi": "100.64.1.1:8686"}]}), patch.object(cum, "may_nay", lambda: {"ma_may": "M2"}), \
                patch.object(cum, "_lay", lambda *a: json.dumps(kia).encode()), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cum.hop_ds_may(), ["M3"])


if __name__ == "__main__":
    unittest.main()
