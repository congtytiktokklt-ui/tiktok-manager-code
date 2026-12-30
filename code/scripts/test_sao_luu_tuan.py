"""Kiem sao luu dem: am thanh tho trong data/tam khong vao ban sao luu, tep khac van vao. Du lieu gia."""
import os, tempfile, unittest, zipfile
from unittest import mock
import sao_luu_tuan as s


class Kiem(unittest.TestCase):
    def test_bo_am_thanh_tam(self):
        with tempfile.TemporaryDirectory() as d:
            da, dich = os.path.join(d, "da"), os.path.join(d, "dich")
            for t in ("data/tam/ham_go/tam/goc.s16", "data/tam/ham_go/xem/a.WAV", "data/tam/ham_go/loi.json", "data/tam/x.mp4",
                      "data/nhac/giu.wav", "data/tam2/giu.wav", "scripts/a.py"):
                p = os.path.join(da, t); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "w").close()
            with mock.patch.multiple(s, DA=da, DICH=dich, TAM=os.path.join(da, "data", "tam")): s.main()
            with zipfile.ZipFile(os.path.join(dich, os.listdir(dich)[0])) as z: co = sorted(z.namelist())
            self.assertEqual(co, ["data/nhac/giu.wav", "data/tam/ham_go/loi.json", "data/tam2/giu.wav", "scripts/a.py"])


if __name__ == "__main__": unittest.main()
