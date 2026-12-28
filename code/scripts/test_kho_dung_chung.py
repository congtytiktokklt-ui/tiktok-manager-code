"""28/12: kenh con gan duoc phai nam trong ban gui may kia, du kho co hang nghin kenh."""
import json, os, sys, tempfile, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kho_du_lieu as q


class T(unittest.TestCase):
    def test_con_dung_di_truoc(self):
        ds = [{"cid": f"c{i}", "sub": 9, "key": "a" if i < 45 else "b", "dat": True} for i in range(50)] + [{"cid": "to", "sub": 9e5, "dat": True}]
        with tempfile.TemporaryDirectory() as g, patch.object(q, "TEP_KENH_GON", os.path.join(g, "x.jsonl")), patch.object(q, "doc_kenh_dat", return_value=ds), \
                patch.object(q, "_cid_con_dung", return_value={"c40", "c41", "to"}), patch.object(q, "_dong_may_khac", return_value=[]):
            self.assertEqual(q.xuat_kenh_dat_gon(10), 10)
            with open(q.TEP_KENH_GON, encoding="utf-8") as f: r = [json.loads(x)["cid"] for x in f]
        self.assertEqual(r[:3], ["c40", "c41", "to"]); self.assertEqual(len(set(r)), 10)


if __name__ == "__main__": unittest.main()
