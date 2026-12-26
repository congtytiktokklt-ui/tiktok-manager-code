"""Kiem thu 23/12: kho video nap lai khi tep ghi lai, quyen web khong lot qua may kia, ma hoa thong bao, khi nao bam go proxy."""
import http.client, json, os, sqlite3, struct, sys, tempfile, threading, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canh_dang, kho_du_lieu as k, thong_bao as tb, web_bang as wb, web_quyen


class KhoVideo(unittest.TestCase):
    def test_tep_ghi_lai(self):
        with tempfile.TemporaryDirectory() as t:
            tep = os.path.join(t, "v.jsonl")
            def ghi(ds):
                with open(tep, "w", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in ds)
            with patch.object(k, "DB_PATH", os.path.join(t, "a.db")), patch.object(k, "TEP_VIDEO", tep):
                ghi([{"pid": 1, "aweme": "a", "play": 5, "view_48h": None}])
                k.doc_kho_video()
                ghi([{"pid": 1, "aweme": "a", "play": 900, "view_48h": 700}, {"pid": 1, "aweme": "b", "play": 3, "view_48h": None}])
                r = {x["aweme"]: x for x in k.doc_kho_video()[1]}
                self.assertEqual((r["a"]["play"], r["a"]["view_48h"], len(r)), (900, 700, 2))
                ghi([{"pid": 1, "aweme": "b", "play": 4}])   # bai bien mat khoi tep → mat khoi bang
                self.assertEqual([x["aweme"] for x in k.doc_kho_video()[1]], ["b"])


