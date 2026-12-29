# -*- coding: utf-8 -*-
"""beta_dai: nick IT_VIEW lay Shorts dai duoi 100k view truoc; nick khac giu thu tu nhieu view truoc."""
import os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beta_dai as b
V = [{"id": i, "giay": g, "view": w, "ten": "Clip " + i, "cc": False, "s": s} for i, g, w, s in
     (("to", 90, 5_000_000, True), ("nho", 90, 50_000, True), ("nho2", 80, 90_000, True), ("ngang", 90, 95_000, False), ("ngan", 30, 99_000, True), ("nguong", 90, 100_000, True))]


class T(unittest.TestCase):
    def thu_tu(self, p):
        with patch.object(b, "hoi", lambda *a: []), patch.object(b, "doc", lambda q, m: m), patch.object(b, "kenh", lambda u: V):
            return [v["id"] for v in b.clip_con(p, "https://www.youtube.com/@x/shorts", {})]
    def test_it_view(self): self.assertEqual(self.thu_tu(108), ["nho2", "nho", "to", "nguong", "ngan", "ngang"])
    def test_nick_khac(self): self.assertEqual(self.thu_tu(250), ["to", "nguong", "ngan", "ngang", "nho2", "nho"])
    def test_bai_dau_di_mot_minh(self):
        with patch.object(b, "hoi", lambda *a: []), patch.object(b, "doc", lambda q, m: m), patch.object(b, "kenh", lambda u: V):
            self.assertEqual([[v["id"] for v in x] for x in b.chia(b.clip_con(108, "https://www.youtube.com/@x/shorts", {}))[:2]], [["nho2"], ["nho"]])
    def test_du_phong(self):
        P = [{**v, "id": "p_" + v["id"]} for v in V]
        with patch.object(b, "hoi", lambda *a: []), patch.object(b, "doc", lambda q, m: m), patch.object(b, "kenh", lambda u: P if "soyoubuilt3d" in u else V):
            ra = [v["id"] for v in b.con_lai(126, "https://www.youtube.com/@x/shorts", {})]
        self.assertEqual(ra, ["nho2", "nho", "p_nho2", "p_nho", "to", "nguong", "ngan", "ngang"])


if __name__ == "__main__": unittest.main()
