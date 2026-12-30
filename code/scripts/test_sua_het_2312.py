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

    def test_lenh_nhanh_con_3_nut(self):
        import web_lenh
        self.assertEqual(set(web_lenh.LENH), {"dang_bu", "nick_moi", "cong_ty"})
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


class BoCuuProxy(unittest.TestCase):
    def test_tu_cuu_proxy(self):
        """30/12: nguoi dung bao tu giac cuu lai, nhung khong chiem may, khong tran, chi may co co trong may.json."""
        import cuu_proxy_yt as c
        self.assertTrue(c.nen_cuu(50, False, 60)); self.assertFalse(c.nen_cuu(49, False, 999)); self.assertFalse(c.nen_cuu(90, False, 59))
        self.assertTrue(c.nen_cuu(10, True, 30)); self.assertFalse(c.nen_cuu(9, True, 999)); self.assertFalse(c.nen_cuu(100, False, 999, khi_loi=True)); self.assertTrue(c.nen_cuu(20, True, 30, khi_loi=True))
        self.assertTrue(c.nen_cuu(10, False, 10, 1)); self.assertFalse(c.nen_cuu(9, False, 99, 1)); self.assertFalse(c.nen_cuu(50, False, 30, 3))
        self.assertTrue(c.vuong(False, 30, 0)); self.assertFalse(c.vuong(False, 30, 60)); self.assertTrue(c.vuong(False, 2, 60)); self.assertTrue(c.vuong(True, 30, 60)); self.assertFalse(c.vuong(True, 120, 0))
        with patch.object(c, "_may", return_value={}), patch.object(c.p, "dem_chet") as dem: c.canh({}, 0); dem.assert_not_called()

    def test_cuu_hong_thi_bao(self):
        """30/12: hong lan 1 tu thu lai, lan 2 moi bao dien thoai, dem khuya khong bao; duoc thi het dem."""
        import cuu_proxy_yt as c, db_app
        luc = 1798600000.0 - 1798600000 % 86400 + 5 * 3600   # 12h trua gio VN
        for khuya, so_tin in ((False, 1), (True, 0)):
            d = {}
            with patch.object(c, "_may", return_value={"tu_cuu_proxy_yt": True}), patch.object(c.p, "dem_chet", return_value=(94, 60, True)), patch.object(db_app, "ket_noi"), \
                 patch.object(c, "loi_day", return_value=False), patch.object(c, "man_hinh", return_value=(False, 999)), patch.object(c, "cuu", side_effect=[False, False, True]) as cuu, \
                 patch.object(c, "HEN", "khong_co"), patch.object(c, "DO_DANG", "khong_co"), patch.object(tb, "bao") as bao, patch.object(tb, "quen"), patch.object(tb, "dem_khuya", return_value=khuya):
                c.canh(d, luc); self.assertEqual((d["yt_so"], bao.call_count), (0, 0))
                c.canh(d, luc + 300); self.assertEqual(cuu.call_count, 1)
                c.canh(d, luc + 600); self.assertEqual(bao.call_count, so_tin)
                if so_tin: self.assertIn("60/94", bao.call_args[0][2])
                c.canh(d, luc + 1200); self.assertEqual((d["yt_so"], d["yt_hong"]), (1, 0))

    def test_khong_goi_ban_cu(self):
        """Ban cu hoi_sinh_proxy_yt (29/12 bo) khong duoc goi lai."""
        for t in ("canh_dang", "canh_app", "web_lenh"):
            with open(os.path.join(wb.DA, "scripts", t + ".py"), encoding="utf-8") as f: self.assertNotIn("import hoi_sinh_proxy_yt", f.read(), t)

    def test_chay_an_giu_nguyen_lenh(self):
        import chay_an, vao_cum as v
        t = dict(ten="x", lenh="scripts\\a.py --that", log="data\\a.txt", kieu="ngay", gio="01:00", may="mot", viec="tim_kenh")
        lenh = v.lenh_tao_task(t, 1, r"C:\P y\py.exe", r"C:\P\pythonw.exe")
        self.assertNotIn("'cmd.exe'", lenh)
        doi_so = lenh.split("-Argument '", 1)[1].split("' -WorkingDirectory", 1)[0]
        d = chay_an.duoi(r'"C:\P\pythonw.exe" ' + doi_so)
        self.assertTrue(d.startswith('/c ""C:\\P y\\py.exe"') and d.endswith('2>&1"') and " && " in d, d)


if __name__ == "__main__": unittest.main()
