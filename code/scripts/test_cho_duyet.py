"""Kiem han viec theo doi (22/12): py -X utf8 scripts/test_cho_duyet.py"""
import datetime as dt, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cho_duyet as cd

NAY = dt.date(2026, 12, 22)


class T(unittest.TestCase):
    def ma(self, d): return [x[0] for x in cd.qua_han(d, NAY)]

    def test_han(self):
        t = {"loai": "theo_doi"}
        self.assertEqual(self.ma({"cu": {**t, "tu_ngay": "06/12"}, "moi": {**t, "tu_ngay": "2026-12-22"},
                                  "hen": {**t, "tu_ngay": "2026-12-01", "han": "2026-12-27"}, "du3": {**t, "tu_ngay": "2026-12-19"},
                                  "mu": {**t}, "q": {"loai": "quyet", "tu_ngay": "2026-12-01"}}), ["mu", "cu", "du3"])

    def test_them_giu_ngay_va_gia_han(self):
        cu = cd.TEP, sys.argv
        with tempfile.TemporaryDirectory() as tm:
            try:
                cd.TEP = os.path.join(tm, "c.json")
                cd.ghi({"a": {"viec": "x", "tu_ngay": "2026-12-01", "loai": "theo_doi"}})
                sys.argv = ["x", "them", "a", "y", "z", "--theo-doi", "--han=2026-12-30"]; self.assertEqual(cd.xu_ly(), 0)
                self.assertEqual((cd.doc()["a"]["tu_ngay"], cd.doc()["a"]["han"], cd.doc()["a"]["viec"]), ("2026-12-01", "2026-12-30", "y"))
                sys.argv = ["x", "han", "a", "2026-12-31", "cho so"]; self.assertEqual(cd.xu_ly(), 0)
                self.assertEqual(cd.doc()["a"]["han"], "2026-12-31")
                sys.argv = ["x", "han", "a", "bay", "cho so"]; self.assertEqual(cd.xu_ly(), 2)
            finally: cd.TEP, sys.argv = cu

    def test_gan_ten(self):
        cu = cd.ten_nick
        try:
            cd.ten_nick = lambda ps: {p: f"a{p}" for p in ps if p != 9}
            self.assertRegex(cd.gan_ten("#29 hỏng, #299 lỗi, #29 lại, #9 lạ"), r"^#29 \(\S* ?@a29\) hỏng, #299 \(\S* ?@a299\) lỗi, #29 lại, #9 lạ$")
            self.assertEqual(cd.gan_ten("#5 (M1 @x) ok"), "#5 (M1 @x) ok")
            self.assertEqual(cd.gan_ten("#1 #2 #3 #4 #5"), "#1 #2 #3 #4 #5")
        finally: cd.ten_nick = cu


if __name__ == "__main__": unittest.main()
