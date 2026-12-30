"""Tai hien loi 30/12: tep dich dang bi mo (Windows) luc thay tep. py -X utf8 scripts/test_ghi_ben.py"""
import json, os, sys, tempfile, threading, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import antigravity as ag, cum, ghi_ben, khoa_viec, san_kenh_no as san


class T(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        self.f = os.path.join(self.t.name, "a.json")
        with open(self.f, "w") as f: f.write('{"cu": 1}')

    def doc(self, f=None):
        with open(f or self.f, encoding="utf-8") as h: return json.load(h)

    def test_dang_bi_mo_thi_cho_roi_ghi_duoc(self):
        for ghi in (ag.ghi_json, san._ghi_json):
            h = open(self.f); hen = threading.Timer(1.0, h.close); hen.start()
            ghi(self.f, {"moi": 2}); hen.join()
            self.assertEqual(self.doc(), {"moi": 2})
        self.assertEqual(os.listdir(self.t.name), ["a.json"])

    def test_giu_mai_thi_bao_loi_va_giu_tep_cu(self):
        with open(self.f):
            with self.assertRaises(PermissionError): ghi_ben.ghi_json(self.f, {"moi": 2}, cho=0.3)
        self.assertEqual(self.doc(), {"cu": 1}); self.assertEqual(os.listdir(self.t.name), ["a.json"])

    def test_tu_khoa_hong_thi_chu_de_chua_bi_danh_dau_da_nhan(self):
        d = os.path.join(self.t.name, "data"); os.makedirs(d)
        dx = os.path.join(d, "dx.json"); thu = os.path.join(d, "thu_chu_de.json")
        ghi_ben.ghi_json(dx, {"chu_de": {"x": {"ngay": "2026-12-30", "tu_khoa": ["k"]}}}); ghi_ben.ghi_json(thu, {"chu_de": {}})
        def ghi(f, v):
            if "tu_khoa" in f: raise PermissionError(5, "x")
            ghi_ben.ghi_json(f, v)
        with patch.object(ag, "DA", self.t.name), patch.object(ag, "CHU_DE_MOI", dx), patch.object(cum, "phu_trach", lambda v: True), \
             patch.object(khoa_viec, "giu", lambda *a, **k: True), patch.object(khoa_viec, "tha", lambda *a: 0):
            with patch.object(ag, "ghi_json", ghi), self.assertRaises(PermissionError): ag.nhan_chu_de_moi(True)
            self.assertEqual(self.doc(thu)["chu_de"], {})
            self.assertEqual(ag.nhan_chu_de_moi(True), 1)
        self.assertIn("x", self.doc(thu)["chu_de"])


if __name__ == "__main__": unittest.main()
