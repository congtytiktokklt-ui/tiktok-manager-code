"""24/12: sap lai thong bao day (nguoi dung duyet). Khong gui that: moi cho gui deu bi thay."""
import datetime as dt, json, os, sqlite3, sys, tempfile, time, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canh_dang as cg, cum, gemini_youtube as gy, thong_bao as tb, web_chat as wc

NGAY, DEM = dt.datetime(2026, 12, 24, 10).timestamp(), dt.datetime(2026, 12, 24, 2).timestamp()


class T(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.t = t.name
        self.gui, self.nhan = [], 1
        for o, k, v in ((tb, "NHO", os.path.join(t.name, "nho.json")), (tb, "HEN", os.path.join(t.name, "hen")),
                        (tb, "gui", lambda a, b, u="/app", chi="": (self.gui.append((a, b, u)), (self.nhan, 1))[1])):
            p = mock.patch.object(o, k, v); p.start(); self.addCleanup(p.stop)

    def test_tin_dem_de_sang(self):
        with mock.patch.object(tb.time, "time", lambda: DEM), mock.patch.object(tb, "dem_khuya", lambda nay=None: True):
            self.assertFalse(tb.tin("a", "b")); self.assertEqual(tb.xa_hen(), 0); self.assertEqual(self.gui, [])
            self.assertTrue(tb.tin("gap", "b", ngay=True))
        with mock.patch.object(tb, "dem_khuya", lambda nay=None: False), mock.patch.object(tb.time, "time", lambda: DEM + 6 * 3600):
            self.nhan = 0; self.assertEqual(tb.xa_hen(), 0)          # gui hong → con giu
            self.nhan = 1; self.assertEqual(tb.xa_hen(), 1); self.assertEqual(tb.xa_hen(), 0)
        self.assertEqual([x[0] for x in self.gui], ["gap", "a", "a"])
        self.assertEqual([tb.dem_khuya(dt.datetime(2026, 12, 24, h).timestamp()) for h in (22, 23, 6, 7)], [False, True, True, False])

    def test_ngung_dang_30_phut(self):
        d, xau = {}, dict(cho="tai", lien=9, cuoi="x", ngan=dict(ok=0), so_tai=9, so_ky=0, gan={}, truoc={})
        tot = dict(xau, cho="", lien=0, ngan=dict(ok=3))
        with mock.patch("su_co_dang.bao", lambda s: "Lỗi tải"):
            for p in (0, 25): cg.canh_ngung(d, xau, "M1", tb, NGAY + p * 60)
            cg.canh_ngung(d, tot, "M1", tb, NGAY + 1700); self.assertEqual(self.gui, [])    # tu het → im
            for p in (40, 60, 71, 76): cg.canh_ngung(d, xau, "M1", tb, NGAY + p * 60)
            self.assertEqual(len(self.gui), 1); self.assertIn("31 phút", self.gui[0][1])
            with mock.patch.object(tb, "dem_khuya", lambda nay=None: False): cg.canh_ngung(d, tot, "M1", tb, NGAY + 9000)
        self.assertEqual(self.gui[-1][0], "M1 đã đăng lại được")

    def test_tong_ket(self):
        x = lambda t, n=None: dict(ngay="2026-12-24", tang_fl_1n=t, ok24=900, loi24=100, qua_moc_1n=n or {"500": 1, "1000": 2})
        ds = [dict(ma_may="M1", chi_so=x(5061)), dict(ma_may="M2", chi_so=x(-9))]
        gio = lambda h, p: dt.datetime(2026, 12, 24, h, p)
        with mock.patch.object(cum, "phu_trach", lambda v: True):
            d = {}
            cg.tong_ket_sang(d, tb, gio(7, 10), lambda: ds); self.assertEqual(self.gui, [])
            cg.tong_ket_sang(d, tb, gio(7, 15), lambda: ds); cg.tong_ket_sang(d, tb, gio(7, 20), lambda: ds)
            self.assertEqual(len(self.gui), 1); self.assertEqual(self.gui[0][0], "Sáng nay: +5.052 follow")
            self.assertEqual(self.gui[0][1], "Follow: M1 +5.061 · M2 -9\nNick mới qua 500: 2, 1.000: 4\n24 giờ: đăng 1.800 bài, lỗi 10%")
            ds[1]["chi_so"] = dict(x(1), ngay="2026-12-23"); d = {}
            cg.tong_ket_sang(d, tb, gio(8, 0), lambda: ds); self.assertEqual(len(self.gui), 1)    # cho may kia
            cg.tong_ket_sang(d, tb, gio(8, 30), lambda: ds); self.assertIn("Chưa có số: M2", self.gui[-1][1])
            cg.tong_ket_sang({}, tb, gio(15, 0), lambda: ds); self.assertEqual(len(self.gui), 2)
        with mock.patch.object(cum, "phu_trach", lambda v: False):
            cg.tong_ket_sang({}, tb, gio(8, 30), lambda: ds); self.assertEqual(len(self.gui), 2)

    def test_nick_ngon(self):
        c = sqlite3.connect(":memory:"); c.execute("create table post_history(id integer primary key, profile_id, result, error, posted_at)")
        g = lambda p, r, e, ph: c.execute("insert into post_history(profile_id,result,error,posted_at) values(?,?,?,?)",
                                          (p, r, e, dt.datetime.fromtimestamp(NGAY - ph * 60, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")))
        g(1, "failed", "prevented from posting", 60); g(1, "success", "", 10)      # da het → im
        g(2, "failed", "prevented from posting", 5); g(3, "failed", "yt-dlp", 5)
        tep = os.path.join(self.t, "n.json"); json.dump({"nick": {"1": 900, "2": 1200, "3": 700}, "tut": {}, "mat": {}}, open(tep, "w"))
        d = {}
        cg.canh_nick_ngon(d, c, "M1", tb, DEM + 86400, tep); self.assertEqual(self.gui, [])       # dem khuya
        cg.canh_nick_ngon(d, c, "M1", tb, NGAY, tep); cg.canh_nick_ngon(d, c, "M1", tb, NGAY + 300, tep)
        self.assertEqual(self.gui, [("M1 #2 gặp chuyện", "1.200 follow, bị TikTok cấm đăng tạm thời.", "/nick?may=M1&id=2")])
        json.dump({"nick": {}, "tut": {"5": {"fl": 800, "qua": 1000}}, "mat": {"6": 2000}}, open(tep, "w"))
        cg.canh_nick_ngon(d, c, "M1", tb, NGAY + 600, tep)
        self.assertEqual(self.gui[-1][0], "M1: 2 nick tốt gặp chuyện"); self.assertIn("#5: follow tụt 1.000 → 800", self.gui[-1][1])

    def test_chat_xong(self):
        goi = []
        with mock.patch.object(tb, "tin", lambda *a: goi.append(a)), mock.patch.dict(wc._xem, clear=True):
            c, m = dict(id="abc", tieu_de="hỏi"), dict(luc=time.time() - 400, chu="**Xong** rồi")
            def bao(c=c, m=m): r = wc.bao_xong(c, m); time.sleep(.05); return r
            self.assertTrue(bao()); self.assertEqual(goi[0][0], "Claude đã trả lời xong"); self.assertEqual(goi[0][1], "hỏi\nXong rồi")
            self.assertRegex(goi[0][2], r"^/may/M\d+/chat\?c=abc$"); self.assertTrue(goi[0][3])
            self.assertFalse(bao(m=dict(m, luc=time.time() - 60))); self.assertFalse(bao(c=dict(c, cho=[1])))
            self.assertFalse(bao(m=dict(m, chu="⏹ Đã dừng theo yêu cầu."))); wc._xem["abc"] = time.time(); self.assertFalse(bao())
            self.assertEqual(len(goi), 1)

    def test_gemini_xong(self):
        goi = []
        with mock.patch.object(tb, "tin", lambda *a: goi.append(a)):
            luc = dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            gy._bao_xong({"noi_dung": "a", "luc": luc}, {"ten_gon": "Sửa đồ", "thong_ke": {}, "kenh_dat": [1, 2]})
            gy._bao_xong({"noi_dung": "a", "luc": "2026-12-01 10:00:00"}, {"thong_ke": {}, "tham_khao": [1]})
        self.assertEqual(goi[0], ("Gemini tìm xong: Sửa đồ", "2 kênh dùng được, bấm vào để chọn.", "/nghien-cuu?muc=gm", True))
        self.assertIn("1 kênh để tham khảo", goi[1][1]); self.assertFalse(goi[1][3])


if __name__ == "__main__": unittest.main()
