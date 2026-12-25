# -*- coding: utf-8 -*-
"""Test hashtag_do + cham thi nghiem theo chi so da hen (25/12/2026)."""
import datetime as dt, os, sqlite3, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hashtag_do as h, so_thi_nghiem as s, web_do as w

D = dt.date


class T(unittest.TestCase):
    def test_ngay_le(self):
        n = {x["ma"]: x["ngay"] for x in h.su_kien(2027)}
        self.assertEqual((n["ta_on"], n["me"], n["cha"], n["tuong_niem"]), (D(2027, 11, 25), D(2027, 5, 9), D(2027, 6, 20), D(2027, 5, 31)))
        self.assertTrue(h.dung_mua(h.dip("nam_moi", D(2026, 12, 30)), D(2026, 12, 30)))   # qua nam
        self.assertFalse(h.dung_mua(h.dip("halloween", D(2026, 12, 10)), D(2026, 12, 10)))

    def test_so_trong_cung_nick(self):
        # nick manh/yeu khac nhau, tag luon cao hon 1 don vi log
        by = {p: [{"log": p + (i % 2) + i * 1e-3, "ngay": D(2026, 12, 10), "tag": ["x"] if i % 2 else []} for i in range(8)] for p in range(12)}
        r = h.so(by, lambda x: "x" in x["tag"])
        self.assertEqual((r["nick"], r["bai"]), (12, 48)); self.assertAlmostEqual(r["l"], 1, delta=.02)

    def test_gop_hai_may_trai_nhau_thi_chua_ro(self):
        x = lambda l: {"ngay": "2026-12-25", "bai": 1, "nick": 1, "loai": [{"ten": "a", "bai": 99, "nick": 50, "l": l, "se": .02}]}  # noqa: E731
        self.assertEqual(h.gop([x(.4), x(.3)])["loai"][0]["muc"], "ro"); self.assertEqual(h.gop([x(.4), x(-.1)])["loai"][0]["muc"], "")
        self.assertEqual(h.gop([None]), {})

    def test_hang_cho(self):
        c = sqlite3.connect(":memory:"); c.executescript("create table profile_schedules(profile_id,time_slots,enabled,video_source); create table channel_videos(id,profile_id,title,status,source,auto,sort_seq,published_at);")
        c.execute("insert into profile_schedules values(1,'[\"08:00\"]',1,'youtube')")
        for i, t in enumerate(["halloween cake"] + ["a"] * 5 + ["Happy New Year"] + ["b"] * 30 + ["halloween 2"]): c.execute("insert into channel_videos values(?,1,?,'pending','youtube',0,?,'')", (i, t, i))
        r = h.hang_cho(D(2026, 12, 25), c)
        self.assertEqual(r["trai_mua"], [{"ten": "Halloween", "bai": 1, "nick": 1}])   # nam moi roi dung 31/12, halloween 2 con xa
        self.assertEqual([x["ma"] for x in r["sap_toi"]][:2], ["noel", "nam_moi"])

    def test_ty_le_hong(self):
        c = sqlite3.connect(":memory:"); c.execute("create table post_history(profile_id,result,posted_at)")
        T, C = list(range(1, 17)), list(range(21, 37))
        for p in T + C:
            for i in range(4): c.execute("insert into post_history values(?,?,'2026-12-24T05:00:00.000Z')", (p, "failed" if p > 20 and i < 1 + p % 2 else "success"))
            c.execute("insert into post_history values(?,'failed','2026-12-20T05:00:00.000Z')", (p,))   # truoc thi nghiem: khong tinh
        t = {"T": T, "C": C, "vao": {}, "bat_dau": "2026-12-23", "luc": "2026-12-23 12:00:00", "ngay_so": "2026-12-30", "chinh": "hong"}
        r = s.so_chinh(t, w, {}, {}, s.bai_dang(t, c))
        self.assertEqual((r["T"], r["C"], r["mT"], r["nC"]), (0.0, 37.5, 64, 16)); self.assertGreater(r["t"] or 0, 1.96)   # it hong hon = tot hon
        self.assertEqual(s.thieu_chinh(r), [])


if __name__ == "__main__": unittest.main()
