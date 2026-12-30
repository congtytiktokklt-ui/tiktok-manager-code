"""Nick buff (follow mua) phai dung rieng, khong lot vao so chung.   py -X utf8 scripts/test_nick_buff.py"""
import os, sqlite3, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nick_buff as nb, web_do as w, web_nay as n


class Buff(unittest.TestCase):
    def test_theo_folder(self):
        c = sqlite3.connect(":memory:"); c.executescript("create table folders(id,name);create table profiles(id,folder_id,deleted_at);"
            "insert into folders values(2,'Acc đang nuôi'),(5,'beta buff'),(6,'BUFF 2');insert into profiles values(1,2,null),(2,5,null),(3,6,null),(4,5,'x'),(5,null,null);")
        self.assertEqual(nb.tu_db(c), {2, 3})

    def test_so_chung_bo_buff(self):
        goc = {"2026-12-25": {1: 5, 2: 24}, "2026-12-26": {1: 9, 2: 11400}}
        with patch.object(w, "_nho_tam", lambda k, g, ham: goc), patch.object(nb, "ds", lambda *a: frozenset({2})):
            self.assertEqual(w.fl_theo_ngay(), {"2026-12-25": {1: 5}, "2026-12-26": {1: 9}}); self.assertEqual(w.fl_theo_ngay(ca_buff=True), goc)
            self.assertEqual([x["pid"] for x in n.tang_fl(w.fl_theo_ngay(), {1: "a", 2: "b"}, 1)], [1])
        self.assertEqual(goc["2026-12-26"][2], 11400)

    def test_nhom_rieng(self):
        d = n.xep_buff({"2026-12-26": {1: 9, 2: 11400}}, {1: "a", 2: "b", 3: "c"}, {2, 3, 9}, {2: 7}, {3: "Hết video"})
        self.assertEqual([(x["pid"], x["fl"], x["ghi"]) for x in d], [(2, 11400, "đã đăng 7 bài"), (3, None, "Hết video")])
        d = n.xep_buff({"2026-12-26": {1: 9}}, {1: "a", 2: "b", 3: "c"}, {1, 2, 3}, {2: 7}, {3: "Hết video"}, {"1": "ngan", "3": "dai"})   # loi dang quan trong hon do dai
        self.assertEqual({x["pid"]: x["ghi"] for x in d}, {1: "còn đăng bài dưới 1 phút", 2: "đã đăng 7 bài", 3: "Hết video"})
        self.assertEqual(n.xep_buff({}, {1: "a"}, frozenset(), {}, {}), [])

    def test_db_khoa_giu_ban_cu(self):
        with patch.dict(nb._nho, {"ds": frozenset({7}), "luc": 0}), patch("db_app.ket_noi", side_effect=sqlite3.OperationalError):
            self.assertEqual(nb.ds(), {7})


if __name__ == "__main__": unittest.main()
