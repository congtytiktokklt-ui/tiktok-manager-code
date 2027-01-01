"""Video tu lam cua nick beta tren web: tim video chua dang, trang thai bai da hen, xem tren dien thoai. Khong mo app.   py -X utf8 scripts/test_video_tu_lam.py"""
import json, os, shutil, subprocess, sys, tempfile, time, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gui_video as g, video_tu_lam as k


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
        self.assertEqual(self.cho([]), [(133, 1), (133, 2), (133, 0), (40, 0)])   # bo nick thuong #7, video qua 14 ngay #9, thu muc cu
        self.assertEqual(self.cho([{"tep": "data/tam/dot/40/dang_40.mp4"}, {"tep": "data/tam/dot/133a/ra.mp4"}]), [(133, 2), (133, 0)])   # da hen = cung thu muc, ten tep khac van nhan ra
        self.assertEqual({x["goc"]["link"] for x in k.chua_dang([], {133}, self.nay)}, {"https://www.youtube.com/watch?v=x"})   # 133a dung chung phim cua 133
        self.video("40", 0); self.assertNotIn((40, 0), self.cho([]))   # dang ghi do

    def test_gui_rieng(self):
        _ghi(os.path.join(self.d, "data", "xem_video", "a" * 12 + ".json"), {"ten": "Mẫu #40", "goc": os.path.join(self.d, "data", "x.mp4")}); self.assertEqual(self.cho([], {40}), [(40, 0)])   # chua co tep
        _ghi(os.path.join(self.d, "data", "xem_video", "a" * 12 + ".mp4"), b"x"); self.assertEqual(len(self.cho([], {40})), 2); self.assertEqual(len(self.cho([{"tep": "data/x.mp4"}], {40})), 1)

    def test_xem(self):
        m = next(m for m, x in k.ban_nhap().items() if x["phan"] == 2)
        self.assertEqual(g.tep(m), b"133b"); self.assertIn("#133 · Phần 2", g.trang(m).decode())
        for x in ("../../CLAUDE", "", None, "b" * 12): self.assertIsNone(g.tep(x)); self.assertIsNone(g.trang(x))

    def test_so_dang(self):
        import canh_beta, nick_buff
        p = os.path.join(self.d, "data", "m2_lich", "hang_cho.json")
        with patch.object(nick_buff, "ds", return_value=frozenset({133, 9, 50})), patch.object(canh_beta, "dai_nay", return_value=[{"pid": 133, "kieu": "tat"}, {"pid": 9, "kieu": "tat"}, {"pid": 50, "kieu": "ngan"}]):
            d = k.cho_web(); self.assertEqual((len(d["cho"]), d["hen"], d["thieu"]), (3, [], [9])); self.assertEqual(k.so_chua_dang(), 3)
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
const v=(nick,phan,goc)=>({ma:'a'.repeat(12),nick,phan,luc:1798740000,giay:217,goc,tep:'data/x.mp4'}),d={cho:[v(133,1,{ten:'<b>',link:'https://y/1'}),v(133,2),v(133,0),v(5,0),v(6,0),v(7,0)],soi:'2026-12-31 09:47',thieu:[29,40],
 hen:[{nick:504,at:'abc',ten:'P2',tt:'len',luc:1798740000,bai:'77',xem:null},{nick:504,at:'abc',ten:'P1',tt:'len',luc:1798740000,bai:'76',xem:693,trung:true,giay:123},{nick:162,ten:'A',tt:'chua_thay',luc:null}]};
let h=kyTuLam([{tu_lam:d},null]);
for(const x of ['6 video dựng xong, chưa đăng','M1#133 · Phần 1','Bản một tập','lúc 01:00 ngày 01/01','Dài 3 phút 37 giây','/may/M1/xem-video?ma=aaaaaaaaaaaa','/may/M1/chat?nhap=','Xem thêm 2 video','#6, #7','2 bài đã lên','1 bài có vấn đề','chưa đo lượt xem','693 xem','TikTok coi là trùng','@abc/video/77','Đã gửi, chưa thấy trên nick','2 nick chưa có video tiếp theo','09:47 ngày 31/12','https://y/1'])assert.ok(h.includes(x),x);
assert.ok(!h.includes('<b></a>')&&!/undefined|NaN|null/.test(h),h);
ADMIN=false;h=kyTuLam([{tu_lam:d},null]);assert.ok(!h.includes('xem-video')&&!h.includes('/chat'));   // nguoi chi xem: khong hien nut se bi chan
h=kyTuLam([{tu_lam:{cho:[],hen:[],thieu:null,soi:null}},{}]);assert.ok(h.includes('0 video dựng xong')&&h.includes('Chưa kiểm được')&&!/undefined|NaN|null/.test(h));
assert.ok(veKey([{key:[],tu_lam:d,test:[]},{}]).includes('Video tự làm'));""")
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=20); self.assertEqual(r.returncode, 0, r.stderr[:1500])

    def test_trang_xem(self):
        with tempfile.TemporaryDirectory() as d, patch.object(g, "KHO", d):
            _ghi(os.path.join(d, "a" * 12 + ".mp4"), b"x"); _ghi(os.path.join(d, "a" * 12 + ".json"), {"ten": "T"}); s = g.trang("a" * 12).decode()
        r = subprocess.run(["node", "--check", "-"], input=s.split("<script>")[1].split("</script>")[0], encoding="utf-8", capture_output=True, timeout=20); self.assertEqual(r.returncode, 0, r.stderr[:800])


if __name__ == "__main__": unittest.main()
