"""02/01/2027: nick chet tu chuyen folder, nick nghi chet tu doi kenh 1 lan; the chi len khi may lam khong duoc.
Kem: het luot tra YouTube khong bi bao nham la Gemini hong."""
import io, json, os, sqlite3, sys, tempfile, types, unittest, urllib.error
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import canh_ai, gemini_youtube as g, khoa_viec, nhom_thu, nick_chet as n


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); d = self.t.name
        os.makedirs(os.path.join(d, "data")); self.db = os.path.join(d, "x.db")
        c = sqlite3.connect(self.db)
        c.executescript("create table folders(id, name); create table profiles(id, folder_id, deleted_at); create table profile_schedules(profile_id, enabled);"
                        "insert into folders values(2,'Acc đang nuôi'),(4,'Acc tắt lịch'),(7,'Khác');"
                        "insert into profiles values(1,2,null),(2,2,null),(3,7,null),(4,2,'x');"
                        "insert into profile_schedules values(1,0),(2,1),(3,0),(4,0);"); c.commit(); c.close()
        self.ghi_bv({"nick": {"50": {}}})
        self.goi = []
        for k, v in {"DB": self.db, "DA": d, "LOG": os.path.join(d, "l.txt"), "TT_NGHI": os.path.join(d, "n.json"), "call": self.app}.items():
            p = mock.patch.object(n, k, v); p.start(); self.addCleanup(p.stop)
        for m, k, v in ((khoa_viec, "ai_giu", lambda *a, **k: []), (khoa_viec, "giu", lambda *a, **k: True), (khoa_viec, "tha", lambda *a: 1),
                        (nhom_thu, "tn_dang_chay", lambda: {60})):
            p = mock.patch.object(m, k, v); p.start(); self.addCleanup(p.stop)

    def ghi_bv(self, d): json.dump(d, open(os.path.join(self.t.name, "data", "nick_bao_ve.json"), "w"))

    def app(self, ten, a):
        self.goi.append((ten, a)); c = sqlite3.connect(self.db)
        c.executemany("update profiles set folder_id=? where id=?", [(a["folderId"], p) for p in a["profiles"]]); c.commit(); c.close()

    def test_chi_chuyen_nick_da_tat_lich_trong_folder_nuoi(self):
        self.assertEqual(n.chuyen_folder([1, 2, 3, 4]), ([2, 3, 4, 1], []))
        self.assertEqual(self.goi, [("profiles_move_folder", {"profiles": [1], "folderId": 4})])

    def test_app_loi_thi_de_luot_sau(self):
        with mock.patch.object(n, "call", side_effect=OSError("app dong")): self.assertEqual(n.chuyen_folder([1]), ([], [1]))

    def doi(self, ids, ma):
        chay = []
        def run(lenh, **k): chay.append(int(lenh[4])); return types.SimpleNamespace(returncode=ma, stdout="x", stderr="")
        with mock.patch.object(n.subprocess, "run", run): return n.doi_kenh_nghi([{"pid": p} for p in ids]), chay

    def test_doi_1_lan_bo_bao_ve_va_thi_nghiem(self):
        self.assertEqual(self.doi([50, 60, 11, 12, 13, 14], 0), (([11, 12, 13], []), [11, 12, 13]))
        self.assertEqual(self.doi([11, 12, 13], 0), (([], []), []))

    def test_hong_3_luot_moi_bao(self):
        for bao in ([], [], [11]): self.assertEqual(self.doi([11], 1)[0], ([], bao))

    def test_lich_con_tat_thi_bao_ngay_den_khi_bat(self):
        self.assertEqual(self.doi([1], 2)[0], ([], [1]))
        c = sqlite3.connect(self.db); c.execute("update profile_schedules set enabled=1 where profile_id=1"); c.commit(); c.close()
        self.assertEqual(self.doi([], 0)[0], ([], []))

    def test_mat_danh_sach_bao_ve_thi_khong_doi(self):
        os.remove(os.path.join(self.t.name, "data", "nick_bao_ve.json"))
        self.assertEqual(self.doi([11], 0), (([], []), []))

    def test_youtube_het_luot_ngung_goi_va_khong_bao_gemini(self):
        dem, log = [], []
        def mo(*a, **k): raise urllib.error.HTTPError("u", 403, "x", {}, io.BytesIO(b'{"error":{"errors":[{"reason":"quotaExceeded"}]}}'))
        with mock.patch.object(g.urllib.request, "urlopen", mo), mock.patch.object(g, "_cong_quota_yt", dem.append), mock.patch.object(g, "_ghi_log", log.append), \
             mock.patch.object(g, "yt_quota_con", lambda: {"con": 5}), mock.patch.object(g.cau_hinh_ai, "lay_khoa", lambda: {"youtube_api_key": "k"}):
            self.assertIsNone(g._yt_get("videos", {}))
        self.assertEqual(dem, [g.TRAN_QUOTA_YT])
        os.makedirs(os.path.join(self.t.name, "data", "gemini_yt"))
        def ghi(nguon):
            with open(os.path.join(self.t.name, "data", "gemini_yt", "log.jsonl"), "w") as f:
                for _ in range(30): f.write(json.dumps({"luc": "2999-01-01T00:00:00", "nguon": nguon, "viec": "videos", "ok": False, "loi": "HTTP 403"}) + "\n")
        with mock.patch.object(canh_ai, "DA", self.t.name):
            ghi("youtube_api"); self.assertEqual(canh_ai.gemini_hong(), [])
            ghi("gemini"); self.assertEqual(len(canh_ai.gemini_hong()), 1)


if __name__ == "__main__": unittest.main()
