"""Video tu lam cua nick beta tren web: tim video chua dang, trang thai bai da hen, xem tren dien thoai. Khong mo app.   py -X utf8 scripts/test_video_tu_lam.py"""
import datetime as dt, json, os, shutil, subprocess, sys, tempfile, time, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import duyet_video as dv, gui_video as g, video_tu_lam as k
KQ = "\ufeff# Kết quả\n## Gợi ý đăng\n- **Tên bài:** He fixed it: twice\n- Mô tả: Would you?\n- #a1 #b2 #c3\n## Bài học\n- #40 bị chê\n"


def _ghi(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "wb") as f: f.write(d if isinstance(d, bytes) else json.dumps(d).encode())


class Tim(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.d = d = t.name; self.nay = time.time()
        D = {x: os.path.join(d, "data", y) for x, y in (("TAM", "tam"), ("LICH", "m2_lich"), ("KHO", "xem_video"), ("CANH", "canh_beta"))}
        for x in [patch.object(k, a, b) for a, b in D.items()] + [patch.object(k, "DA", d), patch.object(g, "KHO", D["KHO"]), patch.object(k, "_giay", return_value=70), patch.object(k, "_at", return_value={9: "ten9"})]: x.start(); self.addCleanup(x.stop)
        for n, cu in (("133", 9), ("133a", 5), ("133b", 4), ("40", 8), ("7", 3), ("9", 20 * 24), ("126_cu", 3)): self.video(n, cu)
        _ghi(os.path.join(d, "data", "tam", "dot", "133", "goc.info.json"), {"title": "Bão tuyết", "webpage_url": "https://www.youtube.com/watch?v=x"})
    def video(self, n, gio):
        p = os.path.join(self.d, "data", "tam", "dot", n, f"xem_{n}.mp4"); _ghi(p, n.encode()); os.utime(p, (self.nay - gio * 3600,) * 2); return p
    def cho(self, so, buff={133, 40, 9}): return [(x["nick"], x["phan"]) for x in k.chua_dang(so, buff, self.nay)]

    def test_chua_dang(self):
        self.assertEqual(self.cho([]), [(133, 1), (133, 2), (40, 0)])   # bo nick thuong #7, video qua 14 ngay #9, thu muc cu
        self.assertEqual(self.cho([{"tep": "data/tam/dot/40/dang_40.mp4"}, {"tep": "data/tam/dot/133a/ra.mp4"}]), [(133, 2)])   # da hen = cung thu muc, ten tep khac van nhan ra
        self.assertEqual({x["goc"]["link"] for x in k.chua_dang([], {133}, self.nay)}, {"https://www.youtube.com/watch?v=x"})   # 133a dung chung phim cua 133
        self.video("40", 0); self.assertNotIn((40, 0), self.cho([]))   # dang ghi do

    def test_ban_cu(self):
        """110 → 110b → 110c la lam lai: chi ban cuoi cho nguoi dung. 133a 133b la cac phan: giu ca."""
        for n in ("50", "50b", "50c"): self.video(n, 2)
        self.assertEqual([os.path.basename(x["tep"]) for x in k.chua_dang([], {50}, self.nay)], ["xem_50c.mp4"]); self.assertEqual(len(k.chua_dang([], {50}, self.nay, True)), 2)
        self.assertEqual(self.cho([{"tep": "data/tam/dot/50c/dang_50c.mp4"}], {50}), [])   # ban cuoi da hen thi ban cu khong hien lai
        x = k.chua_dang([], {50}, self.nay)[0]; _ghi(os.path.join(self.d, "data", "m2_lich", "bo.json"), {x["ma"]: int(x["luc"])}); self.assertEqual(self.cho([], {50}), [])
        self.video("50c", 1); self.assertEqual(self.cho([], {50}), [(50, 0)])   # dung lai sau khi bo → hien lai

    def test_phim_khac_khong_phai_phan(self):
        """02/01: 133a 133b la 2 phan, 133d cat tu phim khac ma web ghi "Phan 4". 133e lam lai 133d thi chi con 133e."""
        def them(n, phim, gio): self.video(n, gio); _ghi(os.path.join(self.d, "data", "tam", "dot", n, "ket_qua.md"), f'https://www.youtube.com/watch?v={phim * 11} "P"'.encode())
        ds = lambda: sorted((os.path.basename(x["tep"]), x["phan"]) for x in k.chua_dang([], {50}, self.nay))
        for n, m in (("50a", "a"), ("50b", "a"), ("50d", "b")): them(n, m, 2)
        self.assertEqual(ds(), [("xem_50a.mp4", 1), ("xem_50b.mp4", 2), ("xem_50d.mp4", 0)])
        them("50e", "b", 1); them("50f", "c", 1); self.assertEqual(ds(), [("xem_50a.mp4", 1), ("xem_50b.mp4", 2), ("xem_50e.mp4", 0), ("xem_50f.mp4", 0)])

    def test_phim_goc(self):
        """01/01: 110c lam tu phim khac nhung web ghi phim cua 110."""
        for n in ("50", "50b", "50c"): self.video(n, 2)
        t = lambda n, *x: os.path.join(self.d, "data", "tam", "dot", n, *x); _ghi(t("50", "goc.info.json"), {"title": "Ghế", "webpage_url": "https://www.youtube.com/watch?v=aaaaaaaaaaa"})
        self.assertEqual(k._goc(t("50"))["ten"], "Ghế"); self.assertIsNone(k._goc(t("50b")))   # ban lam lai khong ghi phim: de trong, khong muon phim ban cu
        _ghi(t("50c", "ket_qua.md"), '## Phim gốc\nhttps://www.youtube.com/watch?v=bbbbbbbbbbb "Violin", kênh X'.encode()); self.assertEqual(k._goc(t("50c")), {"ten": "Violin", "link": "https://www.youtube.com/watch?v=bbbbbbbbbbb"})

    def test_trung_phim(self):
        """01/01: 133d va 504b cung cat tu 1 phim. Chi ban dung xong truoc duoc dang; cung nick (cac phan) thi khong tinh."""
        for n, g in (("50", 3), ("60", 2), ("70", 1)): self.video(n, g); _ghi(os.path.join(self.d, "data", "tam", "dot", n, "ket_qua.md"), f"https://www.youtube.com/watch?v={'c' * 11 if n == '70' else 'b' * 11} \"P\"".encode())
        kt = lambda so=[], b={50, 60, 70, 133}: {x["nick"]: x["kt"] for x in k.chua_dang(so, b, self.nay)}
        self.assertEqual([kt()[n] == "trung" for n in (50, 60, 70, 133)], [False, True, False, False])
        self.assertEqual(kt([{"tep": "data/tam/dot/60/dang_60.mp4"}])[50], "trung")   # ban sau da len truoc → ban kia bi chan
        self.assertEqual(kt([{"tep": "data/xem/khac/a.mp4"}, {}])[60], "trung")   # so co tep ngoai day chuyen: khong vo
        self.assertEqual(k.phim_da_dung()["b" * 11], {50, 60})

    def test_nhan_bai_mat_mo_ta(self):
        """01/01 #29: bai len that nhung mo ta chi con #bushcraft."""
        t = lambda bai, giay=246, gui="2027-01-01T17:42:00": k.trang_thai({"luc": "2027-01-01 17:09", "caption": "Two friends tried to stay dry under roofs"}, {"luc_gui": gui}, bai, self.nay, giay)
        g = dt.datetime(2027, 1, 1, 17, 42).timestamp(); b = lambda phut, giay=246: {"luc": g + phut * 60, "giay": giay, "ten": "#bushcraft", "view": 213}
        self.assertEqual([t({"a": b(2)})[x] for x in ("tt", "bai", "xem")], ["len", "a", 213])
        for bai, kw in (({"a": b(2, 218)}, {}), ({"a": b(-30)}, {}), ({"a": b(200)}, {}), ({"a": b(2), "b": b(9)}, {}), ({"a": b(2)}, {"giay": None}), ({"a": b(2)}, {"gui": "hong"})): self.assertEqual(t(bai, **kw)["tt"], "chua_thay", (bai, kw))

    def test_loi_dang(self):
        p = os.path.join(self.d, "data", "tam", "dot", "40"); self.assertIsNone(k.loi_dang(p))
        for chu in (KQ, KQ.replace("Tên bài", "Tên"), "**Tên bài:** He fixed it: twice\n**Mô tả:** Would you?\n**Hashtag:** #a1 #b2 #c3\n"):
            k._nho.clear(); _ghi(os.path.join(p, "ket_qua.md"), chu.encode()); self.assertEqual(k.loi_dang(p), {"title": "He fixed it: twice", "caption": "Would you?", "hashtags": "#a1 #b2 #c3"})
        k._nho.clear(); _ghi(os.path.join(p, "ket_qua.md"), "- Tên bài: A\n- #a #b".encode()); self.assertIsNone(k.loi_dang(p))   # thieu mo ta: khong doan

    def test_gio_toi(self):
        t = lambda so, luc="2027-01-01 16:00", nick=5: f"{k.gio_toi(nick, so, dt.datetime.strptime(luc, '%Y-%m-%d %H:%M').timestamp()):%d %H}"
        h = lambda luc, nick=9: {"nick": nick, "luc": luc}
        self.assertEqual([t([]), t([h("2027-01-01 23:00"), h("2027-01-02 00:30")]), t([], "2027-01-01 22:45"), t([], "2027-01-02 05:10")], ["01 23", "02 01", "02 00", "02 23"])   # con duoi 20 phut thi lui 1 gio
        self.assertEqual(t([h("2027-01-01 23:00", 5)]), "02 23"); self.assertEqual(t([{"luc": "hong"}, {}]), "01 23")

    def nut(self, viec, ma, luc, tu_dong=""):
        import canh_beta, nick_buff, tool_profile.bao_ve_kenh as bv
        with patch.object(nick_buff, "ds", return_value=frozenset({133, 40})), patch.object(canh_beta, "dai_nay", return_value=[]), patch.object(bv, "kieu_tu_dong", return_value=tu_dong), patch.object(dv, "DA", self.d):
            return dv.lam({"viec": viec, "ma": ma, "luc": str(luc)}), k.cho_web()

    def test_nut(self):
        thu = os.path.join(self.d, "data", "tam", "dot", "40"); so = os.path.join(self.d, "data", "m2_lich", "hang_cho.json"); _ghi(so, {"ghi_chu": "giu", "ds": []})
        lay = lambda: next(x for x in k.chua_dang(k._doc(so, {})["ds"], {40}, self.nay)); x = lay(); ma, luc = x["ma"], int(x["luc"]); self.assertEqual((x["kt"], x["gio"]), ("loi", None))
        self.assertFalse(self.nut("vd_dang", ma, luc)[0]["ok"]); _ghi(os.path.join(thu, "ket_qua.md"), KQ.encode()); self.assertEqual(lay()["kt"], "tep")
        ra = os.path.join(thu, "ra.mp4"); _ghi(ra, b"net"); self.assertEqual(lay()["kt"], "khac"); self.assertFalse(self.nut("vd_dang", ma, luc)[0]["ok"])   # ra.mp4 moi hon ban da xem → khong dang nham
        os.utime(ra, (self.nay - 8 * 3600 + 120,) * 2); self.assertIsNone(lay()["kt"])
        for a in (("vd_dang", ma, luc, "nhap"), ("vd_dang", ma, luc - 5), ("vd_dang", "khong_co", luc), ("vd_dang", "../x", luc), ("vd_la", ma, luc)): self.assertFalse(self.nut(*a)[0]["ok"], a)   # may tu chay, ban khac, ma la
        self.assertEqual(k._doc(so, {})["ds"], [])
        r, d = self.nut("vd_dang", ma, luc); self.assertTrue(r["ok"], r); s = k._doc(so, {}); v = s["ds"][0]
        self.assertEqual((s["ghi_chu"], v["nick"], v["duyet"], v["tep"], v["title"], v["hashtags"]), ("giu", 40, True, "data/tam/dot/40/dang_40.mp4", "He fixed it: twice", "#a1 #b2 #c3"))
        with open(os.path.join(thu, "dang_40.mp4"), "rb") as f: self.assertEqual(f.read(), b"net")
        self.assertEqual(([x["nick"] for x in d["cho"]], d["hen"][0]["tt"]), ([133, 133], "hen")); self.assertFalse(self.nut("vd_dang", ma, luc)[0]["ok"])   # bam 2 lan: khong hen 2 lan
        dau = os.path.join(self.d, "data", "m2_lich", "da_gui", v["ma"] + ".json"); _ghi(dau, {}); self.assertFalse(self.nut("vd_huy", v["ma"], 0)[0]["ok"]); os.remove(dau)   # da gui: khong huy
        r, d = self.nut("vd_huy", v["ma"], 0); self.assertTrue(r["ok"]); self.assertEqual((len(d["cho"]), d["hen"]), (3, []))
        with patch.object(dv, "_gui") as gui:   # Dang ngay: ghi so gio hien tai + goi dang.py dung 1 bai
            r, _ = self.nut("vd_ngay", ma, luc); self.assertTrue(r["ok"], r); w = k._doc(so, {})["ds"][0]; gui.assert_called_once_with(w["ma"]); self.assertTrue(w["duyet"]); self.assertLess(abs(time.time() - time.mktime(time.strptime(w["luc"], "%Y-%m-%d %H:%M"))), 120)
            self.assertFalse(self.nut("vd_ngay", ma, luc)[0]["ok"]); gui.assert_called_once()   # bam 2 lan: gui 1 lan
        _ghi(so, {"ds": []})
        with patch.object(dv, "_gui", side_effect=OSError("x")): self.assertFalse(self.nut("vd_ngay", ma, luc)[0]["ok"])
        self.assertEqual(k._doc(so, {})["ds"], [])   # khong mo duoc lenh thi khong de sot trong so
        with patch.object(dv, "_gui") as gui: self.assertFalse(self.nut("vd_ngay", ma, luc, "nhap")[0]["ok"]); gui.assert_not_called()
        _ghi(so, {"ds": [{**v, "luc": time.strftime("%Y-%m-%d %H:%M", time.localtime(time.time() + 120))}]}); self.assertFalse(self.nut("vd_huy", v["ma"], 0)[0]["ok"]); _ghi(so, {"ds": []})   # sat gio
        r, d = self.nut("vd_bo", ma, luc); self.assertTrue(r["ok"]); self.assertEqual((len(d["cho"]), [x["nick"] for x in d["cu"] if x["bo"]]), (2, [40]))
        r, d = self.nut("vd_lay", ma, luc); self.assertTrue(r["ok"]); self.assertEqual(len(d["cho"]), 3)
        _ghi(os.path.join(self.d, "data", "canh_beta", "moi_nhat.json"), {"nick": [{"pid": 40, "y": [["chan", "x"]]}]}); self.assertEqual(lay()["kt"], "cam"); self.assertFalse(self.nut("vd_dang", ma, luc)[0]["ok"])
        _ghi(so, b"\0"); self.assertFalse(self.nut("vd_bo", ma, luc)[0]["ok"])   # so hong: khong lam gi

    def test_gui_rieng(self):
        _ghi(os.path.join(self.d, "data", "xem_video", "a" * 12 + ".json"), {"ten": "Mẫu #40", "goc": os.path.join(self.d, "data", "x.mp4")}); self.assertEqual(self.cho([], {40}), [(40, 0)])   # chua co tep
        _ghi(os.path.join(self.d, "data", "xem_video", "a" * 12 + ".mp4"), b"x"); self.assertEqual(len(self.cho([], {40})), 2); self.assertEqual(len(self.cho([{"tep": "data/x.mp4"}], {40})), 1)

    def test_xem(self):
        m = next(m for m, x in k.ban_nhap().items() if x["phan"] == 2)
        self.assertEqual(open(g.duong(m), "rb").read(), b"133b"); self.assertIn("#133 · Phần 2", g.trang(m).decode())
        for x in ("../../CLAUDE", "", None, "b" * 12): self.assertIsNone(g.duong(x)); self.assertIsNone(g.trang(x))

    def test_so_dang(self):
        import canh_beta, nick_buff
        p = os.path.join(self.d, "data", "m2_lich", "hang_cho.json")
        with patch.object(nick_buff, "ds", return_value=frozenset({133, 9, 50})), patch.object(canh_beta, "dai_nay", return_value=[{"pid": 133, "kieu": "tat"}, {"pid": 9, "kieu": "tat"}, {"pid": 50, "kieu": "ngan"}]):
            d = k.cho_web(); self.assertEqual((len(d["cho"]), len(d["cu"]), d["hen"], d["thieu"]), (2, 1, [], [9])); self.assertEqual(k.so_chua_dang(), 2)
            _ghi(p, b"\0\0\0"); self.assertEqual(k.cho_web(), {"loi": True}); self.assertIsNone(k.so_chua_dang())   # so hong: khong duoc noi "chua dang"
            _ghi(p, {"ds": [{"ma": "a", "nick": 9, "luc": "2099-01-01 07:20", "duyet": True, "title": "T", "tep": "data/y.mp4"}]}); d = k.cho_web(); self.assertEqual((d["thieu"], d["hen"][0]["tt"], d["hen"][0]["at"]), ([], "hen", "ten9"))
            with patch.object(canh_beta, "dai_nay", side_effect=OSError): self.assertIsNone(k.cho_web()["thieu"])
        with patch.object(nick_buff, "ds", return_value=frozenset()): self.assertIsNone(k.cho_web())

    def test_trang_thai(self):
        nay = time.mktime((2027, 1, 1, 12, 0, 0, 0, 0, -1)); v = {"luc": "2027-01-01 07:20", "duyet": True, "caption": "Mot cau du dai hon hai muoi ky tu"}; t = lambda v, dau, bai={}: k.trang_thai(v, dau, bai, nay)["tt"]
        self.assertEqual([t(v, None), t({**v, "luc": "2027-01-01 10:00"}, None), t({**v, "luc": "2027-01-01 13:00", "duyet": False}, None), t({"duyet": True}, None)], ["lo", "hen", "cho", "hen"])
        self.assertEqual([t(v, {"loi": True}), t(v, {}), t(v, {"ma_bai": "1"}), t(v, {"ma_bai": "1"}, {"1": {"luc": nay, "mat": "x"}})], ["hong", "chua_thay", "len", "mat"])
        x = k.trang_thai(v, {"ma_bai": None}, {"5": {"luc": nay, "ten": v["caption"], "view": 7, "trung": True}}, nay); self.assertEqual((x["tt"], x["bai"], x["xem"], x["trung"]), ("len", "5", 7, True))   # len tre, nhan theo loi dan
        self.assertIsNone(k.trang_thai(v, {"ma_bai": "1"}, {}, nay)["xem"])   # chua do ≠ 0


class DoDai(unittest.TestCase):
    def test_dau_tep(self):
        hop = lambda t, d: (8 + len(d)).to_bytes(4, "big") + t + d; so = lambda n, k=4: n.to_bytes(k, "big")
        cu, moi = hop(b"mvhd", so(0) * 3 + so(1000) + so(217109) + so(0) * 5), hop(b"mvhd", so(1 << 24) + so(0, 8) * 2 + so(600) + so(600 * 70, 8) + so(0) * 5)
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "a.mp4")
            for tep, dung in ((hop(b"ftyp", b"isom") + hop(b"moov", cu), 217), (hop(b"mdat", b"x" * 99) + hop(b"moov", moi), 70), (hop(b"ftyp", b"isom"), None), (b"", None), (b"\0" * 64, None), (hop(b"moov", hop(b"mvhd", so(0) * 9)), None)):
                _ghi(p, tep); k._nho.clear(); self.assertEqual(k._giay(p), dung)


