"""Kiem thu 23/12: ban moi nhat khong tron 2 may, kenh chua ro sub phai soat chinh chu, ten ngach co dau."""
import json, os, shutil, subprocess, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho_chung, web_app


class NghienCuu(unittest.TestCase):
    def test_ban_moi_nhat(self):
        r = kho_chung.BAN_MOI_NHAT[0]; b = lambda luc, ds: json.dumps({"luc": luc, "kenh_dat": ds}).encode()
        cu, moi = b("2026-12-19 18:31", ["@BBC"]), b("2026-12-22 18:31", ["@A"])
        self.assertEqual(kho_chung._gop_tri_thuc(r, cu, moi, cu), moi)
        self.assertIsNone(kho_chung._gop_tri_thuc(r, moi, cu, cu))

    def test_chua_ro_sub_khong_vao_kho(self):
        import chuoi_89, kho_kenh, kiem_tich_xanh, loc_noi_dung
        k = lambda cid, sub: dict(cid=cid, handle="@" + cid, ten=cid, sub=sub, so_shorts_mau=60, mau=[], trung_vi_chung=5000)
        with patch.object(chuoi_89, "loc_so_bo", return_value=([k("a", None), k("b", 50_000), k("c", 500_000)], None)), patch.object(kiem_tich_xanh, "ket_qua", return_value={}), \
             patch.object(kho_kenh, "kenh_trong_app", return_value=set()), patch.object(loc_noi_dung, "ly_do", return_value=None), patch.object(kho_kenh, "doc_json", return_value={}), \
             patch.object(chuoi_89, "dung_chu_de", return_value="hai - fail"):
            self.assertEqual({x["cid"] for x in kho_kenh.kho()}, {"b"})
            self.assertEqual({x["cid"] for x in kho_kenh.kho(cho_soat=True)}, {"a", "c"})

    def test_tra_so_cu_ngay(self):
        import threading, time, web_do
        xong = threading.Event(); web_do._nho["_thu"] = (time.time() - 700, "cu")
        def ham(): xong.wait(5); return "moi"
        t0 = time.time(); self.assertEqual(web_do._nho_tam("_thu", 600, ham), "cu"); self.assertLess(time.time() - t0, 1)
        xong.set()
        for _ in range(50):
            if web_do._nho["_thu"][1] == "moi": break
            time.sleep(0.05)
        self.assertEqual(web_do._nho_tam("_thu", 600, ham), "moi")
        web_do._nho["_thu"] = (time.time() - 9999, "qua cu"); self.assertEqual(web_do._nho_tam("_thu", 600, lambda: "tinh lai"), "tinh lai")
        web_do._nho.pop("_thu")

    @unittest.skipUnless(shutil.which("node"), "can node")
    def test_ten_co_dau(self):
        ma = web_app.ten_js() + "const a=require('node:assert/strict');a.equal(vn('quân sự › quan doi chung'),'quân sự › quân đội chung');a.equal(vn('la'),'la');" \
             "a.equal(vnCau('Chủ đề = trẻ: gym: 18 nick, +1.48 fl/nick/ngày (chỉ 0.29 lần cả máy) — đủ'),'Chủ đề: trẻ: gym, 18 nick, +1.48 follow/nick/ngày (chỉ 0.29 lần cả máy)');" \
             "a.equal(vnCau('Chủ đề = hài: 84 nick, +1.32 fl/nick/ngày'),'Chủ đề: hài, 84 nick, +1.32 follow/nick/ngày');"
        ma += "a.equal(vnCau('Chủ đề = trẻ: gaming: 58 nick, +1.31'),'Chủ đề: trẻ: gaming, 58 nick, +1.31');a.equal(vnCau('Bài/ngày = ~2/ngay: ≥15 ngày TB +0.56'),'Bài/ngày: ~2/ngay, ≥15 ngày TB +0.56');"
        r = subprocess.run(["node", "-"], input=ma, encoding="utf-8", capture_output=True); self.assertEqual(r.returncode, 0, r.stderr[-600:])


if __name__ == "__main__": unittest.main()
