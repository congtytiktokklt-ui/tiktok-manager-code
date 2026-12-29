"""The kenh cho chon: hien do dai / bai moi nhat that, khong do duoc thi noi ro (khong thanh 0), khong ton luot cho kenh da chon."""
import json, os, shutil, subprocess, sys, threading, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gemini_youtube as g, web_app, web_kenh_cho as k


def _v(giay, ngay="2026-12-20"): return {"giay": giay, "ngay": ngay, "view": 1}


class DoDai(unittest.TestCase):
    def setUp(self):
        k._nho.clear(); k._dang.clear(); self.goi = []
        self.addCleanup(k._nho.clear)

    def _do(self, ham, cids, con=5000, cho=5):
        def goi(ma, *a): self.goi.append(ma); return ham(ma)
        with patch.object(g, "_yt_api_videos_cua_kenh", goi), patch.object(g, "yt_quota_con", lambda: {"con": con}): return k.do_dai(cids, cho)

    def test_dem_bai_tren_1_phut_va_nho(self):
        ds = [_v(60), _v(61), _v(180, "2026-12-25"), _v(20)]   # dung 60 giay chua phai "tren 1 phut"
        for _ in range(2): self.assertEqual(self._do(lambda m: ds, ["UCa"]), {"UCa": {"doc": 4, "dai": 2, "moi": "2026-12-25"}})
        self.assertEqual(self.goi, ["UUSHa"])   # lan 2 dung so da nho

    def test_khong_do_duoc_la_none(self):
        def hong(m): raise OSError
        self.assertEqual(self._do(lambda m: [], ["UCa"]), {"UCa": None}); self.assertEqual(self._do(hong, ["UCb"]), {"UCb": None})
        self._do(lambda m: [_v(90)], ["UCa"]); self.assertEqual(len(self.goi), 2)   # vua hong → chua thu lai ngay
        k._nho["UCa"] = (0, None); self.assertEqual(self._do(lambda m: [_v(90)], ["UCa"])["UCa"]["dai"], 1)

    def test_het_luot_youtube_thi_khong_goi(self):
        self.assertEqual(self._do(lambda m: [_v(90)], ["UCa"], con=10), {"UCa": None}); self.assertEqual(self.goi, [])

    def test_mang_cham_khong_treo_web(self):
        cho = threading.Event()
        with patch.object(g, "_yt_api_videos_cua_kenh", lambda *a: cho.wait(5) and [_v(90)]), patch.object(g, "yt_quota_con", lambda: {"con": 5000}):
            ds = [{"cid": "UCa", "dat": True, "so": {}}]; k.them_do(ds); self.assertEqual(ds[0]["so"], {"do": None, "dang": True}); viec = k._dang["UCa"]; cho.set(); viec.result(5)
            k.them_do(ds); self.assertEqual((ds[0]["so"]["do"]["dai"], ds[0]["so"]["dang"]), (1, False))

    def test_chi_do_kenh_dang_cho(self):
        ds = [{"cid": c, "dat": d, "quyet": q, **({"so": {}} if s else {})} for c, d, q, s in (("UCa", True, None, 1), ("UCb", True, "ok", 1), ("UCc", False, None, 1), ("UCd", True, None, 0))]
        with patch.object(k, "do_dai", lambda c: {x: {"doc": 1} for x in c}): k.them_do(ds)
        self.assertEqual([x.get("so", {}).get("do") for x in ds], [{"doc": 1}, None, None, None])

    def test_so_kenh_lay_mo_ta_co_dau(self):
        v = {"ly_do": "Video thuc te quay cach gap ghe", "cho_chon": {"trung_vi": 6100, "so_video": 734},
             "videos": [{"url": "https://www.youtube.com/watch?v=IN9cDH4xwpU", "ly_do": "Toi da thay nguoi linh mac quan ao ngụy trang"}, {"url": "https://www.youtube.com/watch?v=IN9cDH4xwpU", "bang_chung": "Gấp ghế thành giường"}, {"url": None}]}
        self.assertEqual(k.so_kenh(v), {"xem": 6100, "video": 734, "mau": ["IN9cDH4xwpU"], "mo_ta": "Gấp ghế thành giường"})
        self.assertEqual(k.so_kenh({"ly_do": "khong dau"}), {"xem": None, "video": None, "mau": [], "mo_ta": ""})

    def test_so_xem(self):
        for dg, mong_doi in [
            ({"trung_vi_chung": 0, "trung_vi": 10000}, 0),
            ({"trung_vi_chung": 500, "trung_vi": 10000}, 500),
            ({"trung_vi_chung": None, "trung_vi": 10000}, 10000),
            ({"trung_vi_chung": None, "trung_vi": 0}, 0),
            ({"trung_vi_chung": "", "trung_vi": 10000}, 10000),
            ({"trung_vi": 10000}, 10000),
            ({}, None),
        ]:
            with self.subTest(dg=dg):
                self.assertEqual(k.so_kenh({"cho_chon": dg})["xem"], mong_doi)

    def test_ban_nhap_khong_ghi_data(self):
        import cum
        with patch.object(cum, "la_ban_nhap", lambda: True), patch.object(g, "_ghi_json", side_effect=AssertionError), patch("builtins.open", side_effect=AssertionError):
            g._cong_quota_yt(1); g._ghi_log({"a": 1})


