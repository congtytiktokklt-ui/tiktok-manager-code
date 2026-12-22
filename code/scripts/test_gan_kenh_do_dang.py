"""Kiem 22/12: luot gan kenh bi cat giua chung phai duoc lam not. Du lieu gia, khong goi app."""
import os, tempfile, time, unittest

import gan_kenh_moi as g
import nick_moi as nm


def muc(pid, h): return {"pid": pid, "handle": h, "kenh": f"https://www.youtube.com/{h}"}


class KiemDoDang(unittest.TestCase):
    def test_tim_luot_do_dang(self):
        with tempfile.TemporaryDirectory() as goc:
            def tao(ten, *teps):
                os.makedirs(os.path.join(goc, ten))
                for t in teps: open(os.path.join(goc, ten, t), "w").close()
            tao("a_thu", "ke_hoach.json")
            tao("b_cat", "ke_hoach.json", "trang_thai.json")
            tao("c_xong", "ke_hoach.json", "trang_thai.json", "ket_qua.json")
            tao("d_cu", "ke_hoach.json", "trang_thai.json")
            cu = time.time() - 40 * 3600; os.utime(os.path.join(goc, "d_cu", "trang_thai.json"), (cu, cu))
            self.assertEqual([os.path.basename(x) for x in g.luot_do_dang(goc=goc)], ["b_cat"])

    def test_loc_ke_hoach_cu(self):
        gan = [muc(1, "@A"), muc(2, "@B"), muc(3, "@C"), muc(4, "@D"), muc(5, "@Czystości")]
        lich = {1: "https://www.youtube.com/@a", 2: "https://www.youtube.com/@Khac", 9: "https://www.youtube.com/@C/shorts",
                5: "https://www.youtube.com/@Czysto%C5%9Bci"}
        con, bo = g.loc_ke_hoach_cu(gan, lich, {1, 2, 3, 5})
        self.assertEqual([x["pid"] for x in con], [1, 5])
        self.assertEqual(set(bo), {2, 3, 4})

    def test_nhan_ket_qua(self):
        tt = {str(p): {"trang_thai": "dang_nhap_ok"} for p in (1, 2, 3, 4)}
        n = nm.nhan_ket_qua(tt, {"hen_bat": [1], "de_tat": {"2": ["it video"]}, "bo": {"3": "đã có kênh", "4": "chưa đăng nhập"}, "bat": [99]})
        self.assertEqual(n, {1, 2, 3}); self.assertTrue(tt["1"]["hen_bat"])
        self.assertEqual([tt[k]["trang_thai"] for k in "1234"], ["xong_bat_lich", "gan_kenh_canh_bao", "xong_bat_lich", "dang_nhap_ok"])


if __name__ == "__main__": unittest.main()
