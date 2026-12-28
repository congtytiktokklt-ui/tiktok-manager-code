"""Offline: bai nhac Duc Quoc xa khong duoc tu tai (28/12, #162 bi cam dang)."""
import os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import beta_dai, clip_dai, loc_noi_dung as l, tai_san, video_hot

XAU, TOT = "The Last Words of the Nazis #ww2", "HMS Barham sinking #ww2"


class CamDang(unittest.TestCase):
    def test_tieu_de(self):
        for t in (XAU, "Hitler's Bodyguard", "Göring's drug habit", "Trial of Adolf Eichmann", "Nuremberg trial"): self.assertTrue(l.cam_dang(t), t)
        for t in (TOT, None, "", "Rommel in Africa", "Scoring goals", "Natzi", "Why German tanks failed", "Exploring caves"): self.assertFalse(l.cam_dang(t), t)

    def test_kenh(self):
        self.assertIn("phan cam", l.ly_do({"handle": "@a", "mau": [XAU, "Hitler facts"] + [TOT] * 8}) or "")
        self.assertIsNone(l.ly_do({"handle": "@a", "mau": [XAU] + [TOT] * 9}))

    def test_noi_chon_video(self):
        with patch.object(beta_dai, "hoi", lambda *a: []), patch.object(beta_dai, "doc", lambda p, m: m), \
             patch.object(beta_dai, "kenh", lambda u: [{"id": "1", "giay": 90, "view": 9, "ten": XAU}, {"id": "2", "giay": 90, "view": 1, "ten": TOT}]):
            self.assertEqual([v["id"] for v in beta_dai.clip_con(1, "https://www.youtube.com/@x/shorts", {})], ["2"])
        with patch.object(tai_san, "hoi", lambda *a: []), patch.object(tai_san, "ten_da_co", lambda p: set()):
            self.assertEqual(tai_san.ung(1, [("1", XAU), ("2", TOT)], set(), {}), [("2", TOT)])
        self.assertFalse(tai_san.ve_youtube_duoc([("2", TOT), ("1", XAU)], {}))
        self.assertTrue(tai_san.ve_youtube_duoc([("2", TOT)], {}))
        with patch.object(clip_dai, "hoi", lambda *a: [("1", XAU), ("2", TOT)]): self.assertEqual(clip_dai.hang(1), [("2", TOT)])
        with patch.object(video_hot, "da_co", lambda p: set()):
            self.assertEqual([v[0] for v in video_hot.ung(1, [["1", XAU, 10**9, 30], ["2", TOT, 10**9, 30]])], ["2"])


if __name__ == "__main__": unittest.main()
