"""Cong noi khung gio (31/12). Khong dung app, khong ghi that."""
import os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mo_khung as m

N = {"bat_dau": "2026-12-30T14:03", "xem": "2027-01-02", "thu": [1], "doi_chung": [2]}


class Thu(unittest.TestCase):
    def chay(self, thu, dc, hom="2027-01-02", kq=None):
        ghi = []
        with patch.object(m, "doc", lambda p, md: {m.NOI: N, m.KQ: kq}.get(p) or md), patch.object(m, "ghi", lambda p, d: ghi.append(d)), \
             patch.object(m, "the") as the, patch.object(m, "dem", lambda tu: thu if 1 in tu else dc):
            return m.ket_luan(True, hom), ghi, the.called

    def test_chua_toi_ngay_thi_khong_mo(self): self.assertEqual(self.chay((0, 90), (0, 90), "2027-01-01"), (None, [], False))
    def test_thieu_mau(self): self.assertEqual(self.chay((0, 29), (0, 90)), (None, [], False))
    def test_dat(self): self.assertTrue(self.chay((1, 50), (1, 50))[0]["mo"])
    def test_loi_cao_hon_thi_bao(self): k, g, t = self.chay((2, 50), (1, 50)); self.assertFalse(k["mo"]); self.assertTrue(t)
    def test_chi_ket_luan_mot_lan(self): self.assertEqual(self.chay((0, 90), (9, 90), kq={"mo": False}), ({"mo": False}, [], False))

    def mo(self, a, b):
        with patch.object(m, "ket_luan", return_value={"mo": True}), patch.object(m, "doc", return_value={"nick": {"1": "2027-01-02T05:00"}}), patch.object(m, "ghi"), \
             patch.object(m, "the"), patch.object(m.db_app, "ket_noi") as c, patch.object(m, "dem", lambda tu: a if 1 in tu else b):
            c.return_value.execute.return_value = [(1,), (2,)]; return m.con_mo(True)

    def test_tu_dung(self): self.assertEqual(self.mo((6, 60), (2, 100)), 0); self.assertEqual(self.mo((4, 60), (2, 100)), m.MOI_LUOT)
    def test_khong_dat_thi_khong_mo(self):
        with patch.object(m, "ket_luan", return_value={"mo": False}): self.assertEqual(m.con_mo(True), 0)


if __name__ == "__main__": unittest.main()
