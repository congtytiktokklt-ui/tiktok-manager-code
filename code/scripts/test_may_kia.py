import base64
import json
import unittest
from unittest.mock import patch
import may_kia as mk


class HaiMay(unittest.TestCase):
    def test_so_sanh(self):
        def doc(ds):
            with patch.object(mk.cum,"ds_may",return_value=ds), patch.object(mk,"doc_nhanh",side_effect=dict):
                return mk.nhanh()["khac_quy_tac"]
        a = dict(quy_tac={"chu_de":"a"})
        self.assertEqual(doc([a,a]),[])
        self.assertEqual(doc([a,dict(quy_tac={"chu_de":"b"})]),["chu_de"])
        self.assertIsNone(doc([a,dict(loi="mat ket noi")]))

    def test_nham_may(self):
        m = dict(ma="M2",dia_chi="test")
        with patch.object(mk.cum,"may_nay",return_value=dict(ma_may="M1")):
            with patch.object(mk.cum,"_lay",return_value=json.dumps(dict(may=dict(ma_may="M1")))):
                self.assertEqual(mk.doc_nhanh(m)["loi"],"Sai máy")
            with patch.object(mk.cum,"_lay",side_effect=EOFError):
                self.assertEqual(mk.doc_nhanh(m)["loi"],"EOFError")

    def test_chan_truoc_lenh(self):
        with patch("tool_profile.bao_ve_kenh.kieu_tu_dong",return_value=False),patch.object(mk,"_dia_chi",return_value="test"),patch.object(mk.subprocess,"run") as goi:
            mk.chay("M2","Get-Date")
            goi.assert_called_once()
            ds = goi.call_args.args[0]
            self.assertIn("StrictHostKeyChecking=yes",ds)
            lenh = base64.b64decode(ds[-1].split()[-1]).decode("utf-16-le")
            self.assertLess(lenh.index("exit 72"),lenh.index("Get-Date"))
            self.assertIn("-ne 'M2'",lenh)


if __name__ == "__main__": unittest.main()
