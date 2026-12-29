"""Kiem gon_so: so ghi bang gach dau dong van gon duoc, khong cat giua viec, khong mat dong nao."""
import datetime, os, sys, tempfile, unittest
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

    def test_dong_dai_va_viec_con_hen(self):
        """29/12: it dong nhung moi dong dai → van phai gon theo KB; viec con hen KIỂM chua toi thi khong duoc mat dau."""
        mai = datetime.date.today() + datetime.timedelta(days=5); qua = datetime.date.today() - datetime.timedelta(days=5)
        with tempfile.TemporaryDirectory() as g:
            os.makedirs(os.path.join(g, "tasks")); so = os.path.join(g, "tasks", "todo.md")
            viec = [f"- 20/12 doi kenh nick 108. " + "x" * 900 + f" KIỂM {mai:%d/%m/%Y}: view nick 108", f"- 20/12 viec cu. KIỂM {qua:%d/%m/%Y}: da qua han"]
            viec += [f"- 21/12 viec {i} " + "y" * 1000 for i in range(40)]
            open(so, "w", encoding="utf-8").write("\n".join(["# So", "## Hồ sơ máy", "- giu", "> Sổ cũ: x", ""] + viec) + "\n")
            with mock.patch.multiple(gon_so, DA=g, SO=so):
                self.assertGreater(gon_so.gon(True), 0)
                self.assertLess(os.path.getsize(so), 13 * 1024)
                moi = open(so, encoding="utf-8").read()
                self.assertIn(f"KIỂM {mai:%d/%m/%Y}: view nick 108", moi); self.assertNotIn("viec cu", moi)
                self.assertEqual(gon_so.gon(True), 0)   # duoi nguong → khong chay tiep
                self.assertGreaterEqual(open(so, encoding="utf-8").read().count("nick 108"), 1)
            cu_d = os.path.join(g, "tasks", "cu"); cu = open(os.path.join(cu_d, os.listdir(cu_d)[0]), encoding="utf-8").read()
            for v in viec: self.assertTrue(v in cu or v in moi)   # ban day du khong mat


if __name__ == "__main__": unittest.main()
