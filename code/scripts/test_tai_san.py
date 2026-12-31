import contextlib, io, json, unittest
from unittest.mock import patch
import hot_truoc
import tai_san as t


class ThuKho(unittest.TestCase):
    def setUp(self):
        self.tn = dict(may="M1", trang_thai="dang_chay", mo_xong="2026-01-01 00:00",
                       nick=[dict(pid=1, dot="cu"), dict(pid=2)], mo_them=3)
        self.ds = [dict(pid=p, url=str(p), hong7=p, tang3=1) for p in (3, 4)]

    def test_duyet_dung_so(self):
        with patch.object(t, "may_nay", return_value="M1"), patch.object(t, "loc", return_value=self.ds), patch.object(t, "ghi") as ghi:
            with self.assertRaises(SystemExit): t.lap_dot(self.tn, 1, True, "ok")
            t.lap_dot(self.tn, 2, False, "")
            ghi.assert_not_called()
            self.assertEqual(self.tn["mo_them"], 3)
            self.assertNotIn("mo_xong", self.tn)
            self.assertEqual(t.trong_dot(self.tn, self.ds), self.ds[::-1])
            self.assertEqual(t.trong_dot(self.tn, [dict(pid=5), dict(pid=3, url="khac")]), [])
            self.assertEqual([x["pid"] for x in t.trong_dot({**self.tn, "uu_tien": [self.ds[0]["pid"]]}, self.ds)][0], self.ds[0]["pid"])

    def test_het_tam_thoi(self):
        with patch.object(t, "hong_gan_day", return_value=(0, 100)), patch.object(t.shutil, "disk_usage") as dia, patch.object(t, "loc", return_value=[]) as loc, patch.object(t, "ghi") as ghi:
            dia.return_value.free = 100 * 2**30
            t.mo_rong(True, self.tn, 41)
            loc.assert_not_called()
            t.mo_rong(True, self.tn, 0)
            t.mo_rong(True, self.tn, 0)
            loc.assert_called_once()
            ghi.assert_called_once()

    def test_khong_qua_han_muc(self):
        self.tn.update(mo_them=2, dot_duyet={"4": "4"})
        with patch.object(t, "hong_gan_day", return_value=(0, 100)), patch.object(t.shutil, "disk_usage") as dia, patch.object(t, "loc", return_value=self.ds), patch.object(t, "ghi"), patch("nap_dung.cau_hinh", return_value={}) as cfg:
            dia.return_value.free = 100 * 2**30
            t.mo_rong(True, self.tn, 0)
            t.mo_rong(True, self.tn, 0)
            cfg.assert_called_once_with(4)
            self.assertEqual(len(self.tn["nick"]), 3)


