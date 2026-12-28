"""Kiem 3 phan tu chay (25/12): nhat ky song, tu xu ly, tu nang cap, gop the, chot chan. 0 luot AI, khong dung so that.
    py -X utf8 scripts/test_tu_chay.py"""
import datetime as dt, json, os, sys, tempfile, time, unittest
from unittest import mock
S = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [S, os.path.dirname(S)]
import cho_duyet as cd, nang_cap as nc, nhat_ky_song as nk, tu_xu_ly as tx, web_chat as wc


class GopThe(unittest.TestCase):
    Q = {"loai": "quyet"}

    def test_cung_nick_cung_chuyen(self):
        d = {"a": {**self.Q, "viec": "Nick #5: sắp hết video nguồn", "tu_ngay": "2026-12-20"}, "b": {**self.Q, "viec": "Nick #5: kênh đã gỡ hết video", "tu_ngay": "2026-12-22"},
             "c": {**self.Q, "viec": "Nick #5: đổi mật khẩu", "tu_ngay": "2026-12-22"}, "d": {**self.Q, "viec": "Kênh của #6 và #7 hỏng", "tu_ngay": "2026-12-22"}}
        self.assertEqual(cd.gom(d), {"a": "b"}); q, con = cd.chia(d)
        self.assertEqual(set(q), {"b", "c", "d"}); self.assertEqual(set(con), {"a"}); self.assertEqual(cd.qua_han(d, dt.date(2027, 1, 30)), [])

    def test_the_dang_giao_la_chinh(self):
        d = {"a": {"loai": "theo_doi", "phien_giao": "p", "viec": "Nick #5: nguồn hết video", "tu_ngay": "2026-12-20"}, "b": {**self.Q, "viec": "Nick #5: kênh gỡ hết video", "tu_ngay": "2026-12-22"}}
        self.assertEqual(cd.gom(d), {"b": "a"}); self.assertFalse(cd.chia(d)[0])

    def test_hoi_lai_cung_the(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(cd, "TEP", os.path.join(t, "c.json")), mock.patch.object(cd, "TEP_XONG", os.path.join(t, "x.jsonl")), mock.patch.object(cd, "gan_ten", lambda s: s):
            cd.ghi({"a": {"loai": "theo_doi", "viec": "x", "phien_giao": "p", "giao_luc": 1, "da_duyet": "có"}})
            with mock.patch.object(sys, "argv", ["x", "hoi", "a", "kẹt vì y", "làm z"]): self.assertEqual(cd.xu_ly(), 0)
            v = cd.doc()["a"]; self.assertEqual((v["loai"], v["viec"], v["de_xuat"]), ("quyet", "kẹt vì y", "làm z")); self.assertNotIn("phien_giao", v); self.assertNotIn("da_duyet", v)
            self.assertTrue(cd.dong("a", "ok")); self.assertFalse(cd.dong("a", "ok"))


class ChotChan(unittest.TestCase):
    def test_lenh_app(self):
        from tool_profile.bao_ve_kenh import chan_tu_dong
        cam = ("schedule_enable", "schedule_save", "profiles_trash", "profiles_delete_permanent", "profiles_edit", "profiles_move_folder", "post_video", "browser_eval", "proxy_set", "autopost_remove_channel")
        with mock.patch.dict(os.environ, {"TTM_TU_DONG": ""}): self.assertFalse(any(chan_tu_dong(x) for x in cam))
        for kieu in ("sua", "nhap", "la"):
            with mock.patch.dict(os.environ, {"TTM_TU_DONG": kieu}): self.assertTrue(all(chan_tu_dong(x) for x in cam), kieu)
        with mock.patch.dict(os.environ, {"TTM_TU_DONG": "sua"}): self.assertIsNone(chan_tu_dong("schedule_trigger"))
        with mock.patch.dict(os.environ, {"TTM_TU_DONG": "nhap"}): self.assertTrue(chan_tu_dong("schedule_trigger")); self.assertIsNone(chan_tu_dong("profiles_list"))

    def test_nhap_khong_ra_ngoai(self):
        import cum, thong_bao
        with mock.patch.dict(os.environ, {"TTM_TU_DONG": "nhap"}):
            self.assertTrue(cum.la_ban_nhap()); self.assertIn("bản nháp", cum.khoi_dong_lai_web()); self.assertEqual(thong_bao.gui("a", "b"), (0, 0))

    def test_tep_cam(self):
        for k in ("scripts/web_quyen.py", "scripts/nang_cap.py", "scripts/mcp.py", "tool_profile/bao_ve_kenh.py", "tac_vu_ai/tac_vu_ai.json", "CLAUDE.md"): self.assertTrue(nc.cam(k), k)
        self.assertFalse(nc.cam("scripts/web_nay.py")); q = json.loads(wc.cai_dat_tu_dong())["permissions"]["deny"]
        self.assertIn("Read(data/bi_mat/**)", q); self.assertIn("Edit(scripts/web_quyen.py)", q)


class TuXuLy(unittest.TestCase):
    def do(self, ten="A|b"): return {ten: {"ten": ten, "ct": "c", "nen": ""}}
    def so(self): return {"do": {}, "viec": [], "nghi": {}}

    def test_hai_lan_kiem_moi_goi(self):
        d, luc = self.so(), time.time(); k0 = lambda k: ""
        tx.dem(d, "1", self.do()); tx.dem(d, "1", self.do()); self.assertEqual(d["do"]["A|b"]["dem"], 1); self.assertEqual(tx.chon(d, luc, k0)[0], "")
        tx.dem(d, "2", self.do()); self.assertEqual(tx.chon(d, luc, k0)[0], "A|b"); self.assertEqual(tx.chon(d, luc, lambda k: "biết rồi")[0], "")
        tx.dem(d, "3", {}); tx.dem(d, "4", self.do()); self.assertEqual(d["do"]["A|b"]["dem"], 1)

    def test_tran_va_nghi(self):
        d, luc = self.so(), dt.datetime(2026, 12, 25, 12).timestamp(); tx.dem(d, "1", self.do()); tx.dem(d, "2", self.do()); k0 = lambda k: ""
        v = {"ma": "x", "khoa": "A|b", "ten": "A", "luc": luc, "tt": "dang", "chat": "c"}; d["viec"] = [v]; self.assertEqual(tx.chon(d, luc, k0)[0], "")
        tx.ket(d, v, "da_sua", "ok", luc); self.assertEqual(tx.chon(d, luc + 60, k0)[0], ""); self.assertEqual(tx.chon(d, luc + 4 * 3600, k0)[0], "A|b")
        d["viec"] = [dict(v) for _ in range(3)]; self.assertIn("đủ 3", tx.chon(d, luc + 4 * 3600, k0)[1]); self.assertEqual(tx.chon(d, luc + 20 * 3600, k0)[0], "A|b")

    def test_khong_bao_thi_khong_tinh_xong(self):
        d, luc = self.so(), time.time(); v = {"ma": "x", "khoa": "A|b", "ten": "A", "luc": luc - 600, "tt": "dang", "chat": "c"}; d["viec"] = [v]
        tx.chot(d, luc, lambda c: (False, "")); self.assertEqual(v["tt"], "dang"); tx.chot(d, luc, lambda c: (True, "xong rồi nhé")); self.assertEqual(v["tt"], "chua_duoc")

    def test_youtube_chan(self):
        k = "Đăng bài|3 giờ gần nhất"; loi = ["Không tải video được"] * 9 + ["khác"]
        self.assertEqual(tx.da_biet(k, loi, "{'not a bot': 128}"), tx.YT_CHAN); self.assertEqual(tx.da_biet(k, loi, "{'not a bot': 2}"), "")
        self.assertEqual(tx.da_biet(k, ["khác"] * 10, "{'not a bot': 128}"), ""); self.assertEqual(tx.da_biet("Đăng bài|Proxy YouTube"), tx.YT_CHAN)
        self.assertEqual(tx.da_biet(k, loi, "{'not a bot': 128} {'not a bot': 3}"), tx.YT_CHAN); self.assertEqual(tx.da_biet("Khác", loi, "{'not a bot': 128}"), "")

    def test_canh_bao_do_co_so_lan_chan(self):
        """28/12: dong do khong ghi so 'not a bot' → tu_xu_ly khong nhan ra YouTube chan, goi AI thua."""
        import canh_app, db_app, dieu_hanh, hoi_sinh_proxy_yt as hs, sqlite3
        c = sqlite3.connect(":memory:"); c.execute("create table post_history (result, error, posted_at)")
        c.executemany("insert into post_history values ('failed', 'Không thể tải video', ?)", [(dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S"),)] * 30)
        with mock.patch.object(hs, "dem_chet", return_value=(94, 69, True)), mock.patch.object(db_app, "ket_noi", return_value=c), \
             mock.patch.object(dieu_hanh, "tin_hieu_tai", return_value={"not a bot": 75}), mock.patch.object(canh_app, "ghi") as ghi:
            canh_app.kiem_proxy_yt()
        dong = ghi.call_args[0][0]; self.assertTrue(dong.startswith("🔴"))
        self.assertEqual(tx.da_biet("Đăng bài|3 giờ gần nhất", ["Không thể tải video"] * 12, dong), tx.YT_CHAN)

    def test_log_gan(self):
        vang = "26/12 03:25 🟡 Lỗi tải: {'not a bot': 42}\n"; do = ["26/12 05:27 🔴 Proxy YouTube\n"] * 8
        self.assertIn("42", tx.log_gan([vang] + do, dt.datetime(2026, 12, 26, 5, 40))); self.assertNotIn("42", tx.log_gan([vang] + do, dt.datetime(2026, 12, 26, 9, 0)))
        self.assertIn("7", tx.log_gan(["31/12 23:25 {'not a bot': 7}\n", "dòng lạ\n"], dt.datetime(2027, 1, 1, 0, 40)))

    def test_het_luot(self):
        import han_muc_claude as hm
        for muc, du in (([{"ma": "phien", "dung": 20}, {"ma": "tuan", "dung": 55}], True), ([{"ma": "phien", "dung": 75}], False), ([{"ma": "phien", "dung": 1}, {"ma": "tuan", "dung": 90}], False), ([], False)):
            with mock.patch.object(hm, "lay", lambda *a, **k: {"muc": muc}): self.assertEqual(tx.du_luot() == "", du)

    def test_doi_luot_mo_lai(self):   # 26/12: het luot 5 gio thi doi, het luot tuan thi bo
        ngu = []
        with mock.patch.object(tx, 'du_luot', mock.Mock(side_effect=['lượt Claude còn ít (5 giờ 72%, tuần 60%)', ''])): self.assertEqual(nc.cho_luot(ngu=ngu.append), '')
        self.assertEqual(len(ngu), 1)
        with mock.patch.object(tx, 'du_luot', lambda: 'lượt Claude còn ít (5 giờ 10%, tuần 90%)'): self.assertTrue(nc.cho_luot(ngu=ngu.append))
        self.assertEqual(len(ngu), 1)


class NangCap(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); r = self.t.name; self.da, self.kho = os.path.join(r, "da"), os.path.join(r, "kho"); self.ma = "2512_0110"
        for p in (("da", "scripts"), ("kho", self.ma, "goc", "scripts"), ("kho", self.ma, "goc", "tool_profile"), ("kho", self.ma, "moi", "scripts"), ("nhap", "scripts"), ("nhap", "tool_profile")): os.makedirs(os.path.join(r, *p))
        self.goc = "".join(f"d{i} = {i}\n" for i in range(12)); self.nhap = os.path.join(r, "nhap")
        for p in (self.tep(), self.tep("goc"), os.path.join(self.nhap, "scripts", "a.py")): self.ghi(p, self.goc)
        self.ghi(self.tep("moi"), self.goc.replace("d1 = 1\n", "d1 = 'moi'\n")); self.va = [mock.patch.object(nc, "DA", self.da), mock.patch.object(nc, "KHO", self.kho), mock.patch.object(nc, "TEP", os.path.join(self.kho, "so.json"))]
        import khoa_viec
        self.va += [mock.patch.object(khoa_viec, "giu", lambda *a, **k: True), mock.patch.object(khoa_viec, "tha", lambda *a, **k: True)]
        for v in self.va: v.start()
        nc.luu(self.ma, tt="cho", tep=["scripts/a.py"], ten="Thử")

    def tearDown(self):
        for v in self.va: v.stop()
        self.t.cleanup()

    def tep(self, o=None): return os.path.join(self.kho, self.ma, o, "scripts", "a.py") if o else os.path.join(self.da, "scripts", "a.py")
    def ghi(self, p, s):
        with open(p, "w", encoding="utf-8", newline="") as f: f.write(s)
    def doc(self, p):
        with open(p, encoding="utf-8", newline="") as f: return f.read()

    def test_ap_roi_lui_giu_phan_nguoi_khac(self):
        self.ghi(self.tep(), self.goc.replace("d10 = 10", "d10 = 'nguoi khac'"))
        self.assertEqual(nc.doi_ma(self.ma, True, lambda *a: set()), ""); s = self.doc(self.tep()); self.assertIn("'moi'", s); self.assertIn("nguoi khac", s)
        self.assertEqual(nc.doi_ma(self.ma, False, lambda *a: set()), ""); s = self.doc(self.tep()); self.assertNotIn("'moi'", s); self.assertIn("nguoi khac", s)

    def test_dung_nhau_thi_khong_ap(self):
        s = self.goc.replace("d1 = 1\n", "d1 = 'khac han'\n"); self.ghi(self.tep(), s); self.assertIn("không gộp", nc.doi_ma(self.ma, True, lambda *a: set())); self.assertEqual(self.doc(self.tep()), s)

    def test_hong_thi_tra_ve(self):
        self.assertIn("trả về bản cũ", nc.doi_ma(self.ma, True, lambda *a, n=[]: n.append(1) or ({"trang trắng"} if len(n) > 1 else set()))); self.assertEqual(self.doc(self.tep()), self.goc)

    def test_gioi_han(self):
        g = os.path.join(self.kho, self.ma, "goc"); a = os.path.join(self.nhap, "scripts", "a.py"); self.assertEqual(nc.khac(g, self.nhap)[0], [])
        self.ghi(a, self.goc + "x = 1\n"); self.assertEqual(nc.khac(g, self.nhap), (["scripts/a.py"], [], 1))
        self.ghi(os.path.join(self.nhap, "scripts", "web_quyen.py"), "x"); self.ghi(os.path.join(self.nhap, "tool_profile", "z.py"), "x"); self.assertEqual(len(nc.khac(g, self.nhap)[1]), 2)
        os.remove(a); self.assertTrue(any("xoá tệp" in x for x in nc.khac(g, self.nhap)[1]))

    def test_go_loi_tat_khong_mat_du_lieu(self):
        import subprocess
        that = os.path.join(self.t.name, "that"); os.makedirs(that); self.ghi(os.path.join(that, "quy.txt"), "x")
        with mock.patch.object(nc, "NHAP", os.path.join(self.t.name, "n")):
            thu = os.path.join(nc.NHAP, self.ma); os.makedirs(thu); subprocess.run(["cmd", "/c", "mklink", "/J", os.path.join(thu, "data"), that], capture_output=True, check=True)
            nc.xoa_nhap(self.ma); self.assertFalse(os.path.exists(thu)); self.assertTrue(os.path.exists(os.path.join(that, "quy.txt")))

    def test_bo(self):
        with mock.patch.object(cd, "dong", lambda *a: True): self.assertTrue(nc.bam(self.ma, False, "không thích")["ok"]); self.assertFalse(nc.bam(self.ma, True)["ok"])
        self.assertEqual((nc.tim(self.ma)["tt"], nc.tim(self.ma)["ly_do"]), ("bo", "không thích")); self.assertIsNone(nc.tim("../x")); self.assertIsNone(nc.anh("../../x", "truoc"))


class NhatKy(unittest.TestCase):
    def test_nguon_hong_van_chay(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(nk, "DA", t):
            d = nk.du_lieu(); self.assertEqual((d["xong"], d["ket"]), ([], []))

    def test_dang_ket_va_da_lam(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(nk, "DA", t):
            luc = time.time(); os.makedirs(os.path.join(t, "data", "tu_xu_ly")); dm = dt.datetime.fromtimestamp(luc)
            with open(os.path.join(t, "data", "tu_xu_ly", "so.json"), "w", encoding="utf-8") as f:
                json.dump({"do": {"A|b": {"ten": "A: b", "ct": "3 lỗi", "dem": 1, "tu": luc}}, "viec": [{"ma": "x", "khoa": "C|d", "ten": "C: d", "luc": luc, "xong": luc, "tt": "da_sua", "ket": "ok", "chat": "z"}]}, f)
            self.assertIn("Mới thấy", nk.ket(luc)[0]["nho"]); self.assertEqual(nk.xong(luc)[0]["chu"], "Tự sửa: C: d")


if __name__ == "__main__": unittest.main()
