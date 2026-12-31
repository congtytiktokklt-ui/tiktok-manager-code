"""Trang ghi chu: nguoi la xem va ghi duoc cai dang mo, khong dung toi ghi chu rieng, khong vao duoc trang khac; hai nguoi sua khong de mat chu."""
import http.client, json, os, sys, tempfile, threading, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_bang, web_ghi_chu as gc, web_quyen

NET = {"Cf-Connecting-Ip": "203.0.113.9"}


class GhiChu(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup)
        for x in (patch.object(gc, "TEP", os.path.join(t.name, "gc", "so.json")), patch.object(gc, "_may_khac", lambda: []), patch.dict(gc._lan, clear=True),
                  patch.object(web_quyen, "tra", lambda tk: {"chu": {"trang_thai": "duyet", "vai": "chu", "ten": "Máy A"}, "xem": {"trang_thai": "duyet", "vai": "xem"}}.get(tk))):
            x.start(); self.addCleanup(x.stop)
        sv = web_bang._MayChuWeb(("127.0.0.1", 0), web_bang.XuLy); threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(sv.server_close); self.addCleanup(sv.shutdown); self.cong = sv.server_address[1]

    def goi(self, duong, d=None, vai="", dau=None):
        c = http.client.HTTPConnection("127.0.0.1", self.cong, timeout=20)
        h = {**NET, **({"Cookie": f"{web_quyen.COOKIE}={vai}"} if vai else {}), **(dau or {})}
        c.request("POST" if d is not None else "GET", duong, json.dumps(d, ensure_ascii=False).encode() if d is not None else None, h)
        r = c.getresponse(); b = r.read().decode("utf-8"); c.close(); return r.status, b

    def luu(self, noi, **k): return gc.lam({"viec": "luu", "tieu": "T", "noi": noi, **k}, "A")

    def test_nguoi_la_xem_khong_can_duyet(self):
        self.luu("cho moi nguoi"); self.luu("chi minh toi", rieng=True); xoa = self.luu("da xoa"); gc.lam({"viec": "xoa", "ma": xoa["ma"]}, "A")
        st, b = self.goi("/app/api/ghi-chu")
        self.assertEqual((st, [x["noi"] for x in json.loads(b)["ghi"]]), (200, ["cho moi nguoi"])); self.assertNotIn('"ai"', b)
        for d in ("/ghichu", "/GhiChu/", "/ghi-chu"):
            st, b = self.goi(d); self.assertEqual((st, "cho moi nguoi" in b, "chi minh toi" in b, "da xoa" in b), (200, True, False, False), d)
        for cam in ('href="/app', 'class="tab"', "/chat", "manifest.webmanifest"): self.assertNotIn(cam, b)

    def test_mot_link_moi_vai_mot_trang(self):
        for vai, chu, tab in (("chu", True, True), ("xem", False, True), ("", False, False), ("la", False, False)):
            b = self.goi("/ghichu", vai=vai)[1]; self.assertEqual(('data-v="moi"' in b, 'id="gc-thung"' in b, 'class="tab"' in b), (True, chu, tab), vai)
        for dau, chu in (({"X-Qua-Cum": "1", "X-Vai": "chu"}, True), ({"X-Qua-Cum": "1"}, False), ({"X-Qua-Cum": "1", "Cf-Connecting-Ip": "203.0.113.9"}, False)):
            c = http.client.HTTPConnection("127.0.0.1", self.cong, timeout=20); c.request("GET", "/ghichu", headers=dau); b = c.getresponse().read().decode(); c.close()
            self.assertEqual('id="gc-thung"' in b, chu, dau)
        self.assertEqual(self.goi("/may/M1/ghichu")[0], 303); self.assertEqual(self.goi("/g/linkcu")[0], 303)
        for d in ("/app", "/nick", "/ghichu/../app", "/app/api/live"): self.assertEqual(self.goi(d)[0], 303, d)   # trang khac van phai duyet

    def _gui(self, vai="", **d): return json.loads(self.goi("/app/api/ghi-chu", d, vai)[1])

    def test_ai_cung_ghi_duoc(self):
        for vai, ten in (("", "Khách"), ("chu", "Máy A")):
            r = self._gui(vai, viec="luu", tieu="x", noi="y"); self.assertTrue(r["ok"]); self.assertEqual(gc._doc()["ghi"][r["ma"]]["ai"], ten)
        r = self._gui(viec="luu", ma=r["ma"], goc=r["sua"], tieu="x", noi="khach sua"); self.assertTrue(r["ok"]); self.assertNotIn("xoa", r["d"])
        self.assertTrue(self._gui(viec="xoa", ma=r["ma"])["ok"]); self.assertFalse(self._gui(viec="lay_lai", ma=r["ma"])["ok"])
        self.assertTrue(self._gui("chu", viec="lay_lai", ma=r["ma"])["ok"]); self.assertEqual(gc._doc()["ghi"][r["ma"]]["noi"], "khach sua")
        self.assertEqual(self.goi("/app/api/ghi-chu", {"viec": "luu", "noi": "y"}, "", {"Origin": "https://la.example"})[0], 403)

    def test_nguoi_la_khong_dung_toi_ghi_chu_rieng(self):
        a = self.luu("bi mat", rieng=True)
        for d in ({"viec": "luu", "ma": a["ma"], "noi": "pha"}, {"viec": "luu", "ma": a["ma"], "goc": a["sua"], "noi": "pha"}, {"viec": "xoa", "ma": a["ma"]}):
            for vai in ("", "xem"): r = self._gui(vai, **d); self.assertFalse(r["ok"]); self.assertNotIn("bi mat", json.dumps(r))
        self.assertEqual(gc._doc()["ghi"][a["ma"]]["noi"], "bi mat"); r = self._gui(viec="luu", noi="cua khach", rieng=True); self.assertFalse(gc._doc()["ghi"][r["ma"]]["rieng"])
        b = self.luu("mo"); self.luu("mo 2", ma=b["ma"], goc=b["sua"]); self.assertNotIn("ai", self._gui(viec="luu", ma=b["ma"], goc=1, noi="z")["xung_dot"])

    def test_may_bom_bai_bi_chan_admin_thi_khong(self):
        with patch.object(gc, "TOI_DA_PHUT", 2): self.assertEqual([self.goi("/app/api/ghi-chu", {"viec": "luu", "noi": "y"}, v)[0] for v in ("", "", "", "chu", "chu", "chu")], [200, 200, 429, 200, 200, 200])
        with patch.object(gc, "TOI_DA_SO", 3), patch.dict(gc._lan, clear=True): self.assertFalse(self._gui(viec="luu", noi="y")["ok"])

    def test_thiet_bi_chi_xem(self):
        self.luu("bi mat", rieng=True); self.luu("mo"); st, b = self.goi("/app/api/ghi-chu", vai="xem")
        self.assertEqual((st, len(json.loads(b)["ghi"]), "link" in json.loads(b)), (200, 1, False))
        self.assertEqual(len(json.loads(self.goi("/app/api/ghi-chu", vai="chu")[1])["ghi"]), 2)

    def test_so_dong_bo_khong_mo_ra_internet(self):
        self.assertEqual(self.goi("/api/ghi-chu", vai="chu")[0], 403); self.assertEqual(self.goi("/api/ghi-chu-dong-bo", {"ghi": {}}, "chu")[0], 403)

    def test_hai_nguoi_sua_khong_de_nhau(self):
        a = self.luu("goc"); self.assertTrue(self.luu("cua A", ma=a["ma"], goc=a["sua"])["ok"])
        r = self.luu("cua B", ma=a["ma"], goc=a["sua"]); self.assertEqual((r["ok"], r["xung_dot"]["noi"]), (False, "cua A"))
        self.assertTrue(self.luu("ca hai", ma=a["ma"], goc=r["xung_dot"]["sua"])["ok"]); self.assertEqual(gc._doc()["ghi"][a["ma"]]["noi"], "ca hai")

    def test_xoa_lay_lai_va_trong(self):
        a = self.luu("x"); gc.lam({"viec": "xoa", "ma": a["ma"]}, "A"); d = gc.cho_admin(); self.assertEqual((len(d["ghi"]), len(d["xoa"])), (0, 1))
        gc.lam({"viec": "lay_lai", "ma": a["ma"]}, "A"); self.assertEqual(gc.cho_khach()["ghi"][0]["noi"], "x")
        self.assertFalse(gc.lam({"viec": "luu", "noi": "  "}, "A")["ok"]); self.assertFalse(gc.lam({"viec": "xoa"}, "A")["ok"]); self.assertFalse(self.luu("z", ma="khongco")["ok"])

    def test_gop_ban_moi_hon_thang(self):
        a = self.luu("cu"); x = gc._doc()["ghi"][a["ma"]]
        self.assertFalse(gc.hop_nhat({"ghi": {a["ma"]: {**x, "noi": "cu hon", "sua": x["sua"] - 5}}})); self.assertTrue(gc.hop_nhat({"ghi": {a["ma"]: {**x, "noi": "moi", "sua": x["sua"] + 5}, "b": "hong"}}))
        self.assertEqual({m: v["noi"] for m, v in gc._doc()["ghi"].items()}, {a["ma"]: "moi"})

    def test_nhung_san_va_so_ban(self):
        v0 = gc.cho_khach()["v"]; r = self.luu("</script><script>hong()</script>"); self.assertGreater(r["d"]["v"], v0); self.assertEqual(r["d"]["v"], gc.cho_khach()["v"])
        b = self.goi("/ghichu")[1]; self.assertIn("\\u003cscript>hong()", b); self.assertNotIn("<script>hong()", b)
        gc.lam({"viec": "luu", "ma": r["ma"], "goc": r["sua"], "tieu": "T", "noi": "rieng nhe", "rieng": True}, "A"); self.assertNotIn("rieng nhe", self.goi("/ghichu")[1])

    def test_ghi_chu_khong_len_github(self):
        import cum
        self.assertNotIn("ghi_chu_web", json.dumps([cum.CODE, cum.TRI_THUC], default=str))


if __name__ == "__main__": unittest.main()
