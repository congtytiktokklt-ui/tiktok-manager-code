"""Thu chat Gemini tu do (web_chat_gemini.py) bang agy gia, khong goi AI, khong dung so that.   py -X utf8 scripts/test_chat_gemini.py"""
import io, json, os, sys, tempfile, threading, time, unittest, urllib.error, urllib.parse, urllib.request
from unittest.mock import patch
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import antigravity as ag, cau_hinh_ai, web_bang, web_chat_gemini as w, web_quyen

KHOA = "KHOA-BI-MAT-THU-123"
MA = "00000000-0000-0000-0000-000000000000"


def dong(chu="Xin chào", tac_tu="hoidap", ket=None, tim=None):
    ra = [{"event": "init", "conversation_id": MA, "init": {"agent": tac_tu}}]
    if tim: ra.append({"event": "step_update", "step_update": {"step_type": "tool", "state": "ACTIVE", "tool_info": {"parameters": {"query": tim}}}})
    ra += [{"event": "step_update", "step_update": {"step_type": "agent_response", "step_index": 3, "text_delta": x}} for x in chu]
    return ra + [{"event": "result", "result": ket or {"status": "SUCCESS", "response": chu}}]


class AgyGia:
    """Popen gia. giu = Event: treo giua chung toi khi duoc tha hoac bi giet."""
    def __init__(self, ds, giu=None):
        self.ds, self.giu, self.pid, self.rc, self.goi = ds, giu, 1, None, None
        self.stdin = io.BytesIO(); self.stdin.close = lambda: None
        self.stdout = self._ra()
    def _ra(self):
        for i, x in enumerate(self.ds):
            if self.giu and i == len(self.ds) - 1: self.giu.wait(5)
            if self.rc is not None: return
            yield json.dumps(x).encode()
    def poll(self): return self.rc
    def wait(self, timeout=None): self.rc = self.rc or 0
    def kill(self): self.rc = 1; self.giu and self.giu.set()


