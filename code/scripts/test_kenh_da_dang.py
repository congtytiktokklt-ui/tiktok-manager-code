"""29/12: kenh nick minh (may nao cung vay) da tung dang thi kho khong gan lai."""
import json, os, sys, tempfile, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho_kenh as k, kho_video as v


class T(unittest.TestCase):
    def test_ghi_va_loc(self):
        with tempfile.TemporaryDirectory() as t:
            os.makedirs(os.path.join(t, "data", "cham_kenh")); f = os.path.join(t, "data", "cham_kenh", "da_dang.json")
            with open(f, "w", encoding="utf-8") as fo: json.dump({"@may_kia": "M1"}, fo)
            with patch.object(v, "DA", t), patch("cum.may_nay", return_value={"ma_may": "M2"}):
                self.assertEqual(v.ghi_kenh_da_dang([{"kenh": "@Cua_Toi"}, {"kenh": None}, {"kenh": "@May_Kia"}]), 1)
            with open(f, encoding="utf-8") as fi: so = json.load(fi)
            self.assertEqual(so, {"@may_kia": "M1", "@cua_toi": "M2"})
            ds = [{"cid": c, "handle": h, "chu_de_lon": "x"} for c, h in (("a", "@May_kia"), ("b", "@Cua_toi"), ("c", "@Moi"))]
            that = k.doc_json
            with patch.object(k, "DA", t), patch.object(k, "doc_duyet", return_value={"bo": {}, "ok": []}), \
                 patch.object(k, "doc_json", side_effect=lambda ten, mac=None: so if "da_dang" in ten else {}):
                self.assertEqual([x["cid"] for x in k.da_duyet(ds, gac=False)], ["c"])


if __name__ == "__main__": unittest.main()
