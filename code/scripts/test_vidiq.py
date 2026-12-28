"""Kiem thu offline: khong goi vidIQ that."""
import io, json, tempfile, unittest, urllib.error
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import cau_hinh_ai, vidiq as v

K = {"channelId": "UC1", "handle": "@a", "channelTitle": "A", "subscriberCount": 9, "email": "x@y.z"}


class ThuVidiq(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(); self.addCleanup(t.cleanup); self.goc = Path(t.name)
        self.tep = self.goc / "api_keys.json"; self.tep.write_text(json.dumps({"gemini_api_key": "GIU", "vidiq_api_key": "k" * 30}))
        self.diem, self.goi_ = 0, []
        for o, n, g in ((v, "OUT", str(self.goc)), (v, "SO", str(self.goc / "so.json")), (v, "LOG", str(self.goc / "log.jsonl")),
                        (cau_hinh_ai, "TEP_KHOA", str(self.tep)), (v, "goi", self.goi)):
            p = patch.object(o, n, g); p.start(); self.addCleanup(p.stop)
        p = patch.dict("os.environ"); p.start(); self.addCleanup(p.stop); v.os.environ.pop("VIDIQ_API_KEY", None)

    def goi(self, ten, ts=None):
        self.goi_.append(ten)
        if ten == "vidiq_balance": return {"totalCredits": self.diem}
        if ten == "vidiq_daily_credits_claim": self.diem += 5; return {}
        self.diem -= 5; return {"channels": [K, {"handle": "thieu ma"}]}

    def tim(self, q="cat shorts", **k):
        with redirect_stdout(io.StringIO()): return v.tim_kenh(q, **k)

    def test_nhan_diem_tang_1_lan_va_nho_ket_qua(self):
        self.assertEqual([k["cid"] for k in self.tim()], ["UC1"]); n = len(self.goi_)
        self.assertEqual(len(self.tim("CAT")), 1); self.assertEqual(len(self.goi_), n)      # dung lai, khong ton diem
        self.assertEqual(self.tim("dog"), [])                                                # het diem, da nhan hom nay
        self.assertEqual((self.goi_.count("vidiq_daily_credits_claim"), self.goi_.count("vidiq_channel_search")), (1, 1))

    def test_con_diem_van_nhan_va_loi_nhan_khong_hong(self):
        self.diem = 100; self.assertEqual(v.con_diem(), 105); self.assertEqual(v.con_diem(), 105)
        (self.goc / "so.json").unlink()
        def hong(ten, ts=None):
            if ten == "vidiq_daily_credits_claim": raise RuntimeError("da nhan roi")
            return self.goi(ten, ts)
        with patch.object(v, "goi", hong), redirect_stdout(io.StringIO()): self.assertEqual(v.con_diem(), 105)

    def test_chua_co_khoa(self):
        self.tep.write_text("{}"); self.assertEqual(self.tim(), []); self.assertEqual(self.goi_, [])

    def test_luu_khoa(self):
        def chay(clip):
            with patch.object(v.subprocess, "run", lambda *a, **k: type("R", (), {"stdout": clip})), redirect_stdout(io.StringIO()) as ra: return v.luu_khoa(), ra.getvalue()
        self.assertEqual(chay("xin chao cac ban")[0], 1)
        ma, chu = chay("viq_" + "z" * 30 + "\r\n"); self.assertEqual(ma, 0); self.assertNotIn("zzz", chu)
        d = json.loads(self.tep.read_text(encoding="utf-8")); self.assertEqual((d["gemini_api_key"], d["vidiq_api_key"]), ("GIU", "viq_" + "z" * 30))


class ThuGoi(unittest.TestCase):
    def test_doc_sse_va_loi_khong_lo_khoa(self):
        def mo(rq, timeout=0):
            m = json.loads(rq.data); ra = io.BytesIO(("event: message\ndata: " + json.dumps({"id": m.get("id"), "result": {"content": [{"text": '{"totalCredits":7}'}]}})).encode())
            ra.headers = {"Mcp-Session-Id": "s"}; return ra
        with patch.object(v, "khoa_api", lambda: "BIMAT"):
            with patch.object(v.urllib.request, "urlopen", mo): self.assertEqual(v.goi("vidiq_balance"), {"totalCredits": 7})
            def hong(*a, **k): raise urllib.error.HTTPError("u", 401, "BIMAT", {}, None)
            with patch.object(v.urllib.request, "urlopen", hong), self.assertRaises(RuntimeError) as e: v.goi("vidiq_balance")
            self.assertNotIn("BIMAT", str(e.exception))


if __name__ == "__main__": unittest.main()
