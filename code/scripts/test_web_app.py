"""Kiem thu bieu do va nut Can quyet bang du lieu gia lap."""

import shutil
import subprocess
import unittest
from unittest.mock import patch

import web_app


@unittest.skipUnless(shutil.which("node"), "Can Node de chay JS cua web")
class KiemThuWeb(unittest.TestCase):
    def chay_js(self, ma):
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_bieu_do_ngay_thieu_may(self):
        bieu_do = web_app.JS_HOM_NAY.split("let DO_HTML=", 1)[1].split("let LO_HTML=", 1)[0]
        self.chay_js("let DO_HTML=" + bieu_do + """
const assert=require('node:assert/strict');
const DS_MAY=[{ma:'M1'},{ma:'M2'}], document={getElementById(){}};
const ketQua=new Map(), bdGoc=bd, dat=()=>{}, f=n=>n??'–';
bd=(ten,ng,dong)=>{ketQua.set(ten,dong.map(d=>d.v));return ''};
veDo([
 [{ngay:'2026-12-20',tong_fl:10,ok24:10,loi24:0,view_tv:0},
  {ngay:'2026-12-21',tong_fl:11,ok24:10,loi24:0,view_tv:1},
  {ngay:'2026-12-22',tong_fl:12,ok24:10,loi24:0,view_tv:2}],
 [{ngay:'2026-12-20',tong_fl:100,ok24:90,loi24:10,view_tv:100},
  {ngay:'2026-12-22',tong_fl:102,ok24:90,loi24:10,view_tv:102}]
]);
assert.deepEqual(ketQua.get('Tổng follower'),[[110,null,114]]);
assert.deepEqual(ketQua.get('Tỷ lệ lỗi đăng (%)'),[[9,null,9]]);
assert.deepEqual(ketQua.get('Lượt xem trung vị mỗi video · từng máy'),[[0,1,2],[100,null,102]]);
assert.ok(DO_HTML.includes('21/12 thiếu M2'));
const h=bdGoc('Tổng follower',['2026-12-20','2026-12-21','2026-12-22'],[{ten:'fl',v:[110,null,114]}]);
assert.equal((h.match(/<circle/g)||[]).length,2);
assert.doesNotMatch(h,/<polyline/);
""")

    def test_nut_quyet_tro_lai_khi_mang_loi(self):
        self.chay_js("""
const assert=require('node:assert/strict');
const nut={innerHTML:'<button>Đồng ý</button>',querySelector(){return null}};
const document={addEventListener(){},getElementById(){return nut}};
const layMay=()=>{}, setInterval=()=>{}, setTimeout=()=>{}, clearTimeout=()=>{};
const prompt=()=>'';
const fetch=()=>Promise.reject(Error('mất mạng'));
""" + web_app.JS_QUYET + """
quyet('/may/M2','M2','viec-thu','dong_y');
assert.match(nut.innerHTML,/Đang ghi/);
setImmediate(()=>{
 assert.ok(nut.innerHTML.includes('<button>Đồng ý</button>'));
 assert.match(nut.innerHTML,/Chưa xác nhận được/);
 assert.equal(dangQuyet,0);
});
""")

    @patch.object(web_app, "ds_may_json", return_value="[]")
    @patch.object(web_app, "_may_dau", return_value="")
    def test_khung_cap_nhat_huy_hieu(self, _may_dau, _ds_may):
        for tab in ("chat", "them", "nc", "mh"):
            trang = web_app.khung("Thử", "", tab, True, True)
            self.assertIn(b"setInterval(taiHuyHieuQuyet,120000)", trang)
            self.assertIn(b"addEventListener('visibilitychange',taiHuyHieuQuyet)", trang)
        for tab in ("app", "quyet"):
            self.assertNotIn(b"taiHuyHieuQuyet", web_app.khung("Thử", "", tab, True, True))


if __name__ == "__main__":
    unittest.main()
