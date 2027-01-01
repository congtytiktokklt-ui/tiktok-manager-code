"""Trang Hom nay: mo la co so ngay, gop dung cac may, may thieu so noi ro, khong chen chu nguy hiem."""
import datetime as dt, json, os, shutil, subprocess, sys, tempfile, time, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_nay as n


def _live(doc=10, te=0):
    return {"cho_duyet": {"a": {"loai": "quyet"}, "b": {"loai": "theo_doi"}}, "dang_nay": {"ok": 5, "loi": 1}, "quet": {"fl": {"co_tep": True, "can": 10, "doc": doc}},
            "moc_1k": {"ngay_quet": "2026-12-25", "tren": 2, "dung": 0, "bien_dong": {"rong": 100, "tang": 3}},
            "dieu_hanh": {"dich": {"doc": 9, "dat": 1, "bat": 10, "ngay": "2026-12-25"}, "su_co": {"ngan": {"tong": 4, "ok": 0}, "gan": {"tong": 20, "ok": 20 - te}}}}


class SoLieu(unittest.TestCase):
    def test_rut_gon(self):
        d = n.rut_gon(_live())
        self.assertEqual((d["fl"], d["k1"], d["k10"], d["quyet"], d["gan"]), (100, 2, 1, 1, 20))   # 4 luot trong 30 phut qua it → lay 60 phut
        self.assertIsNone(n.rut_gon(_live(doc=5))["fl"]); n.rut_gon({})   # quet do / thieu het van khong vo

    def test_xep_nick(self):
        fl = {"2026-12-18": {1: 5, 2: 400, 3: 0, 4: 7}, "2026-12-25": {1: 5, 2: 900, 3: 0, 4: 9}}; nick = {1: "a", 2: "b", 3: "c", 4: "d"}
        ds, dem = n.xep_nick(fl, nick, {1, 2, 4}, {1: 20, 2: 20, 3: 99, 4: 20}, {4: "Hết video", 9: "da ban"})
        self.assertEqual([x["pid"] for x in ds["nhieu"]], [2, 4, 1]); self.assertEqual([x["pid"] for x in ds["sap"]], [2])
        self.assertEqual([x["pid"] for x in ds["dung"]], [1])   # 3 tat lich → khong tinh la dung im
        self.assertEqual((ds["can"][0]["ghi"], dem), ("Hết video", {"nhieu": 3, "sap": 1, "dung": 1, "can": 1})); self.assertEqual(n.xep_nick({}, {}, set(), {}, {}), ({}, {}))

    def test_dem_len(self):
        fl = {"2026-12-18": {1: 5, 2: 9, 9: 1}, "2026-12-24": {1: 7, 2: 9}, "2026-12-25": {1: 9, 2: 8, 3: 4, 9: 5}}
        d, ds = n.dem_len(fl, {1: "a", 2: "b", 3: "c", 4: "d"}, {2: 6})   # 3 moi do 1 lan, 4 chua do lan nao, 9 da ban
        self.assertEqual(d["1"], {"tong": 4, "len": 1, "khong": 1, "giam": 1, "chua": 2}); self.assertEqual(d["7"]["len"], 1)
        self.assertEqual([(x["pid"], x["tang"], x["bai"]) for x in ds["kl1"]], [(2, -1, 6)]); self.assertEqual(n.dem_len({}, {}, {}), ({}, {}))

    def test_phan_gon(self):
        with patch.object(n, "gop", return_value={"may": {"M1": {"fl1": [1] * 40, "dung": [1], "moi": [1]}}, "dang": False}):
            self.assertEqual(n.phan()["may"]["M1"], {"fl1": [1] * 10}); self.assertEqual(set(n.phan("nick")["may"]["M1"]), {"fl1", "dung", "moi"})

    def test_may_kia_mat_giu_so_cu(self):
        import cum
        with tempfile.TemporaryDirectory() as g, patch.object(n, "TEP", os.path.join(g, "x.json")), patch.dict(n._nho, {"gop": {"M2": {"ma": "M2", "luc": 1}}}, clear=True), \
             patch.object(n, "may_nay", return_value={"ma": "M1", "luc": 9}), patch.object(n, "_hoi", return_value=None), patch.object(cum, "ds_may", return_value=[{"ma": "M2", "dia_chi": "x"}]):
            n.lam_moi(); self.assertEqual(n.gop(), {"may": {"M2": {"ma": "M2", "luc": 1}, "M1": {"ma": "M1", "luc": 9}}, "dang": False})
            self.assertEqual(set(n._doc_dia()), {"M1", "M2"})

    def test_so_nam_san_trong_trang(self):
        with patch.object(n, "gop", return_value={"may": {"M1": {"ma": "M1", "x": "</script>"}}, "dang": False}):
            b = n.trang(True, True).decode(); self.assertIn('BAN_DAU={"may"', b); self.assertNotIn('"</script>"', b)


