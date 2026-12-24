"""25/12: tai san (app tat, dai proxy hong), don rac gom ban sao luu cu + hoan tac. Khong dung app, khong dung data that.
    py -X utf8 scripts/test_toi_uu_2512.py"""
import json, os, sys, tempfile, time, unittest, urllib.error
from unittest import mock
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import don_rac, tai_truoc as tt


class TaiSan(unittest.TestCase):
    def test_app_tat(self):
        self.assertTrue(tt.app_tat(urllib.error.URLError(ConnectionRefusedError(10061, "refused"))))
        self.assertTrue(tt.app_tat(RuntimeError("Không nối được Tiktok Manager. Hãy mở app rồi chạy lại.")))
        self.assertFalse(tt.app_tat(urllib.error.URLError(TimeoutError())))
        self.assertFalse(tt.app_tat(RuntimeError("nick khong co lich")))

    def _chon(self, rieng, khac, thu_tu=False):
        ds = [f"http://u:p@10.1.0.{i}:80" for i in range(5)] + [f"http://u:p@10.2.0.{i}:80" for i in range(5)]
        with tempfile.TemporaryDirectory() as d:
            for v, x in (("tai_san", rieng), ("video_hot", khac)):
                os.makedirs(os.path.join(d, "data", v))
                with open(os.path.join(d, "data", v, "suc_khoe_proxy.json"), "w", encoding="utf-8") as f: json.dump(x, f)
            with mock.patch.multiple(tt, DA=d, PX=os.path.join(d, "data", "tai_san", "suc_khoe_proxy.json"), hoi=lambda *a: [("ytextract_proxy_list", "\n".join(ds))]), \
                    mock.patch.object(tt.random, "random", return_value=.5):
                ra = [p.split("@")[1] for p in tt.proxy_dung()]
                return ra if thu_tu else {x[:4] for x in ra}

    def test_muon_so_viec_khac(self):
        self.assertEqual(self._chon({}, {"10.2.0.1:80": {"ok": 0, "hong": 39}}), {"10.1"})

    def test_so_rieng_thang(self):   # viec nay tu tai duoc → khong nghe so cu cua viec khac
        self.assertEqual(self._chon({"10.2.0.1:80": {"ok": 9, "hong": 1}}, {"10.2.0.1:80": {"ok": 0, "hong": 39}}), {"10.1", "10.2"})

    def test_hong_het_van_con_proxy(self):
        x = {"10.1.0.1:80": {"ok": 0, "hong": 20}, "10.2.0.1:80": {"ok": 0, "hong": 20}}
        self.assertEqual(self._chon({}, x), {"10.1", "10.2"})


class DiemTungProxy(TaiSan):
    def test_proxy_tot_cua_viec_khac_len_dau(self):
        self.assertEqual(self._chon({}, {"10.1.0.3:80": {"ok": 27, "hong": 13}, "10.1.0.1:80": {"ok": 0, "hong": 3}}, True)[0], "10.1.0.3:80")

    def test_viec_khac_vua_bi_chan_thi_nghi(self):
        self.assertNotIn("10.1.0.3:80", self._chon({}, {"10.1.0.3:80": {"ok": 27, "hong": 13, "nghi_toi": time.time() + 600}}, True))


class DonRac(unittest.TestCase):
    def test_sao_luu_cu(self):
        with tempfile.TemporaryDirectory() as d:
            cu = time.time() - 30 * 86400
            def tao(r, luc):
                p = os.path.join(d, r); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").close(); os.utime(p, (luc, luc)); os.utime(os.path.dirname(p), (luc, luc))
            for r in ("sao_luu_0101/a.txt", "sao_luu/cu_0101/a.txt", "sao_luu_code/x.zip", "sao_luu_0101_mail/a.txt", "sao_luu/that.db", "sao_luu/con_dung/a.txt", "khac/a.txt"): tao(r, cu)
            tao("sao_luu/moi/a.txt", time.time())
            with mock.patch.object(don_rac, "DATA", d): ra = don_rac.sao_luu_cu(14, "doc con_dung")
            self.assertEqual({x.replace("\\", "/") for x in ra}, {"sao_luu_0101", "sao_luu/cu_0101", "sao_luu_code/x.zip"})


if __name__ == "__main__": unittest.main()
