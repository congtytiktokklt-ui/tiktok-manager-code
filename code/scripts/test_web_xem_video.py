"""02/01: video gui tung khuc (Range), chuyen qua may kia khong doc het, man hinh cho toi khi doi moi tra."""
import hashlib, os, sys, tempfile, threading, unittest, urllib.error, urllib.request
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cum, gui_video, web_bang, web_man_hinh as wm, web_quyen  # noqa: E402

DL = os.urandom(700_000)


def hoi(url, **td):
    try: r = urllib.request.urlopen(urllib.request.Request(url, headers={k.replace("_", "-"): v for k, v in td.items()}), timeout=10)
    except urllib.error.HTTPError as loi: r = loi
    with r: return r.status, r.headers, r.read()


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        f = tempfile.NamedTemporaryFile(delete=False, suffix=".mp4"); f.write(DL); f.close(); cls.tep = f.name
        cls.sv = web_bang._MayChuWeb(("127.0.0.1", 0), web_bang.XuLy); threading.Thread(target=cls.sv.serve_forever, daemon=True).start()
        cls.dc = f"127.0.0.1:{cls.sv.server_port}"; cls.u = f"http://{cls.dc}/xem-video?ma=aaaaaaaaaaaa&tep=1"
        cls.v = [patch.object(gui_video, "duong", lambda ma: cls.tep if ma == "aaaaaaaaaaaa" else None), patch.object(cum, "may_nay", lambda: {"ma_may": "M1"}),
                 patch.object(web_bang, "_may_cum", lambda: {"M1": "", "M9": cls.dc})]
        for x in cls.v: x.start()

    @classmethod
    def tearDownClass(cls):
        for x in cls.v: x.stop()
        cls.sv.shutdown(); cls.sv.server_close(); os.remove(cls.tep)

    def test_khuc(self):
        for goc in (self.u, self.u.replace("/xem-video", "/may/M9/xem-video")):   # truc tiep, va qua may kia
            with self.subTest(goc):
                ma, h, b = hoi(goc); self.assertEqual((ma, b, h["Accept-Ranges"]), (200, DL, "bytes")); tag = h["ETag"]
                ma, h, b = hoi(goc, Range="bytes=0-1"); self.assertEqual((ma, b, h["Content-Range"], h["Content-Length"]), (206, DL[:2], "bytes 0-1/700000", "2"))   # iPhone hoi 2 byte dau
                self.assertEqual(hoi(goc, Range="bytes=600000-")[2], DL[600000:]); self.assertEqual(hoi(goc, Range="bytes=-10")[2], DL[-10:])
                ma, h, _ = hoi(goc, Range="bytes=700000-"); self.assertEqual((ma, h["Content-Range"]), (416, "bytes */700000"))
                self.assertEqual(hoi(goc, Range="bytes=0-1", If_Range='"khac"')[0], 200); self.assertEqual(hoi(goc, Range="bytes=0-1", If_Range=tag)[0], 206)

    def test_khong_co(self):
        self.assertEqual(hoi(self.u.replace("aaaaaaaaaaaa", "../../x"))[0], 404)

    def test_quyen(self):
        """Tu Internet: nguoi chi xem va thiet bi la khong lay duoc video, ca truc tiep lan qua may kia."""
        for x in (None, {"trang_thai": "duyet", "vai": "xem"}, {"trang_thai": "cho"}):
            for goc in (self.u, self.u.replace("/xem-video", "/may/M9/xem-video"), self.u.replace("/xem-video", "/may/M1/xem-video")):
                with patch.object(web_quyen, "tra", return_value=x): ma, _, b = hoi(goc, Cf_Connecting_Ip="1.2.3.4", Range="bytes=0-99")
                self.assertNotEqual(ma, 206); self.assertNotIn(DL[:50], b)
        with patch.object(web_quyen, "tra", return_value={"trang_thai": "duyet", "vai": "chu"}):
            self.assertEqual(hoi(self.u.replace("/xem-video", "/may/M9/xem-video"), Cf_Connecting_Ip="1.2.3.4", Range="bytes=0-99")[2], DL[:100])

    def test_loi_may_kia(self):
        """02/01: link dinh dau cham van mo; may kia bao 404 thi la 404, may kia tat thi 503 co chu Viet, khong bao gio 502."""
        ad = patch.object(web_quyen, "tra", return_value={"trang_thai": "duyet", "vai": "chu"})
        with ad, patch.object(gui_video, "trang", lambda ma: b"<p>co</p>" if ma == "aaaaaaaaaaaa" else None):
            for goc in ("/xem-video", "/may/M1/xem-video", "/may/M9/xem-video"):
                for td in ({}, {"Cf_Connecting_Ip": "1.2.3.4"}):
                    u = f"http://{self.dc}{goc}?ma="
                    self.assertEqual(hoi(u + "aaaaaaaaaaaa.", **td)[0], 200, goc); self.assertEqual(hoi(u + "bbbbbbbbbbbb", **td)[0], 404, goc)
            with patch.object(web_bang, "_may_cum", lambda: {"M9": "127.0.0.1:9"}):
                ma, _, b = hoi(f"http://{self.dc}/may/M9/app", Cf_Connecting_Ip="1.2.3.4"); self.assertEqual(ma, 503); self.assertIn("tự tải lại", b.decode())

    def test_man_hinh(self):
        wm._nho.clear(); hinh = [b"A"]
        with patch.object(wm, "_chup_nhanh", lambda m, r: hinh[0]):
            a = wm.khung_hinh("1", "1080"); ma = hashlib.md5(a).hexdigest()[:20]; self.assertEqual(a, b"A")
            self.assertEqual(wm.khung_hinh("1", "1080", ma, cho=0.3), b"")
            threading.Timer(0.3, lambda: hinh.__setitem__(0, b"B")).start(); self.assertEqual(wm.khung_hinh("1", "1080", ma, cho=3), b"B")
        wm._nho.clear()

    def test_chat_cho_doi(self):
        """02/01: cuoc dang chay thi giu lai toi khi co chu moi; cuoc da xong thi tra ngay."""
        import time, web_chat as wc
        c = {"id": "x", "tin": [{"ai": "ban", "chu": "a", "xong": True}, {"ai": "ai", "chu": "b"}]}
        with patch.dict(wc._cuoc, {"x": c}), patch.object(wc, "_ghi", lambda c: None):
            with patch.object(wc, "_chay", {"x": 1}):
                a = wc.cho_doi("x", None, ""); self.assertEqual(a["tin"][1]["chu"], "b")
                t = time.time(); self.assertEqual(wc.cho_doi("x", 1, a["dau"], cho=0.5)["dau"], a["dau"]); self.assertGreaterEqual(time.time() - t, 0.5)
                threading.Timer(0.3, lambda: c["tin"][1].update(chu="b c")).start(); t = time.time()
                b = wc.cho_doi("x", 1, a["dau"], cho=5); self.assertEqual(b["tin"][0]["chu"], "b c"); self.assertLess(time.time() - t, 1.5)
            c["tin"][1]["xong"] = True; d = wc.tra_cuoc("x")["dau"]; t = time.time(); wc.cho_doi("x", 1, d, cho=5); self.assertLess(time.time() - t, 0.5)


if __name__ == "__main__": unittest.main()
