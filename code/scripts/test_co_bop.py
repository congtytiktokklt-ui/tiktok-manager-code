"""Kiem luat 22/12: mat co bop = CHUA RO (khong phai sach); chi doc tep luot xem da do XONG. Du lieu gia, khong goi app."""
import json
import os
import tempfile
import time
import unittest
from unittest.mock import patch

import dieu_tiet_bai as dtb
import do_luot_xem as dlx
import soi_0view as s0


def v(play, shadow=None, **k):
    return {"play": play, "shadow": shadow, "createTime": time.time() - 3 * 86400, **k}


class KiemCoBop(unittest.TestCase):
    def test_co_that_giu_nhu_cu(self):
        self.assertTrue(dlx.co_bop(v(900, "yes")))
        self.assertTrue(dlx.co_bop(v(900, None, penaltyFlag=True)))
        self.assertFalse(dlx.co_bop(v(0, "no")))
        self.assertFalse(dlx.chua_ro_bop(v(0, "no")))    # app doc duoc co "no" thi tin co, du it view
        self.assertFalse(dlx.chua_ro_bop(v(0, "yes")))   # da ro la bi bop

    def test_mat_co(self):
        self.assertTrue(dlx.chua_ro_bop(v(0)))
        self.assertTrue(dlx.chua_ro_bop(v(None)))
        self.assertTrue(dlx.chua_ro_bop(v(49)))
        self.assertFalse(dlx.chua_ro_bop(v(50)))         # du view = da duoc phan phoi

    def _thu_muc(self, d, ten, diem, tuoi_ngay=0):
        f = os.path.join(d, f"{ten}.jsonl")
        with open(f, "w", encoding="utf-8") as g: g.write(json.dumps({"pid": 1, "ok": True, "video": [v(10)]}) + "\n")
        t = time.time() - tuoi_ngay * 86400; os.utime(f, (t, t))
        if diem:
            p = os.path.join(d, f"diem_{ten}.json"); open(p, "w").write("{}"); os.utime(p, (t, t))
        return f

    def test_chi_lay_tep_do_xong(self):
        with tempfile.TemporaryDirectory() as d, patch.object(dlx, "OUT", d):
            self.assertIsNone(dlx.tep_do_xong())
            hom_qua = self._thu_muc(d, "2112", True, 1); hom_nay = self._thu_muc(d, "2212", False)
            self.assertEqual(dlx.tep_do_xong(), hom_qua)      # hom nay dang do → dung hom qua
            open(os.path.join(d, "diem_2212.json"), "w").write("{}")
            self.assertEqual(dlx.tep_do_xong(), hom_nay)

    def test_tep_qua_cu_thi_bo(self):
        with tempfile.TemporaryDirectory() as d, patch.object(dlx, "OUT", d):
            self._thu_muc(d, "1812", True, 4)
            self.assertIsNone(dlx.tep_do_xong())
            self.assertEqual(dtb.video_gan({})[0], {})
            self.assertEqual(s0.video_du_tuoi({}), ({}, ""))
            self.assertEqual(s0.nick_co_som({}), {})
            self.assertFalse(s0.co_doc_duoc())


if __name__ == "__main__":
    unittest.main()
