import datetime as dt, unittest
import khoi_dong_lai as K

LUC = dt.datetime(2026, 12, 29, 12, 0).timestamp()
IM = dict(phut=61, hong=10, slot=20)


class T(unittest.TestCase):
    def test_hai_lan_khong_tra_loi(self):
        d = {}
        self.assertEqual(K.ly_do(d, LUC, "khong_ro", False, None), "")
        self.assertTrue(K.ly_do(d, LUC + 300, "khong_ro", False, None))

    def test_hai_lan_khong_lien(self):
        d = {}
        K.ly_do(d, LUC, "khong_ro", False, None)
        self.assertEqual(K.ly_do(d, LUC + 3600, "khong_ro", False, None), "")

    def test_60_phut_khong_bai(self):
        self.assertTrue(K.ly_do({}, LUC, "ok", False, IM))
        self.assertEqual(K.ly_do({}, LUC, "ok", False, dict(IM, phut=59)), "")
        self.assertEqual(K.ly_do({}, LUC, "ok", False, dict(phut=90, hong=0, slot=2)), "")

    def test_chan(self):
        self.assertEqual(K.ly_do({}, LUC, "ok", True, IM), "")
        self.assertEqual(K.ly_do({}, LUC, "het", False, IM), "")
        self.assertEqual(K.ly_do({"im_den": LUC + 60}, LUC, "ok", False, IM), "")
        self.assertEqual(K.ly_do({}, dt.datetime(2026, 12, 29, 4, 20).timestamp(), "ok", False, IM), "")
        self.assertEqual(K.ly_do({"kd_lan": [LUC - 3600]}, LUC, "ok", False, IM), "")
        self.assertEqual(K.ly_do({"kd_lan": [LUC - 9 * 3600, LUC - 6 * 3600, LUC - 3 * 3600]}, LUC, "ok", False, IM), "")


if __name__ == "__main__":
    unittest.main()
