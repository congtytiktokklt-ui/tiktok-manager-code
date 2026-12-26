# -*- coding: utf-8 -*-
"""Test the Can quyet co nhieu lua chon (26/12): tach dung cach / viec, nut gui dung cai da chon, the thuong giu nguyen."""
import json, os, shutil, subprocess, sys, unittest
S = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [S, os.path.dirname(S)]
import web_app
from lua_chon import tach

NORD = "Chọn 1: mua thêm 1 acc Nord cho máy 1, HOẶC chuyển 46 nick này sang máy 2 (như lần 15/12)."
HAI = ("Duyệt cả hai: (1) tải sẵn video cho thêm 100 nick M2, không đổi kênh; (2) M2 ngừng tự bấm Kiểm tra proxy đến hết 27/12 rồi so lỗi. "
       "Rủi ro: máy dùng mạng nhà nhiều hơn.")


class Tach(unittest.TestCase):
    def test_chon_mot(self):
        r = tach(NORD); self.assertFalse(r["nhieu"])
        self.assertEqual(r["ds"], ["Mua thêm 1 acc Nord cho máy 1", "Chuyển 46 nick này sang máy 2 (như lần 15/12)"])
        r = tach("Hashtag không thêm view. Bạn chọn: Giữ nguyên, soi tiếp đến 21/12 / Hoàn tác về như cũ ngay.")
        self.assertEqual((r["ds"], r["dau"]), (["Giữ nguyên, soi tiếp đến 21/12", "Hoàn tác về như cũ ngay"], "Hashtag không thêm view."))
        self.assertEqual(tach("Chuyển lô này sang máy 2 — hoặc mua thêm acc Nord cho máy 1")["ds"], ["Chuyển lô này sang máy 2", "Mua thêm acc Nord cho máy 1"])
        self.assertEqual(tach("Nên: đổi dải với nhà bán (hoặc gửi cho tôi). Cách khác: tạm bỏ 70 dòng đó.")["ds"], ["Đổi dải với nhà bán (hoặc gửi cho tôi)", "Tạm bỏ 70 dòng đó"])
        self.assertFalse(tach("Chọn 1: (1) mua thêm acc; (2) chuyển sang máy 2")["nhieu"])

    def test_nhieu_viec(self):
        r = tach(HAI); self.assertTrue(r["nhieu"]); self.assertEqual(len(r["ds"]), 2)
        self.assertEqual((r["dau"], r["cuoi"]), ("", "Rủi ro: máy dùng mạng nhà nhiều hơn."))
        self.assertEqual(len(tach("Duyệt 3 việc (áp >20 nick): (1) nới luật; (2) thêm bài; (3) sửa hồ sơ")["ds"]), 3)

    def test_the_thuong_giu_nguyen(self):
        for s in ("", None, "Đổi 7 nick này sang kênh khác CÙNG chủ đề, giữ nguyên giờ đăng và số bài. Đồng ý thì nhắn: đổi kênh 7 nick.",
                  "Bạn dán thêm 1 lô proxy YouTube KHÁC dải (ưu tiên 160.187.x) vào app tối nay; máy tự thay dải kém 163.61 / 161.248.212.",
                  "Bạn chọn nguồn video được phép dùng (video tự làm, hoặc kênh cho phép dùng lại), tôi đưa vào.",
                  "Bỏ nick đã kiểm, đã bán hoặc đã tắt lịch.", "Xem mục (2) và (1) trong báo cáo", "Chọn 1: " + "a" * 400 + " HOẶC b cách hai"):
            self.assertIsNone(tach(s), s)