class QuyenWeb(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sv = wb._MayChuWeb(("127.0.0.1", 0), wb.XuLy); threading.Thread(target=cls.sv.serve_forever, daemon=True).start()
    @classmethod
    def tearDownClass(cls): cls.sv.shutdown(); cls.sv.server_close()

    def lay(self, duong, dau):
        c = http.client.HTTPConnection("127.0.0.1", self.sv.server_port, timeout=10); c.request("GET", duong, headers=dau); r = c.getresponse(); r.read(); return r.status

    def test_vai_xem_khong_lot(self):
        import duong_noi
        with patch.object(web_quyen, "tra", return_value={"trang_thai": "duyet", "vai": "xem"}), patch.object(duong_noi, "lay", return_value=(b"LOT", "text/plain")) as lay, \
             patch.object(wb, "_may_cum", return_value={"M1": "100.64.0.1:1", "M2": "100.64.0.2:1"}), patch.object(wb.XuLy, "log_message"):
            import cum
            kia = "M2" if cum.may_nay()["ma_may"] == "M1" else "M1"; toi = cum.may_nay()["ma_may"]
            for d in (f"/may/{kia}/may/{toi}/quyen", f"/may/{kia}/may/{toi}/api/quyen", f"/may/{kia}//quyen", f"/may/{kia}//api/quyen", f"/may/{kia}/quyen", f"/may/{kia}/api/may", f"/may/{toi}//quyen", "/app/api/thong-bao"):
                self.assertEqual(self.lay(d, {"Cf-Connecting-Ip": "1.2.3.4"}), 403, d)
            self.assertEqual(lay.call_count, 0)
            self.assertEqual(self.lay(f"/may/{kia}/app/api/do", {"Cf-Connecting-Ip": "1.2.3.4"}), 200)
            for d in ("/quyen", "/api/quyen", "/chat", "/lenh"): self.assertEqual(self.lay(d, {"X-Qua-Cum": "1", "X-Vai": "xem"}), 403, d)

    def test_web_cu_ve_app(self):
        """23/12 bo web kieu cu: link cu dua ve /app, ke ca qua /may/<ma>/; thiet bi chua duyet van gap trang xin vao."""
        import cum
        toi = cum.may_nay()["ma_may"]; kia = "M2" if toi == "M1" else "M1"
        with patch.object(web_quyen, "tra", return_value={"trang_thai": "duyet", "vai": "xem"}), patch.object(wb.XuLy, "log_message"), \
             patch.object(wb, "_may_cum", return_value={"M1": "100.64.0.1:1", "M2": "100.64.0.2:1"}):
            for d in ("/", "/index.html", "/bang", "/ca-cum"):
                self.assertEqual(self.lay(d, {}), 303, d)
                for t in ("", f"/may/{toi}", f"/may/{kia}"): self.assertEqual(self.lay(t + d, {"Cf-Connecting-Ip": "1.2.3.4"}), 303, t + d)
            self.assertEqual(self.lay("/tab/baihoc", {}), 404)
            self.assertEqual(self.lay("/muc/giaithich", {}), 200)
        with patch.object(web_quyen, "tra", return_value=None), patch.object(wb.XuLy, "log_message"):
            self.assertEqual(self.lay("/", {"Cf-Connecting-Ip": "1.2.3.4"}), 200)

    def test_lenh_nhanh_con_4_nut(self):
        import web_lenh
        self.assertEqual(set(web_lenh.LENH), {"dang_bu", "nick_moi", "cong_ty", "hoi_sinh_proxy_yt"})
        for v in web_lenh.LENH.values():
            for x in v[4]:
                if x.startswith("scripts/"): self.assertTrue(os.path.exists(os.path.join(wb.DA, x)), x)

    def test_wifi_nha_khong_phai_noi_bo(self):
        import ipaddress as i
        with patch.object(wb, "_may_cum", return_value={"M2": "100.105.1.2:8686"}):
            self.assertFalse(wb._ip_tin(i.ip_address("192.168.1.50")))
            for x in ("127.0.0.1", "100.105.1.2", "100.70.0.9"): self.assertTrue(wb._ip_tin(i.ip_address(x)))


class ThongBao(unittest.TestCase):
    def test_ma_hoa_giai_lai_duoc(self):
        from cryptography.hazmat.primitives import hashes
        from cryptography.hazmat.primitives.asymmetric import ec
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        from cryptography.hazmat.primitives.kdf.hkdf import HKDF
        ho = ec.generate_private_key(ec.SECP256R1()); cong = tb._diem(ho.public_key()); auth = os.urandom(16)
        g = tb.ma_hoa("Máy ngừng đăng".encode(), tb._b64(cong), tb._b64(auth))
        muoi, (rs, n) = g[:16], struct.unpack("!IB", g[16:21]); toi = g[21:21 + n]
        chung = ho.exchange(ec.ECDH(), ec.EllipticCurvePublicKey.from_encoded_point(ec.SECP256R1(), toi))
        h = lambda d, s, i, v: HKDF(hashes.SHA256(), d, s, i).derive(v)
        ikm = h(32, auth, b"WebPush: info\0" + cong + toi, chung)
        ro = AESGCM(h(16, muoi, b"Content-Encoding: aes128gcm\0", ikm)).decrypt(h(12, muoi, b"Content-Encoding: nonce\0", ikm), g[21 + n:], None)
        self.assertEqual((rs, ro), (4096, "Máy ngừng đăng".encode() + b"\2"))

    def test_chi_gui_toi_may_chu_day(self):
        x = {"p256dh": tb._b64(b"\4" * 65), "auth": tb._b64(b"1" * 16)}
        for d, dung in (("https://web.push.apple.com/abc", True), ("https://fcm.googleapis.com/fcm/send/a", True), ("http://web.push.apple.com/a", False),
                        ("https://127.0.0.1/a", False), ("https://push.apple.com.ke-xau.com/a", False), ("https://web.push.apple.com:8443/a", False)):
            self.assertEqual(tb._hop_le({**x, "endpoint": d}), dung, d)


class CuuProxy(unittest.TestCase):
    def test_khi_nao_bam(self):
        b = canh_dang.nen_bam
        self.assertEqual(b(60, True, 0, 25), "chuỗi lỗi tải")
        self.assertEqual(b(60, False, 0, 30), "")
        self.assertEqual(b(60, False, 0, 121), "đến giờ 2 tiếng")
        for a in ((5, True, 0, 999), (60, True, 12, 999), (60, True, 0, 10)): self.assertEqual(b(*a), "")
        self.assertEqual(b(60, False, 0, 121, tai_tot=True), "")
        self.assertEqual(b(60, True, 0, 25, tai_tot=True), "chuỗi lỗi tải")

    def test_bam_hut_tra_luot(self):
        d = {"so": 12, "luc_bam": 5}
        self.assertTrue(canh_dang.tra_luot(d, True)); self.assertEqual((d["so"], d["tra"], d["luc_bam"]), (11, 1, 5))
        self.assertFalse(canh_dang.tra_luot(d, False)); self.assertEqual(d["so"], 11)
        for _ in range(9): canh_dang.tra_luot(d, True)
        self.assertEqual((d["so"], d["tra"]), (6, canh_dang.TRAN_TRA))

    def test_hut_khi_khong_thay_cua_so(self):
        import hoi_sinh_proxy_yt as hs, canh_app
        from unittest.mock import patch
        for tl, hut in ((["LOI"] * 3, True), (["LOI", ""], False), ([""], False)):
            with patch.object(hs, "doc_cau_hinh", lambda: ("\n".join(f"u:p@1.1.1.{i}:80" for i in range(30)), {f"1.1.1.{i}:80" for i in range(20)}, True)), \
                 patch.object(hs, "bam_kiem_tra", side_effect=tl), patch.object(hs, "xoa_dan", lambda: ""), patch.object(hs, "tra_do_dang", lambda: True), patch.object(hs, "thu_song", lambda x: True), patch.object(hs, "sao_luu"), \
                 patch.object(hs, "ghi_log"), patch.object(hs, "_giu_khoa", lambda: True), patch.object(hs, "tam_dung", lambda: False), \
                 patch.object(hs, "TEP_BAM", os.devnull), patch.object(hs, "KHOA", "khong_co_tep_nay"), patch.object(hs, "NGHI_GIAY", 0), \
                 patch.object(canh_app, "lam_moi_dang_chay", lambda: False):
                hs.chay(True)
            self.assertEqual(hs.HUT, hut)

    def test_dan_xong_phai_kiem_tra_lai(self):
        import hoi_sinh_proxy_yt as hs, tempfile
        ps = hs.PS_XOA_DAN; self.assertLess(ps.index("SetValue($v)"), ps.rindex("(Kiem)"))      # dan xong moi Kiem tra lan 2
        with tempfile.TemporaryDirectory() as t:
            for chu, hong in (("DA DAN 5", False), ("DA DAN 5\nKIEM TRA LAI KHONG XONG", True)):
                with patch.object(hs, "SAO_LUU_NGOAI", t), patch.object(hs, "TEP_DO_DANG", os.path.join(t, "d.txt")), \
                     patch.object(hs, "doc_cau_hinh", lambda: ("u:p@1.1.1.1:80", set(), True)), \
                     patch.object(hs.subprocess, "run", lambda *a, **k: type("R", (), {"stdout": chu})()):
                    self.assertEqual(bool(hs.xoa_dan()), hong)

    def test_xoa_dan_khong_mat_proxy(self):
        import bo_dai_proxy_yt as bd, hoi_sinh_proxy_yt as hs, tempfile
        ds = [f"u:p@1.1.1.{i}:80" for i in range(5)]
        with tempfile.TemporaryDirectory() as t:
            tep = os.path.join(t, "d.txt")
            for dut, dat_duoc in ((False, True), (True, True), (True, False)):
                app = {"ds": list(ds)}
                def ps(*a, **k):
                    app["ds"] = ds[:2] if dut else list(ds)      # dut: xoa xong chua dan lai
                    return type("R", (), {"stdout": "LOI: dut" if dut else "DA DAN"})()
                def dat(x): app["ds"] = list(x) if dat_duoc else app["ds"]; return dat_duoc, ""
                with patch.object(hs, "SAO_LUU_NGOAI", t), patch.object(hs, "TEP_DO_DANG", tep), patch.object(hs.subprocess, "run", ps), patch.object(bd, "dat", dat), \
                     patch.object(hs.time, "sleep"), patch.object(hs, "ghi_log"), patch.object(hs, "doc_cau_hinh", lambda: ("\n".join(app["ds"]), set(), True)):
                    loi = hs.xoa_dan()
                    self.assertEqual(bool(loi), dut)
                    self.assertEqual((sorted(app["ds"]) == ds, os.path.exists(tep)), (dat_duoc, not dat_duoc))
                    if not dat_duoc:                             # luot sau tra lai duoc, giu ca dong nguoi dung moi them
                        app["ds"].append("moi"); dat_duoc = True
                        self.assertTrue(hs.tra_do_dang()); self.assertEqual(set(app["ds"]), {*ds, "moi"}); self.assertFalse(os.path.exists(tep))

    def test_dang_tai_tot(self):
        import datetime as dt, sqlite3
        nay = dt.datetime(2026, 12, 26, tzinfo=dt.timezone.utc); luc = "2026-12-25T23:50:00"
        for ok, hong, dung in ((10, 1, True), (10, 5, False), (3, 0, False)):
            c = sqlite3.connect(":memory:"); c.execute("create table post_history(result, error, source, posted_at)")
            c.executemany("insert into post_history values(?,?,'scheduler',?)", [("success", None, luc)] * ok + [("failed", "Không thể tải video", luc)] * hong)
            self.assertEqual(canh_dang.dang_tai_tot(c, nay), dung)


if __name__ == "__main__": unittest.main()