@unittest.skipUnless(shutil.which("node"), "Can Node")
class BoNhoTam(unittest.TestCase):
    def test_mang_truoc_ban_luu_sau(self):
        """25/12: dien thoai tung mo trang CU truoc trang moi → lan bo cuc cu/moi. Co mang thi phai ra ban moi, mat mang moi ra ban luu."""
        import web_man_hinh as mh
        ma = "const H={},location={origin:'http://x'},self={addEventListener:(k,f)=>H[k]=f,skipWaiting(){}};let da='CU',tra=()=>Promise.resolve({ok:true,headers:new Map([['content-type','text/html']]),clone(){return 'MOI'},ten:'MOI'});" \
             "globalThis.fetch=()=>tra();const caches={match:async()=>da,open:async()=>({put:async()=>{}}),delete(){}};" + mh.SW.decode() + """
const mo=async()=>{let r;H.fetch({request:{method:'GET',mode:'navigate',url:'http://x/app'},respondWith:p=>r=p,waitUntil(){}});return r};
(async()=>{const a=require('node:assert/strict');a.equal((await mo()).ten,'MOI');tra=()=>Promise.reject(Error('mat mang'));a.equal(await mo(),'CU');da=undefined;a.ok((await (await mo()).text()).includes('Thử lại'));process.exit(0)})().catch(e=>{console.error(e);process.exit(1)});"""
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=20); self.assertEqual(r.returncode, 0, r.stderr[:1500])


@unittest.skipUnless(shutil.which("node"), "Can Node")
class Ve(unittest.TestCase):
    def test_gop_hai_may(self):
        bay = time.time()
        def may(ma, tang, te=0, luc=bay):
            return {"ma": ma, "luc": luc, **n.rut_gon(_live(te=te)), "xem_tang": 1000000, "ngay_fl": "2026-12-25", "fl1": [{"pid": 1, "at": "a<b", "tang": tang, "fl": 9}], "fl7": [],
                    "ngay14": [["2026-12-24", 50, 100, 5], [dt.date.today().isoformat(), 100, 200, 6]], "vao": [3, 4], "dem": {"can": 2, "dung": 1}, "tn": [["a", "A", "2026-12-28"]],
                    "no": [{"pid": 1, "at": "z", "ma": "7", "xem": 1300000, "tang": 500000, "chu": "<img> hay #tag", "tao": "2026-12-24"}], "tong": []}
        ma = "const ADMIN=false,DS_MAY=[{ma:'M1'},{ma:'M2'}],localStorage={getItem(){return '{\"vd\":\"xau\"}'},setItem(){}},o={},document={addEventListener(){},getElementById:i=>o[i]??={},visibilityState:'visible'};let R={};const dat=(a,h)=>{R[a]=h};" \
             + "const BAN_DAU=" + json.dumps({"may": {"M1": may("M1", 10), "M2": may("M2", 20, 8)}}) + ";" + n.JS + """
const assert=require('node:assert/strict');veNay();
D.M1.nhip.thu={so:3,trung:0,thieu:0};
assert.ok(!hieuQua().includes('Cần tách nhóm'));
D.M1.nhip.thu={so:2,trung:1,thieu:0};
assert.ok(hieuQua().includes('1 nick trùng nhóm'));
D.M1.nhip.thu={so:3,trung:0,thieu:1};
assert.ok(hieuQua().includes('chưa đọc được 1 tệp')&&!hieuQua().includes('Cần tách nhóm'));
delete D.M1.nhip.thu;
BAN_DAU.goi_dau={ngay:homNay(),thieu:[],qua:[{so:1,ngay:7}],viec:{loi:'<kiểm>'},lop:['Dưới 100'],ds:[['M2',4,0,20,7,3,0,'loi']]};
assert.ok(!goiDau().includes('id=4'));
mo.goi=true;assert.ok(goiDau().includes('may=M2&id=4')&&!goiDau().includes('<kiểm>'));
viecGoi='kho';assert.ok(!goiDau().includes('id=4'));viecGoi='';mo.goi=false;delete BAN_DAU.goi_dau;
D.M1.nk={ket:[{chu:'Đăng',ct:'9 lỗi',nho:'YT',tu:'1'}],dang:[{chu:'Bù',nho:''}],xong:[{gio:'10:00',chu:'<b>x</b>',nho:''}]};D.M2.nk={ket:[{chu:'Đăng',ct:'7 lỗi',nho:'YT',tu:'1'}],dang:[],xong:[{gio:'11:00',chu:'B',nho:''}]};D.M1.luc=D.M2.luc=Date.now()/1000;veNay();
assert.ok(R['#s6'].includes('M1 9 lỗi · M2 7 lỗi')&&R['#s6'].indexOf('11:00')<R['#s6'].indexOf('10:00')&&!R['#s6'].includes('<b><b>'));
assert.ok(R['#s1'].includes('+200')&&R['#s1'].includes('+2 tr')&&!R['#s1'].includes('/50')&&!R['#s1'].includes('chỉ M1'));
assert.ok(R['#s6'].includes('2 việc cần bạn quyết')&&R['#s2'].includes('lỗi nhiều (40%)')&&o['so-quyet'].textContent===2);
assert.ok(R['#s3'].indexOf('+20')<R['#s3'].indexOf('+10<')&&!R['#s3'].includes('a<b'));
assert.ok(!R['#s4'].includes('<img>')&&!R['#s4'].includes('#tag')&&R['#s4'].includes('1,3 tr'));
assert.ok(R['#s2'].includes('6/8')&&R['#s2'].includes('4 nick')&&R['#s2'].includes('1 đang chạy'));
assert.ok(R['#s1'].includes('▲ 100%')&&R['#s5'].includes('+200')&&!R['#s5'].includes('thiếu'));
D.M2.ngay14=null;veNay();assert.ok(!R['#s1'].includes('▲')&&R['#s5'].includes('thiếu M2'));
D.M2.luc-=9999;D.M1.fl=null;veNay();assert.ok(R['#s2'].includes('Mất kết nối')&&R['#s1'].includes('chỉ M2'));
"""
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr[:1500])


if __name__ == "__main__": unittest.main()
