"""Kiem gon_so: so ghi bang gach dau dong van gon duoc, khong cat giua viec, khong mat dong nao."""
import os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gon_so


class TestGonSo(unittest.TestCase):
    def test_gach_dau_dong(self):
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, "tasks")); so = os.path.join(g, "tasks", "todo.md")
            dau = ["# So", "## Hồ sơ máy", "- giu", "> Sổ cũ: x", "", "## 14/12 muc cu"]
            viec = [d for i in range(100) for d in (f"- {i % 28 + 1}/12 viec {i}", f"  chi tiet {i}")]
            open(so, "w", encoding="utf-8").write("\n".join(dau + viec) + "\n")
            with mock.patch.multiple(gon_so, DA=g, SO=so):
                n = gon_so.gon(True, bat_buoc=True)
            moi = open(so, encoding="utf-8").read().splitlines()
            cu_d = os.path.join(g, "tasks", "cu"); cu = open(os.path.join(cu_d, os.listdir(cu_d)[0]), encoding="utf-8").read().splitlines()
            self.assertGreater(n, 100); self.assertIn("- giu", moi); self.assertLess(len(moi), 95)
            self.assertEqual([d for d in cu + moi if "viec " in d or "chi tiet" in d], viec)   # khong mat, khong dao thu tu
            self.assertRegex(next(d for d in moi if "viec " in d or "chi tiet" in d), r"^- ")   # khong cat giua viec


if __name__ == "__main__": unittest.main()
