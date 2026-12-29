"""py -X utf8 scripts/test_cho_song.py — luat cho song, khong dung app."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cho_song as cs


class T(unittest.TestCase):
    def test_vao(self):
        self.assertTrue(cs.nen_vao(14, 8, 999, 2))
        for a in ((13.9, 8, 999, 2), (14, 7, 999, 2), (14, 8, 1000, 2), (14, 8, 999, 1)): self.assertFalse(cs.nen_vao(*a), a)

    def test_viec(self):
        so = {"1": {"slot_cu": None}, "2": {"slot_cu": ["01:00", "09:00"]}, "3": {"slot_cu": ["01:00", "09:00"]}, "4": {"slot_cu": None}, "5": {"slot_cu": None}, "6": {"slot_cu": None}}
        lich = {1: ["01:00", "09:00"], 2: ["01:00"], 3: ["01:00"], 5: ["02:00", "08:00"], 6: ["02:00"]}   # 4: lich tat
        vw = {1: (9, 500), 2: (9, 1200), 3: (9, 300), 4: (9, 5000), 5: (9, 20000), 6: (9, 10)}
        self.assertEqual(cs.viec(so, lich, vw), ([1], [2, 5]))   # 3 da giam, 4 tat lich → yen, 6 san 1 khung


if __name__ == "__main__": unittest.main()
