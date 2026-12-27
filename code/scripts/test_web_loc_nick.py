"""Tab Loc nick: dung dieu kien nguoi dung hay nho, thieu so thi noi ro (khong thanh 0), chep dung nhung nick dang hien."""
import json, os, shutil, subprocess, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_loc_nick as lo, web_nay as n, web_nick


def _bai(*xem, **k): return [{"play": x, **k} for x in xem]


class Bang(unittest.TestCase):
    def test_bang(self):
        fl = {"2026-12-20": {4: 9}, "2026-12-26": {1: 5, 2: 7}, "2026-12-27": {1: 6}}; nick = {1: "a", 2: "b", 3: "c", 4: "d", 5: "", 6: "g"}
        kv = {1: _bai(90, 10) + _bai(999, da_xoa=True) + _bai(999, rieng_tu=True), 2: _bai(50), 4: _bai(5, 5), 5: _bai(9), 6: _bai(None), 9: _bai(8)}
        d = lo.bang(fl, nick, kv)
        # 1: so moi nhat, bo bai da xoa / rieng tu; 2: hom nay chua quet toi → lay hom qua; 4: so follow qua cu → None; 5 chua dang nhap; 3 + 6 chua do view; 9 khong con dung
        self.assertEqual(d, {"ngay": "2026-12-27", "chua": 2, "ds": [[1, "a", 6, 100, 90], [2, "b", 7, 50, 0], [4, "d", None, 10, 50]]})
        self.assertEqual(lo.bang({}, {}, {}), {"ngay": None, "chua": 0, "ds": []})

    def test_chi_tab_loc_moi_tai(self):
        g = {"may": {"M1": {"ma": "M1", "luc": 1, "fl1": [1], "loc": {"ds": []}}, "M2": {"ma": "M2", "luc": 2, "fl1": [2]}}, "dang": False}
        with patch.object(n, "gop", return_value=g):
            for ten in ("", "nick"): self.assertNotIn("loc", json.dumps(n.phan(ten)))
            self.assertEqual(n.phan("loc")["may"], {"M1": {"ma": "M1", "luc": 1, "loc": {"ds": []}}, "M2": {"ma": "M2", "luc": 2}})
        self.assertIn("loc", g["may"]["M1"])   # khong sua vao ban nho chung

    def test_khong_buff_khong_da_ban(self):
        import nick_buff
        d = n._tinh()["loc"]; co = {x[0] for x in d["ds"]}
        self.assertTrue(co); self.assertFalse(co & nick_buff.ds()); self.assertLessEqual(co, set(n._nick()))


