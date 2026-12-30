import unittest
from unittest.mock import patch
import soi_studio as soi


class DocTrang(unittest.TestCase):
    def doc(self, tt="studio", loi=None, den_lan=1):
        self.lan = self.hoi = 0

        def goi(ten, ts, **them):
            if ten == "browser_goto":
                self.lan += 1
                if loi:
                    raise RuntimeError(loi)
                return {}
            if ts["script"] == soi.JS:
                self.hoi += 1
                return {"value": {"bai": [1]} if self.lan >= den_lan else {"loi": "chua_co_api"}}
            return {"value": tt}

        with patch.object(soi.may, "json_tool", side_effect=goi), patch.object(soi.time, "sleep"):
            return soi.doc_trang(1)

    def test_qua_gio_nhung_tai_xong(self):
        self.assertEqual(self.doc(loi="Timeout: Page.goto")["bai"], [1])

    def test_tai_lai_toi_da_mot_lan(self):
        self.assertEqual(self.doc(den_lan=2)["bai"], [1])
        self.assertIn("loi", self.doc(den_lan=3))
        self.assertEqual(self.lan, 2)

    def test_khong_dang_nhap_khong_doc_ngoai_studio(self):
        for tt in ("khac","dang_nhap","xac_minh"):
            self.assertIn("loi", self.doc(tt))
            self.assertEqual((self.lan,self.hoi), (1,0))

    def test_dung_proxy(self):
        with self.assertRaises(RuntimeError):
            self.doc(loi="Proxy die timeout 407")
        self.assertEqual(self.hoi, 0)


if __name__ == "__main__": unittest.main()
