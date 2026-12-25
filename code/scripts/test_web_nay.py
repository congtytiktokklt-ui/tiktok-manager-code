"""Trang Hom nay gon: gop 2 may dung thu tu, may thieu so thi noi ro, khong cong thieu."""
import os, shutil, subprocess, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_nay


@unittest.skipUnless(shutil.which("node"), "Can Node")
class TrangNay(unittest.TestCase):
    def test_gop_hai_may(self):
        js = web_nay.JS.split("taiLive();taiNay()")[0]
        ma = """const DS_MAY=[{ma:'M1'},{ma:'M2'}],ADMIN=true,localStorage={getItem(){return null},setItem(){}},document={addEventListener(){},visibilityState:'visible'};
let RA='';const dat=(a,h)=>{RA=h},layMay=()=>Promise.resolve(),soQuyet=()=>{},nk=(m,p)=>m+'#'+p;
""" + js + """
const assert=require('node:assert/strict');
const may=(tang,te)=>({cho_duyet:{a:{loai:'quyet'}},dang_nay:{ok:5,loi:1},quet:{fl:{co_tep:true,can:10,doc:10}},moc_1k:{ngay_quet:homNay(),tren:2,dung:0,bien_dong:{rong:tang,tang:3}},
 dieu_hanh:{dich:{doc:9,dat:1,dich:50,con:29},su_co:{ngan:{tong:10,ok:10-te}}}});
const nay=(t,x)=>({ngay_fl:'2026-12-25',ngay_xem:'2026-12-25',xem_tang:x,fl1:[{pid:1,at:'a<b',tang:t,fl:9}],fl7:[],no:[{pid:1,at:'z',ma:'7',xem:1300000,tang:5e5,chu:'<img>',tao:'2026-12-24'}],tong:[]});
LIVE=[may(100,0),may(50,2)];LX=[1,1];NAY=[nay(10,1e6),nay(20,2e6)];NX=[1,1];veNay();
assert.ok(RA.includes('+150')&&RA.includes('+3 tr')&&RA.includes('2/50')&&RA.includes('2 việc cần bạn quyết'));
assert.ok(RA.indexOf('+20')<RA.indexOf('+10<')&&RA.includes('Đăng ổn')&&RA.includes('20% lượt lỗi'));
assert.ok(!RA.includes('<img>')&&!RA.includes('a<b'));
LIVE=[may(100,0),null];NAY=[nay(10,1e6),null];veNay();
assert.ok(RA.includes('Chưa có số M2')&&RA.includes('chưa kết nối được')&&!RA.includes('+100<'));
"""
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr[:1500])


if __name__ == "__main__": unittest.main()
