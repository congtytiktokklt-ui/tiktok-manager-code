"""Kiem chep sao luu cheo: doc danh sach + giu ban moi. Du lieu gia, khong goi may kia."""
import os, tempfile, unittest
import chep_sao_luu as c


class Kiem(unittest.TestCase):
    def test_doc(self):
        h = "A" * 64
        chu = "\n".join([f"TEP|du_an|C:\\Users\\8\\S\\du_an_2026-12-22.zip|10|{h}", f"TEP|app|C:\\backup\\x;rm.ttmbak|10|{h}",
                         "rac", f"TEP|app|C:\\backup\\TiktokManager-backup-2026-12-22.ttmbak|5|{h[:9]}"])
        ds = c.doc_danh_sach(chu)
        self.assertEqual([(x["ten"], x["ngay"]) for x in ds], [("du_an_2026-12-22.zip", "2026-12-22")])

    def test_giu_ban_moi(self):
        with tempfile.TemporaryDirectory() as d:
            for n in range(1, 6): open(os.path.join(d, f"du_an_2026-12-0{n}.zip"), "w").close()
            open(os.path.join(d, "khac.txt"), "w").close(); c.don_cu(d)
            self.assertEqual(sorted(os.listdir(d)), ["du_an_2026-12-03.zip", "du_an_2026-12-04.zip", "du_an_2026-12-05.zip", "khac.txt"])


if __name__ == "__main__": unittest.main()