class TrungTieuDe(unittest.TestCase):
    """31/12: kenh dat 1 tieu de cho moi video → may tu lay tiep, khong bao nham "sap het video". Chay ca lam(), khong dung app / DB / mang."""
    def chay(self, hc, tep=(), slot=1, giu=(), da=None, dang=(), hot=None, bao_it=False, that=True):
        u = "https://www.youtube.com/@a/shorts"; self.tai = []; self.bao = []
        tn = dict(may="M1", trang_thai="dang_chay", nick=[dict(pid=7, url=u, giu=list(giu), goc={"contentType": "short"}, **({"bao_it": True} if bao_it else {}))])
        gio = json.dumps(["05:00", "11:00", "17:00"][:slot])
        def hoi(sql, ts=()):
            if "from post_history" in sql: return [(v,) for v in dang]
            if sql.startswith("select profile_id"): return [(7, 1, gio, u, "local")]
            if sql.startswith("select enabled"): return [(1, gio, u, "local")]
            return []
        import khoa_viec, nap_dung, soi_studio, video_hot_lon as vl   # nap truoc khi bat stdout: vai tep goi sys.stdout.reconfigure luc nap
        gia = [patch.object(t, "doc", lambda p, md: {t.TEP: tn, t.SO: {"7": da or {}}}.get(p, md)), patch.object(t, "ghi"), patch.object(t, "may_nay", return_value="M1"), patch.object(t, "hoi", hoi),
               patch.object(t, "hang", return_value=hc), patch.object(t, "ten_da_co", return_value=set(tep)), patch.object(t, "mo_rong"), patch.object(t, "nhieu_view", return_value=0), patch.object(t, "truot_mai", lambda v, l: l), patch.object(hot_truoc, "canh"), patch.object(hot_truoc, "dang_thu", return_value={}), patch.object(t, "bao_dong", lambda p, m: self.bao.append(m)),
               patch.object(t.os, "makedirs"), patch.object(t.shutil, "disk_usage"), patch.object(khoa_viec, "giu", return_value=False), patch.object(vl, "canh"), patch.object(vl, "dang_thu", return_value=hot or {}),
               patch.object(vl, "hoi", return_value=[]), patch.object(vl, "doc", lambda p, md: md), patch.object(t.time, "sleep"),
               patch.multiple(t.tt, nick_bai_dai=lambda: set(), ton=lambda p: [], chua_nap=lambda p: [], proxy_dung=lambda: [], ghi_proxy=lambda nk: None, don=lambda: None,
                              tai=lambda vid, dich, ds: (self.tai.append(vid), (dich, "", 1, []))[1])]
        with contextlib.ExitStack() as s, contextlib.redirect_stdout(io.StringIO()) as ra:
            for g in gia: s.enter_context(g)
            t.shutil.disk_usage.return_value.free = 500 * 2**30
            t.lam(that)
        return ra.getvalue()

    def test_ca_kenh_mot_tieu_de(self):
        """#899, #1176: moi video cung ten, ten da co tren o dia → truoc day con 0 va bao dong."""
        ra = self.chay([(f"v{i}", "Fishing net") for i in range(9)], tep={"fishing net"}, giu=["v0"], da={"v1": {"tep": "x"}}, dang=["v2"])
        self.assertEqual((self.tai, self.bao), (["v3", "v4"], [])); self.assertIn("lay them tu 6 video trung", ra)

    def test_ten_rieng_lay_truoc(self):
        self.chay([("a", "Cu"), ("b", "Moi"), ("c", "Cu")], tep={"cu"}); self.assertEqual((self.tai, self.bao), (["b", "a"], []))

    def test_du_ten_rieng_thi_nhu_cu(self):
        ra = self.chay([("a", "Cu"), ("b", "Moi 1"), ("c", "Moi 2")], tep={"cu"}); self.assertEqual(self.tai, ["b", "c"]); self.assertNotIn("trung tieu de", ra)

    def test_het_that_van_bao(self):
        """#1105: kenh het video that → van phai bao, dung 1 lan."""
        self.chay([("a", "Cu"), ("g", "Cu")], tep={"cu"}, giu=["g"], slot=2); self.assertEqual(self.tai, ["a"]); self.assertEqual(len(self.bao), 1); self.assertIn("còn 1,", self.bao[0])
        self.chay([], slot=2, bao_it=True); self.assertEqual((self.tai, self.bao), ([], []))
        self.chay([], that=False); self.assertEqual(self.bao, [])

    def test_bai_cam_van_bo(self):
        self.chay([("x", "Hitler facts"), ("a", "Cu")], tep={"cu", "hitler facts"}); self.assertEqual(self.tai, ["a"]); self.assertEqual(len(self.bao), 1)

    def test_nick_dang_thu_nhieu_view(self):
        """Nhom thu lay video nhieu view truoc, thieu moi toi video trung tieu de; khong lap ma."""
        self.chay([("a", "Cu"), ("h", "Hot"), ("b", "Cu")], tep={"cu"}, slot=2, hot={"7": [["h", "Hot", 50_000]]}); self.assertEqual((self.tai, len(self.bao)), (["h", "a", "b"], 1))


if __name__ == "__main__": unittest.main()
