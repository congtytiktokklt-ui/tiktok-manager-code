"""Cac loi phien san loi 26/12 tim ra. 0 luot AI, khong dung so that.   py -X utf8 scripts/test_sua_2612.py"""
import contextlib, datetime as dt, io, json, os, re, sqlite3, subprocess, sys, tempfile, time, unittest
from unittest import mock
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path[:0] = [S, DA]
import cho_duyet, cum, dieu_hanh, khoa_viec, kho_chung as kc, kiem_cum, nang_cap as nc, nick_0fl, nick_nam_im as ni, so_an_toan, tu_xu_ly as tx, web_bang, web_chat, web_quyen
from tool_profile import bao_ve_kenh as bv


def ghi(p, s):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f: f.write(s.encode() if isinstance(s, str) else s)


def doc(p):
    with open(p, "rb") as f: return f.read().decode().replace("\r\n", "\n")


class So(unittest.TestCase):
    def test_so_hong_khong_tra_rong(self):
        with tempfile.TemporaryDirectory() as t:
            f = os.path.join(t, "a.json"); self.assertEqual(so_an_toan.doc(f, {}), {}); so_an_toan.ghi(f, {"a": 1}); self.assertEqual(so_an_toan.doc(f, {}), {"a": 1}); self.assertEqual(os.listdir(t), ["a.json"])
            ghi(f, b"\0" * 20); self.assertRaises(so_an_toan.SoHong, so_an_toan.doc, f, {})
            with mock.patch.object(khoa_viec, "TEP", f), contextlib.redirect_stderr(io.StringIO()): self.assertTrue(khoa_viec.giu("p", "v", nick=[1])); self.assertTrue(os.path.exists(f + ".hong"))
            q = os.path.join(t, "q.json"); so_an_toan.ghi(q, {"h": {"trang_thai": "duyet"}})
            with mock.patch.object(web_quyen, "TEP", q): self.assertIn("h", web_quyen._doc()); ghi(q, b"\0"); self.assertIn("h", web_quyen._doc())

    def test_the_can_quyet(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(cho_duyet, "TEP", os.path.join(t, "c.json")):
            cho_duyet.sua_the({"a": {"viec": "1"}, "b": {"viec": "2", "tu_ngay": "2026-12-01"}}); cho_duyet.sua_the({"a": {"viec": "3"}, "b": None, "khong_co": None})
            d = cho_duyet.doc(); self.assertEqual(list(d), ["a"]); self.assertEqual(d["a"]["viec"], "3"); self.assertIn("tu_ngay", d["a"])
            ghi(cho_duyet.TEP, "{"); self.assertRaises(so_an_toan.SoHong, cho_duyet.sua_the, {"a": None})

    def test_nam_moi(self):
        class D(dt.date):
            @classmethod
            def today(cls): return cls(2027, 1, 2)
        with mock.patch.object(nick_0fl.dt, "date", D): self.assertEqual(str(nick_0fl._ngay_tu_ten("2312.json")), "2026-12-23"); self.assertEqual(str(nick_0fl._ngay_tu_ten("0101.json")), "2027-01-01")
        with open(os.path.join(S, "xep_gio.py"), encoding="utf-8") as f: self.assertIn("key=os.path.getmtime", f.read())

    def test_tu_xu_ly(self):
        v = {"ma": "x1", "khoa": "k", "tt": "dang", "luc": 1}; r = tx.gop({"viec": [dict(v)], "nghi": {}, "do": {}}, {"viec": [{**v, "tt": "da_sua", "xong": 5}], "nghi": {"k": 9}, "do": {}})
        self.assertEqual((r["viec"][0]["tt"], r["nghi"]["k"]), ("da_sua", 9)); self.assertEqual(tx.gop({"viec": [dict(v)], "nghi": {}, "do": {}}, {"viec": [v], "nghi": {}, "do": {}})["viec"][0]["tt"], "dang")


class Chot(unittest.TestCase):
    def test_go_bien_van_chan(self):
        ma = "import sys;sys.path[:0]=['scripts','.']\nfrom mcp import rpc\nprint(rpc('tools/call',{'name':'schedule_enable','arguments':{}}))\nimport may_kia\ntry: may_kia.chay('M2','x')\nexcept SystemExit as e: print('CHAN',e)"
        cha = f"import subprocess,sys,os;e={{k:v for k,v in os.environ.items() if k!='TTM_TU_DONG'}};print(subprocess.run([sys.executable,'-X','utf8','-c',{ma!r}],env=e,capture_output=True,text=True,encoding='utf-8').stdout)"
        ra = subprocess.run([sys.executable, "-X", "utf8", "-c", cha], cwd=DA, env={**os.environ, "TTM_TU_DONG": "sua"}, capture_output=True, text=True, encoding="utf-8").stdout
        self.assertIn("không được dùng lệnh schedule_enable", ra); self.assertIn("CHAN", ra)
        self.assertIn("Bash(*may_kia*)", json.loads(web_chat.cai_dat_tu_dong())["permissions"]["deny"])

    def test_bao_ve_hong(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            db = os.path.join(t, "p.db"); c = sqlite3.connect(db); c.execute("create table profile_schedules(profile_id,youtube_url,folder_path,video_source)"); c.execute("insert into profile_schedules values(5,'a','','youtube')"); c.commit(); c.close()
            f = Path(t) / "b.json"; f.write_bytes(b"\0\0")
            with mock.patch.object(bv, "TEP", f), mock.patch.object(bv, "DB", Path(db)):
                self.assertIn("bị hỏng", bv.ly_do_chan("schedule_save", {"profile": 5, "youtubeUrl": "b"})); self.assertIsNone(bv.ly_do_chan("schedule_save", {"profile": 5, "youtubeUrl": "a"}))
                f.unlink(); self.assertIsNone(bv.ly_do_chan("schedule_save", {"profile": 5, "youtubeUrl": "b"}))

    def test_nang_cap_dut_giua_chung(self):
        with tempfile.TemporaryDirectory() as t:
            kho = os.path.join(t, "nc"); da = os.path.join(t, "da")
            with mock.patch.multiple(nc, KHO=kho, DA=da, TEP=os.path.join(kho, "so.json")):
                a, b, m = (os.path.join(da, "scripts", x) for x in ("a.py", "b.py", "m.py")); k = os.path.join(kho, "0101_0101")
                for x, cu in (("a", "cu"), ("b", "cu")): ghi(os.path.join(k, "goc", "scripts", x + ".py"), cu); ghi(os.path.join(k, "cu_ap", "scripts", x + ".py"), cu)
                for x in "abm": ghi(os.path.join(k, "da_ghi", "scripts", x + ".py"), "moi")
                ghi(a, "moi"); ghi(b, "cu"); ghi(m, "moi"); nc.luu("0101_0101", tt="dang_ap", bam_luc=time.time() - 60, tep=["scripts/a.py", "scripts/b.py", "scripts/m.py"])
                self.assertEqual(nc.cuu_do_dang(), []); nc.luu("0101_0101", bam_luc=time.time() - 9999); self.assertEqual(nc.cuu_do_dang(), ["0101_0101"])
                self.assertEqual((doc(a), doc(b), os.path.exists(m)), ("cu", "cu", False)); self.assertEqual(nc.tim("0101_0101")["tt"], "loi_ap")
                ghi(a, "moi"); nc.luu("0101_0101", tt="dang_ap", bam_luc=1, ap_luc=5); nc.cuu_do_dang(); self.assertEqual(doc(a), "moi"); self.assertEqual(nc.tim("0101_0101")["tt"], "ap")   # dut luc lui, chua ghi gi


class NamIm(unittest.TestCase):
    def test_cuu(self):
        import hen_bat_lich
        with tempfile.TemporaryDirectory() as t:
            tm = os.path.join(t, "gk"); ghi(os.path.join(tm, "trang_thai.json"), json.dumps({"1": {"luu": "ok", "canh": ["thu tai LOI"], "loi": "x"}}))
            ds = [{"pid": p, "loai": l, "cho": 50, "kenh": "k", "ngay": n} for p, l, n in ((1, "tai", "2026-12-26"), (2, "tai", "2026-12-19"), (3, "it_video", "2026-12-27"), (4, "tai", "2026-12-27"))]
            hen = []; q = {"tu_ngay": "2026-12-26", "doi_kenh": False}
            with mock.patch.object(ni, "danh_sach", lambda c=None: ds), mock.patch.object(ni, "phep", lambda: q), mock.patch.object(ni, "_ke_hoach", lambda p, k: tm), mock.patch.object(hen_bat_lich, "them", lambda *a: hen.append(a)), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(ni.cuu(False)["hen"], []); self.assertFalse(hen)
                kq = ni.cuu(True, lambda c, p: (p == 1, "Sign in to confirm you're not a bot")); self.assertEqual((kq["hen"], kq["con"], kq["cho_phep"]), ([1], [4], [2, 3])); self.assertEqual(hen, [(tm, [1], 0)])
                self.assertEqual({k: v for k, v in json.load(open(os.path.join(tm, "trang_thai.json"), encoding="utf-8"))["1"].items() if k in ("luu", "canh", "bat", "loi")}, {"luu": "ok", "canh": [], "bat": "de_tat"})

    def test_thu_tai_qua_video_rieng_tu(self):
        import ap_dung_2411 as ad
        def chay(kq):
            goi = []
            with mock.patch.object(ad, "hang_doi", lambda c, p: ([(0, 0, u) for u in kq], {})), mock.patch.object(ad, "thu_tai", lambda u: goi.append(u) or kq[u]): return ni.thu_tai(None, 1), len(goi)
        rieng = (False, "Private video. Sign in if you've been granted access"); chan = (False, "Sign in to confirm you're not a bot")
        self.assertEqual(chay({"a": rieng, "b": (True, "")}), ((True, ""), 2)); self.assertEqual(chay({"a": chan, "b": (True, "")}), (chan, 1)); self.assertFalse(ni.bi_chan(rieng[1]))

    def test_lap_ke_hoach(self):
        c = sqlite3.connect(":memory:"); c.execute("create table profile_schedules(profile_id,time_slots,content_type)"); c.execute("insert into profile_schedules values(5,'[\"08:00\"]','short')")
        with tempfile.TemporaryDirectory() as t, mock.patch.object(ni, "DA", t):
            d = ni._lap_ke_hoach(c, 5, "https://www.youtube.com/@Ab%20c/shorts"); x = json.loads(doc(os.path.join(d, "ke_hoach.json")))["gan"][0]
            self.assertEqual((x["handle"], x["gio"], x["chia"]), ("@Ab c", ["08:00"], False)); self.assertTrue(os.path.exists(os.path.join(d, "ket_qua.json"))); self.assertIsNone(ni._lap_ke_hoach(c, 9, "https://www.youtube.com/@a"))

    def test_chay_trong_web(self):   # pythonw: sys.stdout = None
        r = subprocess.run([sys.executable, "-X", "utf8", "-c", "import sys;sys.path.insert(0,'scripts');sys.stdout=None\nimport nick_nam_im,hen_bat_lich,db_app"], cwd=DA, capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr[-400:])

    def test_ke_hoach_thieu_kenh(self):
        import gan_kenh_moi as gk
        self.assertEqual(gk.loc_ke_hoach_cu([{"pid": 7}], {}, {7})[1], {7: "kế hoạch thiếu kênh"})


class Web(unittest.TestCase):
    def test_thieu_bai(self):
        c = sqlite3.connect(":memory:"); c.execute("create table profiles(id,deleted_at)"); c.execute("create table profile_schedules(profile_id,time_slots,enabled)"); c.execute("create table post_history(profile_id,result,source,posted_at)")
        nay = dt.datetime.now().astimezone().replace(hour=20, minute=0); luc = nay.astimezone(dt.timezone.utc).isoformat()[:19]
        for p in range(1, 5): c.execute("insert into profiles values(?,null)", (p,)); c.execute("insert into profile_schedules values(?,?,1)", (p, '["08:00","12:00","23:00"]'))
        for p, kq in ((1, "failed"), (1, "failed"), (1, "failed"), (2, "failed"), (2, "success"), (2, "success"), (3, "failed"), (4, "success")): c.execute("insert into post_history values(?,?,'scheduler',?)", (p, kq, luc))
        self.assertEqual(dieu_hanh.thieu_bai(c, {3}, {}, nay), {"bai": 2, "nick": 1, "chua_bu": 1}); self.assertEqual(dieu_hanh.thieu_bai(c, set(), {"1": {}}, nay), {"bai": 3, "nick": 2, "chua_bu": 1})

    def test_nua_dem_dung_so_hom_qua(self):
        h = dt.date(2027, 1, 1); q = {"2026-12-31": {1: 1, 2: 2, 3: 3}}
        self.assertEqual(str(dieu_hanh.ngay_so_lieu(q, h)), "2026-12-31"); self.assertEqual(dieu_hanh.ngay_so_lieu({**q, "2027-01-01": {1: 1, 2: 2}}, h), h); self.assertEqual(dieu_hanh.ngay_so_lieu({}, h), h)

    def test_dia_chi_may(self):
        self.assertEqual(web_bang.an_nhay_cam("http://100.101.2.3:8686 va 192.168.1.9, ban 1.12.2.3"), "http://[địa chỉ máy] va [địa chỉ máy], ban 1.12.2.3")

    def test_viec_moi_cai(self):
        from pathlib import Path
        with tempfile.TemporaryDirectory() as t:
            luc = dt.datetime.now() - dt.timedelta(minutes=10); f = os.path.join(t, "scripts", "tac_vu_cum.json"); ghi(f, '{"ds":[{"ten":"a"},{"ten":"b"}]}')
            ghi(os.path.join(t, "data", "cong_ty", "so_lieu.json"), json.dumps({"luc": luc.isoformat(), "nhan_vien": [{"ten": "a", "ket_qua": "OK"}, {"ten": "card do hoa 2512", "ket_qua": "LỖI 6"}]}))
            k = kiem_cum.hien_tai(Path(t)); self.assertEqual((k["thieu"], k["moi_cai"], k["loi"]), ([], ["b"], [])); os.utime(f, (1, 1)); self.assertEqual(kiem_cum.hien_tai(Path(t))["thieu"], ["b"])


if __name__ == "__main__": unittest.main()