@unittest.skipUnless(shutil.which("node"), "Can Node")
class GiaoDien(unittest.TestCase):
    def _chay(self, ma):
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=20); self.assertEqual(r.returncode, 0, r.stderr[:1500])

    def test_loc_ve_chep(self):
        dau = r"""
const assert=require('node:assert/strict'),ADMIN=false,DS_MAY=[{ma:'M1'},{ma:'M2'}],R={},O={},H={},kho={},location={search:'?nhom=loc'};let chep='';
const localStorage={getItem:k=>kho[k]??null,setItem:(k,v)=>{kho[k]=v}},window={isSecureContext:true};Object.defineProperty(globalThis,'navigator',{value:{clipboard:{writeText:async t=>{chep=t}}},configurable:true});
const document={visibilityState:'visible',addEventListener:(k,f)=>(H[k]??=[]).push(f),getElementById:i=>O[i]??={id:i,value:''}},dat=(a,h)=>{R[a]=h};let tra=()=>new Promise(()=>{});globalThis.fetch=u=>tra(u);
const PHAN='nick',BAN_DAU={may:{M1:{luc:1},M2:{luc:1}}};"""
        self._chay(dau + n.JS_NICK + lo.JS + r"""
const may=(ds,luc=5)=>({luc,loc:{ngay:'2026-12-27',chua:3,ds}}),cho=()=>new Promise(r=>setTimeout(r,5));
(async()=>{
 veNay();assert.equal(chon.loai,'loc');assert.ok(R['#loc-kq'].includes('Đang lấy số')&&R['#ds'].includes('Lọc nick'));assert.equal(O['loc-v'].value,'100000');
 // may 2 chua co so → van ra danh sach nhung noi ro thieu M2
 locBan=0;tra=u=>{assert.ok(u.endsWith('phan=loc'));return Promise.resolve({ok:true,json:async()=>({dang:false,may:{M1:may([[700,'x<y',30,200000,80],[400,'cu',30,300000,10],[401,'it',5,100000,20],[402,'nho',1,99999,0],[403,'thieu',null,500000,0]]),M2:{luc:5}}})})};
 taiLoc();await cho();let h=R['#loc-kq'];assert.ok(h.includes('3 nick đạt')&&h.includes('Chưa có số M2')&&h.includes('1 nick đủ lượt xem nhưng chưa đọc được follow')&&h.includes('1 bài chiếm 80%')&&!h.includes('x<y'));
 assert.ok(h.indexOf('@it')<h.indexOf('@cu')&&h.indexOf('@cu')<h.indexOf('@x&lt;y')&&!h.includes('@nho')&&!h.includes('NaN')&&!h.includes('undefined'));
 // "tu profile 500 tro ve": go so → loc ngay, chi nhan chu so; chep dung nhung nick dang hien, dung dinh dang nguoi dung hay xin
 const o=O['loc-b'];o.value='5a00';H.input.forEach(f=>f({target:o}));assert.equal(o.value,'500');assert.ok(!R['#loc-kq'].includes('#700'));
 const nut={textContent:'Chép 2 link'},bam=()=>Promise.all(H.click.map(f=>f({target:{closest:s=>s==='.chep-loc'?nut:null}})));
 await bam();assert.equal(chep,'tiktok.com/@it\ntiktok.com/@cu');assert.ok(nut.textContent.includes('Đã chép 2 link'));assert.equal(JSON.parse(kho.locNick).b,'500');
 // chi 1 may, xep nguoc, cat dung so nick
 L.M2=may([[9,'hai',900,150000,0]]);assert.deepEqual(locNick(L,{...LOC0,x:'nhieu',n:'2'},'').ds.map(x=>x.at),['hai','cu']);assert.deepEqual(locNick(L,LOC0,'M2').ds.map(x=>x.at),['hai']);
 assert.deepEqual(locNick(L,{...LOC0,x:'view',a:'401'},'M1').ds.map(x=>x.at),['x<y','it']);
 // may khong cho chep → hien o chu de chep tay, khong bao "da chep"
 navigator.clipboard.writeText=async()=>{throw 1};document.createElement=()=>({select(){},remove(){}});document.body={appendChild(){}};document.execCommand=()=>false;nut.textContent='x';O['loc-tay']={};await bam();
 assert.equal(nut.textContent,'x');assert.ok(O['loc-tay'].innerHTML.includes('Giữ tay')&&O['loc-tay'].innerHTML.includes('tiktok.com/@it'));
 // mat mang luc dau → noi ro, khong hien 0
 L={};tra=()=>Promise.reject(1);locBan=0;taiLoc();await cho();assert.ok(R['#loc-kq'].includes('Chưa đọc được số')&&!R['#loc-kq'].includes('nick đạt'));
 // ve lai tab Nick van chay
 chon.loai='nick';D.M1.dem_fl={};veNay();assert.ok(R['#ds'].includes('Tổng nick'));process.exit(0)})().catch(x=>{console.error(x);process.exit(1)});""")

    def test_cu_phap_ca_trang(self):
        js = web_nick.trang(True, False, tim_nick=False).decode().rsplit("<script>", 1)[1].split("</script>")[0]
        r = subprocess.run(["node", "--check", "-"], input=js, encoding="utf-8", capture_output=True); self.assertEqual(r.returncode, 0, r.stderr[:400])
        self.assertIn("veLoc", js)


if __name__ == "__main__": unittest.main()
