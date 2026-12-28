"""Kiem thu offline: chia cap can bang, chua duyet thi khong doi gi, 2 nhom vao deu."""
import random, tempfile, types, unittest
from pathlib import Path
from unittest.mock import patch
import cum, doi_kenh_tu_dong as dk, nick_0fl, thu_nguoi_my as t


class Thu(unittest.TestCase):
    def test_ghep_va_chia(self):
        kho = [{"cid": f"{cd}{i}", "handle": f"@{cd}{i}", "chu_de": cd, "trung_vi_chung": 1000 * i} for cd in "xy" for i in range(8)]
        diem = {k["cid"]: {"diem": 8 if int(k["cid"][1]) < 3 else 2} for k in kho}; diem["x7"] = {"diem": None}
        cap, du = t.ghep_kenh(kho, diem)
        self.assertEqual(len(cap), 6); self.assertEqual(len(du["C", "x"]), 1)      # x7 chua kiem → khong vao ben nao
        for a, b in cap: self.assertEqual(a["chu_de"], b["chu_de"]); self.assertGreaterEqual(diem[a["cid"]]["diem"], 7); self.assertLess(diem[b["cid"]]["diem"], 7)
        nick = [{"pid": i, "fl": i % 2, "view_tv": i} for i in range(20)]
        ra = t.chia(nick, cap, {i: {"x"} for i in range(20)}, 5, random.Random(1))
        self.assertEqual(len(ra), 3); self.assertEqual({c["chu_de"] for c in ra}, {"y"})     # khong ve chu de da thu
        p = [c[n]["pid"] for c in ra for n in "TC"]; self.assertEqual(len(p), len(set(p)))

    def chay(self, duyet, hop, out="Đã ghi sổ\n BẬT ok"):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d); goi = []
            with patch.object(t, "KH", str(d / "kh.json")), patch.object(t, "TEP", str(d / "tn.json")), patch.object(t, "DIEM", str(d / "di.json")), \
                 patch.object(cum, "may_nay", lambda: {"ma_may": "M2"}), patch.object(dk, "danh_sach", lambda: ([{"pid": p} for p in hop], "")), \
                 patch.object(dk, "_kenh_hien_tai", lambda p: ("@cu", "x")), patch.object(nick_0fl, "them_doi", lambda *a: None), \
                 patch.object(t.subprocess, "run", lambda a, **k: goi.append(a) or types.SimpleNamespace(stdout=out, stderr="")):
                t.ghi(t.KH, {"duyet": duyet, "du": {}, "giu_kenh": [9], "cap": [{"chu_de": "x", "T": {"pid": i, "kenh": f"@t{i}"}, "C": {"pid": i + 1, "kenh": f"@c{i}"}} for i in (1, 3, 5)]})
                kq = {}; n = t.chay(kq, lambda: None, 5)
                return n, goi, t.doc(t.TEP), kq

    def test_chay(self):
        n, goi, tn, _ = self.chay(False, [1, 2, 3, 4, 5, 6]); self.assertEqual((n, goi, tn), (0, [], None))
        n, goi, tn, _ = self.chay(True, [1, 2, 3, 4, 5, 6]); self.assertEqual(n, 4)       # tran 5 → chi 2 cap tron
        self.assertEqual(sorted(x["nhom"] for x in tn["nick"]), ["C", "C", "T", "T"]); self.assertEqual(tn["giu_kenh"], [9])
        n, _, tn, _ = self.chay(True, [1, 3, 4]); self.assertEqual({x["pid"] for x in tn["nick"]}, {3, 4})     # nick 2 da khoi → bo ca cap 1-2
        n, _, tn, kq = self.chay(True, [1, 2], out="Thử tải trước khi đổi bị LỖI"); self.assertEqual((n, tn), (0, None)); self.assertFalse(kq["1"]["xong"])


if __name__ == "__main__": unittest.main()