@unittest.skipUnless(shutil.which("node"), "Can Node")
class Ve(unittest.TestCase):
    def test_ve(self):
        import web_chu_de, web_key
        ma = ("const assert=require('node:assert/strict');let ADMIN=true;const DS_MAY=[{ma:'M1',goc:'/may/M1'},{ma:'M2',goc:'/may/M2'}],f=n=>String(n),e=s=>String(s??'').replace(/</g,'&lt;'),nk=(m,p)=>m+'#'+p,kyLay=()=>null;"
              + next(x for x in web_chu_de.JS_DAU.splitlines() if x.startswith("const hang=")) + web_key.JS_KEY + """
assert.equal(kyTuLam([{},{tu_lam:null}]),'');assert.ok(kyTuLam([null,{tu_lam:null}]).includes('Chưa nhận được số của M1'));   // may cu / khong co nick beta thi im, mat mang thi noi
assert.ok(kyTuLam([{tu_lam:{loi:true}},null]).includes('Chưa đọc được sổ đăng'));
const loi={title:'T<1',caption:'C?',hashtags:'#a #b'},v=(nick,phan,goc,t)=>({ma:'a'.repeat(12),nick,phan,luc:1798740000.7,giay:217,goc,tep:'data/x.mp4',loi,kt:null,gio:1798819200,gan:null,...t}),d={cu:[v(8,0,null,{bo:true}),v(9,0,null,{bo:false})],cho:[v(133,1,{ten:'<b>',link:'https://y/1'}),v(133,2),v(162,0,null,{kt:'cam',gio:null}),v(5,0),v(6,0),v(7,0)],soi:'2026-12-31 09:47',thieu:[29,40],
 hen:[{ma:'h1',nick:60,ten:'Hẹn',tt:'hen',luc:1798819200},{nick:504,at:'abc',ten:'P2',tt:'len',luc:1798740000,bai:'77',xem:null},{nick:504,at:'abc',ten:'P1',tt:'len',luc:1798740000,bai:'76',xem:693,trung:true,giay:123},{nick:162,ten:'A',tt:'chua_thay',luc:null}]};
let h=kyTuLam([{tu_lam:d},null]);
for(const x of ['6 video chờ bạn xem','M1#133 · Phần 1','T&lt;1','đang cấm nick này','2 bản cũ hoặc đã bỏ','Lấy lại','Có bản mới hơn','Huỷ hẹn','1 bài chờ tới giờ','lúc 01:00 ngày 01/01','Dài 3 phút 37 giây','/may/M1/xem-video?ma=aaaaaaaaaaaa','/may/M1/chat?nhap=','Xem thêm 2 video','#6, #7','2 bài đã lên','1 bài có vấn đề','chưa đo lượt xem','693 xem','TikTok coi là trùng','@abc/video/77','Đã gửi, chưa thấy trên nick','2 nick chưa có video tiếp theo','09:47 ngày 31/12','https://y/1'])assert.ok(h.includes(x),x);
assert.ok(!h.includes('<b></a>')&&!/undefined|NaN|null/.test(h),h);assert.equal(h.split("'vd_dang'").length-1,5);   // nick bi cam: khong co nut Dang
// bam Dang: hoi lai kem gio + loi dang, bam Khong thi khong gui; gui dung ban dang nhin
{let hoi='',gui=[],bao=[],dongY=false;KYS={luc:Date.now(),lan:0,xong:[1,1],ds:[{tu_lam:d},{}]};globalThis.confirm=x=>{hoi=x;return dongY};globalThis.alert=x=>bao.push(x);const cu=kyGui;kyGui=(...a)=>gui.push(a);
tlBam('vd_dang','a'.repeat(12));assert.ok(hoi.includes('#133')&&hoi.includes('23:00 ngày 01/01')&&hoi.includes('T<1')&&hoi.includes('#a #b'),hoi);assert.equal(gui.length,0);dongY=true;
tlBam('vd_dang','a'.repeat(12));assert.deepEqual(gui[0].slice(0,2),['/may/M1',{viec:'vd_dang',ma:'a'.repeat(12),luc:1798740000}]);tlBam('vd_huy','h1');assert.equal(gui[1][1].viec,'vd_huy');tlBam('vd_dang','khac');assert.equal(gui.length,2);
KYS.xong=[0,0];tlBam('vd_dang','a'.repeat(12));assert.equal(gui.length,2);KYS.xong=[1,1];kyGui=cu}   // so chua lay lai: khong cho gui
ADMIN=false;h=kyTuLam([{tu_lam:d},null]);assert.ok(!h.includes('xem-video')&&!h.includes('/chat')&&!h.includes('tlBam'));   // nguoi chi xem: khong hien nut se bi chan
h=kyTuLam([{tu_lam:{cho:[],hen:[],thieu:null,soi:null}},{}]);assert.ok(h.includes('Không có video nào chờ bạn')&&h.includes('Chưa kiểm được')&&!/undefined|NaN|null/.test(h));
assert.ok(veKey([{key:[],tu_lam:d,test:[]},{}]).includes('Video tự làm'));""")
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=20); self.assertEqual(r.returncode, 0, r.stderr[:1500])

    def test_trang_xem(self):
        with tempfile.TemporaryDirectory() as d, patch.object(g, "KHO", d):
            _ghi(os.path.join(d, "a" * 12 + ".mp4"), b"x"); _ghi(os.path.join(d, "a" * 12 + ".json"), {"ten": "T"}); s = g.trang("a" * 12).decode()
        r = subprocess.run(["node", "--check", "-"], input=s.split("<script>")[1].split("</script>")[0], encoding="utf-8", capture_output=True, timeout=20); self.assertEqual(r.returncode, 0, r.stderr[:800])


if __name__ == "__main__": unittest.main()
