"""Kiem thu offline, khong goi Gemini, YouTube hay app."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import gemini_youtube as g
import kho_kenh
import tim_99_link as m
import web_app


def video(**sua):
    return {**dict(dat=True, da_xem_duoc=True, dung_chu_de=True, bang_chung="Tay sửa ghế",
                   diem_tiem_nang_fl=8, kieu_noi_dung="faceless_visual", vi_pham=[],
                   co_watermark=False, ngach_nho="DIY", ly_do="Đúng đề"), **sua}


def kenh(cid):
    return dict(cid=cid, handle="@"+cid, ten=cid, video_mau=[
        dict(url=cid+str(i), view=i) for i in (1, 2)])


class ThuGemini(unittest.TestCase):
    def setUp(self):
        thu = tempfile.TemporaryDirectory()
        self.addCleanup(thu.cleanup)
        self.goc = Path(thu.name)
        (self.goc / "data").mkdir()
        self.kho = self.goc / "danh_gia.jsonl"
        self.xem = self.goc / "da_xem.json"
        self.chan(g, "DA_XEM", str(self.xem))
        self.chan(g, "HANG_DOI", str(self.goc / "hang_doi.json"))
        self.chan(g, "CHAY_LOCK", str(self.goc / "khoa.json"))
        self.chan(m.t, "DANH_GIA", self.kho)
        self.chan(web_app, "DA", str(self.goc))
        self.chan(g, "gemini4_con_luot", lambda: False)
        self.chan(g, "_sub_web", lambda c: None)
        self.chan(m.t, "bo_tranh", lambda: {})
        self._danh_gia_that = m.t.danh_gia
        self.chan(m.t, "danh_gia", lambda k, _, noi=False: dict(k, dat=True))
        import luot_youtube
        self.so_lieu_that = luot_youtube.so_lieu_kenh
        self.chan(luot_youtube, "so_lieu_kenh", lambda cids: {})
        self.chan(kho_kenh, "da_duyet", lambda *a: [])
        self.chan(g, "yt_api_tim_kenh", lambda tu_khoa, **_: [kenh(tu_khoa), kenh(tu_khoa+"2")])
        self.chan(g, "tim_kenh_theo_video", lambda kw: [kenh(kw), kenh(kw+"2")])
        self.chan(g, "do_nhieu_kenh", lambda ds, v, n: ds)
        self.chan(kho_kenh, "doc_duyet", lambda: {"ok": [], "bo": {}})
        self.loc_that = g.loc_tieu_de
        self.chan(g, "loc_tieu_de", lambda de, ds, xep=False: ds)
        self.xem_that, self.tt_that = g.xem_video, g.soat_tiktok_ten
        import vidiq
        self.chan(vidiq, "khoa_api", lambda: "")      # 28/12: test tung goi vidIQ that, ton diem
        import kiem_tich_xanh
        self.chan(g, "soat_tiktok_ten", lambda k, that=False: ("", ""))     # khong goi mang
        self.chan(kiem_tich_xanh, "ket_qua", lambda: {})
        self.chan(g, "xem_video", lambda url, *a, **k: video(url=url))
        import luot_youtube
        self.chan(luot_youtube, "binh_luan", lambda vid: [])      # khong goi mang

    def chan(self, obj, ten, gia_tri):
        p = patch.object(obj, ten, gia_tri)
        p.start()
        self.addCleanup(p.stop)

    def tim(self, hop=True, so=1):
        return g.nghien_cuu_chu_de("sửa chữa / tự làm", {"tu_khoa": ["A", "B"], "hop_luat": hop}, so, True)

    def test_dung_de_cho_chon_va_khong_trung(self):
        import khoa_viec
        self.chan(khoa_viec, "giu", lambda *a, **k: True)
        self.chan(khoa_viec, "tha", lambda *a: None)
        self.chan(kho_kenh, "kenh_trong_app", lambda: set())
        import web_do
        self.chan(web_do, "_nho_tam", lambda ten, giay, ham: ham())
        r = self.tim(so=2)
        self.assertEqual([k["cid"] for k in r["kenh_dat"]], ["A", "B"])
        self.assertFalse(self.kho.exists())
        self.assertFalse(web_app.gemini_duyet("X", "ok")["ok"])
        for _ in range(2):
            self.assertTrue(web_app.gemini_duyet("A", "ok")["ok"])
        self.assertEqual(len(self.kho.read_text(encoding="utf8").splitlines()), 1)
        self.assertTrue(web_app.gemini_duyet("B", "bo")["ok"])
        self.assertFalse(web_app.gemini_duyet("B", "ok")["ok"])

    def test_tren_phut_phai_co_mau_that(self):
        h = {"tu_khoa": ["A"], "hop_luat": True}
        self.chan(g, "mau_tren_phut", lambda k: None if k["cid"] == "A" else [])
        r = g.nghien_cuu_chu_de("Shorts trên 1 phút", h, 2)
        self.assertFalse(r["kenh_dat"])
        self.assertEqual((r["thong_ke"]["thieu_dai"], r["thong_ke"]["chua_do_dai"]), (1, 1))

    def test_hong_mot_de_khong_ket_ca_hang(self):
        hd = Path(g.HANG_DOI)
        hd.write_text(json.dumps({"ds": [{"noi_dung": k, "luc": k, "trang_thai": "cho"} for k in "AB"]}), encoding="utf8")
        self.chan(g, "hieu_viec", lambda muc: ({"hop_luat": True}, ""))
        def thu(muc, hieu, that):
            if muc == "A": raise ValueError()
            return {"ket_qua": "xong"}
        self.chan(g, "nghien_cuu_chu_de", thu)
        self.assertEqual(g.xu_ly_hang_doi(True), 1)
        a, b = json.loads(hd.read_text(encoding="utf8"))["ds"]
        self.assertEqual((a["trang_thai"], a["loi_tim_lai"], b["trang_thai"]), ("cho", 1, "xong"))

    def test_viec_giao_luc_dang_chay_duoc_lam_luon(self):
        hd = Path(g.HANG_DOI)
        ghi = lambda ds: hd.write_text(json.dumps({"ds": ds}), encoding="utf8")
        ghi([{"noi_dung": "A", "luc": "1", "trang_thai": "cho"}])
        buoc = []
        def nc(muc, hieu, that=False):
            g._bao_buoc("Bước 2/4")
            ds = json.loads(hd.read_text(encoding="utf8"))["ds"]
            buoc.append((muc, [x["ket_qua"] for x in ds if x["noi_dung"] == muc]))
            if muc == "A": ghi(ds + [{"noi_dung": "B", "luc": "2", "trang_thai": "cho"}])
            return {"ket_qua": "xong " + muc}
        self.chan(g, "hieu_viec", lambda muc: ({"tu_khoa": [muc], "hop_luat": True}, ""))
        self.chan(g, "nghien_cuu_chu_de", nc)
        self.assertEqual(g.xu_ly_hang_doi(True), 2)
        self.assertEqual(buoc, [("A", ["Bước 2/4"]), ("B", ["Bước 2/4"])])
        self.assertEqual([x["ket_qua"] for x in json.loads(hd.read_text(encoding="utf8"))["ds"]], ["xong A", "xong B"])
        self.assertFalse(Path(g.CHAY_LOCK).exists())

    def test_viec_loi_khong_lap_mai_va_khoa_chet(self):
        Path(g.HANG_DOI).write_text(json.dumps({"ds": [{"noi_dung": "A", "luc": "1", "trang_thai": "cho"}]}), encoding="utf8")
        goi = []
        self.chan(g, "hieu_viec", lambda muc: goi.append(muc) or (None, "loi"))
        self.assertEqual(g.xu_ly_hang_doi(True), 0)
        self.assertEqual(goi, ["A"])
        import time
        khoa = Path(g.CHAY_LOCK)
        khoa.write_text(json.dumps({"ts": time.time(), "pid": 2 ** 30}), encoding="utf8")
        self.assertFalse(g.hang_doi_ban())
        khoa.write_text(json.dumps({"ts": time.time(), "pid": g.os.getpid()}), encoding="utf8")
        self.assertTrue(g.hang_doi_ban())

    def test_giao_trung_khong_tao_hai_viec(self):
        import subprocess
        tep = self.goc / "data/gemini_yt/hang_doi.json"
        self.chan(g, "HANG_DOI", str(tep))
        goi = []
        self.chan(subprocess, "Popen", lambda *a, **k: goi.append(a))
        for v in ("sửa đồ cũ", "Sửa đồ cũ ", "câu cá"):
            self.assertTrue(web_app.gemini_them_viec("chu_de", v)["ok"])
        self.assertEqual(len(json.loads(tep.read_text(encoding="utf8"))["ds"]), 2)
        self.assertEqual(len(goi), 3)

    def test_kenh_da_dung_khong_moi_chon(self):
        import khoa_viec, web_do
        self.chan(khoa_viec, "giu", lambda *a, **k: True)
        self.chan(khoa_viec, "tha", lambda *a: None)
        self.chan(web_do, "_nho_tam", lambda ten, giay, ham: ham())
        self.chan(web_app, "kiem_gemini", lambda: {})
        self.tim(so=2)
        (self.goc / "data/gemini_yt").mkdir()
        (self.goc / "data/gemini_yt/da_xem.json").write_text(self.xem.read_text(encoding="utf8"), encoding="utf8")
        self.chan(kho_kenh, "kenh_trong_app", lambda: {"@a"})
        q = {k["cid"]: k["quyet"] for k in web_app.du_lieu_gemini()["kenh_xem"]}
        self.assertEqual(q, {"A": "dung", "B": None})
        self.assertEqual(web_app.gemini_duyet("A", "ok")["quyet"], "dung")
        self.assertTrue(web_app.gemini_duyet("B", "ok")["ok"])

    def test_dong_kho_tim_dung_kenh(self):
        self.assertIsNone(web_app._dong_kho(self.kho, "A"))
        self.kho.write_text("", encoding="utf8")
        self.assertIsNone(web_app._dong_kho(self.kho, "A"))
        self.kho.write_text('{"cid": "B", "goc": "A", "dat": true}\n{"cid": "A", "ten": "Mèo", "dat": false}\n{"cid": "A", "dat": true}', encoding="utf8")
        self.assertEqual(web_app._dong_kho(self.kho, "A"), {"cid": "A", "ten": "Mèo", "dat": False})
        self.assertIsNone(web_app._dong_kho(self.kho, "C"))

    def test_diem_cao_van_lech(self):
        self.chan(g, "xem_video", lambda url, *a, **k: video(
            dung_chu_de=url.endswith("2"), diem_tiem_nang_fl=10, bang_chung="Review đồ chơi"))
        r = self.tim(); self.assertEqual((r["thong_ke"]["lech"], [k["cid"] for k in r["ngoai_de"]], r["kenh_dat"]), (1, ["A"], []))
        self.assertFalse(self.xem.exists())

    def test_chi_tham_khao(self):
        self.assertEqual(self.tim(False)["thong_ke"]["tham_khao"], 1)
        self.chan(g, "xem_video", lambda *a, **k: video(kieu_noi_dung="talking_head"))
        self.assertEqual(self.tim()["thong_ke"]["tham_khao"], 1)
        self.chan(g, "xem_video", lambda *a, **k: video(co_watermark=True))
        self.assertIn("logo", self.tim()["tham_khao"][0]["ly_do"])
        self.assertFalse(self.xem.exists())
        self.assertFalse(self.kho.exists())

    def test_the_thao_phim_tre_em_van_lam(self):
        """25/12: khong loai nua, chi canh bao; bam Dung thi kho khong chan lai."""
        import chuoi_89, khoa_viec, loc_noi_dung, web_do
        loi_nhac = []
        self.chan(g, "gemini_goi", lambda parts, **k: loi_nhac.append(parts[-1]["text"]) or (None, "", ""))
        that = self.xem_that
        that("u", "soat_kenh", de_bai="bóng rổ"); that("u", "soat_kenh")
        self.assertNotIn("pro sports", loi_nhac[0]); self.assertIn("de_gay", loi_nhac[0]); self.assertIn("real children", loi_nhac[0])
        self.assertNotIn("pro sports", loi_nhac[1]); self.assertIn("de_gay", loi_nhac[1])   # 25/12 chieu: kho dem cung luat moi
        self.chan(g, "xem_video", lambda url, *a, **k: video(url=url, de_gay=True, ly_do_gay="cảnh trận NBA"))
        r = self.tim()
        self.assertEqual(r["kenh_dat"][0]["de_gay"], "cảnh trận NBA")
        self.assertEqual(json.loads(self.xem.read_text(encoding="utf8"))["A"]["de_gay"], "cảnh trận NBA")
        self.assertTrue(loc_noi_dung.de_gay({"ten": "NBA Clips"}))
        self.assertTrue(loc_noi_dung.de_gay({"ten": "x", "mau": ["Baby laughs", "Babies dance", "Dog"]}))
        self.assertFalse(loc_noi_dung.de_gay({"ten": "Trick Shots", "mau": ["Crazy trick shot", "Bowling tricks"]}))
        self.chan(khoa_viec, "giu", lambda *a, **k: True); self.chan(khoa_viec, "tha", lambda *a: None)
        self.chan(kho_kenh, "kenh_trong_app", lambda: set()); self.chan(web_do, "_nho_tam", lambda ten, giay, ham: ham())
        self.assertTrue(web_app.gemini_duyet("A", "ok")["ok"])
        self.assertTrue(json.loads(self.kho.read_text(encoding="utf8"))["nguoi_chon"])
        mau = ["NBA football highlights of the game", "Peppa toys for the kids", "Marvel movie scene you missed", "The best soccer goals today"]
        goc = dict(ten="NBA Kids Football", sub=50_000, so_shorts_mau=60, trung_vi_chung=9000, mau=mau, dat=True, quoc_gia="United States")
        ds = [dict(goc, cid="M", handle="@m"), dict(goc, cid="N", handle="@n", ten="NBA Kids Football 2", nguoi_chon=True)]
        import kho_du_lieu
        self.chan(kho_du_lieu, "doc_kenh_dat", lambda: ds); self.chan(kho_du_lieu, "TEP_KENH", str(self.kho))
        self.chan(chuoi_89.t, "da_giao", lambda: {}); self.chan(chuoi_89.t, "doc_bo", lambda: {})
        self.assertEqual([k["cid"] for k in kho_kenh.kho()], ["N"])
        # Kho dem: ten khong de gay thi cho Gemini xem theo luat moi, xem dat moi vao kho; ten de gay thi khong bao gio tu vao
        ds[:] = [dict(goc, cid="S", handle="@s", ten="Street Soccer", mau=["Soccer drill for you", "Soccer trick at home", "Best pass", "Easy goal"]), ds[0]]
        xem = {}
        doc = kho_kenh.doc_json
        self.chan(kho_kenh, "doc_json", lambda ten, mac=None: xem if ten == "gemini_yt/da_xem.json" else {} if ten == "may.json" else doc(ten, mac))
        self.assertEqual(kho_kenh.kho(), []); self.assertEqual([k["cid"] for k in kho_kenh.kho(cho_xem=True)], ["S"])
        for ban, co in ((dict(dat=True), []), (dict(dat=True, luat=2512, de_gay="x"), []), (dict(dat=False, luat=2512), []), (dict(dat=True, luat=2512, de_gay=""), ["S"])):
            xem["S"] = ban
            self.assertEqual([k["cid"] for k in kho_kenh.kho()], co)
        self.assertEqual(kho_kenh.kho(cho_xem=True), [])

    def test_kho_dem_khong_lay_ngach_de_gay(self):
        import gemini_soat_kho_manh as gm
        self.chan(g, "yt_lay_video_mau", lambda c, so=2: [dict(url="u1", title="a"), dict(url="u2", title="b")])
        self.assertTrue(g.xem_kenh("C")["dat"])
        self.chan(g, "xem_video", lambda url, *a, **k: video(url=url, de_gay=True, ly_do_gay="cảnh NBA"))
        self.assertFalse(g.xem_kenh("C")["dat"]); self.assertIn("NBA", g.xem_kenh("C")["ly_do"])
        self.assertTrue(gm.xet(video(de_gay=True))[0]); self.assertFalse(gm.xet(video(de_gay=False))[0])

    def test_chan_phim_tv_va_nguoi_xem_khong_phai_my(self):
        """28/12 nguoi dung duyet: chan chuong trinh TV / phim, doc binh luan xem co phai nguoi My."""
        import luot_youtube
        nhac = []
        self.chan(g, "gemini_goi", lambda parts, **k: nhac.append(parts[-1]["text"]) or (None, "", ""))
        self.xem_that("u", "soat_kenh")
        self.assertNotIn('"diem_tiem_nang_fl": 8', nhac[0]); self.assertIn("cat_phim_tv", nhac[0])
        self.chan(g, "yt_lay_video_mau", lambda c, so=2: [dict(id="u1", url="u1", title="a", view=2), dict(id="u2", url="u2", title="b", view=1)])
        self.chan(g, "xem_video", lambda url, *a, **k: video(url=url, cat_phim_tv=True))
        self.assertIn("truyền hình", g.xem_kenh("C")["ly_do"])
        self.assertTrue(g.la_cat_phim_tv(video(cat_phim_tv=True), "bóng rổ")); self.assertFalse(g.la_cat_phim_tv(video(cat_phim_tv=True), "review phim"))
        self.chan(g, "xem_video", lambda url, *a, **k: video(url=url, cat_phim_tv=False))
        self.chan(luot_youtube, "binh_luan", lambda vid: ["(1 thich) nice"] * 10)
        self.chan(g, "gemini_goi", lambda parts, **k: ({"diem_my": 4, "ly_do": "x"}, "", ""))
        r = g.xem_kenh("C"); self.assertTrue(r["dat"]); self.assertEqual(r["nguoi_my"]["diem"], 4)      # mac dinh chi ghi, khong chan
        self.chan(g, "CHAN_NGUOI_MY", True)
        for tra, dat in (({"diem_my": 4, "ly_do": "x"}, False), ({"diem_my": 8, "ly_do": "x"}, True), (None, None)):
            self.chan(g, "gemini_goi", lambda parts, **k: (tra, "hong", ""))
            self.assertIs(g.xem_kenh("C")["dat"], dat)
        self.chan(luot_youtube, "binh_luan", lambda vid: [])      # tat binh luan = chua kiem, khong loai
        r = g.xem_kenh("C"); self.assertTrue(r["dat"]); self.assertIsNone(r["nguoi_my"]["diem"])

    def test_mo_lai_khong_bi_may_kia_keo_ve(self):
        import cum
        m1 = {"ok": [], "bo": {"B": "x"}, "mo_lai": {"A": "ly do cu"}}
        self.assertEqual(cum._gop_duyet(m1, {"ok": [], "bo": {"A": "ly do cu"}})["bo"], {"B": "x"})
        self.assertIn("A", cum._gop_duyet(m1, {"ok": [], "bo": {"A": "ly do MOI"}})["bo"])

    def test_soat_tiktok_truoc_khi_hien(self):
        import kiem_tich_xanh as kx
        self.chan(g, "soat_tiktok_ten", self.tt_that); self.chan(kx, "KQ", str(self.goc / "kq.jsonl"))
        kq = dict(cid="A", ket_luan="bo", ddg_loi=False, xanh=[dict(u="that", follower=9000)], chu=[], gan=[])
        self.chan(kx, "kiem_http", lambda k: kq)
        self.chan(kx, "luu_quyet_dinh", lambda d: None)
        ai = {}; self.chan(g, "_ai_so_chu", lambda ds: ai)
        ai["A"] = ("giu", None, ""); self.assertEqual(len(self.tim()["kenh_dat"]), 1); ai.clear()     # khac nguoi → khong loai oan
        self.assertIn("@that", self.tim()["tham_khao"][0]["ly_do"])
        kq.update(ket_luan="xem")
        self.assertIn("@that", self.tim()["kenh_dat"][0]["nghi_tiktok"])
        kq.update(ddg_loi=True); (self.goc / "kq.jsonl").unlink()
        self.assertIn("chưa tìm được", self.tim()["kenh_dat"][0]["nghi_tiktok"]); self.assertFalse((self.goc / "kq.jsonl").exists())

    def test_thieu_bang_chung(self):
        for loi in [video(da_xem_duoc=False), video(dung_chu_de="false"), video(bang_chung=""), {"dat": None}]:
            self.chan(g, "xem_video", lambda *a, **k: loi)
            self.assertEqual(self.tim()["thong_ke"]["gemini_loi"], 1)
        self.assertFalse(self.xem.exists())

    def test_xem_lai_va_loc_nguon(self):
        self.chan(g, "gemini4_con_luot", lambda: True)
        self.chan(g, "xem_video", lambda *a, **k: video(dung_chu_de=not k.get("viec_rieng")))
        self.assertEqual(self.tim()["thong_ke"]["lech"], 1)
        self.chan(g, "gemini4_con_luot", lambda: False)
        self.chan(m.t, "danh_gia", lambda *a, **k: {"bo": "ít Shorts"})
        self.chan(g, "xem_video", lambda *a, **k: self.fail("kenh hong nguon thi khong duoc xem"))
        r = self.tim()
        self.assertEqual({k["ly_do"] for k in r["loai_som"]}, {"ít Shorts"})
        self.assertEqual((r["thong_ke"]["da_xet"], r["tham_khao"], r["kenh_dat"]), (0, [], []))
        self.assertFalse(self.xem.exists())

    def test_loc_nguon_truoc_bu_kenh_khac(self):
        """28/12: kenh da co TikTok bi loai truoc, kenh ke tiep duoc xem thay; loi mang thi van cho xem."""
        dem = []
        def dg(k, _, noi=False):
            dem.append(k["cid"])
            if k["cid"] == "c1": return dict(k, bo="đã có TikTok @c1")
            if k["cid"] == "c2": raise RuntimeError("429")
            return dict(k, dat=True)
        self.chan(m.t, "danh_gia", dg)
        con, bo, lai, kiem = g.loc_nguon_truoc([kenh(f"c{i}") for i in range(6)], 3, {})
        self.assertEqual([k["cid"] for k in con], ["c0", "c2", "c3"])
        self.assertEqual([k["cid"] for k in bo], ["c1"])
        self.assertEqual([k["cid"] for k in lai], ["c4", "c5"])
        self.assertEqual(set(kiem), {"c0", "c3"})
        self.assertEqual(sorted(dem), ["c0", "c1", "c2", "c2", "c3"])      # loi mang thu lai 1 lan

    def test_dong_kho_nho_theo_tep(self):
        import tempfile, web_app as w
        t = os.path.join(tempfile.mkdtemp(), "a.jsonl"); ghi = lambda s, c="a": open(t, c, encoding="utf-8").write(s)
        self.assertIsNone(w._dong_kho(t, "UC1")); ghi('{"cid":"UC2","dat":1}\n'); self.assertIsNone(w._dong_kho(t, "UC1"))
        dem = []; cu = w._do_dong_kho; self.chan(w, "_do_dong_kho", lambda *a: dem.append(1) or cu(*a))
        self.assertIsNone(w._dong_kho(t, "UC1")); self.assertEqual(dem, [])          # tep chua doi → khong do lai
        ghi('{"cid":"UC1","dat":0}\n'); self.assertEqual(w._dong_kho(t, "UC1")["dat"], 0)      # tep doi → thay ngay
        w._dong_kho(t, "UC1")["dat"] = 5; self.assertEqual(w._dong_kho(t, "UC1")["dat"], 0); self.assertEqual(len(dem), 1)

    def test_luot_tu_video_dang_no(self):
        import luot_no as n, luot_youtube as ly
        v = lambda yt, k, **s: dict(yt_id=yt * 11, kenh=k, yt_title=yt, **s)
        ma = {"1": v("a", "@X"), "2": v("b", "@x"), "3": v("c", "@Y", da_xoa=True), "4": v("d", "@Z", yt_giay=900), "5": v("e", "@W"), "6": v("f", "@V"), "7": v("h", "@cu")}
        top = [[1, "1", 50], [1, "2", 90], [1, "3", 80], [1, "4", 70], [9, "5", 60], [1, "6", 10], [1, "7", 99]]
        mam = n.chon_mam(top, ma, {1}, {"@cu"})
        self.assertEqual([m["yt"][0] for m in mam], ["b", "f"])      # 1 video/kenh; bo buff, da xoa, video dai, kenh vua dung
        self.assertEqual(n._da_dung([{"luc": "2026-12-20 1", "mam_no": mam[:1]}, {"luc": "2026-12-01 1", "mam_no": mam[1:]}], g.dt.date(2026, 12, 28)), {"b" * 11, "@x"})
        self.assertTrue(n.la_viec("Lướt từ video đang nổ 28/12") and not n.la_viec("Lướt YouTube tự do") and not g.la_luot_tu_do("Lướt từ video đang nổ"))
        self.chan(n, "mam_dem_nay", lambda: mam)
        self.chan(ly, "luot_bang_tin", lambda i: [dict(cid=i[0] + str(j), handle="@" + i[0] + str(j), kenh="k", tieng="hi" if j == 2 else "en") for j in range(3)])
        self.chan(ly, "luot", lambda *a, **k: self.fail("khong can Gemini lai")); self.chan(g, "_viec_giao", [True])
        self.chan(g, "do_nhieu_kenh", lambda ds, v, n: [{**k, "video_mau": kenh(k["cid"])["video_mau"]} for k in ds])
        h, loi = g.hieu_viec("Lướt từ video đang nổ 28/12"); r = g.nghien_cuu_chu_de("x", h, 3, True)
        self.assertEqual([k["cid"] for k in r["kenh_dat"]], ["b0", "f0", "b1"]); self.assertEqual(r["mam_no"], mam); self.assertIn("Lướt từ 2 video", r["ket_qua"])
        self.chan(n, "mam_dem_nay", lambda: []); self.assertIsNone(g.hieu_viec("lướt từ video nổ")[0])

    def test_vidiq_gop_kenh_va_loi_thi_van_chay(self):
        import vidiq
        goi = []
        self.chan(vidiq, "tim_kenh", lambda q, tren_1_phut=False: goi.append((q, tren_1_phut)) or [dict(cid="V", handle="@V", ten="V", sub=5)])
        self.chan(g, "do_nhieu_kenh", lambda ds, v, n: [{**k, "video_mau": kenh(k["cid"])["video_mau"]} for k in ds])
        self.chan(g, "_viec_giao", [True]); import luot_youtube
        self.chan(luot_youtube, "luot", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("khong mang")))
        r = self.tim(so=1)
        self.assertEqual((r["kenh_dat"][0]["cid"], r["kenh_dat"][0]["tu_vidiq"]), ("V", True))
        self.assertEqual((r["thong_ke"]["vidiq"], r["thong_ke"]["vidiq_dat"], goi), (1, 1, [("A", False)]))
        self.assertTrue(g._kenh_vidiq({"tu_khoa": ["A"]}, "short trên 1 phút") and goi[-1][1])
        self.chan(vidiq, "tim_kenh", lambda *a, **k: 1 / 0)
        self.assertEqual(self.tim(so=1)["kenh_dat"][0]["cid"], "A")

    def test_tim_dem_kiem_nguon_ca_kenh_co_san_so_lieu(self):
        self.chan(g, "XOAY_CHU_DE", str(self.goc / "xoay.json"))
        self.chan(g, "yt_api_tim_kenh", lambda tu_khoa, **_: [dict(kenh("A"), trung_vi_chung=9000), dict(kenh("B"), trung_vi_chung=9000)])
        self.chan(m.t, "danh_gia", lambda k, _: dict(k, bo="đã có TikTok @a") if k["cid"] == "A" else dict(k, dat=True))
        xem = []
        self.chan(g, "xem_kenh", lambda cid, **k: xem.append(cid) or {"dat": True, "diem": 8})
        r = g.tim_chu_de("meo", tu_khoa=["meo"])
        self.assertEqual((xem, [k["cid"] for k in r]), (["B"], ["B"]))

    def test_tu_khoa_va_hang_doi(self):
        self.chan(g, "gemini_goi", lambda *a, **k: ({"tu_khoa": ["VFX", "Marvel movie review", "Marvel movie review"],
                                                   "hop_luat": "false"}, "", "thu"))
        h = g.hieu_chu_de("review phim Marvel")
        self.assertEqual(h["tu_khoa"], ["Marvel movie review"])
        self.assertFalse(h["hop_luat"])
        viec = dict(noi_dung="review phim Marvel", trang_thai="cho", luc="12:00")
        g._ghi_json(g.HANG_DOI, {"ds": [viec, viec]})
        self.assertEqual(g._xu_ly_hang_doi(True), 1)
        for v in json.loads(Path(g.HANG_DOI).read_text(encoding="utf8"))["ds"]:
            self.assertEqual(v["trang_thai"], "xong")
            self.assertFalse(v["kenh_dat"])
            self.assertTrue(v["tham_khao"])

    def test_tach_link(self):
        f = g.tach_link_kenh
        self.assertEqual(f("http://www.youtube.com/@TOI-Histoire hoặc các dạng kênh như này"), [{"forHandle": "@TOI-Histoire"}])
        self.assertEqual(f("giống @abc.d và https://youtu.be/H3wFHgMrbHM?t=1"), [{"video": "H3wFHgMrbHM"}, {"forHandle": "@abc.d"}])
        self.assertEqual(f("https://www.youtube.com/channel/UCcqqp3_AZAzB2Kj782s3_ww/shorts"), [{"id": "UCcqqp3_AZAzB2Kj782s3_ww"}])
        self.assertEqual(f("pov thú cưng, mail a@gmail.com"), [])

    def test_link_hong_khong_doan_theo_ten(self):
        self.chan(g, "doc_kenh_mau", lambda _: None)
        self.chan(g, "gemini_goi", lambda *a, **k: self.fail("khong duoc hoi Gemini"))
        self.chan(g, "yt_api_tim_kenh", lambda *a, **k: self.fail("khong duoc tim mo"))
        g._ghi_json(g.HANG_DOI, {"ds": [dict(noi_dung="youtube.com/@TOI-Histoire", trang_thai="cho", luc="1")]})
        for _ in range(3):
            g._xu_ly_hang_doi(True)
        v = json.loads(Path(g.HANG_DOI).read_text(encoding="utf8"))["ds"][0]
        self.assertEqual(v["trang_thai"], "xong")
        self.assertIn("Không mở được kênh", v["ket_qua"])

    def test_kenh_mau_video_dai(self):
        mau = dict(cid="G", handle="@g", ten="TOI", mo_ta="", tu_khoa_kenh="", quoc_gia="FR", tieng="fr", sub=1, trung_vi=9,
                   giay=960, so_shorts=0, so_video=1, video_mau=[dict(url="u", title="Et si tu", view=1, giay=960, the=[])])
        self.chan(g, "doc_kenh_mau", lambda _: mau)
        goi = []
        self.chan(g, "gemini_goi", lambda parts, **k: goi.append(parts) or (
            {"de_bai": "hoạt hình nếu bạn", "tu_khoa": ["what if you"]}, "", "thu"))
        h, _ = g.hieu_viec("youtube.com/@g")
        self.assertEqual(goi[0][0]["videoMetadata"]["endOffset"], "120s")
        self.assertEqual([k.get("do_dai", "short") for k in h["ke_hoach_tim"]], ["short", "medium"])
        self.assertEqual(len(h["kenh_mau"][0]["vuong"]), 2)
        de = []
        self.chan(g, "tim_kenh_theo_video", lambda kw: [kenh("G"), kenh("A")])
        self.chan(g, "yt_api_tim_kenh", lambda tu_khoa, **_: [])
        self.chan(g, "xem_video", lambda url, *a, **k: de.append(k["de_bai"]) or video(url=url))
        r = g.nghien_cuu_chu_de("youtube.com/@g", h, 5, False)
        self.assertEqual([k["cid"] for k in r["kenh_dat"]], ["A"])
        self.assertEqual(set(de), {"hoạt hình nếu bạn"})

    def test_loc_tieu_de(self):
        ds = [kenh("A"), kenh("B"), kenh("C")]
        self.chan(g, "gemini_goi", lambda *a, **k: ({"diem": [{"i": 0, "d": 6}, {"i": 1, "d": 1}, {"i": 2, "d": 9}]}, "", ""))
        self.assertEqual([k["cid"] for k in self.loc_that("x", ds, True)], ["C", "A"])
        self.chan(g, "gemini_goi", lambda *a, **k: (None, "", ""))
        self.assertEqual(self.loc_that("x", ds), ds)

    def test_viec_giao_co_luot_rieng(self):
        import antigravity as ag
        self.chan(g, "AGY_VIDEO_DEM", str(self.goc / "dem.json"))
        self.chan(ag, "AGY", __file__)
        self.chan(ag, "trang_thai_agy", lambda *a: {"da_dang_nhap": True, "han_con": 0.2})
        self.chan(g, "_loi_lien_tiep", 0)
        g._ghi_json(g.AGY_VIDEO_DEM, {"ngay": g.dt.date.today().isoformat(), "n": 40, "hong": 0})
        self.assertFalse(g.agy_video_con_luot())
        self.assertTrue(g.agy_video_con_luot(True))
        goi = []
        self.chan(g, "_agy_xem_video", lambda p, s, v: goi.append(v) or ({"a": 1}, "x", "agy_neon"))
        self.chan(g, "_gemini_goi_1", lambda *a: ({"b": 1}, "y", "gemini_api"))
        chu = [{"text": "x"}]
        self.assertEqual(g.gemini_goi(chu, viec="loc_tieu_de")[2], "gemini_api")
        self.chan(g, "_viec_giao", [True])
        self.assertEqual(g.gemini_goi(chu, viec="loc_tieu_de", model="m")[2], "agy_neon")
        self.assertEqual(goi, ["loc_tieu_de"])

    def test_xoay_chu_de(self):
        thieu, ts = {"an": 0, "bien": 0, "cau": 0, "quan": 0}, {"quan": 2.5, "cau": 2, "bien": 1, "an": 0.3}
        self.assertEqual(g.chon_chu_de_xoay(thieu, ts, {}, 2), ["quan", "cau"])
        da = {"quan": {"luc": "2026-12-22T22:30:00"}, "cau": {"luc": "2026-12-22T22:30:01"}}
        self.assertEqual(g.chon_chu_de_xoay(thieu, ts, da, 3), ["bien", "an", "quan"])

    def test_loc_tu_khoa_moi(self):
        import nghi_tu_khoa as n
        self.assertEqual(n.chuan_key("Gutter  Cleaning Shorts shorts"), "gutter cleaning")
        kq = {"chu_de": [{"ten": "a", "tu_khoa": ["Tug Boat shorts", "one", "da tim", "tug boat", "epoxy table", "x y"]},
                         {"ten": "la", "tu_khoa": ["a b"]}, "hong"]}
        self.assertEqual(n.chon_key(kq, {"a": 2}, {"da tim"}), {"a": ["tug boat", "epoxy table"]})
        self.assertEqual(n.chon_key(None, {"a": 2}, set()), {})

    def test_bo_kenh_da_xet(self):
        self.chan(kho_kenh, "doc_duyet", lambda: {"ok": [], "bo": {"B": "xau"}})
        self.kho.write_text(json.dumps({"cid": "A", "dat": True}) + "\n" + json.dumps({"cid": "A2", "dat": False}) + "\n", encoding="utf8")
        self.chan(kho_kenh, "da_duyet", lambda *a: [dict(kenh("A"), diem_de=9)])
        r = self.tim(so=5)
        self.assertEqual([k["cid"] for k in r["kenh_dat"]], ["B2"])
        self.assertEqual([k["cid"] for k in r["kho_co"]], ["A"])
        self.assertEqual((r["thong_ke"]["da_biet"], r["thong_ke"]["co_san"]), (3, 1))

    def test_kenh_mau_khong_co_api(self):
        """Het luot API: ban doc qua yt-dlp phai du truong cho hieu_kenh_mau."""
        import yt_dlp, tim_link_yt as t
        class Y:
            def __init__(self, *_): pass
            def __enter__(self): return self
            def __exit__(self, *_): pass
            def extract_info(self, url, download=False):
                if url.endswith("/shorts"): raise RuntimeError("no shorts tab")
                return {"channel_id": "UCx", "channel": "TOI", "uploader_id": "@TOI", "entries": [{"id": "v1", "title": "What if", "view_count": 9000, "duration": 1200}]}
        self.chan(yt_dlp, "YoutubeDL", Y)
        self.chan(t, "cho_yt", lambda: None)
        self.chan(t, "doc_about", lambda c: {"quoc_gia": "France"})
        self.chan(g, "_sub_web", lambda c: 287000)
        k = g._doc_kenh_mau_web({"forHandle": "@TOI"})
        self.assertEqual((k["sub"], k["so_shorts"], k["trung_vi"]), (287000, 0, 9000))
        self.chan(g, "gemini_goi", lambda *a, **b: (None, "", ""))
        g.hieu_kenh_mau("kenh nhu nay", [k])    # khong duoc KeyError

    def test_gemini_tu_luot(self):
        """25/12: Gemini tu lai; ma la, viec trung, qua tran deu bi bo; vi du bia khong lot vao bai hoc."""
        import luot_youtube as l
        self.chan(l.diem_x, "ghi_viec", lambda *a: None)
        v = lambda i, c, view: dict(id=i, cid=c, kenh=c, title="t" + i, view=view, giay=20, ngay="2026-12-01")
        goi = []
        self.chan(l, "tim", lambda q: goi.append(q) or [v("a", "A", 5), v("b", "B", 9)])
        self.chan(l, "luot_bang_tin", lambda i: [v("c", "C", 100)])
        self.chan(l, "xem", lambda *a: {"da_xem_duoc": True, "thay_gi": "x"})
        tl = [{"nhan_dinh": "n1", "viec": [{"c": "tim", "q": "x"}, {"c": "tim", "q": "x"}, {"c": "xem", "v": "v99"}, {"c": "xoa", "q": "x"}, "hong"]},
              {"nhan_dinh": "n2", "viec": [{"c": "tim", "q": "x"}, {"c": "luot", "v": "v1"}] + [{"c": "xem", "v": f"v{i}"} for i in (1, 2)], "kenh_hay": ["k1", "k77"]},
              {"nhan_dinh": "n3", "viec": [], "xong": True}]
        self.chan(g, "gemini_goi", lambda *a, **k: (tl.pop(0), "", ""))
        s = l.luot("de", vong=5)
        self.assertEqual(goi, ["x"])
        self.assertEqual(s.da_lam, ["tim x", "luot v1", "xem v1", "xem v2"])
        self.assertEqual([k["cid"] for k in s.ung_vien()], ["A", "C", "B"])
        self.chan(g, "gemini_goi", lambda *a, **k: ({"tom_tat": "hay (v1)", "cong_thuc": [{"ten": "c", "vi_du": ["v3", "v9"]}]}, "", ""))
        b = l.ket_luan(s, "de")
        self.assertEqual((b["tom_tat"], [x["id"] for x in b["cong_thuc"][0]["vi_du"]], b["so"]["xem"]), ("hay", ["c"], 2))

    def test_diem_x(self):
        """25/12 thi nghiem x/VPH: moc bo video moi 2 ngay va chinh no, VPH that can 2 lan do, nhom C khong thay diem."""
        import datetime as dt
        import luot_youtube as l
        d = l.diem_x
        ngay = lambda n: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=n)).strftime("%Y-%m-%dT%H:%M:%SZ")
        ks = [dict(id=f"s{i}", view=1000, dang=ngay(10 + i)) for i in range(9)] + [dict(id="moi", view=9_000_000, dang=ngay(0.5))]
        nen = d.tinh_nen(ks)
        self.assertEqual((nen["tv"], nen["n"]), (1000, 9))
        self.assertEqual(d.diem(20_000, "z", nen), 20.0)
        self.assertIsNone(d.tinh_nen(ks[:5]))
        self.assertIsNone(d.vph_that([[0, 100]], 500, 3600))
        self.assertEqual(d.vph_that([[0, 100]], 500, 4 * 3600), 100.0)
        self.chan(d, "nen_kenh", lambda c, *a: {"A": nen}); self.chan(d, "ghi_moc", lambda vs: {"a": 7.0})
        vs = d.cham([dict(id="a", cid="A", view=50_000, ngay="", dang=ngay(5)), dict(id="b", cid="A", view=50_000, ngay="2020-01-01"), dict(id="c", cid="A", view=5, ngay="", dang=ngay(5))])
        self.assertEqual((vs[0]["x"], vs[0]["vph_that"]), (50.0, 7.0))
        self.assertTrue(all("x" not in v for v in vs[1:]))
        self.assertIn("x50 7 views/hour now", d.chu(vs[0])); self.assertEqual(d.chu(vs[1]), "")
        hoi = []
        self.chan(d, "ghi_viec", lambda *a: None)
        self.chan(g, "gemini_goi", lambda parts, **k: hoi.append(parts[0]["text"]) or ({"viec": [], "xong": True}, "", ""))
        for n in "TC":
            self.chan(d, "nhom", lambda de: n); l.luot("de", vong=1)
        self.assertIn("READING THE SCORES", hoi[0]); self.assertNotIn("READING THE SCORES", hoi[1])

    def test_luot_nhieu_dot_toi_khi_du_kenh(self):
        import luot_youtube as l
        self.chan(g, "_viec_giao", [True])
        self.chan(l, "ket_luan", lambda *a: {"tom_tat": "ok"})
        phan = []
        def luot(de, so=None, phan_hoi="", **k):
            phan.append(phan_hoi); so = so or l.So()
            so.them([dict(id=f"i{len(phan)}{j}", cid=f"L{len(phan)}{j}", kenh="x", title="t", view=9, giay=9, ngay="") for j in range(2)])
            return so
        self.chan(l, "luot", luot)
        self.chan(g, "do_nhieu_kenh", lambda ds, v, n: [{**k, **kenh(k["cid"])} for k in ds])
        r = self.tim(so=3)
        self.assertEqual((len(phan), phan[0]), (2, ""))
        self.assertIn("3 channels usable", phan[1])
        self.assertEqual((r["thong_ke"]["dat"], r["bai_hoc"]["tom_tat"]), (6, "ok"))
        phan.clear(); self.tim(False)
        self.assertEqual(len(phan), 1)

    def test_noi_luat_2912(self):
        """29/12 nguoi dung: luat dung cang qua. Thieu nhe thi van dua ra kem luu y; kho dem giu muc cu; chinh chu that van loai."""
        t = m.t; that = self._danh_gia_that
        ve = dict(quoc_gia="United States", so_video=36, tong_view=10**6, links=[], tiktok_html=[], mo_ta="Fixing old things at home with simple tools every day")
        tt = {}
        self.chan(t, "doc_about", lambda c: dict(ve)); self.chan(t, "tiktok", lambda u: (bool(tt), dict(tt, u=u) if tt else None))
        shorts = [6000] * 12 + [3500] * 24
        self.chan(t, "doc_tab", lambda c, tab: [(x, f"How to repair the old wooden chair number {i} in your kitchen") for i, x in enumerate(shorts)])
        self.chan(t, "ngon_ngu", lambda *a: ("en", 1.0)); self.chan(t, "tieu_de_nghi", lambda mau: False)
        k = dict(cid="UCx", handle="@oldchairfix", ten="Old Chair Fix")
        self.assertIn("ít video", that(k, {})["bo"])
        r = that(k, {}, noi=True); self.assertTrue(r["dat"]); self.assertEqual(len(r["vuong_nhe"]), 2)
        tt.update(ten="Old Chair Fix", follower=3, video=6, bio="", xanh=False)
        r = that(k, {}, noi=True); self.assertTrue(r["dat"]); self.assertIn("bỏ trống", r["vuong_nhe"][-1])
        for sua in (dict(video=81), dict(follower=2000), dict(xanh=True), dict(video=None)):
            cu = dict(tt); tt.update(sua); self.assertIn("đã có TikTok", that(k, {}, noi=True)["bo"]); tt.update(cu)
        shorts[:] = [2000] * 40; self.assertIn("view", that(k, {}, noi=True)["bo"])

    def test_khong_loi_da_xem_thi_dung_duoc(self):
        """@laylaranks: khong ro tieng → truoc bi treo mai du Gemini vua xem va cho dat."""
        self.chan(m.t, "danh_gia", lambda k, _, noi=False: dict(k, khong_loi="cho_ai"))
        r = self.tim(); self.assertEqual(len(r["kenh_dat"]), 1)
        self.assertTrue(json.loads(self.xem.read_text(encoding="utf8"))["A"]["cho_chon"]["khong_loi"].startswith("AI"))
        self.chan(m.t, "danh_gia", lambda *a, **k: (_ for _ in ()).throw(RuntimeError("tiktok")))
        self.assertIn("chưa kiểm được TikTok", self.tim()["tham_khao"][0]["ly_do"])

    def test_cong_cu_kiem_luc_luot(self):
        """Gemini tu chay bo loc that: kenh hong khong vao hang do, kenh qua len dau, khong kiem lai."""
        import luot_youtube as l
        self.chan(l.diem_x, "ghi_viec", lambda *a: None)
        v = lambda i, c, view: dict(id=i, cid=c, kenh=c, title="t" + i, view=view, giay=20, ngay="2026-12-01")
        self.chan(l, "tim", lambda q: [v("a", "A", 5), v("b", "B", 9), v("c", "C", 100), v("d", "D", 50)])
        self.chan(l, "so_lieu_kenh", lambda cids: {"D": dict(handle="@d", ten="D", sub=1, video=3, view_tb=9, nuoc="", bo="ít video (3)")})
        self.chan(l, "tim_kenh", lambda q: [dict(cid="E", kenh="E", handle="@e", sub=5, video=90, view_tb=8000, nuoc="US")])
        nhac, kiem = [], []
        tl = [{"viec": [{"c": "tim", "q": "x"}, {"c": "tim_kenh", "q": "y"}]}, {"viec": [{"c": "kiem", "k": ["k1", "k2", "k4", "k5", "k99"]}, {"c": "kiem", "k": ["k3"]}]}, {"viec": []}]
        self.chan(g, "gemini_goi", lambda parts, **k: nhac.append(parts[0]["text"]) or (tl.pop(0), "", ""))
        so = l.So(); so.biet = lambda c, h: ""
        so.kiem = lambda k: kiem.append(k["cid"]) or {"A": {"bo": "đã có TikTok @a"}, "B": {"dat": True, "trung_vi_chung": 7000, "vuong_nhe": ["ít bài (33 Shorts)"]}, "E": None}[k["cid"]]
        s = l.luot("de", vong=5, so=so)
        self.assertEqual(sorted(kiem), ["A", "B", "E"])                      # D da biet la hong, k99 la ma la, moi vong 1 lenh kiem
        self.assertIn("UNUSABLE: ít video (3)", nhac[1])
        self.assertIn("PASSED CHECK", nhac[2]); self.assertIn("đã có TikTok", nhac[2]); self.assertIn("could not check", nhac[2]); self.assertIn("ít bài", nhac[2])
        self.assertEqual([k["cid"] for k in s.ung_vien()], ["B", "C", "E"])
        self.assertEqual(set(s.so_kiem), {"A", "B"})

    def test_so_lieu_kenh_hang_loat(self):
        import luot_youtube as l
        it = lambda c, n, view, nuoc="US", mo="": {"id": c, "snippet": {"title": c, "country": nuoc, "description": mo}, "statistics": {"videoCount": str(n), "viewCount": str(view), "subscriberCount": "5"}}
        ds = [it("A", 100, 10**6), it("B", 100, 10**6, "IN"), it("C", 9, 10**6), it("D", 100, 5000), it("E", 100, 10**6, mo="me: tiktok.com/@e")]
        self.chan(g, "_yt_get", lambda *a, **k: {"items": ds})
        r = self.so_lieu_that(list("ABCDE")); self.assertEqual([c for c, x in r.items() if not x["bo"]], ["A"])
        self.chan(g, "_yt_get", lambda *a, **k: None); self.assertEqual(self.so_lieu_that(["A"]), {})       # het luot API = chua biet, khong loai

    def test_video_thu_ba_phan_xu(self):
        k3 = dict(cid="A", handle="@a", ten="A", video_mau=[dict(url=f"A{i}", view=i) for i in (1, 2, 3)])
        self.chan(g, "xem_video", lambda url, *a, **k: video(url=url, kieu_noi_dung="talking_head" if url == "A3" else "asmr", dung_chu_de=True, dat=url != "A3"))
        self.assertTrue(g.xem_kenh("A", thong_tin=k3, de_bai="x")["dat"])
        self.chan(g, "xem_video", lambda url, *a, **k: video(url=url, dung_chu_de=url == "A3"))
        self.assertTrue(g.xem_kenh("A", thong_tin=k3, de_bai="x")["lech"])

    def test_luot_tu_do(self):
        self.assertTrue(g.la_luot_tu_do("Lướt YouTube tự do 25/12"))
        self.assertTrue(g.la_luot_tu_do("tự lướt ytb"))
        self.assertFalse(g.la_luot_tu_do("lướt sóng"))

    def test_gon_hang_doi(self):
        v = lambda t, x="": dict(noi_dung="a", luc="1", trang_thai=t, xong_luc=x)
        g._ghi_json(g.HANG_DOI, {"ds": [v("xong", "1"), v("dang_chay"), dict(noi_dung="b", luc="2", trang_thai="cho"), v("xong", "2"), v("cho")]})
        g.gon_hang_doi()
        ds = json.loads(Path(g.HANG_DOI).read_text(encoding="utf8"))["ds"]
        self.assertEqual([(x["noi_dung"], x["trang_thai"], x.get("xong_luc")) for x in ds], [("a", "xong", "2"), ("b", "cho", None)])


if __name__ == "__main__":
    unittest.main()
