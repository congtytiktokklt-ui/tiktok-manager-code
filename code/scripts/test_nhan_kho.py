"""30/12: nhan chu de kho lay tu ngach nho AI doc tieu de; moi ngach deu co nhan, AI khong ro thi khong giu tu khoa luc tim."""
import json, os, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import chu_de_lon as l, kho_kenh as k


class T(unittest.TestCase):
    def test_moi_ngach_co_nhan(self):
        with open(os.path.join(k.DA, "data", "cham_kenh", "ma_ngach.json"), encoding="utf-8") as f: ma = json.load(f)
        self.assertEqual([x for x in ma if not l.nhan_tu_ngach(*x)], [])
        self.assertEqual(l.nhan_tu_ngach("sinh tồn/câu cá", "cau ca song ho"), "thien nhien - sinh ton")
        self.assertEqual(l.nhan_tu_ngach("sinh tồn/câu cá", "dong vat hoang da"), "dong vat hoang da - san moi")
        self.assertIsNone(l.nhan_tu_ngach("?", "?")); self.assertIsNone(l.nhan_tu_ngach(None, None))

    def test_thu_tu_nhan(self):
        import chuoi_89 as c, kiem_tich_xanh as kx, loc_noi_dung as n
        m = lambda cid, t: {"cid": cid, "handle": "@" + cid, "sub": 9000, "so_shorts_mau": 60, "mau": [t] * 5}  # noqa: E731
        ds = [m("go", "the best of the day"), m("mo", "the best of the day"), m("that", "the best of the day"), m("sua", "the best of the day"), m("chua", "the best of the day")]
        d = {"cham_kenh/kenh.json": {"go": {"lon": "nghệ thuật/thủ công", "nho": "go / dieu khac go", "dang": "that"}, "mo": {"lon": "?", "nho": "?", "dang": "khong_ro"},
                                     "that": {"lon": "?", "nho": "?", "dang": "that"}},
             "kho_kenh_nhan_sua.json": {"sua": {"go": {"chu_de": "nau an - cong thuc"}, "sua": {"chu_de": "hai - fail"}}}}
        with patch.object(c, "loc_so_bo", return_value=(ds, None)), patch.object(c, "dung_chu_de", return_value="thu cung - dong vat"), patch.object(kx, "ket_qua", return_value={}), \
             patch.object(k, "kenh_trong_app", return_value=set()), patch.object(k, "doc_danh_gia_cd", return_value={"cam": [], "trong_so": {}}), \
             patch.object(n, "ly_do", return_value=None), patch.object(k, "doc_json", side_effect=lambda t, mac=None: d.get(t, mac)):
            ra = {x["cid"]: x["chu_de"] for x in k.kho()}
        self.assertEqual(ra, {"go": "ve - nghe thuat", "mo": "doi song", "that": "doi song", "chua": "thu cung - dong vat", "sua": "hai - fail"})


if __name__ == "__main__": unittest.main()
