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
                        (tb, "gui", lambda a, b, u="/app", chi="", nhan="": (self.gui.append((a, b, u)), (self.nhan, 1))[1])):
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
        d = {}; n = lambda p, hong=0, slot=0: dict(phut=p, hong=hong, slot=slot, cuoi="x", loi="Lỗi lạ")
        ch = lambda x, len_=0, luc=NGAY: cg.canh_ngung(d, x, len_, "M1", tb, luc)
        ch(n(25, 20, 20)); ch(n(300, 2, 0)); self.assertEqual(self.gui, [])              # chua du 30 phut / lich khong co gio
        d["im_den"] = NGAY + 60; ch(n(90, 0, 50)); self.assertEqual(self.gui, [])          # may vua bat lai
        d.clear(); ch(n(31, 0, 9)); ch(n(36, 0, 12))
        self.assertEqual(len(self.gui), 1); self.assertIn("lịch bị đứng", self.gui[0][1]); self.assertEqual(self.gui[0][0], "🔴 M1 ngừng đăng 31 phút"); self.assertIn("/may/M1/chat?nhap=", self.gui[0][2])
        ch(n(3), 1); self.assertEqual(len(self.gui), 1)                                    # moi len 1 bai, chua chac
        with mock.patch.object(tb, "dem_khuya", lambda nay=None: False): ch(n(3), 3); ch(n(3), 5)
        self.assertEqual([x[0] for x in self.gui[1:]], ["🟢 M1 đã đăng lại được"]); self.assertIn("Ngừng khoảng 28 phút", self.gui[1][1]); self.assertNotIn("ngung_tu", d)
        ch(n(70, 27, 0)); self.assertIn("1 giờ 10 phút", self.gui[-1][0]); self.assertIn("lỗi lạ", self.gui[-1][1])

    def test_do_ngung(self):
        c = sqlite3.connect(":memory:"); c.execute("create table post_history(result, error, posted_at)"); c.execute("create table profile_schedules(enabled, time_slots)")
        nay = dt.datetime(2026, 12, 24, 0, 50); g = lambda p: (nay - dt.timedelta(minutes=p)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")
        self.assertIsNone(cg.do_ngung(c, nay))
        c.executemany("insert into post_history values(?,?,?)", [("success", "", g(100)), ("failed", "abc", g(120)), ("failed", "abc", g(50))])
        c.executemany("insert into profile_schedules values(?,?)", [(1, '["23:30","00:10","00:45"]'), (0, '["00:10"]'), (1, "hỏng"), (1, '["22:00"]')])
        r = cg.do_ngung(c, nay); self.assertEqual((round(r["phut"]), r["hong"], r["slot"]), (100, 1, 2))

    def test_mat_dien(self):
        d = {}
        with mock.patch.object(tb, "dem_khuya", lambda nay=None: False):
            cg.canh_mat_dien(d, "M1", tb, NGAY, NGAY - 9e5); cg.canh_mat_dien(d, "M1", tb, NGAY + 300, NGAY - 9e5)
            cg.canh_mat_dien(d, "M1", tb, NGAY + 3000, NGAY - 9e5); self.assertEqual(self.gui, [])     # tre nhung khong khoi dong lai
            cg.canh_mat_dien(d, "M1", tb, NGAY + 10800, NGAY + 10500)
        self.assertEqual(self.gui[0][0], "🟢 M1 đã chạy lại"); self.assertIn("2 giờ 5 phút", self.gui[0][1]); self.assertEqual(d["im_den"], NGAY + 12600)

    def test_tong_ket(self):
        x = lambda t, n=None: dict(ngay="2026-12-24", tang_fl_1n=t, ok24=900, loi24=100, qua_moc_1n=n or {"500": 1, "1000": 2})
        ds = [dict(ma_may="M1", chi_so=x(5061)), dict(ma_may="M2", chi_so=x(-9))]
        gio = lambda h, p: dt.datetime(2026, 12, 24, h, p)
        with mock.patch.object(cum, "phu_trach", lambda v: True):
            d = {}
            cg.tong_ket_sang(d, tb, gio(7, 10), lambda: ds); self.assertEqual(self.gui, [])
            cg.tong_ket_sang(d, tb, gio(7, 15), lambda: ds); cg.tong_ket_sang(d, tb, gio(7, 20), lambda: ds)
            self.assertEqual(len(self.gui), 1); self.assertEqual(self.gui[0][0], "☀️ Sáng nay +5.052 follow")
            self.assertEqual(self.gui[0][1], "M1 +5.061 · M2 -9\nLên mốc mới: 2 nick qua 500, 4 nick qua 1.000\n24 giờ qua đăng 1.800 bài, lỗi 10%")
            ds[1]["chi_so"] = dict(x(1), ngay="2026-12-23"); d = {}
            cg.tong_ket_sang(d, tb, gio(8, 0), lambda: ds); self.assertEqual(len(self.gui), 1)    # cho may kia
            cg.tong_ket_sang(d, tb, gio(8, 30), lambda: ds); self.assertIn("Chưa có số của M2", self.gui[-1][1])
            cg.tong_ket_sang({}, tb, gio(15, 0), lambda: ds); self.assertEqual(len(self.gui), 2)
            trong = [dict(ma_may="M1", chi_so={}), dict(ma_may="M2", song=False)]
            cg.tong_ket_sang({}, tb, gio(8, 55), lambda: trong); self.assertEqual(len(self.gui), 2)
            cg.tong_ket_sang({}, tb, gio(9, 0), lambda: trong); self.assertEqual(self.gui.pop()[0], "☀️ Sáng nay chưa có số follow")
            ds[1] = dict(ma_may="M2", chi_so=x(1), cho_quyet=2); d = {"tong_ket_so": {"ngay": "2026-12-23", "tang": 7331}}
            cg.tong_ket_sang(d, tb, gio(7, 15), lambda: ds); t = self.gui.pop()
            self.assertIn("Ít hơn hôm qua 2.269", t[1]); self.assertIn("👉 2 việc chờ bạn quyết", t[1]); self.assertEqual(t[2], "/can-quyet"); self.assertEqual(d["tong_ket_so"]["tang"], 5062)
        with mock.patch.object(cum, "phu_trach", lambda v: False):
            cg.tong_ket_sang({}, tb, gio(8, 30), lambda: ds); self.assertEqual(len(self.gui), 2)

    def test_nick_ngon(self):
        c = sqlite3.connect(":memory:"); c.execute("create table post_history(id integer primary key, profile_id, result, error, posted_at)")
        c.execute("create table profile_schedules(profile_id, enabled)"); c.executemany("insert into profile_schedules values(?,?)", [(4, 1), (7, 0)])
        g = lambda p, r, e, ph: c.execute("insert into post_history(profile_id,result,error,posted_at) values(?,?,?,?)",
                                          (p, r, e, dt.datetime.fromtimestamp(NGAY - ph * 60, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.000Z")))
        g(1, "failed", "prevented from posting", 60); g(1, "success", "", 10)      # da het → im
        g(2, "failed", "prevented from posting", 5); g(3, "failed", "yt-dlp", 5)
        tep = os.path.join(self.t, "n.json"); json.dump({"nick": {"1": 900, "2": 1200, "3": 700}, "tut": {}, "mat": {}}, open(tep, "w"))
        d = {}
        cg.canh_nick_ngon(d, c, "M1", tb, DEM + 86400, tep); self.assertEqual(self.gui, [])       # dem khuya
        cg.canh_nick_ngon(d, c, "M1", tb, NGAY, tep); cg.canh_nick_ngon(d, c, "M1", tb, NGAY + 300, tep)
        self.assertEqual(self.gui, [("⚠️ M1 #2 bị chặn đăng tạm", "Nick 1.200 follow đang bị TikTok không cho đăng.\nBấm để xem nick.", "/nick?may=M1&id=2")])
        json.dump({"nick": {"4": 600, "7": 600}, "tut": {}, "mat": {}}, open(tep, "w")); cg.canh_nick_ngon(d, c, "M1", tb, NGAY + 400, tep)
        self.assertEqual(self.gui[-1][:2], ("⚠️ M1 #4 2 ngày chưa lên bài", "Nick 600 follow, lịch vẫn bật mà không bài nào lên.\nBấm để xem nick."))
        json.dump({"nick": {}, "tut": {"5": {"fl": 800, "qua": 1000}}, "mat": {"6": 2000}}, open(tep, "w"))
        cg.canh_nick_ngon(d, c, "M1", tb, NGAY + 600, tep)
        self.assertEqual(self.gui[-1][0], "⚠️ M1: 2 nick tốt gặp chuyện"); self.assertIn("#5 (800 follow) tụt 200 follow", self.gui[-1][1])

    def test_chat_xong(self):
        goi = []
        with mock.patch.object(tb, "tin", lambda *a: goi.append(a)), mock.patch.dict(wc._xem, clear=True):
            c, m = dict(id="abc", tieu_de="câu đầu", tin=[dict(ai="ban", chu="câu vừa hỏi"), dict(ai="ai", chu="")]), dict(luc=time.time() - 400, chu="**Xong** rồi")
            def bao(c=c, m=m): r = wc.bao_xong(c, m); time.sleep(.05); return r
            self.assertTrue(bao()); self.assertEqual(goi[0][0], "✅ Claude trả lời xong (6 phút)"); self.assertEqual(goi[0][1], "Xong rồi\nBạn hỏi: “câu vừa hỏi”"); self.assertEqual(goi[0][4], "chat_abc")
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
        self.assertEqual(goi[0], ("🎬 Gemini tìm xong “Sửa đồ”", "Có 2 kênh dùng được.\n👉 Bấm để chọn kênh.", "/nghien-cuu?muc=gm", True))
        self.assertIn("1 kênh để tham khảo", goi[1][1]); self.assertFalse(goi[1][3])


if __name__ == "__main__": unittest.main()
