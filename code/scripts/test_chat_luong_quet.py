"""Kiem tra doc du lieu va ket luan, khong mo app hoac ghi du lieu that."""
import json
from pathlib import Path
import tempfile
import unittest

import chat_luong_quet as q
import web_do as w


class KiemTra(unittest.TestCase):
    def test_dem_theo_nick(self):
        with tempfile.TemporaryDirectory() as thu_muc:
            tep = Path(thu_muc) / "thu.jsonl"
            ds = [dict(pid=1, fl=0, code=0, uid="x", uid_db="x"), dict(pid=1, code=10221),
                  dict(pid=2, fl=20, uid="a", uid_db="b"), dict(pid=4, fl=99)]
            tep.write_text("\n".join(map(json.dumps, ds)) + "\n{", encoding="utf8")
            a = q.doc(tep, "fl", {1: "x", 2: "b", 3: "y"})
            self.assertEqual((a["doc"], a["loi"], a["thieu"], a["hong"]), (1, 1, 1, 1))

    def test_view_thieu(self):
        with tempfile.TemporaryDirectory() as thu_muc:
            tep = Path(thu_muc) / "thu.jsonl"
            ds = [dict(pid=1, ok=False), dict(pid=1, ok=True, video=[]), dict(pid=2, ok=False)]
            tep.write_text("\n".join(map(json.dumps, ds)), encoding="utf8")
            a = q.doc(tep, "view", dict.fromkeys([1, 2, 3]))
            self.assertEqual((a["doc"], a["loi"], a["thieu"]), (1, 1, 1))
            self.assertIsNone(q.doc(tep, "view")["thieu"])

    def test_khong_lay_view_hien_tai(self):
        self.assertIsNone(w._view48({"tuoi_video_h": 65, "play": 8765}))
        self.assertEqual(w._view48({"tuoi_video_h": 65, "view_48h": 0}), 0)

    def test_chot_dung_ngay(self):
        fl = {"2026-12-01": {1: 1}, "2026-12-02": {1: 6}, "2026-12-03": {1: 999}}
        self.assertEqual(w._nhom_so([1], "2026-12-01", "2026-12-02", {}, fl)["fl_ngay"], 5)

    def test_chi_so_chinh(self):
        self.assertEqual(w.ket_luan("view", 1.7, 2.21, False), "dang_chay")
        self.assertEqual(w.ket_luan("view", None, 4, True), "thieu_so")
        self.assertEqual(w.ket_luan("fl", -2, 2, True), "trai_chieu")
        self.assertEqual(w.ket_luan("fl", 0, 2, True), "thang")
        self.assertEqual(w.ket_luan("fl", 0, -2, False), "som_thua")


if __name__ == "__main__":
    unittest.main()
