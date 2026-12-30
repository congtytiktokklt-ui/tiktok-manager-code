import gzip
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError

import dieu_hanh as dh
import duong_noi
import web_app


class KiemDieuHanh(unittest.TestCase):
    def test_thieu_khong_la_dung(self):
        self.assertEqual(dh.nhom_dung([2, None, 2, 2], True, [500]*3), "thieu")
        self.assertEqual(dh.nhom_dung([2, 3, 2, 2], True, [500]*3), "bien_dong")
        self.assertEqual(dh.nhom_dung([2]*4, False, [500]*3), "chua_dang")

    def test_tai_lap(self):
        k = dh.tai_lap(dh.Counter({1: 2, 2: 3, 3: 17}), {2: "", 3: "Lỗi tải video"})
        self.assertEqual((k["so"], k["luot"]), (2, 20))
        self.assertEqual([x["pid"] for x in k["mau"]], [3, 2])
        self.assertEqual([x["da_dang"] for x in k["mau"]], [False, True])

    def test_view(self):
        self.assertEqual(dh.nhom_dung([0]*4, True, [100, 300]), "thieu_view")
        self.assertEqual(dh.nhom_dung([0]*4, True, [0, 299, 9999]), "it_view")
        self.assertEqual(dh.nhom_dung([0]*4, True, [0, 300, 9999]), "co_view")

    def test_khung(self):
        self.assertEqual(dh.so_khung('["10:00","11:00","11:00"]'), 2)
        for x in (None, "[]", "null", '["39:22"]', "loi"):
            self.assertEqual(dh.so_khung(x),0)

    def test_thu_chi(self):
        self.assertNotIn(b"tinhTien(",web_app.trang_chi_tiet(False,True))
        self.assertIn(b"tinhTien(",web_app.trang_chi_tiet(True,True))

    def test_do_lai(self):
        import do_luot_xem as do
        with tempfile.TemporaryDirectory() as d:
            tep=Path(d)/"do.jsonl"
            dong=[dict(pid=3,ok=True,video=[]), dict(pid=3,ok=False,video=[])]
            tep.write_text("\n".join(map(json.dumps,dong))+'\n{"pid":8',encoding="utf8")
            with patch.object(do,"TEP",str(tep)),patch.object(do,"view_da_tung_doc",return_value={}),patch.object(do,"call") as goi:
                self.assertTrue(do.do([3]))
                goi.assert_not_called()
                self.assertTrue(do.dong_da_do(tep)[3]["ok"])
                self.assertTrue(tep.read_bytes().endswith(b"\n"))


class KiemNoi(unittest.TestCase):
    @patch("duong_noi.time.sleep")
    @patch("duong_noi.urllib.request.urlopen")
    def test_thu_lai(self, mo, nghi):
        tra=io.BytesIO(gzip.compress(b"ok"))
        tra.headers={"Content-Encoding":"gzip"}
        mo.side_effect=[ConnectionResetError(),tra]
        self.assertEqual(duong_noi.lay("may","/app/api/live",3,{"X-Vai":"xem"})[0],b"ok")
        self.assertEqual(mo.call_count,2)
        self.assertEqual(mo.call_args.args[0].get_header("X-vai"),"xem")

    @patch("duong_noi.urllib.request.urlopen")
    def test_khong_lap_ghi(self,mo):
        mo.side_effect=ConnectionResetError()
        with self.assertRaises(OSError):
            duong_noi.lay("may","/api/dang-ky?ma=M3",3)
        mo.assert_called_once()

    @patch("duong_noi.urllib.request.urlopen")
    def test_khong_lap_cam(self,mo):
        mo.side_effect=HTTPError("may",403,"cam",{},None)
        with self.assertRaises(HTTPError):
            duong_noi.lay("may","/app/api/live",3)
        mo.assert_called_once()


if __name__ == "__main__": unittest.main()