@unittest.skipUnless(shutil.which("node"), "Can Node")
class GiaoDien(unittest.TestCase):
    def test_the(self):
        ma = r"""
const assert=require('node:assert/strict'),ADMIN=true,GMB={},vn=s=>s||'',f=n=>Number(n).toLocaleString('vi-VN'),e=s=>String(s??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c])),gmLink=k=>e(k.handle);
""" + k.JS + r"""
const moi=n=>new Date(Date.now()-n*864e5).toISOString().slice(0,10),x=(cid,so,them)=>({cid,handle:'@'+cid,goc:'/may/M1',so,...them});
const a=x('a',{xem:22000,video:74,mau:['IN9cDH4xwpU'],mo_ta:'Gấp <ghế>',do:{doc:50,dai:0,moi:moi(224)}}),b=x('b',{mau:[],do:{doc:50,dai:29,moi:moi(0)}}),c=x('c',{mau:[],do:null});
let h=gmThe(a);assert.ok(h.includes('22.000</b> lượt xem')&&h.includes('0/50</b> bài trên 1 phút')&&/class="xuong">Bài mới nhất <b>224 ngày trước/.test(h)&&h.includes('shorts/IN9cDH4xwpU')&&h.includes('&lt;ghế&gt;'));
h=gmThe(b);assert.ok(h.includes('class="len"><b>29/50')&&h.includes('hôm nay')&&!h.includes('lượt xem mỗi bài'));
h=gmThe(c);assert.ok(h.includes('Chưa đo được độ dài')&&!h.includes('0/')&&!/undefined|NaN|null/.test(h)&&h.includes("duyetGm('/may/M1','c','ok')"));
assert.deepEqual(gmXepCho([c,a,b]).map(y=>y.cid),['b','a','c']);   // chua do duoc thi xuong cuoi
// may dang do → trang tu hoi lai, het 4 lan hoac da co so thi thoi
let lan=0,hen;globalThis.setTimeout=h=>{hen=h;return 1};globalThis.clearTimeout=()=>{hen=null};globalThis.MUC='gm';globalThis.ve=()=>{lan++;gmDoLai(dang)};
const dang=[null,{kenh_xem:[x('d',{do:null,dang:true})]}];assert.ok(gmThe(dang[1].kenh_xem[0]).includes('Đang đo'));gmDoLai(dang);while(hen){const h=hen;hen=null;h()}assert.equal(lan,4);
GMDL=0;gmDoLai([{kenh_xem:[b,c]}]);assert.equal(hen,null);
GMB.c={tb:'Máy bận'};assert.ok(gmThe(c).includes('Máy bận'));
"""
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=20); self.assertEqual(r.returncode, 0, r.stderr[:1500])

    def test_hoi_gon(self):
        """30/12: viec dang chay chi thay dung viec do; viec xong / viec moi thi phai lay ca trang."""
        js = web_app.JS_NC; ham = "const gmChay=" + js.split("const gmChay=", 1)[1].split("\n", 1)[0] + "\nfunction gmGon" + js.split("function gmGon", 1)[1].split("function gmHoi", 1)[0]
        ma = "const assert=require('node:assert/strict');" + ham + """
const v=(t,tt,kq)=>({noi_dung:t,luc:'1',trang_thai:tt,ket_qua:kq}),m={hang_doi:[v('a','dang_chay','1'),v('b','xong','x')]};
assert.ok(gmGon(m,[v('a','dang_chay','2')]));assert.equal(m.hang_doi[0].ket_qua,'2');assert.equal(m.hang_doi[1].ket_qua,'x');
assert.ok(!gmGon(m,[]));assert.ok(!gmGon(m,[v('a','dang_chay','2'),v('c','cho','')]));assert.ok(!gmGon(m,[v('c','cho','')]));assert.ok(!gmGon({},[v('a','cho','')]));
"""
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=20); self.assertEqual(r.returncode, 0, r.stderr[:1500])
        with patch.object(web_app, "_hang_doi_web", lambda: [{"trang_thai": "xong"}, {"trang_thai": "cho"}, {"trang_thai": "dang_chay"}]):
            self.assertEqual([x["trang_thai"] for x in web_app.gemini_dang_chay()["chay"]], ["cho", "dang_chay"])

    def test_cu_phap_ca_trang(self):
        js = web_app.trang_nghien_cuu(True, False).decode().rsplit("<script>", 1)[1].split("</script>")[0]
        r = subprocess.run(["node", "--check", "-"], input=js, encoding="utf-8", capture_output=True); self.assertEqual(r.returncode, 0, r.stderr[:400])
        self.assertLess(js.index("function gmThe"), js.index("function veGM"))


if __name__ == "__main__": unittest.main()
