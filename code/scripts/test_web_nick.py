"""Kiem thu trang nick: ten co dau du bang, khong lo truong nhay cam, tim an toan, JS dung cu phap."""
import json, os, shutil, subprocess, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chu_de_lon as C, web_app, web_nick as n


class Nick(unittest.TestCase):
    def test_moi_ngach_co_ten(self):
        self.assertEqual([x for ds in C.CHU_DE_LON.values() for x in ds if x not in C.TEN_NGACH], [])
        self.assertEqual([x for x in C.NHAN_CU_SANG_LON if x not in C.TEN_NHAN and x not in C.TEN_VN], [])
        self.assertEqual((C.ten_hien("cau ca"), C.ten_hien("la lam"), C.ten_hien(None)), ("câu cá", "la lam", ""))

    def test_khong_lo_nhay_cam(self):
        for tu in ("email", "password", "cookie", "proxy_", "token"): self.assertNotIn(tu, n.COT.lower())

    def test_so_va_tim(self):
        import db_app
        c = db_app.ket_noi(); pid = c.execute("select profile_id from post_history where result='success' order by posted_at desc limit 1").fetchone()[0]; c.close()
        d = n.so(pid); json.dumps(d)
        self.assertEqual(d["id"], pid); self.assertIsNone(n.so(999999999))
        self.assertEqual(n.tim(str(pid))[0]["id"], pid); self.assertEqual(n.tim(d["at"])[0]["at"], d["at"])
        for x in ("", "_%_", "' or 1=1 --"): self.assertEqual(n.tim(x), [], x)

    def test_nhan_xet(self):
        g = dict(da_ban=False, bat=True, cho=100, gio=["1:00"], loi_lien=0, bai7=8, fl7=0, view_tv=90)
        self.assertIn("Lượt xem thấp", n.nhan_xet(g)[0]); self.assertEqual(n.nhan_xet({**g, "fl7": 5}), [])
        self.assertIn("hết video", n.nhan_xet({**g, "fl7": 5, "cho": 0})[0]); self.assertEqual(n.nhan_xet({**g, "da_ban": True}), ["Nick đã bán."])

    @unittest.skipUnless(shutil.which("node"), "Can Node")
    def test_cu_phap_js(self):
        for h in (n.trang(True, False), web_app.trang_hom_nay(True, False), web_app.trang_chi_tiet(True, False), web_app.trang_nghien_cuu(True, False), web_app.trang_them(True, False)):
            js = h.decode().rsplit("<script>", 1)[1].split("</script>")[0]
            r = subprocess.run(["node", "--check", "-"], input=js, encoding="utf-8", capture_output=True)
            self.assertEqual(r.returncode, 0, r.stderr[:400])


if __name__ == "__main__": unittest.main()
