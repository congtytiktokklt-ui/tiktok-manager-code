"""01/01/2027 Cham video tu lam sau 24 gio so voi muc thuong cua nick. So GIA, khong goi app. py -X utf8 scripts/test_ket_qua_tu_lam.py"""
import json, os, shutil, subprocess, sys, tempfile, unittest
from unittest.mock import patch
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import ket_qua_tu_lam as q
GIO = 3600
MUC = {"5": {"24": [1000, 20], "48": [2000, 20]}}


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.addCleanup(shutil.rmtree, self.d, True)
        for x in (patch.object(q, "DO", os.path.join(self.d, "do.json")), patch.object(q, "MUC", os.path.join(self.d, "muc.json")), patch.object(q, "DA", self.d)): x.start(); self.addCleanup(x.stop)
    def ghi(self, p, d):
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as f: f.write(d if isinstance(d, str) else json.dumps(d))

    def test_cham_dung_moc(self):
        c = lambda *do: q.cham({"do": [list(x) for x in do]}, MUC["5"])
        self.assertIsNone(c((3, 900), (23.9, 5000))); self.assertIsNone(q.cham(None, MUC["5"]))
        self.assertEqual(c((3, 9), (25, 1500), (60, 9000)), {"xem": 1500, "gio": 25, "thuong": 1000, "ti": 1.5})   # lan DAU sau 24 gio, khong lay so dep hon ve sau
        self.assertIsNone(c((50,1500)))
        self.assertEqual(q.cham({"do":[[50,1500]]}, MUC["5"],48)["ti"],.75)
        self.assertIsNone(c((27,1200)))
        self.assertIsNone(q.cham({"do":[[82,1500]]}, MUC["5"],48))
        self.assertIsNone(q.cham({"do": [[26, 9]]}, {})["ti"]); self.assertEqual(c((26, 0))["ti"], 0)

    def test_muc_thuong_bo_bai_tu_lam(self):
        ds = [{"pid": 5, "aweme": str(i), "tao": f"2026-12-{i:02}", "view_24h": 100 * (i > 5), "view_48h": None} for i in range(1, 26)] + [{"pid": 5, "aweme": "tl", "tao": "2026-12-30", "view_24h": 99999}, {"pid": 5, "aweme": "kin", "tao": "2026-12-30", "view_24h": 99999, "rieng_tu": True}, {"pid": 6, "aweme": "z", "tao": "1", "view_24h": 1}]
        self.ghi(os.path.join(self.d, "data", "kho_video", "kho_video.jsonl"), "\n".join(map(json.dumps, ds)) + "\nhong")
        self.assertEqual(q.muc_thuong({5, 6}, {"tl"}), {"5": {"24": [100, 20]}})   # 20 bai moi nhat; #6 chi 1 bai → khong du de so

    def test_do_va_tong(self):
        nay = 1_000_000_000; b = lambda ma, tuoi, xem, giay=200: {"awemeId": ma, "createTime": nay - tuoi * GIO, "play": xem, "duration": giay * 1000, "like": 1}
        hen = [{"ma": m, "bai": m, "nick": p, "tt": tt, "ten": "T|" + m, "luc": nay - t * GIO, "giay": None} for m, p, tt, t in (("a", 5, "len", 30), ("b", 5, "len", 5), ("c", 6, "len", 30), ("d", 5, "hen", 0), ("e", 5, "len", 400))]; goi = []
        def doc(p):
            goi.append(p)
            if p == 6: raise RuntimeError("app ban")
            return [b("a", 26, 1500), b("b", 5, 70, 60)]
        s = q.do(hen, doc, nay); self.assertEqual((goi, s["hong"], sorted(s["bai"])), ([5, 6], [6], ["a", "b"]))   # bai qua 8 ngay thi thoi, nick hong thi noi ra
        self.ghi(q.DO, s); self.ghi(q.MUC, MUC); t = q.them_kq(hen,nay)
        self.assertEqual((t["n"], t["hon"], t["giua"], t["dai"]["n"], t["ngan"]["n"], t["doi"]), (1, 1, 1.5, 1, 0, 1)); self.assertEqual(t["tre"],2); self.assertEqual((hen[1]["xem"], hen[1].get("kq"), hen[0]["kq"]["ti"]), (70, None, 1.5))
        m = q.viet(hen, t, lambda x: {"link": "https://y/1"}); self.assertIn("| 1.5 | #5 | 200s | 1.500 / 1.000 | T/a | https://y/1 |", m); self.assertIn("mới là dấu hiệu", m); self.assertNotIn("T/b", m); self.assertNotIn("ĐÃ DÙNG", m); self.assertIn("chọn lại:** aa, bb", q.viet(hen, t, lambda x: None, {"bb": {1}, "aa": {2}}))
        os.remove(q.DO); self.assertEqual(q.them_kq([])["n"], 0); self.assertIn("Chưa bài nào", q.nhan_xet(q.them_kq([])))

    def test_web(self):
        import web_key
        js = web_key.JS_KEY; i = js.index("const tlSo="); doan = js[i:js.index("const tlLuc=")]
        kt = "const assert=require('assert'),f=x=>Number(x).toLocaleString('vi-VN');" + doan + """
const nay=new Date(Date.now()+7*36e5).toISOString().slice(0,16).replace('T',' '),n={n:15,hon:3,giua:.25,doi:16,luc:nay,dai:{n:2,hon:1,giua:1.2},ngan:{n:0}};let h=tlKQ(n);
for(const t of ['3/15','đạt 25%','Từ 2 phút: 1/2 bài hơn (còn ít bài, chưa kết luận)'])assert.ok(h.includes(t),t+h);assert.ok(!/Dưới 2 phút|Số cũ|undefined|NaN/.test(h),h);
assert.ok(tlKQ({...n,luc:'2026-12-01 10:00'}).includes('Số cũ'));h=tlKQ({n:0,hon:0,giua:null,doi:2,luc:null,dai:{n:0},ngan:{n:0}});assert.ok(!/NaN|null|0%/.test(h),h);assert.equal(tlKQ(null),'');
assert.ok(tlSo({ti:1.5,thuong:10}).includes('Hơn')&&tlSo({ti:.8,thuong:10}).includes('Gần bằng')&&tlSo({ti:.1,thuong:10}).includes('Kém')&&tlSo({ti:null}).includes('chưa đủ bài')&&tlSo(undefined).includes('sau 24 giờ'));"""
        r = subprocess.run(["node", "-"], input=kt, capture_output=True, encoding="utf-8"); self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__": unittest.main()
