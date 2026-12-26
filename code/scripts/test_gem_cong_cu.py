"""Thu bo cong cu cua chat Gemini (gem_cong_cu.py), khong goi mang.   py -X utf8 scripts/test_gem_cong_cu.py"""
import datetime as dt, io, json, os, re, sys, unittest
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import gem_cong_cu as g

doc = lambda r: json.loads(r[0]["text"])


class ThuCongCu(unittest.TestCase):
    def test_giao_thuc(self):
        vao = [{"id": 1, "method": "server/discover"}, {"id": 2, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}}, {"method": "notifications/initialized"},
               {"id": 3, "method": "tools/list"}, {"id": 4, "method": "tools/call", "params": {"name": "rm", "arguments": {}}}]
        ra = io.StringIO(); g.phuc_vu(iter([json.dumps(x) for x in vao] + ["hong"]), ra); d = {x["id"]: x for x in map(json.loads, ra.getvalue().splitlines())}
        self.assertEqual(sorted(d), [1, 2, 3, 4]); self.assertIn("error", d[1]); self.assertEqual(d[2]["result"]["protocolVersion"], "2025-11-25")
        self.assertEqual({x["name"] for x in d[3]["result"]["tools"]}, set(g.CONG_CU)); self.assertIn("loi", doc(d[4]["result"]["content"]))

    def test_khong_co_duong_ghi(self):
        """Bo cong cu chi doc: khong goi mcp.py, khong mo tep de ghi, khong chay lenh."""
        with open(g.__file__, encoding="utf-8") as f: ma = f.read()
        for x in (r"import mcp\b", r"subprocess", r"os\.(remove|replace|system|makedirs)", r"open\([^)]*[\"'][wa]b?[\"']", r"\b(update|insert|delete) ", r"danh_gia_handle"): self.assertIsNone(re.search(x, ma), x)

    def test_tai_lieu_chi_theo_ten(self):
        for x in ("../data/bi_mat/api_keys.json", "C:/Windows/win.ini", "bi_mat", ""): self.assertIn("loi", doc(g.goi("tai_lieu", {"ten": x})))
        self.assertFalse([f for f in g._ds_tai_lieu().values() if "bi_mat" in f or "lo_" in f or not f.endswith(".md")]); self.assertIn("chu", doc(g.goi("tai_lieu", {"ten": "so_tri_thuc"})))

    def test_vua_co(self):
        r = json.loads(g._vua({"a": ["đ" * 50] * 500, "b": 1})); self.assertGreater(r["da_bot"], 0); self.assertEqual(r["b"], 1)
        self.assertLessEqual(len(g._vua({"a": ["đ" * 50] * 500}).encode()), g.BYTE_RA); self.assertIn("loi", json.loads(g._vua({"a": "đ" * 9000})))

    def test_loi_khong_lo_khoa(self):
        def hong(**k): raise RuntimeError("https://x/?key=KHOA-BI-MAT")
        with patch.dict(g.CONG_CU, {"nick": (hong, *g.CONG_CU["nick"][1:])}): self.assertNotIn("KHOA", g.goi("nick", {"tim": "1", "la": 2})[0]["text"])
        self.assertIn("thieu tham so", g.goi("nick", {})[0]["text"])

    def test_tom_kenh(self):
        ngay = lambda n: (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=n)).isoformat()
        sh = [{"id": f"v{i}", "ten": "t", "ngay": ngay(i), "view": 10_000 if i else 5, "giay": 70 if i < 10 else 30, "cc": i == 3} for i in range(40)]
        r = g.tom_kenh(sh, []); self.assertEqual((r["trung_vi_view"], r["so_bai_60_180_giay"], r["so_bai_giay_phep_cc"], r["qua_moc_loc"]), (10_000, 10, 1, True))   # bai duoi 2 ngay khong keo trung vi
        self.assertFalse(g.tom_kenh(sh[:20], [])["qua_moc_loc"]); self.assertFalse(g.tom_kenh([], [])["qua_moc_loc"])
        for a, b in (("https://youtube.com/shorts/-mfp3da2gh4?x=1", "-mfp3da2gh4"), ("https://youtu.be/aY0XAghc_RA", "aY0XAghc_RA"), ("https://evil.com", "")): self.assertEqual(g._ma_video(a), b)


if __name__ == "__main__": unittest.main()
