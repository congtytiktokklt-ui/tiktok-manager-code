"""py -X utf8 scripts/test_co_trung_chi_dinh.py — 30/12: thieu co 'trung' = chua ro; kenh chi dinh cho nick bao ve. Khong dung app."""
import json, os, sqlite3, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doi_kenh_1nick as d1, doi_kenh_het_video as hv, hieu_qua_kenh as hq, kenh_con_video as kc, tai_san as ts


class T(unittest.TestCase):
    def test_pt_trung(self):
        self.assertEqual(hq.pt_trung([{"trung": True}, {"trung": False}, {"trung": None}, {}]), 50.0)
        self.assertIsNone(hq.pt_trung([{"trung": None}]))

    def test_danh_sach_chi_dinh(self):
        c = sqlite3.connect(":memory:")
        c.executescript("create table folders(id,name); create table profiles(id,folder_id,deleted_at); create table profile_schedules(profile_id,enabled,video_source);"
                        "create table channel_videos(profile_id,auto,source,status); insert into folders values(1,'Acc đang nuôi');")
        for p, n in {1: 4, 2: 5, 3: 2, 4: 3, 5: 1}.items():
            c.execute("insert into profiles values(?,1,null)", (p,)); c.execute("insert into profile_schedules values(?,1,'youtube')", (p,))
            c.executemany("insert into channel_videos values(?,0,'youtube','pending')", [(p,)] * n)
        cd = {"1": {"handle": "@a"}, "2": {"handle": "@b"}, "4": {"handle": "@c", "xong": "x"}}
        jl = lambda f, m=None: cd if f == hv.CHI_DINH else {"nick": {"1": 1, "2": 1, "3": 1, "4": 1}}
        with mock.patch.object(hv.db_app, "ket_noi", lambda: c), mock.patch.object(hv.ss, "acc_da_ban", lambda c: set()), mock.patch.object(hv.ss, "acc_beta", lambda c: set()), \
             mock.patch.object(hv, "tn_dang_chay", lambda: set()), mock.patch.object(hv, "jl", jl), mock.patch.object(ts, "cua_minh", lambda: {}):
            ra, bo = hv.danh_sach()
        self.assertEqual([(x["pid"], x.get("chi_dinh")) for x in ra], [(5, None), (1, "@a")])   # 2 con du 5, 4 da doi xong → nhu nick bao ve thuong
        self.assertEqual({x["pid"] for x in bo}, {3, 4})

    def test_kenh_nick_khac_dang_dung(self):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "data")); json.dump({"1": {"handle": "@Aa"}, "2": {"handle": "@Bb"}}, open(os.path.join(t, "data", "kenh_chi_dinh.json"), "w"))
            c = sqlite3.connect(":memory:"); c.executescript("create table profiles(id,deleted_at); create table profile_schedules(profile_id,youtube_url);"
                                                             "insert into profiles values(9,null); insert into profile_schedules values(9,'https://www.youtube.com/@aa/shorts');")
            with mock.patch.object(d1, "DA", t), mock.patch.object(d1.db_app, "ket_noi", lambda: c), mock.patch.object(d1.kho_kenh, "doc_json", lambda *a: {}):
                self.assertEqual(d1.chi_dinh("@Aa"), []); self.assertEqual(d1.chi_dinh("@bb")[0]["handle"], "@Bb"); self.assertEqual(d1.chi_dinh("@cc"), [])


class TepSan(unittest.TestCase):
    """01/01: nick dang tu tep tai san, dong 'pending' cua video da dang khong duoc tinh la con video."""
    def setUp(self):
        self.c = sqlite3.connect(":memory:")
        self.c.executescript("create table profiles(id,folder_id,deleted_at); create table profile_schedules(profile_id,enabled,youtube_url);"
                             "insert into profiles values(1,1,null),(2,1,null),(3,1,null); insert into profile_schedules values(1,1,'k1'),(2,1,'k2'),(3,1,'moi');")
    def test_tep_san_can(self):
        with mock.patch.object(ts, "cua_minh", lambda: {1: "k1", 2: "k2", 3: "cu"}), mock.patch.object(ts, "doc", lambda *a: {}), mock.patch.object(ts, "con_that", lambda p, so=None: {1: 3, 2: 21, 3: 0}[p]):
            self.assertEqual(hv.tep_san_can(self.c, set()), [(1, 1, 3)]); self.assertEqual(hv.tep_san_can(self.c, {1}), [])
            self.assertEqual(kc.dem_tep_san(self.c, 1, 52), (3, 9)); self.assertEqual(kc.dem_tep_san(self.c, 3, 52), (52, 9))
    def test_bao_ve_can_chon_kenh(self):
        with mock.patch.dict(os.environ), mock.patch.object(ts.tt, "dat", lambda p, cfg, **k: self.assertEqual(os.environ["CHO_DOI_KENH_NICK_NGON"], "7")):
            os.environ.pop("CHO_DOI_KENH_NICK_NGON", None); ts.ve_youtube(7, {}, "short"); self.assertNotIn("CHO_DOI_KENH_NICK_NGON", os.environ)


if __name__ == "__main__": unittest.main()
