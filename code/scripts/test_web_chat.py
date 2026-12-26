"""Thu chat dong thoi bang luong gia, khong goi AI hay dung so chat that."""
from concurrent.futures import ThreadPoolExecutor
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from unittest.mock import patch, Mock

import web_chat as w


class ThuChat(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory()
        self.addCleanup(tam.cleanup)
        self.tam = tam.name
        self.enterContext(patch.multiple(w, THU=tam.name, _chay={}, _cuoc={}, _doi={}, _bi_dung=set()))
        self.enterContext(patch.object(w, "tim_claude", return_value="claude"))
        self.enterContext(patch.object(w, "trang_thai_dang_nhap", return_value={"dang_nhap": True}))
        self.enterContext(patch.object(w, "loi_dan", return_value="thu"))

    def test_anh(self):
        import io
        from PIL import Image
        b = io.BytesIO(); im = Image.new("RGB", (3000, 1000)); ex = im.getexif(); ex[274] = 6; im.save(b, "JPEG", exif=ex)
        ten = w.luu_anh(b.getvalue()); ra = Image.open(io.BytesIO(w.doc_anh(ten)))
        self.assertEqual((ra.height, len(ra.getexif())), (2000, 0))   # xoay dung chieu, thu nho, bo thong tin chup
        with self.assertRaises(ValueError): w.luu_anh(b"khong phai anh")
        for xau in ("../x.json", "..\\x.jpg", "", ten + "/..", "a" * 12 + ".png"): self.assertIsNone(w.doc_anh(xau))
        with patch.object(w.threading, "Thread"), patch.object(w.subprocess, "Popen", return_value=Mock()) as mo:
            cid = w.gui(None, "", "haiku", "low", [ten, "../x.jpg"])[0]
            self.assertIn(os.path.join(self.tam, "anh", ten), mo.call_args[0][0][2]); self.assertNotIn("../x", mo.call_args[0][0][2])
            self.assertEqual((w._cuoc[cid]["tin"][0]["anh"], w._cuoc[cid]["tieu_de"]), ([ten], "Ảnh"))
        with patch.object(w.threading, "Thread") as th:      # 26/12: Gemini xem duoc anh
            w.gui(None, "xem", "gemini", "low", [ten]); self.assertEqual(th.call_args.kwargs["args"][3], [ten])
        self.assertIsNone(w.gui(None, "", "haiku")[0])

    def test_nguoi_la_khong_gui_duoc_anh(self):
        import http.client, web_bang
        sv = web_bang.ThreadingHTTPServer(("127.0.0.1", 0), web_bang.XuLy); self.addCleanup(sv.server_close); self.addCleanup(sv.shutdown)
        threading.Thread(target=sv.serve_forever, daemon=True).start()
        def goi(cach, duong, than=None, **h):
            k = http.client.HTTPConnection("127.0.0.1", sv.server_address[1], timeout=20)
            try: k.request(cach, duong, than, h); return k.getresponse().status
            finally: k.close()
        la = {"Cf-Connecting-Ip": "1.2.3.4"}
        self.assertEqual(goi("POST", "/chat/api/anh", b"x" * 100, **la), 403); self.assertIn(goi("GET", "/chat/anh/" + "a" * 12 + ".jpg", **la), (303, 403))
        for duong, h in (("/chat/api/anh", la), ("/chat/api/gui", {})):   # tep to: nguoi la va duong khac deu bi chan truoc khi doc
            try: self.assertEqual(goi("POST", duong, b"x" * 70000, **h), 413)
            except ConnectionError: pass
        self.assertEqual(goi("POST", "/chat/api/anh", b"x" * 70000), 200); self.assertFalse(os.path.exists(os.path.join(self.tam, "anh")))

    def test_gemini_dung_chung_dong_co(self):
        import web_chat_gemini as wg
        def gia(ls, hoi, viet, dang):
            viet(buoc="Đo kênh", cong_cu="Đo kênh"); viet(chu="dở"); cho.wait(5); return ("⏹ Đã dừng theo yêu cầu.", True) if dang["dung"] else ("xong", False)
        for bam in (False, True):
            cho = threading.Event()
            with patch.object(wg, "tra_loi_chung", side_effect=gia), patch.object(wg, "_giet", side_effect=lambda p: cho.set()):
                cid = w.gui(None, "x", "gemini")[0]
                for _ in range(200):
                    if w.tra_cuoc(cid)["tin"][1].get("chu") == "dở": break
                    time.sleep(.01)
                self.assertEqual(w.tra_cuoc(cid)["tin"][1]["cong_cu"], ["Đo kênh"])
                if bam: self.assertEqual(w.dung(cid), "ok")
                else: cho.set()
                for _ in range(200):
                    if not w.tra_cuoc(cid)["dang_chay"]: break
                    time.sleep(.01)
            m = w.tra_cuoc(cid)["tin"][1]; self.assertEqual((m["loi"], m["xong"]), (bam, True)); self.assertIn("dừng" if bam else "xong", m["chu"])

    def test_6_cuoc(self):
        with patch.object(w.threading, "Thread"):
            ds = [w.gui(None, str(i), "gemini")[0] for i in range(6)]
            self.assertEqual(list(w._chay), ds[:4])
            self.assertEqual(w.tra_cuoc(ds[4])["vi_tri"], 1)
            self.assertEqual(w.tra_cuoc(ds[5])["vi_tri"], 2)
            self.assertEqual(sum(bool(c["vi_tri"]) for c in w.danh_sach()), 2)
            self.assertEqual(w.dung(ds[4], bo_cho=True), "ok")
            self.assertEqual(w.tra_cuoc(ds[5])["vi_tri"], 1)
            w.gui(ds[0], "sau", "gemini")
            w._cuoc[ds[0]]["tin"][-1]["xong"] = True
            w._ket_thuc(ds[0])
            self.assertIn(ds[5], w._chay)
            self.assertEqual(w.tra_cuoc(ds[0])["vi_tri"], 1)
            w._ket_thuc(ds[1])
            self.assertEqual(w.tra_cuoc(ds[0])["tin"][-2]["chu"], "sau")
            self.assertNotIn(ds[4], w._chay)
            self.assertFalse(w._doi)

    def test_khoi_dong_loi_van_nhuong_cho(self):
        with patch.object(w.threading, "Thread"), patch.object(w, "TOI_DA_CHAY", 1):
            a = w.gui(None, "tin 1", "gemini")[0]
            b = w.gui(None, "tin 2", "sonnet")[0]
            c = w.gui(None, "tin 3", "gemini")[0]
            with patch.object(w.subprocess, "Popen", side_effect=OSError("thu loi")):
                w._ket_thuc(a)
            self.assertTrue(w.tra_cuoc(b)["tin"][-1]["loi"])
            self.assertEqual(list(w._chay), [c])

    def test_han_muc_khong_ghi_de_tin_moi(self):
        import han_muc_claude as hm
        m = dict(ai="ai", luc=10, xong=True)
        cu = dict(id="abc", tin=[m])
        w._ghi(dict(id="abc", tin=[m, dict(ai="ban", luc=11, chu="mới")]))
        with patch.object(hm, "lay", return_value={}), patch.object(hm, "muc_5h", return_value=(15, 1)):
            w._ton_luot(cu, m, Mock(), [(10, 1)])
        kq = w.doc("abc")["tin"]
        self.assertEqual(kq[0]["ton"], 5)
        self.assertEqual(kq[1]["chu"], "mới")

    def test_12_cuoc_song_song(self):
        cong = threading.Event()
        def gia_lap(cid, chu, ls_cu, *_):
            cong.wait(5)
            with w._khoa:
                c = w._cuoc[cid]
                c["tin"][-1].update(chu="xong "+chu, xong=True)
                w._ghi(c)
            w._ket_thuc(cid)
        with patch.object(w, "_chay_gemini", gia_lap):
            with ThreadPoolExecutor(12) as nhom:
                ds = list(nhom.map(lambda i: w.gui(None, str(i), "gemini")[0], range(12)))
            self.assertEqual((len(w._chay), len(w._doi)), (4, 8))
            cong.set()
            het = time.time()+8
            while time.time() < het and (w._chay or w._doi):
                time.sleep(.05)
            self.assertFalse(w._chay or w._doi)
            for i, cid in enumerate(ds):
                self.assertEqual(w.tra_cuoc(cid)["tin"][-1]["chu"], "xong "+str(i))

    @unittest.skipUnless(sys.platform == "win32", "Khoa Windows")
    def test_4_tien_trinh_giu_cung_tep(self):
        tep = os.path.join(self.tam, "khoa.json")
        lenh = "import sys,khoa_viec as k;k.TEP=sys.argv[1];print(int(k.giu(sys.argv[2],'thu',file=['a.py'])))"
        ds = [subprocess.Popen([sys.executable, "-X", "utf8", "-c", lenh, tep, str(i)],
              cwd=os.path.dirname(w.__file__), stdout=subprocess.PIPE) for i in range(4)]
        kq = [int(p.communicate(timeout=20)[0].splitlines()[-1]) for p in ds]
        self.assertEqual(sum(kq), 1)
        with open(tep, encoding="utf8") as f:
            self.assertEqual(len(json.load(f)), 1)


if __name__ == "__main__":
    unittest.main()
