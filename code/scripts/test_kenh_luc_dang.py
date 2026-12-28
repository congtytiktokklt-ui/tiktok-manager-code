"""28/12: bai cu phai mang ten kenh LUC DANG, khong mang ten kenh moi; kenh khong co @ khong duoc gan."""
import os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doi_kenh_1nick as d1, kho_kenh, kho_video as kv


class T(unittest.TestCase):
    def test_kenh_luc(self):
        m = kv.lich_su_kenh({"phan_cong": [{"profile_id": 1, "kenh": "@c", "chu_de": "x"}, {"profile_id": 2, "kenh": "@z"}],
                             "kenh_da_dung": [{"profile_id": 1, "kenh": "@b", "ngay_doi": "2026-12-20"}, {"profile_id": 1, "kenh": "@a", "channel_id": "A", "ngay_doi": "2026-12-10"}]}, {"A": "hai"})
        k = lambda p, n: kv.kenh_luc(m.get(p, []), n).get("kenh")  # noqa: E731
        self.assertEqual([k(1, f"2026-12-{n}") for n in ("09", "10", "11", "19", "20", "21")], ["@a", None, "@b", "@b", None, "@c"])
        self.assertEqual((k(2, "2026-11-01"), k(3, "2026-11-01")), ("@z", None)); self.assertEqual(kv.kenh_luc(m[1], "2026-12-01")["chu_de"], "hai")

    def test_kenh_khong_ten(self):
        ds = [{"cid": "1", "handle": ""}, {"cid": "2", "handle": "@khong_co_that_xyz"}, {"cid": "3"}]
        self.assertEqual([x["cid"] for x in kho_kenh.da_duyet(ds)], ["2"])
        with patch.object(d1, "nick", side_effect=AssertionError("khong duoc di tiep")): self.assertEqual(d1.main(["1", "--kenh", ""]), 1)


if __name__ == "__main__": unittest.main()
