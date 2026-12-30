import unittest
from unittest.mock import patch
import tai_san as t


class ThuKho(unittest.TestCase):
    def setUp(self):
        self.tn = dict(may="M1", trang_thai="dang_chay", mo_xong="2026-01-01 00:00",
                       nick=[dict(pid=1, dot="cu"), dict(pid=2)], mo_them=3)
        self.ds = [dict(pid=p, url=str(p), hong7=p, tang3=1) for p in (3, 4)]

    def test_duyet_dung_so(self):
        with patch.object(t, "may_nay", return_value="M1"), patch.object(t, "loc", return_value=self.ds), patch.object(t, "ghi") as ghi:
            with self.assertRaises(SystemExit): t.lap_dot(self.tn, 1, True, "ok")
            t.lap_dot(self.tn, 2, False, "")
            ghi.assert_not_called()
            self.assertEqual(self.tn["mo_them"], 3)
            self.assertNotIn("mo_xong", self.tn)
            self.assertEqual(t.trong_dot(self.tn, self.ds), self.ds[::-1])
            self.assertEqual(t.trong_dot(self.tn, [dict(pid=5), dict(pid=3, url="khac")]), [])
            self.assertEqual([x["pid"] for x in t.trong_dot({**self.tn, "uu_tien": [self.ds[0]["pid"]]}, self.ds)][0], self.ds[0]["pid"])

    def test_het_tam_thoi(self):
        with patch.object(t, "hong_gan_day", return_value=(0, 100)), patch.object(t.shutil, "disk_usage") as dia, patch.object(t, "loc", return_value=[]) as loc, patch.object(t, "ghi") as ghi:
            dia.return_value.free = 100 * 2**30
            t.mo_rong(True, self.tn, 41)
            loc.assert_not_called()
            t.mo_rong(True, self.tn, 0)
            t.mo_rong(True, self.tn, 0)
            loc.assert_called_once()
            ghi.assert_called_once()

    def test_khong_qua_han_muc(self):
        self.tn.update(mo_them=2, dot_duyet={"4": "4"})
        with patch.object(t, "hong_gan_day", return_value=(0, 100)), patch.object(t.shutil, "disk_usage") as dia, patch.object(t, "loc", return_value=self.ds), patch.object(t, "ghi"), patch("nap_dung.cau_hinh", return_value={}) as cfg:
            dia.return_value.free = 100 * 2**30
            t.mo_rong(True, self.tn, 0)
            t.mo_rong(True, self.tn, 0)
            cfg.assert_called_once_with(4)
            self.assertEqual(len(self.tn["nick"]), 3)


if __name__ == "__main__": unittest.main()
