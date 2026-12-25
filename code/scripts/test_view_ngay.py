"""View tang them moi ngay + view tuc thoi trang nick."""
import json, os, sys, tempfile, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import view_ngay, web_nick


class ViewNgay(unittest.TestCase):
    def test_tang_quy_24_gio(self):
        t = 1_797_000_000
        a = [{"pid": 1, "ok": True, "video": [{"awemeId": "a", "play": 100, "createTime": t - 9}, {"awemeId": "c", "play": 50, "createTime": t - 9}]}]
        b = [{"pid": 1, "ok": True, "video": [{"awemeId": "a", "play": 160, "createTime": t - 9}, {"awemeId": "b", "play": 40, "createTime": t + 9},
                                                 {"awemeId": "c", "play": 0, "createTime": t - 9}, {"awemeId": "x", "play": 999, "createTime": t - 99}]},
             {"pid": 2, "ok": False, "video": []}]
        with tempfile.TemporaryDirectory() as g:
            ds = []
            for ten, rs, luc in (("1", a, t), ("2", b, t + 43200)):
                p = os.path.join(g, ten); ds.append((luc, p))
                with open(p, "w", encoding="utf-8") as f: f.writelines(json.dumps(r) + "\n" for r in rs)
            ra = view_ngay.tinh(ds)
        self.assertEqual([x["tang"] for x in ra.values()], [200])   # (60 + 40) x 2; bai cu moi thay va so tut khong tinh

    def test_xem_ngay_loi_khong_thanh_0(self):
        import do_luot_xem as dl
        with patch.object(dl, "doc_ytdlp", return_value={"ok": False, "video": []}) as m:
            self.assertIn("loi", web_nick.xem_ngay(-1))
            m.return_value = {"ok": True, "video": [{"awemeId": "a", "play": 7}, {"awemeId": "b", "play": None}]}
            self.assertEqual(web_nick.xem_ngay(-1)["xem"], {"a": 7}); web_nick.xem_ngay(-1)
            self.assertEqual(m.call_count, 2)   # lan 3 lay ban giu 5 phut
        web_nick._XEM.pop(-1, None)


if __name__ == "__main__": unittest.main()