class ThuChatGemini(unittest.TestCase):
    def setUp(self):
        tam = tempfile.TemporaryDirectory(ignore_cleanup_errors=True); self.addCleanup(tam.cleanup); self.tam = tam.name
        self.st = {"co_bin": True, "da_dang_nhap": True, "han_con": .8, "han_5h": .8}
        self.enterContext(patch.multiple(w, GOC=tam.name, _chay={}, _da_gui={}, _don_agy=lambda *a: None, _giet=lambda p: p and p.kill()))
        self.enterContext(patch.object(ag, "trang_thai_agy", side_effect=lambda *a, **k: self.st))
        self.enterContext(patch.object(cau_hinh_ai, "lay_khoa", return_value={"gemini_api_key": KHOA, "gemini_model": "m1", "gemini_model_du_phong": ["m2"]}))

    def agy(self, *a, **k):
        g = AgyGia(dong(*a, **{x: y for x, y in k.items() if x != "giu"}), k.get("giu"))
        def mo(lenh, **kw): g.goi = (lenh, kw); return g
        self.enterContext(patch.object(w.subprocess, "Popen", side_effect=mo)); return g

    def xong(self, cid):
        for _ in range(300):
            c = w.tra_cuoc(cid)
            if not c["dang_chay"]: return c
            time.sleep(.01)
        self.fail("treo")

    def test_hoi_va_nho_cau_truoc(self):
        self.agy("Chào Lan"); r = w.gui(None, "Tôi tên Lan"); c = self.xong(r["id"])
        self.assertEqual((c["tin"][1]["chu"], c["tin"][1]["nguon"], w.con_luot()), ("Chào Lan", "Gemini Pro", w.TRAN_NGAY - 1))
        g = self.agy("Bạn tên Lan"); w.gui(r["id"], "Tôi tên gì?"); c = self.xong(r["id"]); gui = g.stdin.getvalue().decode()
        for x in ("Tôi tên Lan", "Chào Lan", "Tôi tên gì?"): self.assertIn(x, gui)
        self.assertEqual((len(c["tin"]), len(w.danh_sach()["ds"]), w.danh_sach()["ds"][0]["so"]), (4, 1, 2))
        self.assertIn("kể cả chuyện ngoài dự án", w.LOI_DAN)

    def test_chi_xem_khong_sua(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": KHOA}): g = self.agy(); self.xong(w.gui(None, "a; rm -rf /")["id"])
        lenh, kw = g.goi; self.assertEqual(lenh[1:3], ["--agent", "hoidap"])
        self.assertFalse([x for x in lenh if "skip-permissions" in x or "rm -rf" in x]); self.assertNotIn(KHOA, str(kw["env"]))
        with open(os.path.join(kw["cwd"], ".agents", "agents", "hoidap.md"), encoding="utf-8") as f: self.assertIn("\ntools: [search_web]\n", f.read())
        with open(lenh[lenh.index("--settings") + 1], encoding="utf-8") as f: q = json.load(f)["permissions"]
        self.assertEqual(q["allow"], ["mcp(du_an/*)"])
        for x in ("command(*)", "write_file(*)", "read_file(*)", "execute_url(*)"): self.assertIn(x, q["deny"])
        with open(os.path.join(kw["cwd"], ".agents", "mcp_config.json"), encoding="utf-8") as f: mc = json.load(f)["mcpServers"]
        self.assertEqual(list(mc), ["du_an"]); self.assertTrue(os.path.isfile(mc["du_an"]["args"][-1])); self.assertFalse(mc["du_an"]["command"].endswith("pythonw.exe"))

    def test_buoc_va_anh(self):
        d = dong("xong", "hoidap_anh"); d[1:1] = [{"event": "step_update", "step_update": {"step_type": "tool", "state": tt, "step_index": 2, "tool_info": {"parameters": {"ServerName": "du_an", "ToolName": "yt_kenh", "Arguments": {"kenh": ["https://www.youtube.com/@a", "@b"]}}}}} for tt in ("ACTIVE", "ACTIVE", "DONE")]
        g = AgyGia(d); ten = "a" * 12 + ".jpg"
        with patch.object(w.subprocess, "Popen", return_value=g), patch("web_chat.doc_anh", side_effect=lambda x: b"x" if x == ten else None):
            c = self.xong(w.gui(None, "", "m", ten + ",../x.jpg")["id"])
        self.assertEqual((c["tin"][1]["cong_cu"], c["tin"][0]["anh"], c["tieu_de"]), (["Đo kênh YouTube: @a, @b"], [ten], "Ảnh")); self.assertIn("/anh/", g.stdin.getvalue().decode())
        self.assertEqual(os.listdir(os.path.join(self.tam, "agy", "anh")), [])      # xong thi xoa ban chep
        for f, doc_tep in (("hoidap.md", False), ("hoidap_anh.md", True)):
            with open(os.path.join(self.tam, "agy", ".agents", "agents", f), encoding="utf-8") as h: self.assertEqual("read_file" in h.read().split("---")[1], doc_tep)
        self.assertNotIn("read_file", str(w.CAM_ANH["permissions"]["allow"]))

    def test_tac_tu_la_thi_khong_nhan(self):
        self.agy("đã chạy lệnh", tac_tu="default")
        with patch.object(w, "hoi_api", return_value=("dự phòng", "m1")): c = self.xong(w.gui(None, "x")["id"])
        self.assertEqual((c["tin"][1]["chu"], c["tin"][1]["nguon"]), ("dự phòng", "Gemini dự phòng"))

    def test_het_han_muc_bao_ro(self):
        self.agy(ket={"status": "ERROR", "error": "RESOURCE_EXHAUSTED: quota"})
        with patch.object(w.urllib.request, "urlopen", side_effect=urllib.error.HTTPError("https://x", 429, KHOA, {}, None)): c = self.xong(w.gui(None, "x")["id"])
        self.assertIn("hết hạn mức", c["tin"][1]["chu"]); self.assertTrue(c["tin"][1]["loi"]); self.assertEqual(w._lich_su(c["tin"]), [])
        self.st.update(han_con=.01); g = self.agy()
        with patch.object(w, "hoi_api", side_effect=w.HetHan()): c = self.xong(w.gui(None, "x")["id"])
        self.assertIsNone(g.goi); self.assertIn("hết hạn mức", c["tin"][1]["chu"])   # gan can: khong goi agy nua
        for goc, _, ds in os.walk(self.tam):
            for t in ds:
                with open(os.path.join(goc, t), encoding="utf-8") as f: self.assertNotIn(KHOA, f.read())

    def test_loi_la_van_bao(self):
        with patch.object(w, "hoi_agy", side_effect=ValueError("bí mật")), patch.object(w, "hoi_api", side_effect=OSError("x")): c = self.xong(w.gui(None, "x")["id"])
        self.assertIn("Hỏi lại", c["tin"][1]["chu"]); self.assertNotIn("bí mật", json.dumps(c, ensure_ascii=False))

    def test_dung_va_gui_trung(self):
        self.agy("một hai", giu=threading.Event()); r = w.gui(None, "x", "ma1"); cid = r["id"]
        for _ in range(200):
            if w.tra_cuoc(cid)["tin"][1]["chu"]: break
            time.sleep(.01)
        self.assertEqual(w.tra_cuoc(cid)["tin"][1]["chu"], "một hai")   # chu hien dan khi chua xong
        self.assertEqual(w.gui(None, "x", "ma1"), {"id": cid, "tb": "ok"}); self.assertIn("đang trả lời", w.gui(cid, "y", "ma2")["tb"]); self.assertIn("Dừng trước", w.xoa(cid)["tb"])
        w.dung(cid); c = self.xong(cid); self.assertIn("⏹ Đã dừng", c["tin"][1]["chu"]); self.assertEqual(w.gui(None, "x", "ma1")["id"], cid); self.assertEqual(w._dem()["n"], 1)
        self.assertEqual(w.xoa(cid)["tb"], "ok"); self.assertTrue(w.tra_cuoc(cid)["mat"])

    def test_gioi_han(self):
        self.assertIn("dài quá", w.gui(None, "a" * 6001)["tb"]); self.assertNotIn("id", w.gui(None, "  "))
        w._ghi_json(os.path.join(self.tam, "dem.json"), {"ngay": w.dt.date.today().isoformat(), "n": w.TRAN_NGAY}); self.assertIn("Hôm nay đã hỏi đủ", w.gui(None, "x")["tb"])
        for xau in ("../dem", "..\\dem", "", "a" * 11, "a" * 12 + "/.."): self.assertIsNone(w.doc(xau))
        self.assertLess(len(urllib.parse.urlencode({"chu": "ế" * w.CHU_TOI_DA, "ma": "x" * 30, "id": "a" * 12})), 65536)

    def test_lich_su_dai(self):
        cap = lambda i, n: [{"ai": "ban", "chu": f"hoi{i}"}, {"ai": "ai", "chu": "đ" * n, "xong": True}]
        ls = w._lich_su(sum((cap(i, 3000) for i in range(20)), [])); self.assertEqual(ls[-2]["chu"], "hoi19")
        self.assertLess(len(w.soan(ls, "ế" * w.CHU_TOI_DA).encode()), 58000); self.assertEqual(len(w._lich_su(cap(0, 90000))), 2)

    def test_web_khoi_dong_lai(self):
        w._ghi_json(w._tep("a" * 12), {"id": "a" * 12, "tieu_de": "t", "sua": 1, "tin": [{"ai": "ban", "chu": "x"}, {"ai": "ai", "chu": "", "xong": False, "buoc": "Đang nghĩ"}]})
        m = w.tra_cuoc("a" * 12)["tin"][1]; self.assertTrue(m["xong"] and m["loi"]); self.assertIn("khởi động lại", m["chu"])

    def test_quyen(self):
        sv = web_bang.ThreadingHTTPServer(("127.0.0.1", 0), web_bang.XuLy); sv.daemon_threads = True; threading.Thread(target=sv.serve_forever, daemon=True).start()
        self.addCleanup(sv.server_close); self.addCleanup(sv.shutdown)
        class KhongChuyen(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a): return None
        mo = urllib.request.build_opener(KhongChuyen)
        import cum; ma = cum.may_nay()["ma_may"]
        def goi(duong, d=None, **h):
            try:
                with mo.open(urllib.request.Request(f"http://127.0.0.1:{sv.server_port}{duong}", data=d, headers=h), timeout=20) as r: return r.status, r.read().decode()
            except urllib.error.HTTPError as x: return x.code, ""
        net = {"Cf-Connecting-Ip": "9.9.9.9"}
        for vai in (None, "xem"):
            with patch.object(web_quyen, "tra", return_value=vai and {"trang_thai": "duyet", "vai": vai}), patch.object(w, "gui") as g:
                for goc in ("", f"/may/{ma}"):
                    for d in ("/nghien-cuu/chat", "/app/api/gemini-chat-ds", "/app/api/gemini-chat-cuoc?id=" + "a" * 12): self.assertIn(goi(goc + d, **net)[0], (303, 403), (vai, goc + d))
                    for d in ("gui", "dung", "xoa"): self.assertEqual(goi(goc + w.API + d, b"chu=x", **net)[0], 403, (vai, d))
                g.assert_not_called()
        with patch.object(web_quyen, "tra", return_value={"trang_thai": "duyet", "vai": "chu"}):
            ma_tt, h = goi("/nghien-cuu/chat", **net); self.assertEqual(ma_tt, 200); self.assertIn("Hỏi Gemini…", h); self.assertNotIn(KHOA, h)
            self.agy("Chào"); r = json.loads(goi(f"/may/{ma}{w.API}gui", b"chu=hi", **net)[1]); self.assertEqual(self.xong(r["id"])["tin"][1]["chu"], "Chào")
            self.assertEqual(goi(f"/may/{ma}{w.API}gui", b"chu=hi", Origin="https://la.example", **net)[0], 403)


if __name__ == "__main__": unittest.main()
