"""01/01/2027 Khoa loi lap: nap them kenh lam nick dang tu tep san bi lat ve YouTube (#500 M1, ca M2). App GIA, DB GIA, khong dung app that.
   py -X utf8 scripts/test_nap_tep_san.py"""
import json, os, sqlite3, sys, tempfile, unittest
from pathlib import Path
from unittest import mock
S = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [S, os.path.dirname(S)]
import nap_dung as nd
from tool_profile import bao_ve_kenh as bv
COT = {"youtubeUrl": "youtube_url", "folderPath": "folder_path", "videoSource": "video_source", "contentType": "content_type", "postOrder": "post_order", "timeSlots": "time_slots"}


class Khoa(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(t.cleanup); self.db = Path(t.name) / "p.db"; self.goi = []; self.nap_loi = False
        c = sqlite3.connect(self.db)
        c.execute("create table profile_schedules(profile_id,youtube_url,folder_path,video_source,content_type,split_enabled,split_random_one,post_order,time_slots)")
        c.execute("create table channel_videos(profile_id,video_type,auto,status)")
        for p, n in ((500, "local"), (501, "local"), (7, "youtube")): c.execute("insert into profile_schedules values(?,?,?,?,?,0,0,'popular','[\"07:00\"]')", (p, "kenh", "D:/tep" if n == "local" else "", n, "both"))
        c.commit(); c.close()
        bao_ve = Path(t.name) / "bv.json"; bao_ve.write_text(json.dumps({"nick": {"500": {"ly_do": "nick mạnh"}}}), encoding="utf-8")
        may = mock.Mock(); may.json_tool = lambda ten, ts, timeout=60: self.app(ten, ts, True)
        for x in (mock.patch.object(bv, "DB", self.db), mock.patch.object(bv, "TEP", bao_ve), mock.patch.object(nd, "may", may), mock.patch.object(nd, "call", self.app), mock.patch.object(nd.time, "sleep"),
                  mock.patch.object(nd.db_app, "ket_noi", self.ket_noi), mock.patch.object(nd.nap68, "diet_videos"), mock.patch.dict(os.environ)): x.start(); self.addCleanup(x.stop)
        for k in ("CHO_NAP_KENH_NICK_TEP", "CHO_DOI_KENH_NICK_NGON"): os.environ.pop(k, None)
    def ket_noi(self): c = sqlite3.connect(self.db); self.addCleanup(c.close); return c
    def nguon(self, p): return self.ket_noi().execute("select video_source,folder_path from profile_schedules where profile_id=?", (p,)).fetchone()
    def app(self, ten, ts, nem=False):
        """App that: nap kenh xong la lat nguon ve youtube + contentType both. Moi lenh qua dung chot chan that."""
        ld = bv.ly_do_chan(ten, ts)
        if ld:
            if nem: raise RuntimeError(ld)
            return {"result": {"isError": True, "content": [{"text": ld}]}}
        self.goi.append(ten); c = self.ket_noi(); p = ts["profile"]
        if ten == "schedule_import_channel":
            c.execute("update profile_schedules set video_source='youtube',folder_path='',content_type='both' where profile_id=?", (p,)); c.commit()
            if self.nap_loi: raise RuntimeError("đứt giữa chừng")
            return {}
        if ten == "schedule_save":
            for k, cot in COT.items():
                if k in ts: c.execute(f"update profile_schedules set {cot}=? where profile_id=?", (json.dumps(ts[k]) if k == "timeSlots" else ts[k], p))
            c.commit(); return {"result": {}}
        r = c.execute("select " + ",".join(COT.values()) + " from profile_schedules where profile_id=?", (p,)).fetchone(); d = dict(zip(COT, r)); d["timeSlots"] = json.loads(d["timeSlots"])
        g = {"config": {**d, "splitEnabled": False}}; return g if nem else {"result": {"content": [{"text": json.dumps(g)}]}}

    def test_goi_thang_bi_chan(self):
        for p in (500, "501"): self.assertIn("tệp tải sẵn", bv.ly_do_chan("schedule_import_channel", {"profile": p}))
        self.assertIn("số nick", bv.ly_do_chan("schedule_import_channel", {"profile": "@abc"}))
        self.assertIsNone(bv.ly_do_chan("schedule_import_channel", {"profile": 7})); self.assertIsNone(bv.ly_do_chan("schedule_import_folder", {"profile": 500}))
        with mock.patch.object(bv, "DB", self.db.parent / "khong_co.db"): self.assertIn("Thử lại", bv.ly_do_chan("schedule_import_channel", {"profile": 7}))

    def test_nap_xong_tra_dung_nguon(self):
        for p in (500, 501):   # 500 = nick bao ve, chinh la ca hong 01/01
            for kieu in ("short", "both"): self.assertTrue(nd.nap(p, kieu)["cau_hinh_ok"]); self.assertEqual(self.nguon(p), ("local", "D:/tep"))
        self.assertIn("schedule_import_channel", self.goi); self.assertNotIn("CHO_NAP_KENH_NICK_TEP", os.environ); self.assertNotIn("CHO_DOI_KENH_NICK_NGON", os.environ)
        self.assertTrue(bv.ly_do_chan("schedule_import_channel", {"profile": 500}))   # xong la khoa lai

    def test_nap_dut_van_tra(self):
        self.nap_loi = True
        with self.assertRaises(RuntimeError): nd.nap(500, "both")
        self.assertEqual(self.nguon(500), ("local", "D:/tep")); self.assertNotIn("CHO_DOI_KENH_NICK_NGON", os.environ)

    def test_khong_tra_duoc_thi_bao_loi(self):
        that = self.app
        with mock.patch.object(nd, "call", lambda ten, ts: {} if ten == "schedule_save" else that(ten, ts)), self.assertRaisesRegex(RuntimeError, "KHÔNG trả lại"): nd.nap(501, "both")

    def test_khong_xoa_hang_cho_tep_san(self):
        with self.assertRaisesRegex(ValueError, "không xoá"): nd.nap(501, "short", xoa_truoc=True)
        self.assertNotIn("schedule_videos", self.goi)

    def test_nick_youtube_nhu_cu(self):
        self.assertTrue(nd.nap(7, "both")["cau_hinh_ok"]); self.assertEqual(self.nguon(7)[0], "youtube")


if __name__ == "__main__": unittest.main()
