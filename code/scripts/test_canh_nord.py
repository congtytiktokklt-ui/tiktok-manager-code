import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canh_nord as cn

LOI = "Kiểm tra phiên: connect error: client error (Connect): tunnel error: proxy authorization required"


class T(unittest.TestCase):
    def test_acc_chet(self):
        l = [("Acc 1", 9, "success", None)] + [("Acc 1", i, "failed", LOI) for i in range(5)] + [("Acc 2", 7, "success", None)]
        self.assertEqual(cn.tinh(l), {"Acc 1": 5, "Acc 2": 0})

    def test_dang_lai_duoc_thi_ve_0(self):
        self.assertEqual(cn.tinh([("A", i, "failed", LOI) for i in range(9)] + [("A", 1, "success", None)]), {"A": 0})

    def test_mot_nick_loi_nhieu_lan_va_loi_khac_khong_tinh(self):
        self.assertEqual(cn.tinh([("A", 1, "failed", LOI)] * 6 + [("A", 2, "failed", "Không thể tải video")]), {"A": 1})


if __name__ == "__main__": unittest.main()
