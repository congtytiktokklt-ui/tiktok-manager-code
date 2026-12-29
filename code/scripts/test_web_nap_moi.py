"""29/12 web phu: web chinh giu chat van tra trang bang code moi; web phu tat thi tu tra ban cu; quyen van kiem o web chinh."""
import json, os, sys, tempfile, threading, time, unittest, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_bang as w


class _Phu(BaseHTTPRequestHandler):
    thay = []
    def log_message(self, *a): pass
    def do_GET(self):
        _Phu.thay.append((self.path, self.headers.get("X-Qua-Cum"), self.headers.get("X-Vai")))
        if self.path.startswith("/loi"): self.send_response(500); self.end_headers(); return
        b = b"BAN MOI " + self.path.encode(); self.send_response(200); self.send_header("Content-Type", "text/plain"); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)


class NapMoi(unittest.TestCase):
    def setUp(self):
        _Phu.thay.clear(); self.g = tempfile.TemporaryDirectory(); self.tep = os.path.join(self.g.name, "x.txt"); open(self.tep, "w").close()
        self.phu, self.chinh = w.ThreadingHTTPServer(("127.0.0.1", 0), _Phu), w.ThreadingHTTPServer(("127.0.0.1", 0), w.XuLy)
        for s in (self.phu, self.chinh): s.daemon_threads = True; threading.Thread(target=s.serve_forever, daemon=True).start()
        self.p = [patch.object(w, "_la_web_chinh", True), patch.object(w, "TEP_BAN_MOI", self.tep), patch.object(w, "CONG_PHU", self.phu.server_port)]
        for x in self.p: x.start()

    def tearDown(self):
        for x in self.p: x.stop()
        for s in (self.phu, self.chinh): s.shutdown(); s.server_close()
        self.g.cleanup()

    def lay(self, duong, **dau):
        try:
            with urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{self.chinh.server_port}{duong}", headers=dau), timeout=20) as r: return r.status, r.read()
        except urllib.error.HTTPError as e: return e.code, e.read()

    def test_trang_moi_lay_tu_web_phu(self):
        self.assertEqual(self.lay("/trang-chua-tung-co?a=1"), (200, b"BAN MOI /trang-chua-tung-co?a=1"))
        self.lay("/them", **{"X-Qua-Cum": "1", "X-Vai": "xem"}); self.assertEqual(_Phu.thay[-1], ("/them", "1", "xem"))   # vai tro di kem, khong thanh admin

    def test_chat_va_quyen_o_web_chinh(self):
        for d in ("/chat/api/ds", "/app/api/gemini-chat-ds"): self.assertNotIn(b"BAN MOI", self.lay(d)[1])
        self.assertEqual(self.lay("/chat", **{"X-Qua-Cum": "1", "X-Vai": "xem"})[0], 403); self.assertEqual(_Phu.thay, [])

    def test_khach_la_khong_qua_duoc(self):
        import web_quyen
        with patch.object(web_quyen, "tra", return_value=None): self.assertNotIn(b"BAN MOI", self.lay("/app", **{"Cf-Connecting-Ip": "1.2.3.4"})[1])
        self.assertEqual(_Phu.thay, [])

    def test_web_phu_hong_thi_tra_ban_cu(self):
        self.assertEqual(self.lay("/loi")[0], 404)
        os.utime(self.tep, (time.time() - 100,) * 2); s, b = self.lay("/them"); self.assertEqual(s, 200); self.assertIn("Thêm".encode(), b)

    def test_doi_tep_tinh_so_cung_nap_lai_web(self):
        import kho_chung
        t = kho_chung.tep_web_dung()
        for x in ("thi_dua", "phat_hien", "so_thi_nghiem", "web_nay", "cum"): self.assertIn(f"scripts/{x}.py", t)
        self.assertNotIn("scripts/don_rac.py", t)


if __name__ == "__main__": unittest.main()
