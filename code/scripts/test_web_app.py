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

    def test_nut_quyet_tro_lai_khi_mang_loi(self):
        self.chay_js("""
const assert=require('node:assert/strict');
const nut={innerHTML:'<button>Đồng ý</button>',querySelector(){return null}};
const document={addEventListener(){},getElementById(){return nut}};
let phanHoi;const layMay=(api,fn)=>{phanHoi=fn}, setInterval=()=>{}, setTimeout=()=>{}, clearTimeout=()=>{};
const prompt=()=>'', ADMIN=false;
const fetch=()=>Promise.reject(Error('mất mạng'));
""" + web_app.JS_QUYET + """
assert.match(nhanMoc(homNayVN()),/hôm nay/);
assert.match(nhanMoc('2026-02-29'),/Không rõ mốc ngày/);
assert.match(nhanMoc(null),/Không rõ mốc ngày/);
assert.match(nhanMoc('2099-01-01'),/Không rõ mốc ngày/);
tai();
phanHoi([{cho_duyet:{}},null],[1,0]);
assert.equal(nut.innerHTML,'<button>Đồng ý</button>');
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