@unittest.skipUnless(shutil.which("node"), "Can Node de chay JS cua web")
class Nut(unittest.TestCase):
    def chay(self, de_xuat, kiem, chon=True):
        the = {"cho_duyet": {"viec-thu": {"viec": "Việc <thử>", "de_xuat": de_xuat, "chon": tach(de_xuat) if chon else None, "loai": "quyet", "tu_ngay": "2026-12-26"}}}
        ma = """
const assert=require('node:assert/strict');
let trang='',gui=null,hoi='',dong=true;
const o={innerHTML:'',disabled:false,querySelector(){return null}};
const document={addEventListener(){},getElementById(){return o},querySelector(){return o},visibilityState:'visible'};
const DS_MAY=[{ma:'M1',goc:'/may/M1'}],ADMIN=true,setInterval=()=>{},setTimeout=()=>{},clearTimeout=()=>{};
const layMay=(a,fn)=>{fn([THE],[1]);return Promise.resolve()},dat=(s,h)=>{trang=h};
const prompt=()=>{throw Error('khong duoc bat go chu')},confirm=t=>{hoi=t;return dong};
const fetch=(u,x)=>{if(x?.body)gui=Object.fromEntries(x.body);return new Promise(()=>{})};
const bam=(i,bat)=>danhDau('M1-viec-thu',i,{checked:bat,toggleAttribute(){}});
""".replace("THE", json.dumps(the, ensure_ascii=False)) + web_app.JS_QUYET + kiem
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True, timeout=10)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_moi_cach_mot_nut(self):
        self.chay(NORD, """
assert.ok(!trang.includes('✅ Đồng ý'));assert.equal(trang.split('lc-n').length-1,2);assert.ok(trang.includes('Không làm'));
dong=false;chonCach('/may/M1','M1','viec-thu',1);assert.equal(gui,null);          // bam nham roi Huy → khong gui
dong=true;chonCach('/may/M1','M1','viec-thu',1);
assert.match(hoi,/Chuyển 46 nick/);assert.equal(gui.y,'dong_y');assert.match(gui.ghi,/CHỈ CHỌN.*Chuyển 46 nick.*KHÔNG làm/);assert.doesNotMatch(gui.ghi,/mua thêm/i);
""")

    def test_bo_dau_mot_viec(self):
        self.chay(HAI, """
assert.ok(trang.includes('Làm cả 2 việc'));assert.ok(trang.includes('Rủi ro: máy dùng'));
bam(1,false);assert.match(o.innerHTML,/Chỉ làm 1 việc/);tai();
assert.equal(trang.split(' checked ').length-1,1);                                  // trang tu ve lai van nho o da bo dau
chonViec('/may/M1','M1','viec-thu');assert.equal(gui.ghi,'CHỈ làm việc số (1) trong đề xuất. KHÔNG làm việc số (2)');assert.ok(!hoi.includes('M2 ngừng'));
""")

    def test_bo_het_thi_khong_gui(self):
        self.chay(HAI, "bam(0,false);bam(1,false);assert.equal(o.disabled,true);chonViec('/may/M1','M1','viec-thu');assert.equal(gui,null);")

    def test_lam_het(self):
        self.chay(HAI, "chonViec('/may/M1','M1','viec-thu');assert.equal(gui.ghi,'Làm cả 2 việc');")

    def test_the_doi_noi_dung_thi_danh_dau_lai(self):
        self.chay(HAI, "bam(1,false);LC['M1-viec-thu'].dx='đề xuất cũ';tai();assert.equal(LC['M1-viec-thu'].bo.size,0);")

    def test_the_thuong_va_may_ban_cu(self):
        for d, c in (("Tắt lịch #299", True), (NORD, False)):   # may kia chua nap ban moi → khong co "chon"
            self.chay(d, "assert.ok(trang.includes('✅ Đồng ý'));assert.ok(trang.includes('Đề xuất: '));assert.ok(!trang.includes('lc-n'));", c)


class Gui(unittest.TestCase):
    def test_du_cho_trong_500_chu(self):
        """web_bang cat ghi con 500 chu: cach dai nhat van phai nguyen cau "KHÔNG làm các cách còn lại"."""
        import lua_chon
        self.assertLess(lua_chon.DAI + len('CHỈ CHỌN cách này: "". KHÔNG làm các cách còn lại'), 500)


if __name__ == "__main__": unittest.main()
