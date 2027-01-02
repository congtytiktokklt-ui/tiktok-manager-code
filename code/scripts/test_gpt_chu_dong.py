"""Kiem luong ChatGPT de xuat, Claude phan bien. Khong goi AI hay ghi so that."""
import datetime as dt
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch, MagicMock

import gpt_chu_dong as c
import gemini_youtube as g
import mo_rong as m
import nang_cap as n
import tu_xu_ly as t


class ChuDong(unittest.TestCase):
    def setUp(self):
        thu = tempfile.TemporaryDirectory()
        self.addCleanup(thu.cleanup)
        self.thu = Path(thu.name)
        self.enterContext(patch.object(c, "THU", self.thu))
        self.enterContext(patch.object(c.dk, "THU", self.thu))
        self.enterContext(patch.object(c, "san_sang", return_value=True))
        self.h = "x.tinh"
        self.nguon = {self.h: "def tinh(v):\n    return v or 7"}
        self.de = dict(ham=self.h, ten="Số không", vi="Không lấy nhầm giá trị dự phòng",
                       cu="return v or 7", moi="return 7 if v is None else v",
                       test="from x import tinh\nassert tinh(0)==0")

    def test_de_tai_mot_luot_moi_ngay(self):
        x = dict(ten="Nút dây", vi="Bỏ nếu chỉ có lý thuyết", tu=["camping knots", "camping knots", "rope strength", "https://example.org"])
        with patch.object(c.dk, "tra_json", return_value=x) as hoi:
            k = dict(khoa="A", noi_dung="Đi rừng")
            a = c.de_tai(k, [])
            self.assertEqual(a["tu"], ["camping knots", "rope strength"])
            self.assertEqual(a, c.de_tai(k, []))
            self.assertEqual(c.de_tai(dict(k, khoa="B"), []), {})
            self.assertEqual(hoi.call_count, 1)

    def test_giao_dung_mot_lan(self):
        import cum, cau_hinh_ai
        self.enterContext(patch.object(cum, "phu_trach", return_value=True))
        self.enterContext(patch.object(cau_hinh_ai, "kiem", return_value={}))
        self.enterContext(patch.object(m, "ke_hoach", return_value=dict(khoa="a", kieu="dao_sau", noi_dung="Câu cá", vi_sao="tăng")))
        self.enterContext(patch.object(g, "HANG_DOI", str(self.thu / "hang_doi.json")))
        self.enterContext(patch.object(g, "OUT", str(self.thu)))
        with patch.object(c, "de_tai", return_value={"ten": "Câu cá nhỏ"}) as hoi:
            self.assertFalse(m.giao(False))
            self.assertTrue(m.giao(True))
            self.assertFalse(m.giao(True))
            self.assertEqual(hoi.call_count, 1)
            self.assertEqual(m._ds()[0]["noi_dung"], "Câu cá nhỏ")
            self.assertEqual(m._ds()[0]["tu_chon"]["khoa"], "a")

    def test_gioi_han_ban_va(self):
        self.assertEqual(c.hop_le(self.de, self.nguon), self.de)
        for k, v in [("ham", "../a"), ("cu", "v"), ("moi", "return open('a')"),
                     ("moi", "return v\ndef hack(): pass"), ("moi", "return ("),
                     ("test", "import os\nassert tinh(0)==0"), ("test", "")]:
            self.assertFalse(c.hop_le(dict(self.de, **{k:v}), self.nguon))

    def test_cho_claude_va_bo_ban_cu(self):
        self.enterContext(patch.object(m, "_ds", return_value=[]))
        self.enterContext(patch.object(c, "trich", return_value=self.nguon))
        with patch.object(c.dk, "tra_json", return_value=self.de) as hoi:
            self.assertEqual(c.soan("nhap"), self.de)
            self.assertEqual(c.soan("nhap"), self.de)
            self.assertEqual(hoi.call_count, 1)
            self.nguon[self.h] += " + 1"
            self.assertFalse(c.soan("nhap"))
            self.assertFalse(list(self.thu.glob("*.py")))

    def test_thieu_phan_bien(self):
        self.assertIn("phản biện", n.phan_bien_gpt(str(self.thu), self.de))
        self.assertEqual(c.doc(self.thu / "DE_XUAT_GPT.json"), self.de)
        with patch.object(n, "tim", return_value={"tac_gia":"ChatGPT", "ham_gpt":"x.tinh"}), patch.object(n, "khac", return_value=(["scripts/test_a.py","scripts/x.py"], [], 1)):
            kq = dict(ten="A", thu_nghiem="Thử số không, giữ được số không", do_lai="Kiểm sau 24 giờ, sai số thì quay lại")
            self.assertTrue(n.thieu_bang_chung("ma", "", kq))
            self.assertFalse(n.thieu_bang_chung("ma", "", dict(kq, quyet_dinh="giu", phan_bien="So với trường hợp thiếu số, kết quả khác nhau")))

    def test_loi_khong_duoc_tu_chot(self):
        d = {"viec":[dict(ma="ma", khoa="a", tt="dang", ban_gpt=True)], "nghi":{}}
        with patch.object(t, "doc", return_value=d), patch.object(t, "ghi") as ghi:
            self.assertNotEqual(t.bao_xong("ma","da_sua","xong"), 0)
            ghi.assert_not_called()
            self.assertEqual(t.bao_xong("ma","da_sua","đã đo", "bac - số còn thiếu, đã đối chiếu lần quét mới"), 0)
            self.assertNotIn("do_lai", d["viec"][0])

    def test_loi_do(self):
        yt = MagicMock()
        tyt = MagicMock()
        lay = yt.YoutubeDL.return_value.__enter__.return_value.extract_info
        with patch.dict(sys.modules, {"yt_dlp": yt, "tim_link_yt":tyt}):
            for tac, ly, lan in [([TimeoutError(),TimeoutError()], "qua_gio", 2),
                                 ([ValueError("429")], "chan", 1),
                                 ([{"entries":[]}], "rong", 1),
                                 ([{"entries":[{"id":"x"}]}], "thieu_view", 1)]:
                lay.reset_mock()
                lay.side_effect = tac
                k = {"cid":"x"}
                self.assertFalse(g.do_nhieu_kenh([k], 1, 1))
                self.assertEqual(k["_loi_do"], ly)
                self.assertEqual(lay.call_count, lan)
            lay.side_effect = [TimeoutError(), {"entries":[{"id":"x","view_count":0}]}]
            self.assertFalse(g.do_nhieu_kenh([k], 1, 1))
            self.assertNotIn("_loi_do", k)
            tyt.bi_chan.assert_called_once()

    def test_khong_dem_trung_kenh(self):
        hom = dt.date(2026,12,29)
        x = dict(xong_luc="2026-12-23",trang_thai="xong",thong_ke={"dat":1},kenh_dat=[{"cid":"a"}])
        r = c.thong_ke([x, dict(x,de_gpt={"ten":"a"}),dict(x,xong_luc="2026-12-22"),dict(x,trang_thai="cho")],hom)
        self.assertEqual((r["luot"],r["kenh"],r["gpt_ra"],r["da_dem"]),(2,1,1,0))


if __name__ == "__main__":
    unittest.main()
