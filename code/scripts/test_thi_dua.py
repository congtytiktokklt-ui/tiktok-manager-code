"""Thi dua: nick xoa van tinh +0, doi kenh khong tre lai, thieu so thi khong cham, khong the tinh ngay chi 1 may co."""
import datetime as dt, os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import thi_dua as t

K = {"tu": "2027-01-01", "den": "2027-01-03", "pha": "dau"}


def may(ma, tang=1, n=60, view=100, bai=(90, 10), tb=None, qua=0, k=K, ngay=("2027-01-02", "2027-01-03")):
    return {"ma": ma, "luc": "2027-01-03 08:00", "ky": k, "fl": {d: {"1": [tang * n, n]} for d in ngay}, "nick": 100, "mat": 0, "qua": [[i, 1001, 5, "a"] for i in range(qua)],
            "view": dict.fromkeys(ngay, view), "bai": dict.fromkeys(ngay, list(bai)), "tb": tb or [2] * 7 + [1] * 7, "meo": []}


class Ky(unittest.TestCase):
    def test_ky(self):
        self.assertEqual(t.ky(dt.date(2026, 12, 29)), {"tu": "2026-12-22", "den": "2026-12-29", "pha": "thu"})
        self.assertEqual(t.ky(dt.date(2027, 1, 1))["pha"], "dau"); self.assertEqual(t.ky(dt.date(2027, 1, 31))["pha"], "dau")
        self.assertEqual(t.ky(dt.date(2027, 2, 9)), {"tu": "2027-01-01", "den": "2027-01-31", "pha": "xong"})


class SoTho(unittest.TestCase):
    FL = {"2026-12-31": {1: 0}, "2027-01-01": {1: 900, 2: 5, 3: 7, 4: 1}, "2027-01-02": {1: 950, 2: 5, 4: 9}, "2027-01-03": {1: 1100, 2: 6, 4: 9, 5: 3000}}
    SINH = {1: "2026-11-01", 2: "2026-12-30", 3: "2026-12-30", 4: "2026-12-30"}

    def test_tang_va_qua_moc(self):
        r = t.tinh_fl(self.FL, self.SINH, K, ban={4}, mat={3})
        self.assertEqual(r["fl"]["2027-01-02"], {"3": [50, 1], "0": [0, 2]})   # nick 3 bi xoa: van 1 luot nick-ngay, +0
        self.assertEqual(r["fl"]["2027-01-03"], {"3": [150, 1], "0": [1, 2]})
        self.assertEqual((r["qua"], r["nick"], r["mat"]), ([[1, 1100, 900]], 4, 1))   # nick 5 vao da 3.000 → khong tinh la qua moc; nick 4 da ban

    def test_cach_ngay(self):
        fl = {"2027-01-01": {1: 0}, "2027-01-03": {1: 10}}
        self.assertEqual(t.tinh_fl(fl, {1: "2026-12-30"}, K)["fl"], {"2027-01-03": {"0": [10, 2]}})   # mat 1 lan quet → chia 2 ngay
        self.assertEqual(t.tinh_fl({}, {}, K)["qua"], [])


class Cham(unittest.TestCase):
    def test_an_tron_va_chia_doi(self):
        g = t.gop([may("M1", 3, view=100, bai=(90, 10), qua=2), may("M2", 1, view=200, bai=(95, 5), tb=[3] * 7 + [1] * 7, qua=2)], ["M1", "M2"])
        self.assertEqual({x["ma"]: x["thang"] for x in g["mon"]}, {"fl": "M1", "k1": "", "tien": "M2", "view": "M2", "loi": "M2"})
        self.assertEqual((g["diem"], g["da_cham"], g["dan"]), ({"M1": 45, "M2": 55}, 100, "M2")); self.assertEqual(g["lat"]["may"], "M1")
        self.assertEqual([x["thang"] for x in g["ngay"]], ["M1", "M1"])

    def test_thieu_may_khong_cham(self):
        g = t.gop([may("M1"), None], ["M1", "M2"])
        self.assertEqual((g["thieu"], g["da_cham"], g["dan"], g["diem"]), (["M2"], 0, None, {"M1": 0, "M2": 0})); t.gop([None], ["M1"])

    def test_chi_ngay_chung(self):
        a, b = may("M1", 1), may("M2", 2, ngay=("2027-01-02",)); a["fl"]["2027-01-03"] = {"1": [99999, 60]}
        g = t.gop([a, b], ["M1", "M2"]); self.assertEqual(g["mon"][0]["so"], {"M1": 1, "M2": 2}); self.assertEqual(len(g["ngay"]), 1)

    def test_nhom_tuoi_le_khong_so(self):
        a, b = may("M1", 1), may("M2", 2)
        for d in a["fl"]: a["fl"][d]["3"] = [60000, 60]   # chi M1 co nick tren 30 ngay
        self.assertEqual(t.gop([a, b], ["M1", "M2"])["mon"][0]["thang"], "M2")

    def test_thieu_mot_mon(self):
        a, b = may("M1"), may("M2"); b["view"] = {}
        g = t.gop([a, b], ["M1", "M2"]); self.assertIsNone(g["mon"][3]["thang"]); self.assertEqual(g["da_cham"], 85)

    def test_nua_dem_lech_1_ngay(self):
        g = t.gop([may("M1"), may("M2", k={**K, "den": "2027-01-04"})], ["M1", "M2"]); self.assertEqual(g["thieu"], [])
        g = t.gop([may("M1"), may("M2", k={**K, "den": "2027-01-06"})], ["M1", "M2"]); self.assertEqual(g["thieu"], ["M1"])

    def test_ngay_dau_tran(self):
        k = {**K, "den": "2027-01-01"}; g = t.gop([may(m, k=k, ngay=()) for m in ("M1", "M2")], ["M1", "M2"])
        self.assertEqual(g["ngay"], []); self.assertIsNone(g["mon"][0]["thang"]); self.assertIsNone(g["mon"][1]["thang"])


if __name__ == "__main__": unittest.main()
