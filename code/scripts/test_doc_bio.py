"""28/12: 1 nick qua gio khong duoc lam gay ca luot quet follower; ma loi tam phai doc lai. Khong goi app."""
import json, os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import doc_bio as db


class T(unittest.TestCase):
    def chay(self, tra_loi, da_co=(), so_nick=4, truoc=()):
        """tra_loi: {uid: [ket qua / Exception lan luot]}, het thi doc duoc."""
        goi = []
        def gia(ten, ts, timeout=0):
            uid = ts["script"].split("/@")[1].split("?")[0]; goi.append(uid)
            ds = tra_loi.get(uid) or []
            r = ds.pop(0) if ds else {"uid": uid, "code": 0, "fl": 5}
            if isinstance(r, Exception): raise r
            return {"value": r}
        with tempfile.TemporaryDirectory() as d:
            vao, ra = os.path.join(d, "a.json"), os.path.join(d, "b.jsonl")
            with open(vao, "w", encoding="utf-8") as f: json.dump([{"pid": i, "uid": f"n{i}"} for i in range(1, so_nick + 1)], f)
            with open(ra, "w", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in da_co)
            with open(os.path.join(d, "quet_0101.jsonl"), "w", encoding="utf-8") as f: f.writelines(json.dumps(x) + "\n" for x in truoc)
            with mock.patch.object(db.may, "json_tool", gia), mock.patch.object(db.time, "sleep"), \
                 mock.patch.object(db, "_pid_da_ban", return_value=set()):
                db.quet(vao, ra, 2)
            with open(ra, encoding="utf-8") as f: return [json.loads(l) for l in f], goi

    def test_qua_gio_1_lan_thi_thu_lai(self):
        kq, _ = self.chay({"n2": [RuntimeError("Lỗi: Promise timeout")]})
        self.assertEqual([x["pid"] for x in kq], [1, 2, 3, 4])

    def test_qua_gio_mai_thi_bo_nick_do_di_tiep(self):
        kq, _ = self.chay({"n2": [RuntimeError("Lỗi: Promise timeout")] * 3})
        self.assertEqual([x["pid"] for x in kq], [1, 3, 4])

    def test_3_nick_qua_gio_lien_thi_dung(self):
        q = lambda: [RuntimeError("Promise timeout")] * 3
        kq, goi = self.chay({"n1": q(), "n2": q(), "n3": q()})
        self.assertEqual(kq, []); self.assertNotIn("n4", goi)

    def test_ma_tam_da_ghi_thi_doc_lai_ma_chet_thi_khong(self):
        kq, goi = self.chay({}, da_co=[{"pid": 1, "uid_db": "n1", "code": 100004}, {"pid": 2, "uid_db": "n2", "code": 10221}])
        self.assertIn("n1", goi); self.assertNotIn("n2", goi)

    def test_loi_khac_van_bao(self):
        with self.assertRaises(RuntimeError): self.chay({"n1": [RuntimeError("Không nối được Tiktok Manager")]})

    def test_tu_nhien_ve_0_thi_doc_lai(self):
        r0 = lambda u: {"uid": u, "code": 0, "fl": 0}
        truoc = [{"pid": 1, "uid": "n1", "code": 0, "fl": 67}, {"pid": 2, "uid": "n2", "code": 0, "fl": 2}, {"pid": 3, "uid": "n3", "code": 0, "fl": 40}]
        kq, goi = self.chay({"n1": [r0("n1"), {"uid": "n1", "code": 0, "fl": 71}], "n2": [r0("n2")], "n3": [r0("n3")] * 3}, truoc=truoc)
        cuoi = {x["pid"]: x["fl"] for x in kq}
        self.assertEqual(cuoi, {1: 71, 2: 0, 3: 0, 4: 5})
        self.assertEqual([goi.count(u) for u in ("n1", "n2", "n3")], [2, 1, 3])

    def test_doc_lai_loi_khong_hong_luot(self):
        kq, _ = self.chay({"n1": [{"uid": "n1", "code": 0, "fl": 0}, RuntimeError("Không nối được")]}, truoc=[{"pid": 1, "uid": "n1", "code": 0, "fl": 67}])
        self.assertEqual([x["fl"] for x in kq], [0, 5, 5, 5])


if __name__ == "__main__":
    unittest.main()
