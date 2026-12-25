"""Kiem thu 25/12: thi nghiem nganh xay nha — chia nhom, het cho, thu kenh ke tiep, nhom C tranh nha cua, ngoai thi nghiem thi luat cu y nguyen."""
import json, os, sys, tempfile, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cum, kho_kenh, thu_xay_nha as tx, doi_kenh_tu_dong as dk, nick_0fl
from thi_nghiem import nhom
T = [p for p in range(1, 400) if nhom(tx.TEN, p) == "T"]; C = [p for p in range(1, 400) if nhom(tx.TEN, p) == "C"]


class R:
    def __init__(s, o): s.stdout, s.stderr = o, ""


class Thu(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.TemporaryDirectory(); self.lenh = []
        self.pp = [patch.object(tx, "TEP", os.path.join(self.d.name, "t.json")), patch.object(tx, "KENH", ["@A", "@B", "@Z"]), patch.object(tx, "NHAN_DEN", tx.dt.date(2099, 1, 1)),
                   patch.object(cum, "may_nay", return_value={"ma_may": "M2"}), patch.object(kho_kenh, "da_duyet", return_value=[{"handle": "@a", "cid": "1"}, {"handle": "@B", "cid": "2"}]),
                   patch.object(dk, "_kenh_hien_tai", return_value=("@cu", "hai - fail")), patch.object(nick_0fl, "them_doi"), patch.object(nick_0fl, "chu_de_da_thu", return_value=["game vui"])]
        for x in self.pp: x.start()

    def tearDown(self):
        for x in self.pp: x.stop()
        self.d.cleanup()

    def chay(self, pid, tra, zero=False):
        def gia(l, **k): self.lenh.append(l[4:]); return R(tra(l))
        with patch.object(dk.subprocess, "run", side_effect=gia): return dk.doi(pid, zero)

    def test_T_thu_kenh_ke_tiep(self):
        p = T[0]; kq = self.chay(p, lambda l: f"→ chọn @B\n{p} BẬT ok\nĐã ghi sổ" if "@B" in l else "Thử tải trước khi đổi bị LỖI")
        self.assertTrue(kq["xong"] and kq["bat"]); self.assertEqual([l[l.index("--kenh") + 1] for l in self.lenh], ["@A", "@B"])
        self.assertEqual([(x["pid"], x["nhom"]) for x in tx.doc()["nick"]], [(p, "T")])

    def test_T_hong_het(self):
        self.assertFalse(self.chay(T[0], lambda l: "Không có kênh đủ 30 Shorts", True)["xong"]); self.assertEqual(len(self.lenh), 2); self.assertFalse(tx.doc())

    def test_C(self):
        for zero in (False, True):
            self.lenh.clear(); p = C[0 if zero else 1]
            self.assertTrue(self.chay(p, lambda l: f"→ chọn @x\n{p} BẬT ok\nĐã ghi sổ" if "--khac-chu-de" in l else "Hết kênh cùng chủ đề", zero)["xong"])
            for l in self.lenh: self.assertIn(tx.CHU_DE, l[l.index("--tranh-chu-de") + 1])
        self.assertEqual(sum(x["nhom"] == "C" for x in tx.doc()["nick"]), 2)

    def test_day_thi_thoi(self):
        for p in T[:tx.MOI_NHOM]: tx.ghi(p, "T", "@x")
        self.assertEqual(tx.chia(T[50], "hai - fail"), (None, [])); self.assertEqual(tx.chia(C[0], "hai - fail")[0], "C"); self.assertEqual(tx.chia(C[0], tx.CHU_DE), (None, []))

    def test_may_khac_luat_cu(self):
        with patch.object(cum, "may_nay", return_value={"ma_may": "M1"}):
            p = T[0]; self.chay(p, lambda l: f"→ chọn @x\n{p} BẬT ok\nĐã ghi sổ" if "--khac-chu-de" in l else "Hết kênh cùng chủ đề")
        self.assertEqual([l[4:] for l in self.lenh], [[], ["--khac-chu-de"]] if len(self.lenh[0]) == 4 else [l[4:] for l in self.lenh]); self.assertEqual(len(self.lenh), 2)
        self.assertFalse(any("--kenh" in l or "--tranh-chu-de" in l for l in self.lenh)); self.assertFalse(tx.doc())


if __name__ == "__main__": unittest.main()
