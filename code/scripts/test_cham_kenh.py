"""28/12: cham kenh nguon — thieu so thi khong gac, moi chu de lon luon con kenh, nhan ngach sai dinh dang thi bo."""
import datetime as dt, os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cham_kenh as c, lua_chu_de as l

M = {"ten": ["log view"], "tb": [4.0], "lech": [1.0], "w": {"log view": 1.0}, "moc": [-.5, 0, .5], "ngach": {"tot": {"diem": .6}}}
X = lambda v, nho="?": {"giay": 15, "view": v, "moi": "2026-12-20", "nho": nho, "dang": "that"}  # noqa: E731


class T(unittest.TestCase):
    def test_cham(self):
        h = dt.date(2026, 12, 28); f = lambda x, k={"sub": 5000}: c.cham(k, M, x, h)  # noqa: E731
        self.assertEqual([f(X(v))["hang"] for v in (1e3, 9e3, 2e4, 1e5)], ["D", "C", "B", "A"]); self.assertEqual(f(X(1e4, "tot"))["hang"], "A")
        self.assertIsNone(f(None)); self.assertIsNone(f({**X(1), "moi": None})); self.assertIsNone(f(X(1e4), {"sub": None}))

    def test_gac(self):
        ds = [{"cid": f"a{i}", "chu_de_lon": "to", "sub": 9000} for i in range(20)] + [{"cid": f"b{i}", "chu_de_lon": "be", "sub": 9000} for i in range(3)] + [
            {"cid": "moi", "chu_de_lon": "to", "sub": 9000}, {"cid": "chon", "chu_de_lon": "to", "sub": 9000, "nguoi_chon": 1}]
        kn = {k["cid"]: X(1e5 if k["cid"] in ("a1", "a2") else 100) for k in ds if k["cid"] != "moi"}
        with patch.object(c, "_doc", side_effect=lambda t, m: M if t == "mo_hinh.json" else kn): r = {k["cid"] for k in c.gac(ds)}
        self.assertTrue({"a1", "a2", "moi", "chon", "b0", "b1", "b2"} <= r); self.assertLess(len(r), len(ds)); self.assertGreaterEqual(sum(x[0] == "a" for x in r), c.GIU_IT - 1)
        with patch.object(c, "_doc", side_effect=lambda t, m: m): self.assertEqual(c.gac(ds), ds)

    def test_nhan_va_thu_tu(self):
        with patch.object(c, "_doc", return_value=[["L", "n0"], ["L", "n1"]]):
            r = c.doc_nhan([{"i": 0, "ma": 1, "dang": "that"}, {"i": 1, "ma": 9}, {"i": "x"}, {"i": 2, "ma": -1, "moi": "chess"}, {"i": 7, "ma": 0}], 3)
        self.assertEqual((r[0]["nho"], sorted(r), r[2]["moi_ten"]), ("n1", [0, 2], "chess"))
        t = lambda d: l.thu_tu({"cham": {"diem": d}} if d is not None else {}, {})  # noqa: E731
        self.assertLess(t(.5), t(None)); self.assertLess(t(None), t(-.5))


if __name__ == "__main__": unittest.main()
