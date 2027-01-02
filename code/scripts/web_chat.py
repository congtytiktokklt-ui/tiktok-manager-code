"""CHAT VOI CLAUDE QUA WEB (12/12) — dien thoai nhan tin cho Claude chay TREN MAY (M1/M2), nhu ngoi truoc may.

Moi may dung tai khoan Claude cua chinh may do (Claude Code CLI, dang nhap 1 lan: `claude auth login`).
Moi tin nhan → `claude -p <tin> --output-format stream-json --verbose --include-partial-messages --permission-mode auto [--resume <phien>]`
o thu muc du an (doc CLAUDE.md, skill, luat nhu moi phien). Che do "auto" = co bo kiem duyet tung lenh.
20/12 muot hon: chu hien dan tung chu; dong trang thai "dang lam gi · bao lau" + nut Dung rieng; loi noi giua chung
gom vao "N buoc" (o bong chi con cau tra loi cuoi); nhan them luc Claude dang lam → XEP HANG, tu gui khi xong
(truoc: bi chan, nut Gui bien thanh Dung → de bam nham); bang/gach dau dong hien dung; nut Chep; web chi tra phan moi.

Chi ADMIN (vao tu Internet) — gate o web_bang.py. Luu gon: data/web_chat/<id>.json (tu xoa cuoc > 30 ngay).
"""
from __future__ import annotations

import glob
import hashlib
import re
import json
import os
import shutil
import subprocess
import threading
import time
import uuid

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THU = os.path.join(DA, "data", "web_chat")
TOI_DA_CHAY = 4  # Moi may. Cuoc thu 5 tro di doi theo thu tu gui.
GIU_NGAY = 30
MO_DAU = ("Ban dang tra loi qua WEB tren DIEN THOAI cua nguoi dung (khong phai ngoi truoc may). "
          "Tra loi tieng Viet, ngan, de doc tren man hinh nho; viec rui ro van phai hoi truoc nhu luat CLAUDE.md. "
          "Neu hoi tinh hinh hai may, doc py -X utf8 scripts/may_kia.py nhanh. May thieu so thi bao chua kiem. "
          "Lenh o may kia di qua scripts/may_kia.py va giu khoa tai may dich. Khong tu lap lenh ghi khi mat phan hoi. "
          # 22/12: 19-20/12 chat hen "tu bao sau 20-40 phut" ma khong the bao → nguoi dung phai hoi lai "sao roi"
          "Moi cau tra loi xong la phien KET THUC (toi da 2 tieng/cau): KHONG hua 'se bao lai', 'xong toi bao'. "
          "Viec dai: chay tach rieng khoi phien, ghi tasks/todo.md dong DANG CHAY, va noi ro nguoi dung xem ket qua o dau tren web hoac nhan cau gi de hoi tiep.")
MO_HINH = {"opus": "Opus 5.6", "sonnet": "Sonnet 5.6", "haiku": "Haiku 5.5", "gemini": "Gemini"}      # khoa → ten hien. 16/12: bo Fable, them Gemini
MA_MO_HINH = {"opus": "claude-opus-5-6", "sonnet": "claude-sonnet-5-6", "haiku": "claude-haiku-5-5"}   # 22/12 nguoi dung: dung model moi nhat (CLI alias van tro 5.5)
MUC_NGHI = {"low": "Thấp", "medium": "Vừa", "high": "Cao", "xhigh": "Rất cao", "max": "Tối đa"}
TU_DONG = ("Máy tự xử lý", "Người dùng vừa bấm", "Về việc chờ quyết", "Thí nghiệm \"")   # cuoc do nut tren web tu tao (danh dau 🤖 trong danh sach)
_khoa = threading.Lock()
_chay: dict = {}          # id → Popen | {"p": Popen agy, "dung": bool} (gemini)
_cuoc: dict = {}          # 20/12: id → cuoc DANG CHAY (1 doi tuong chung cho luong doc + gui/xep hang → khong ghi de nhau)
_doi: dict[str, dict] = {}  # Thu tu them vao dict la thu tu cho, moi cuoc chi co mot vi tri.
_bi_dung: set = set()     # cuoc nguoi dung bam Dung (de bao dung ly do)
TIMEOUT_CHAT = 7200   # 20/12: 600s → 30 phut (cat ngang Opus nghi sau). 25/12 nguoi dung: "de lau them" → 2 tieng


def loi_dan():
    import cum
    return MO_DAU + f" Phien nay dang chay tren {cum.may_nay()['ma_may']}."


def tim_claude() -> str | None:
    p = shutil.which("claude")
    if p: return p
    ds = glob.glob(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Microsoft", "WinGet", "Packages", "Anthropic.ClaudeCode*", "claude.exe"))
    return ds[0] if ds else None


_tt_nho: dict = {}


def trang_thai_dang_nhap() -> dict:
    if time.time() - _tt_nho.get("luc", 0) < 60: return _tt_nho["gt"]
    cl = tim_claude(); gt = {"co": bool(cl), "dang_nhap": False}
    if cl:
        try:
            r = subprocess.run([cl, "auth", "status"], capture_output=True, text=True, errors="replace", timeout=20,
                               creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
            j = json.loads(r.stdout or "{}"); gt["dang_nhap"] = bool(j.get("loggedIn")); gt["kieu"] = j.get("authMethod")
        except Exception: pass
    _tt_nho.update(luc=time.time(), gt=gt)
    return gt


# 25/12: phien may TU goi (tu_xu_ly.py, nang_cap.py), khong co nguoi canh → harness chan sua tep quyen / luat an toan va doc mat khau
TEP_CAM = ("scripts/web_quyen.py", "scripts/web_bang.py", "scripts/web_lenh.py", "scripts/web_chat.py", "scripts/mcp.py", "scripts/khoa_viec.py", "scripts/kho_chung.py",
           "scripts/cum.py", "scripts/vao_cum.py", "scripts/tu_xu_ly.py", "scripts/nang_cap.py", "scripts/dong_kiem.py", "scripts/gpt_chu_dong.py", "scripts/canh_ngoai.py", "scripts/thong_bao.py", "scripts/cho_duyet.py",
           "scripts/tac_vu_cum.json", "scripts/luu_tru.txt", "scripts/lap_nick_bao_ve.py", "tool_profile/**", "tac_vu_ai/**", "CLAUDE.md", "AGENTS.md", ".mcp.json", ".claude/**")
DOC_CAM = ("data/bi_mat/**", "data/lo_*", ".mcp.json")


def cai_dat_tu_dong() -> str:
    """26/12: them cam dong lenh di vong — sang may kia, go bien chot chan."""
    lenh = [f"{c}({m})" for c in ("Bash", "PowerShell") for m in ("*may_kia*", "ssh *", "*ssh.exe*", "*TTM_TU_DONG*")]
    return json.dumps({"permissions": {"deny": [f"Edit({x})" for x in TEP_CAM + ("scripts/may_kia.py", "scripts/so_an_toan.py", "data/nick_bao_ve.json", "data/web_quyen.json", "data/nick_moi/nam_im.json", "data/bi_mat/**")]
                                              + [f"Read({x})" for x in DOC_CAM] + lenh}})


def _tep(cid: str) -> str:
    return os.path.join(THU, cid + ".json")


def doc(cid: str) -> dict | None:
    if not cid or not cid.replace("-", "").isalnum(): return None
    try:
        with open(_tep(cid), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return None


def _ghi(c: dict) -> None:
    os.makedirs(THU, exist_ok=True)
    tam = _tep(c["id"]) + ".tam"
    with open(tam, "w", encoding="utf-8") as f: json.dump(c, f, ensure_ascii=False)
    for lan in range(20):   # 20/12: Windows — tep dang bi doc (danh sach) thi replace loi → thu lai, khong de luong doc chet
        try: os.replace(tam, _tep(c["id"])); return
        except PermissionError:
            if lan == 19: raise
            time.sleep(0.05)


def ten_hien(c: dict) -> str:
    """Ten de doc cho cuoc do nut Dong y tao: "Nguoi dung vua bam DONG Y ... 'ma': <viec>. De xuat..." → "Da duyet: <viec>"."""
    ten = c.get("tieu_de", "")
    if not ten.startswith("Người dùng vừa bấm"): return ten
    chu = str(((c.get("tin") or [{}])[0] or {}).get("chu") or "")
    viec = chu.partition("': ")[2].partition(". Đề xuất đã duyệt")[0].strip()
    return "Đã duyệt: " + viec[:80] if viec else ten


def danh_sach() -> list[dict]:
    with _khoa:
        chay = set(_chay)
        vi_tri = {cid: i for i, cid in enumerate(_doi, 1)}
    ra = []
    for f in glob.glob(os.path.join(THU, "*.json")):
        try:
            if time.time() - os.path.getmtime(f) > GIU_NGAY * 86400: os.remove(f); continue
            with open(f, encoding="utf-8") as h: c = json.load(h)
            tin = c.get("tin") or []
            cuoi = next((m for m in reversed(tin) if m.get("ai") == "ai"), {})
            ra.append({"id": c["id"], "tieu_de": ten_hien(c), "sua": c.get("sua", 0), "dang_chay": c["id"] in chay, "vi_tri": vi_tri.get(c["id"]),
                       "loi": bool(cuoi.get("loi")), "xem": " ".join((cuoi.get("chu") or "").split())[:100],
                       "so_tin": sum(1 for m in tin if m.get("ai") == "ban") + len(c.get("cho") or []), "tu_dong": c.get("tieu_de", "").startswith(TU_DONG)})
        except (OSError, ValueError, KeyError): pass
    for f in glob.glob(os.path.join(THU, "anh", "*.jpg")):
        try:
            if time.time() - os.path.getmtime(f) > GIU_NGAY * 86400: os.remove(f)
        except OSError: pass
    return sorted(ra, key=lambda x: -x["sua"])


# ---------- anh gui kem (25/12) ----------
TEN_ANH = re.compile(r"[0-9a-f]{12}\.jpg")
ANH_TOI_DA, ANH_BYTE = 6, 8 * 1024 * 1024   # anh moi tin | co tep nhan vao (dien thoai da thu nho, thuong < 500 KB)


def luu_anh(b: bytes) -> str:
    """Kiem dung la anh, xoay dung chieu, thu nho, ghi lai thanh JPEG sach (bo vi tri chup). Tra ten tep. Loi → ValueError."""
    import io
    from PIL import Image, ImageOps
    try:
        im = Image.open(io.BytesIO(b))
        if im.format not in ("JPEG", "PNG", "WEBP", "GIF") or im.width * im.height > 60_000_000: raise ValueError
        im = ImageOps.exif_transpose(im).convert("RGB"); im.thumbnail((2000, 2000))
    except Exception: raise ValueError("Ảnh này không đọc được. Thử chụp màn hình rồi gửi lại.") from None
    os.makedirs(os.path.join(THU, "anh"), exist_ok=True)
    ten = uuid.uuid4().hex[:12] + ".jpg"; im.save(os.path.join(THU, "anh", ten), "JPEG", quality=88)
    return ten


def doc_anh(ten: str) -> bytes | None:
    if not TEN_ANH.fullmatch(ten or ""): return None
    try:
        with open(os.path.join(THU, "anh", ten), "rb") as f: return f.read()
    except OSError: return None


def _loi_kem_anh(chu: str, anh: list[str]) -> str:
    if not anh: return chu
    return (chu or "(Người dùng chỉ gửi ảnh, không ghi chữ.)") + f"\n\n[Người dùng gửi kèm {len(anh)} ảnh. Dùng công cụ Read xem hết trước khi trả lời:\n" + \
        "\n".join(os.path.join(THU, "anh", x) for x in anh) + "]"


def _tom_cong_cu(ten: str, vao: dict) -> str:
    for k in ("description", "command", "file_path", "pattern", "url", "query", "prompt"):
        if isinstance(vao.get(k), str): return f"{ten}: {vao[k][:140]}"
    return ten


def gui(cid: str | None, chu: str, mo_hinh: str = "sonnet", nghi: str = "medium", anh: list[str] | None = None, che_do: str = "") -> tuple[str | None, str]:
    mo_hinh = mo_hinh if mo_hinh in MO_HINH else "sonnet"; nghi = nghi if nghi in MUC_NGHI else "medium"
    chu = (chu or "").strip()
    anh = [x for x in anh or [] if TEN_ANH.fullmatch(x) and os.path.exists(os.path.join(THU, "anh", x))][:ANH_TOI_DA]
    if not chu and not anh: return None, "Tin trống"
    if mo_hinh != "gemini":
        if not tim_claude(): return None, "Máy chưa cài Claude Code (winget install Anthropic.ClaudeCode)"
        if not trang_thai_dang_nhap()["dang_nhap"]:   # 13/12: truoc day van gui → tra "Not logged in" kho hieu
            import cum
            toi = cum.may_nay()["ma_may"]
            return None, (f"Claude ở máy {toi} chưa đăng nhập. Bấm tab máy khác ở góc trên để chat (Claude máy kia điều khiển được cả máy {toi}). "
                          f"Muốn dùng máy {toi}: ngồi ở máy đó, mở tệp 'Dang nhap Claude nen' trên Desktop → Authorize.")
    with _khoa:
        c = _cuoc.get(cid) or _doi.get(cid) or (doc(cid) if cid else None)
        if not c:
            c = {"id": uuid.uuid4().hex[:12], "tieu_de": ("Gemini: " + chu[:50]) if mo_hinh == "gemini" else chu[:60] or "Ảnh",
                 "tao": time.time(), "phien": None, "tin": []}
        cid = c["id"]
        c.setdefault("cho", []).append({"chu": chu, "luc": time.time(), "mo_hinh": mo_hinh, "nghi": nghi, **({"anh": anh} if anh else {}), **({"che_do": "sua"} if che_do == "sua" else {})})
        c["sua"] = time.time()
        _ghi(c)
        if cid not in _chay:
            _doi.setdefault(cid, c)
            _chay_tiep()
    return cid, "ok"


def _chay_tiep() -> None:
    """Goi trong _khoa. Cuoc vua xong co tin noi tiep se xep cuoi hang."""
    while _doi and len(_chay) < TOI_DA_CHAY:
        cid = next(iter(_doi))
        c = _doi.pop(cid)
        cho = c.get("cho") or []
        if not cho:
            continue
        # Cac tin bo sung lien tiep cung cau hinh dung chung mot luot nhu truoc.
        dau = cho[0]
        n = 1
        while n < len(cho) and all(cho[n].get(k) == dau.get(k) for k in ("mo_hinh", "nghi", "che_do")):
            n += 1
        c["cho"] = cho[n:]
        try:
            _bat_dau(c, "\n\n".join(x["chu"] for x in cho[:n] if x["chu"]), dau.get("mo_hinh", "sonnet"), dau.get("nghi", "medium"),
                     [a for x in cho[:n] for a in x.get("anh") or []], dau.get("che_do", ""))
        except Exception as loi:
            _cuoc.pop(cid, None)
            _chay.pop(cid, None)
            m = c["tin"][-1]
            m.update(chu=f"⚠ Không gửi được tin chờ: {loi}", xong=True, loi=True)
            m.pop("buoc", None)
            _ghi(c)
        if cid not in _chay and c["cho"]:
            _doi[cid] = c


def _bat_dau(c: dict, chu: str, mo_hinh: str, nghi: str, anh: list[str] | None = None, che_do: str = "") -> None:
    """Them tin + bat tien trinh tra loi. GOI KHI DANG GIU _khoa."""
    ls_cu = list(c["tin"])
    c["tin"].append({"ai": "ban", "chu": chu, "luc": time.time(), **({"anh": anh} if anh else {})}); hoi = _loi_kem_anh(chu, anh or [])
    c["tin"].append({"ai": "ai", "chu": "", "cong_cu": [], "luc": time.time(),
                     "xong": False, "mo_hinh": mo_hinh, "nghi": nghi, "buoc": "Đang khởi động", **({"che_do": che_do} if che_do else {})})
    c["sua"] = time.time(); _ghi(c)
    _cuoc[c["id"]] = c
    if mo_hinh == "gemini":
        _chay[c["id"]] = {"p": None, "dung": False}
        threading.Thread(target=_chay_gemini, args=(c["id"], chu, ls_cu, anh or []), daemon=True).start()
        return
    lenh = [tim_claude(), "-p", (" " + hoi) if hoi.startswith("-") else hoi,   # tin bat dau bang "-" bi CLI hieu nham la tuy chon
            "--output-format", "stream-json", "--verbose", "--include-partial-messages", "--permission-mode", "auto",
            "--model", MA_MO_HINH.get(mo_hinh, mo_hinh), "--effort", nghi, "--append-system-prompt", loi_dan() + f" Khi sua file chung hoac ghi app, dung khoa_viec.py giu voi ten phien chat-{c['id']}, xong thi tha."]
    if c.get("phien"): lenh += ["--resume", c["phien"]]
    else: lenh += ["--name", "Web: " + (chu[:40] or "anh")]
    if che_do: lenh += ["--settings", cai_dat_tu_dong(), "--strict-mcp-config"]   # khong nap MCP cua app: chi di qua scripts/mcp.py co chot chan
    try:
        p = subprocess.Popen(lenh, cwd=DA, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL,
                             env={**os.environ, "TTM_TU_DONG": che_do} if che_do else None, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except OSError as loi:
        c["tin"][-1].update(chu=f"⚠ Không chạy được Claude: {loi}", xong=True, loi=True); c["tin"][-1].pop("buoc", None)
        _ghi(c); _cuoc.pop(c["id"], None)
        return
    _chay[c["id"]] = p
    threading.Thread(target=_doc_luong, args=(c["id"], p), daemon=True).start()


BAO_SAU_GIAY = 180
_xem: dict = {}   # id → lan cuoi dien thoai hoi cuoc nay (trang chat dang mo hoi lien tuc)


def bao_xong(c: dict, m: dict) -> bool:
    """24/12: cau tra loi mat qua 3 phut ma nguoi dung khong con mo cuoc do → thong bao day. Tu bam dung / con tin cho → khong bao."""
    cid = c["id"]
    if (time.time() - (m.get("luc") or time.time()) < BAO_SAU_GIAY or time.time() - _xem.get(cid, 0) < 20
            or c.get("cho") or m.get("che_do") or "⏹ Đã dừng" in (m.get("chu") or "")): return False   # che_do: may tu goi, tu_xu_ly.py bao rieng khi can nguoi dung
    import cum, loi_bao, thong_bao
    hoi = next((t.get("chu") or "" for t in reversed(c.get("tin") or []) if t.get("ai") == "ban"), c.get("tieu_de") or "")   # cau VUA hoi, khong phai ten cuoc
    threading.Thread(target=thong_bao.tin, args=(*loi_bao.chat_xong(cum.may_nay()["ma_may"], cid, hoi, m.get("chu") or "",
                     time.time() - m["luc"], bool(m.get("loi"))), True, "chat_" + cid), daemon=True).start()
    return True


def _ket_thuc(cid: str) -> None:
    """Tha cho va chuyen tin bo sung ve cuoi hang, van dung cung phien."""
    with _khoa:
        _bi_dung.discard(cid)
        _chay.pop(cid, None)
        c = _cuoc.pop(cid, None)
        if c and c.get("cho"):
            _doi[cid] = c
        _chay_tiep()


def _chay_gemini(cid: str, chu: str, ls_cu: list[dict], anh: list[str] | None = None) -> None:
    """26/12: dung chung dong co co cong cu voi Chat Gemini (web_chat_gemini.py): do kenh, xem video, so lieu, xem anh. Chi xem, khong sua."""
    t0 = time.time()
    with _khoa: c = _cuoc.get(cid) or doc(cid); dang = _chay.get(cid)
    if not isinstance(dang, dict): dang = {"p": None, "dung": False}
    m = c["tin"][-1]
    try:
        import web_chat_gemini as wg
        def viet(chu=None, buoc=None, cong_cu=None) -> None:
            with _khoa:
                if chu is not None: m["chu"] = chu
                if buoc: m["buoc"] = buoc
                if cong_cu and len(m["cong_cu"]) < wg.BUOC_TOI_DA: m["cong_cu"].append(cong_cu)
                c["sua"] = time.time()
        kq, loi = wg.tra_loi_chung(ls_cu, wg.kem_anh(chu, anh or []), viet, dang)
    except Exception as e:
        kq, loi = f"⚠ Gemini lỗi: {type(e).__name__}", True
    try:
        with _khoa:
            m.update(chu=kq, loi=loi, xong=True, giay=round(time.time() - t0)); m.pop("buoc", None)
            c["sua"] = time.time(); _ghi(c)
    finally:
        _ket_thuc(cid)


def _hm_truoc(truoc: list) -> None:
    try:
        import han_muc_claude as hm
        truoc[0] = hm.muc_5h(hm.lay(15, cho=True))
    except Exception: pass


def _ton_luot(c: dict, m: dict, t0: threading.Thread, truoc: list) -> None:
    """20/12: 1 cau chat ton ~bao nhieu % luot 5 gio = so /usage sau − truoc (viec khac chay cung luc cung bi tinh vao → uoc)."""
    try:
        import han_muc_claude as hm
        t0.join(75)
        sau = hm.muc_5h(hm.lay(0, cho=True))
        if not truoc[0] or not sau or abs(sau[1] - truoc[0][1]) > 120: return   # cua so 5 gio doi giua chung → bo
        # Doc han muc co the mat 75s. Chi cap nhat dung tin tren ban moi nhat.
        with _khoa:
            cid = c["id"]
            moi = _cuoc.get(cid) or _doi.get(cid) or doc(cid)
            if not moi:
                return
            for x in reversed(moi["tin"]):
                if x.get("ai") == "ai" and x.get("luc") == m.get("luc"):
                    x["ton"] = round(max(0.0, sau[0] - truoc[0][0]), 1)
                    _ghi(moi)
                    return
    except Exception: pass


def _doc_luong(cid: str, p: subprocess.Popen) -> None:
    """Doc tung su kien cua Claude (ca tung chu), giu cuoc trong bo nho, ghi ra tep co tiet luu va watchdog timeout.
    O bong chi giu chu tu sau buoc cuoi (= cau tra loi); chu noi giua chung → "💬 ..." trong danh sach buoc."""
    with _khoa: c = _cuoc.get(cid) or doc(cid)
    m = c["tin"][-1]; loi_tho = []
    lan_luu = [0.0]
    truoc = [None]; t0 = threading.Thread(target=_hm_truoc, args=(truoc,), daemon=True); t0.start()
    xong_chu, khoi = [""], [""]   # chu da xong tu sau buoc cuoi | khoi chu dang viet do
    def luu(ep=False):
        now = time.time()
        if not ep and now - lan_luu[0] < 0.8: return
        lan_luu[0] = now
        with _khoa: c["sua"] = now; _ghi(c)
    def ve_chu():
        m["chu"] = xong_chu[0] + ("\n\n" if xong_chu[0] and khoi[0] else "") + khoi[0]
    da_xong = threading.Event()
    def watchdog():
        if da_xong.wait(TIMEOUT_CHAT): return
        if p.poll() is None:
            try: subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, timeout=15)
            except Exception: p.kill()
            loi_tho.append(f"Qua thoi gian {TIMEOUT_CHAT}s -> tu dung")
    threading.Thread(target=watchdog, daemon=True).start()
    try:
        for dong in iter(p.stdout.readline, b""):
            s = dong.decode("utf-8", "replace").strip()
            if not s: continue
            try: ev = json.loads(s)
            except ValueError: loi_tho.append(s[:300]); continue
            t = ev.get("type")
            if ev.get("session_id") and not c.get("phien"): c["phien"] = ev["session_id"]
            phu = bool(ev.get("parent_tool_use_id"))   # su kien cua tac tu con (Task): chi lay buoc, bo chu
            if t == "stream_event":
                if phu: continue
                e = ev.get("event") or {}
                if e.get("type") == "content_block_start":
                    kb = e.get("content_block") or {}
                    if kb.get("type") == "thinking": m["buoc"] = "💭 Đang suy nghĩ"
                    elif kb.get("type") == "text": khoi[0] = ""; m["buoc"] = "✍️ Đang viết"
                    elif kb.get("type") == "tool_use": m["buoc"] = "🔧 " + (kb.get("name") or "công cụ")
                    luu()
                elif e.get("type") == "content_block_delta" and (e.get("delta") or {}).get("type") == "text_delta":
                    khoi[0] += e["delta"].get("text") or ""; ve_chu(); luu()
                continue
            if t == "assistant":
                for b in (ev.get("message") or {}).get("content", []):
                    if b.get("type") == "text" and b.get("text") and not phu:
                        xong_chu[0] = (xong_chu[0] + "\n\n" if xong_chu[0] else "") + b["text"]; khoi[0] = ""; ve_chu()
                    elif b.get("type") == "tool_use":
                        if not phu and (xong_chu[0] or khoi[0]):   # chu noi giua chung → vao danh sach buoc
                            m["cong_cu"].append("💬 " + (xong_chu[0] or khoi[0])[:800]); xong_chu[0] = khoi[0] = ""; ve_chu()
                        buoc = _tom_cong_cu(b.get("name", ""), b.get("input") or {})
                        m["cong_cu"].append(("↳ " if phu else "") + buoc)
                        if not phu: m["buoc"] = "🔧 " + buoc
                luu()
            elif t == "result":
                ket = xong_chu[0] or khoi[0] or (ev.get("result") or "")
                if not ket and m["cong_cu"] and m["cong_cu"][-1].startswith("💬 "): ket = m["cong_cu"].pop()[2:].strip()
                if "Not logged in" in ket: _tt_nho.clear(); ket = "⚠ Claude ở máy này chưa đăng nhập — bấm tab máy khác ở góc trên để chat."
                # 20/12: het han muc goi Claude → nguoi dung tuong "lai loi" (may hong). Noi ro: khong phai loi, may van chay.
                hm = re.search(r"hit your ([\w-]+) limit.*?resets ([0-9:apm]+)", ket or "", re.I | re.S)
                if hm: ket = (f"⏳ Claude tạm hết lượt dùng (giới hạn {hm.group(1)}), mở lại lúc {hm.group(2)}. "
                              "Không phải máy hỏng — máy và các việc hẹn giờ vẫn chạy bình thường. Đến giờ đó nhắn \"tiếp\".")
                m["chu"] = ket
                m["xong"] = True; m["loi"] = bool(ev.get("is_error")); m["giay"] = round((ev.get("duration_ms") or 0) / 1000)
                m.pop("buoc", None)
                luu(True)
        p.wait()
        if not m.get("xong"):
            m["xong"] = True; m["loi"] = True; m["giay"] = round(time.time() - (m.get("luc") or time.time()))
            if not m["chu"] and m["cong_cu"] and m["cong_cu"][-1].startswith("💬 "): m["chu"] = m["cong_cu"].pop()[2:].strip()
            if cid in _bi_dung: m["chu"] = (m["chu"] + "\n\n" if m["chu"] else "") + "⏹ Đã dừng theo yêu cầu."
            elif any(x.startswith("Qua thoi gian") for x in loi_tho):   # 20/12: truoc chi hien "co loi", nguoi dung khong biet vi sao
                m["chu"] = (m["chu"] + "\n\n" if m["chu"] else "") + f"⚠ Quá {TIMEOUT_CHAT // 60} phút nên máy tự dừng câu này — nhắn \"tiếp\" để làm tiếp."
            elif not m["chu"]: m["chu"] = "⚠ Claude dừng giữa chừng" + (": " + " | ".join(loi_tho[-3:]) if loi_tho else "")
    except Exception as loi:   # luong doc khong duoc chet im (truoc: cuoc ket "dang chay" mai)
        m["xong"] = True; m["loi"] = True; m["chu"] = (m.get("chu") or "") + f"\n\n⚠ Web đọc trả lời bị lỗi: {loi}"
    m.pop("buoc", None)
    da_xong.set()
    try:
        luu(True)
    finally:
        _ket_thuc(cid)
    try: bao_xong(c, m)
    except Exception as loi: print("bao chat xong loi", type(loi).__name__)
    threading.Thread(target=_ton_luot, args=(c, m, t0, truoc), daemon=True).start()


def dung(cid: str, bo_cho: bool = False) -> str:
    if bo_cho:   # 20/12: bo cac tin dang xep hang (chua gui)
        with _khoa:
            c = _cuoc.get(cid) or _doi.get(cid) or doc(cid)
            if not c or not c.get("cho"): return "Không có tin chờ gửi"
            _doi.pop(cid, None)
            c["cho"] = []
            if not c["tin"]:
                c["tin"].append({"ai": "ai", "chu": "Đã hủy trước khi chạy.", "luc": time.time(), "xong": True})
            c["sua"] = time.time(); _ghi(c)
        return "ok"
    with _khoa: p = _chay.get(cid)
    if not p: return "Không dừng được hoặc không có tiến trình đang chạy"
    if isinstance(p, dict):
        import web_chat_gemini as wg
        p["dung"] = True; wg._giet(p["p"]); return "ok"
    _bi_dung.add(cid)
    try: subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, timeout=15)
    except Exception: p.kill()
    return "ok"


def tra_cuoc(cid: str, tu: int | None = None) -> dict:
    """tu = so tin dien thoai da co (tru tin cuoi dang viet) → chi tra phan tu do (nhe hon khi cuoc dai)."""
    with _khoa:
        dang = cid in _chay
        c = _cuoc.get(cid) or _doi.get(cid) or doc(cid) or {}
        if not dang and c.get("tin") and not c["tin"][-1].get("xong"):
            m = c["tin"][-1]
            m.update(xong=True, loi=True)
            m.pop("buoc", None)
            if not m.get("chu"):
                m["chu"] = "⚠ Phiên chat đã dừng do web khởi động lại."
            _ghi(c)
        c = json.loads(json.dumps(c, ensure_ascii=False))
        c["vi_tri"] = list(_doi).index(cid) + 1 if cid in _doi else None
        c["so_chay"] = len(_chay)
        c["toi_da"] = TOI_DA_CHAY
    c["dau"] = hashlib.md5(json.dumps([c, dang], sort_keys=True).encode()).hexdigest()[:16]
    tin = c.get("tin") or []
    c["dang_chay"] = dang; c["bay_gio"] = time.time(); c["tong"] = len(tin)
    if tu is not None and 0 <= tu <= len(tin): c["tu"] = tu; c["tin"] = tin[tu:]
    else: c["tu"] = 0
    return c


def cho_doi(cid: str, tu: int | None, dau: str, cho: float = 12) -> dict:
    """02/01: cuoc dang chay thi giu lai toi khi co chu moi roi tra ngay (truoc: dien thoai 1 giay hoi 1 lan). dau = ma ban dien thoai dang co."""
    het = time.time() + cho
    while True:
        c = tra_cuoc(cid, tu)
        if c["dau"] != dau or not (c["dang_chay"] or c["vi_tri"]) or time.time() >= het: return c
        time.sleep(0.25)


# ---------- trang (khung app chung — web_app.khung) ----------
CSS_CHAT = """
main{padding:10px 10px 4px;display:flex;flex-direction:column}
.cuoc{display:block;background:#fff;border-radius:12px;padding:12px 14px;margin-bottom:8px;color:inherit;text-decoration:none;box-shadow:0 1px 2px #0000000d}
.cuoc small{color:#64748b;display:block}.cuoc .xem{display:block;color:#475569;font-size:13.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:2px 0}
.nhom{margin-bottom:8px}.nhom summary{padding:12px 14px;background:#e8eef3;border-radius:12px;font-weight:600;color:#334155;cursor:pointer}.nhom[open] summary{margin-bottom:8px}
.tin{max-width:90%;width:fit-content;margin:5px 0;padding:10px 13px;border-radius:18px;white-space:pre-wrap;overflow-wrap:anywhere}
.ban{margin-left:auto;background:#2563eb;color:#fff;border-bottom-right-radius:5px}.ai{background:#fff;border-bottom-left-radius:5px;box-shadow:0 1px 2px #0000000d}
.tin.cho,.tin.tam{opacity:.6}.tin.cho .meta{color:#dbeafe}.tin.cho button{color:#fff;text-decoration:underline}
.cc{font-size:12.5px;color:#64748b;font-family:ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap}.cc div{padding:3px 0;border-top:1px dashed #e2e8f0}
.ai code{background:#f1f5f9;padding:1px 4px;border-radius:4px;font-size:14px}.ai pre{background:#0f172a;color:#e2e8f0;padding:10px;border-radius:8px;overflow-x:auto;font-size:13px;white-space:pre;margin:4px 0}
.ai a{color:#2563eb}.loi{color:#dc2626;font-size:13px}.meta{font-size:11.5px;color:#94a3b8;margin-top:4px}
.ai hr{border:0;border-top:1px solid #e2e8f0;margin:6px 0}
.bang{overflow-x:auto;margin:4px 0;white-space:nowrap}.bang table{border-collapse:collapse;font-size:13.5px}.bang th,.bang td{border:1px solid #e2e8f0;padding:4px 8px;text-align:left}.bang th{background:#f8fafc}
.dang{display:flex;align-items:center;gap:6px;flex-wrap:wrap;color:#2563eb;font-size:13px;margin-top:4px;white-space:normal}
.cham{width:8px;height:8px;border-radius:50%;background:#2563eb;flex:none;animation:nhay 1s ease-in-out infinite}@keyframes nhay{50%{opacity:.2}}
.dang .bc{flex:1;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.dung{border:0;background:#fee2e2;color:#b91c1c;border-radius:12px;padding:4px 11px;font:600 12.5px system-ui}
.chep{border:0;background:none;color:#2563eb;font:inherit;padding:0;cursor:pointer}
.go{flex:none;background:#fff;border-top:1px solid #e5e7eb;padding:6px 8px}
.chon{display:flex;gap:6px;margin-bottom:5px}.chon select{flex:1;font-size:16px;padding:3px 8px;border:1px solid #cbd5e1;border-radius:10px;background:#f8fafc;color:#0f172a}
.hang{display:flex;gap:6px;align-items:flex-end}.hang textarea{flex:1;resize:none;font:16px/1.4 -apple-system,system-ui;padding:9px 12px;border:1px solid #cbd5e1;border-radius:20px;max-height:140px;min-height:40px}
.hang button{flex:none;height:40px;border:0;border-radius:20px;padding:0 16px;font:600 15px system-ui;background:#2563eb;color:#fff}
.anh{display:flex;flex-wrap:wrap;gap:6px}.anh img{width:132px;height:132px;object-fit:cover;border-radius:12px;background:#dbe3ec;display:block;cursor:zoom-in}.ban .anh+span{display:block;margin-top:8px}
.kem{display:flex;gap:8px;overflow-x:auto;padding:2px 2px 8px}.kem:empty{display:none}.kem div{position:relative;flex:none}.kem img{width:64px;height:64px;object-fit:cover;border-radius:10px;display:block;background:#dbe3ec}
.kem .dang-gui img{opacity:.4}.kem button{position:absolute;top:-2px;right:-2px;width:28px;height:28px;border:2px solid #fff;border-radius:50%;background:#334155;color:#fff;font:700 13px/1 system-ui;padding:0}.kem .hong::after{content:'Lỗi';position:absolute;inset:auto 0 0;background:#dc2626;color:#fff;font-size:12px;text-align:center;border-radius:0 0 10px 10px}
.nut-anh{flex:none;width:42px;height:40px;display:flex;align-items:center;justify-content:center;border-radius:20px;background:#e8eef3;font-size:20px;cursor:pointer}.nut-anh input{position:absolute;opacity:0;width:1px;height:1px}
#xem-anh{position:fixed;inset:0;z-index:9;background:#000d;display:flex;align-items:center;justify-content:center;overflow:auto}#xem-anh img{max-width:100%;max-height:100%}
.canh{padding:12px;background:#fef3c7;border-radius:10px;margin-bottom:8px;font-size:14px}.moi{font-size:14px;color:#2563eb;text-decoration:none;font-weight:600}
.hm{font-size:12.5px;color:#475569;margin:0 4px 5px;line-height:1.35}.hm:empty{display:none}.hm .may{font-weight:600;color:#334155}
.hm b.x{color:#16a34a}.hm b.v{color:#d97706}.hm b.d{color:#dc2626}.hm a{color:#2563eb;text-decoration:none}.hm .cu{color:#94a3b8}
@media (pointer:coarse){body.go-dang nav.tab{display:none}}
"""

# 25/12: tach rieng de Chat Gemini (web_chat_gemini.py) dung chung
JS_MD = r"""
// 20/12: bang | gach dau dong | tieu de | code — hien dung tren dien thoai
function bang(L){const o=L.map(l=>l.replace(/^\s*\|/,'').replace(/\|\s*$/,'').split('|').map(x=>x.trim()));
 return '<div class="bang"><table><tr>'+o[0].map(x=>'<th>'+x+'</th>').join('')+'</tr>'+o.slice(2).map(r=>'<tr>'+r.map(x=>'<td>'+x+'</td>').join('')+'</tr>').join('')+'</table></div>'}
function md(s){s=e(s);const ma=[];s=s.replace(/```[^\n]*\n?([\s\S]*?)```/g,(m,c)=>{ma.push('<pre>'+c.replace(/\n$/,'')+'</pre>');return '\u0001'+(ma.length-1)+'\u0001'});
 const L=s.split('\n'),ra=[],B=/^\s*\|.*\|\s*$/;
 for(let i=0;i<L.length;i++){let l=L[i];
  if(B.test(l)&&i+1<L.length&&/^\s*\|?\s*:?-{3,}/.test(L[i+1])){const b=[];while(i<L.length&&B.test(L[i]))b.push(L[i++]);i--;ra.push(bang(b)+'\u0002');continue}
  const h=l.match(/^#{1,6}\s+(.*)$/);if(h){ra.push('<b>'+h[1]+'</b>');continue}
  if(/^\s*([-*_])(\s*\1){2,}\s*$/.test(l)){ra.push('<hr>\u0002');continue}
  ra.push(l.replace(/^(\s*)[-*+]\s+/,'$1• '))}
 s=ra.join('\n').replace(/\u0002\n?/g,'');
 s=s.replace(/`([^`\n]+)`/g,'<code>$1</code>').replace(/\*\*([^*\n]+)\*\*/g,'<b>$1</b>').replace(/(https?:\/\/(?:(?!&(?:quot|gt|#39);)[^\s<)])*(?!&(?:quot|gt|#39);)[^\s<).,;:!?'\"*…])/g,'<a href="$1" target="_blank" rel="noopener">$1</a>');
 return s.replace(/\u0001(\d+)\u0001\n?/g,(m,i)=>ma[i])}
"""

JS_CHAT = r"""
const G=GOC;let cid=new URLSearchParams(location.search).get('c'),chay=false,hen,ds=[],lech=0;
const $=s=>document.querySelector(s),e=s=>(s||'').replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const LS=localStorage,cam=matchMedia('(pointer:coarse)').matches,o=$('#o'),noi=$('#noi'),k=document.querySelector('main');
['mo','ng'].forEach(x=>{const v=LS.getItem('chat_'+x);if(v&&!(x==='ng'&&/^(xhigh|max)$/.test(v)))$('#'+x).value=v;$('#'+x).onchange=function(){LS.setItem('chat_'+x,this.value)}});
const khoaNhap=()=> 'chat_nhap|'+TOI+'|'+(cid||'moi');
const nhap=new URLSearchParams(location.search).get('nhap');o.value=nhap||LS.getItem(khoaNhap())||'';
""" + JS_MD + r"""const MH={opus:'Opus',sonnet:'Sonnet',haiku:'Haiku',gemini:'Gemini'},NG={low:'thấp',medium:'vừa',high:'cao',xhigh:'rất cao',max:'tối đa'};
function gio(s){s=Math.max(0,Math.round(s));return s<60?s+' giây':Math.floor(s/60)+' phút'+(s%60?' '+s%60+'s':'')}
const anhHTML=l=>(l||[]).length?`<div class="anh">${l.map(x=>`<img src="${/^(blob|data):/.test(x)?x:G+'/chat/anh/'+e(x)}" alt="Ảnh đã gửi">`).join('')}</div>`:'';
function veTin(m,i){if(m.ai==='ban')return `<div class="tin ban">${anhHTML(m.anh)}${m.chu?`<span>${e(m.chu)}</span>`:''}</div>`;
 const cc=m.cong_cu||[],gc=cc.filter(x=>x.startsWith('💬')).length,bc=cc.length-gc;
 let h='<div class="tin ai">';
 if(cc.length)h+=`<details class="cc" data-k="cc${i}"><summary>🔧 ${bc} bước${gc?' · '+gc+' ghi chú':''}</summary>${cc.map(x=>'<div>'+e(x)+'</div>').join('')}</details>`;
 if(m.chu)h+=md(m.chu);
 if(!m.xong)h+=`<div class="dang"><span class="cham"></span><span class="bc">${e(m.buoc||'Đang làm')}</span><span class="dh" data-luc="${m.luc||0}"></span><button type="button" class="dung">■ Dừng</button></div>`;
 if(m.xong&&m.loi)h+='<div class="loi">⚠ có lỗi</div>';
 if(m.xong)h+=`<div class="meta">${MH[m.mo_hinh]||m.mo_hinh||''}${m.nghi&&m.mo_hinh!=='gemini'?' · nghĩ '+(NG[m.nghi]||m.nghi):''}${m.giay?' · '+gio(m.giay):''}${m.ton!=null?' · tốn ~'+(m.ton<1?'<1':Math.round(m.ton))+'% lượt 5 giờ':''}${m.chu?` · <button type="button" class="chep" data-i="${i}">📋 Chép</button>`:''}</div>`;
 return h+'</div>'}
function dongHo(){document.querySelectorAll('.dh').forEach(x=>x.textContent=gio(Date.now()/1000-lech-x.dataset.luc))}setInterval(dongHo,1000);
// chi ve lai tin nao DOI (chon/chep chu khong bi mat, khong giat)
function ve(cho,viTri){const cuoi=k.scrollHeight-k.scrollTop-k.clientHeight<150;
 const trangThai=viTri?'Chờ lượt số '+viTri:chay?'Tự gửi khi đến lượt':'Web đã khởi động lại. Gửi thêm để tiếp tục';
 const H=ds.map(veTin).concat((cho||[]).map((x,i)=>`<div class="tin ban cho">${anhHTML(x.anh)}<span>${e(x.chu)}</span><div class="meta">⏳ ${trangThai}${i?'':' · <button type="button" class="bo">Hủy tin chờ'+(cho.length>1?' ('+cho.length+')':'')+'</button>'}</div></div>`));
 if(!noi._chat){noi.innerHTML='';noi._chat=1}
 H.forEach((h,i)=>{let d=noi.children[i];if(!d){d=document.createElement('div');noi.appendChild(d)}if(d._h===h)return;
  const mo={};d.querySelectorAll('details[data-k]').forEach(x=>mo[x.dataset.k]=x.open);d.innerHTML=h;d._h=h;
  d.querySelectorAll('details[data-k]').forEach(x=>{if(x.dataset.k in mo)x.open=mo[x.dataset.k]})});
 while(noi.children.length>H.length)noi.lastChild.remove();
 dongHo();if(cuoi)k.scrollTop=k.scrollHeight}
const theCuoc=c=>`<a class="cuoc" href="?c=${c.id}"><b>${c.tu_dong?'🤖 ':''}${e(c.tieu_de)}</b>${c.xem?`<span class="xem">${e(c.xem)}</span>`:''}<small>${new Date(c.sua*1000).toLocaleString('vi-VN')}${c.vi_tri?' · ⏳ chờ lượt số '+c.vi_tri:c.dang_chay?' · ⏳ đang chạy':c.loi?' · ⚠ lỗi':''}${c.so_tin>1?' · '+c.so_tin+' tin':''}</small></a>`;
// 27/12: danh sach qua dai → chi hien cuoc tu go moi nhat (5; 29/12 nguoi dung tim khong thay chat cu → 15) + cuoc dang chay/cho; con lai gom vao 2 muc bam moi mo (khong xoa)
const moNhom={};
function nhomDs(L){const song=c=>c.dang_chay||c.vi_tri,tay=L.filter(c=>!c.tu_dong),gan=new Set(tay.slice(0,15)),hien=L.filter(c=>song(c)||gan.has(c));
 const nhom=(k,ten,M)=>{const l=M.filter(c=>c.loi).length;return M.length?`<details class="nhom" data-n="${k}"${moNhom[k]?' open':''}><summary>${ten} (${M.length})${l?' · ⚠ '+l+' lỗi':''}</summary>${M.map(theCuoc).join('')}</details>`:''};
 return hien.map(theCuoc).join('')+nhom('cu','🕘 Chat cũ hơn',tay.filter(c=>!hien.includes(c)))+nhom('may','🤖 Máy tự làm',L.filter(c=>c.tu_dong&&!song(c)))}
noi.addEventListener('toggle',ev=>{const n=ev.target.dataset&&ev.target.dataset.n;if(n)moNhom[n]=ev.target.open},true);
function veDs(){if(cid)return;clearTimeout(hen);fetch(G+'/chat/api/ds',{cache:'no-store'}).then(r=>r.json()).then(L=>{if(cid||$('#nut').disabled)return;noi._chat=0;
 const so=L.filter(c=>c.dang_chay).length,cho=L.filter(c=>c.vi_tri).length;
 $('#taiChat').textContent=so+'/'+TOI_DA_CHAT+' cuộc đang chạy'+(cho?' · '+cho+' đang chờ':'');
 noi.innerHTML=(L.length?'':'<div class="nho" style="padding:8px 4px">Chưa có cuộc chat nào. Gõ bên dưới để bắt đầu.</div>')+
 nhomDs(L)}).catch(()=>{if(!cid)$('#taiChat').textContent='Chưa tải được danh sách. Đang thử lại…'}).finally(()=>{if(!cid)hen=setTimeout(veDs,10000)})}
let lanTai=0,dauCuoc='';
function tai(){if(!cid)return;const lan=++lanTai;clearTimeout(hen);const tu=Math.max(0,ds.length-1);
 fetch(G+'/chat/api/cuoc?id='+cid+'&tu='+tu+'&dau='+dauCuoc,{cache:'no-store'}).then(r=>r.json()).then(c=>{if(lan!==lanTai)return;dauCuoc=c.dau||'';if(c.bay_gio)lech=Date.now()/1000-c.bay_gio;
  if(typeof c.tu==='number'&&c.tu<=ds.length){ds.length=c.tu;ds.push(...(c.tin||[]))}else ds=c.tin||[];
  const truoc=chay;chay=!!(c.dang_chay||c.vi_tri);ve(c.cho,c.vi_tri);
  $('#taiChat').textContent=c.vi_tri?'Đang chờ lượt số '+c.vi_tri+' · '+c.so_chay+'/'+c.toi_da+' cuộc đang chạy':'';
  o.placeholder=chay?'Nhắn thêm, tự gửi khi đến lượt':'Nhắn Claude…';
  if(truoc&&!chay)hanMuc(1);
  if(truoc&&!chay&&document.hidden)document.title='✅ Claude xong';
  hen=setTimeout(tai,chay?(c.dau?200:1000):6000)}).catch(()=>{if(lan===lanTai){$('#taiChat').textContent='Mất kết nối, đang thử lại…';hen=setTimeout(tai,3000)}})}
function mo(){$('#moi').hidden=!cid;if(cid)tai();else veDs()}
function goi(u,b){return fetch(G+u,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams(b)})}
// 25/12: gui anh. Thu nho ngay tren dien thoai, tai len lien, bam Gui thi cho anh len du
let KEM=[];
function veKem(){$('#kem').innerHTML=KEM.map((x,i)=>`<div class="${x.ten?'':x.loi?'hong':'dang-gui'}"><img src="${x.url}" alt=""><button type="button" data-bo="${i}" aria-label="Bỏ ảnh">✕</button></div>`).join('')}
const thuNho=t=>new Promise(xong=>{const im=new Image(),u=URL.createObjectURL(t);im.onload=()=>{const r=Math.min(1,1800/Math.max(im.width,im.height)),c=document.createElement('canvas');c.width=Math.round(im.width*r);c.height=Math.round(im.height*r);
 const x=c.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,c.width,c.height);x.drawImage(im,0,0,c.width,c.height);URL.revokeObjectURL(u);c.toBlob(b=>xong(b||t),'image/jpeg',.86)};im.onerror=()=>{URL.revokeObjectURL(u);xong(t)};im.src=u});
const taiAnh=(goc,b)=>{const ac=new AbortController(),h=setTimeout(()=>ac.abort(),60000);return fetch(goc+'/chat/api/anh',{method:'POST',headers:{'Content-Type':'image/jpeg'},body:b,signal:ac.signal}).then(async r=>{const j=await r.json().catch(()=>({}));if(!j.ten)throw Error(j.tb||'Không tải được ảnh lên');return j.ten}).finally(()=>clearTimeout(h))};
function themAnh(fs){const L=[...fs].filter(x=>/^image\//.test(x.type)||/\.(heic|jpe?g|png|webp)$/i.test(x.name||''));if(!L.length)return;
 if(KEM.length+L.length>6)alert('Mỗi tin gửi tối đa 6 ảnh.');
 L.slice(0,6-KEM.length).forEach(t=>{const x={url:URL.createObjectURL(t)};KEM.push(x);x.cho=thuNho(t).then(b=>{x.blob=b;return taiAnh(G,b)}).then(n=>{x.ten=n}).catch(l=>{x.loi=l.message||'lỗi'}).finally(veKem)});veKem()}
$('#tep').onchange=function(){themAnh(this.files);this.value=''};
o.addEventListener('paste',ev=>{const f=[...(ev.clipboardData?.files||[])];if(f.length){ev.preventDefault();themAnh(f)}});
$('#kem').onclick=ev=>{const b=ev.target.closest('[data-bo]');if(b){KEM.splice(+b.dataset.bo,1);veKem()}};
noi.addEventListener('click',ev=>{const t=ev.target;
 if(t.matches('.anh img')){const d=document.createElement('div');d.id='xem-anh';d.innerHTML='<img alt="Ảnh phóng to">';d.firstChild.src=t.src;d.onclick=()=>d.remove();document.body.appendChild(d);return}
 if(t.closest('.dung,.bo')){const bo=t.closest('.bo');t.disabled=true;
  goi('/chat/api/dung',{id:cid,bo_cho:bo?'1':'0'}).then(r=>r.json()).then(j=>{if(j.tb!=='ok')alert(j.tb)})
   .catch(()=>alert('Chưa xác nhận được, đang kiểm tra lại.')).finally(()=>{t.disabled=false;tai()});return}
 const b=t.closest('.chep');if(!b)return;const x=(ds[+b.dataset.i]||{}).chu||'',ok=()=>{b.textContent='✅ Đã chép'};
 if(navigator.clipboard&&window.isSecureContext)navigator.clipboard.writeText(x).then(ok,()=>{});
 else{const a=document.createElement('textarea');a.value=x;document.body.appendChild(a);a.select();document.execCommand('copy');a.remove();ok()}});
const co=()=>{o.style.height='auto';o.style.height=Math.min(o.scrollHeight,140)+'px'};co();
o.addEventListener('input',()=>{co();LS.setItem(khoaNhap(),o.value)});
// may tinh: Enter = gui, Shift+Enter = xuong dong. Dien thoai: Enter = xuong dong, bam nut Gui
o.enterKeyHint=cam?'enter':'send';
o.addEventListener('keydown',ev=>{if(ev.key==='Enter'&&!ev.shiftKey&&!cam&&!ev.isComposing){ev.preventDefault();$('#f').requestSubmit()}});
// iPhone: ban phim mo → khung vua phan nhin thay, an thanh tab cho rong cho
const vv=window.visualViewport;if(vv&&cam){const khop=()=>{document.body.style.height=vv.height+'px';if(document.body.classList.contains('go-dang'))window.scrollTo(0,0)};
 vv.addEventListener('resize',khop);vv.addEventListener('scroll',khop)}
o.addEventListener('focus',()=>{const cuoi=k.scrollHeight-k.scrollTop-k.clientHeight<150;document.body.classList.add('go-dang');setTimeout(()=>{if(cuoi)k.scrollTop=k.scrollHeight},350)});
o.addEventListener('blur',()=>setTimeout(()=>document.body.classList.remove('go-dang'),350));
document.addEventListener('visibilitychange',()=>{if(!document.hidden){document.title='Chat với Claude';if(cid)tai();else veDs();hanMuc()}});
// 20/12: han muc goi Claude (5 gio / tuan) tren o go tin — nguoi dung "khong biet het luc nao". So do /usage cua tung may (0 luot)
const HM={};
function conLai(s){s=Math.max(0,Math.round(s/60));const g=Math.floor(s/60),p=s%60;return g?g+'g'+(p<10?'0':'')+p:p+' phút'}
function veHM(){const h=$('#hm'),d=HM[TOI];if(!h||!d)return;
 const bay=Date.now()/1000-d.lech,mau=p=>p>=90?'d':p>=70?'v':'x',L=d.muc||[],ph=L.find(x=>x.ma==='phien'),tu=L.find(x=>x.ma==='tuan');
 if(!ph&&!tu){h.innerHTML=`<span class="may">${e(TOI)}</span> Hạn mức Claude: chưa đọc được${d.loi?' — '+e(d.loi.slice(0,90)):''}`;return}
 const muc=(x,ten)=>{if(x.mo_lai&&bay>=x.mo_lai)return ten+': <b class="x">đã mở lại</b>';
  const moc=x.mo_lai?` · mở lại ${e(x.mo_lai_chu)}${x.ma==='phien'||x.dung>=100?' (còn '+conLai(x.mo_lai-bay)+')':''}`:'';
  return x.dung>=100?`<b class="d">⛔ Hết lượt ${ten.toLowerCase()}</b>${moc}`:`${ten}: <b class="${mau(x.dung)}">${Math.round(x.dung)}%</b>${moc}`};
 let s=`<span class="may">${e(TOI)}</span> `+[ph&&muc(ph,'5 giờ'),tu&&muc(tu,'Tuần')].filter(Boolean).join(' · ');
 DS_MAY.forEach(m=>{const x=HM[m.ma],p=x&&(x.muc||[]).find(y=>y.ma==='phien');if(m.ma!==TOI&&p)s+=` · <a href="${m.goc}/chat">${e(m.ma)}: ${Math.round(p.dung)}%</a>`});
 if(bay-d.luc>900)s+=` <span class="cu">(số lúc ${new Date(d.luc*1000).toLocaleTimeString('vi-VN',{hour:'2-digit',minute:'2-digit'})})</span>`;
 const mk=!cid&&mayKhac();if(mk)s+=` <b class="x">→ tin mới tự gửi sang ${e(mk.ma)}</b>`;
 h.innerHTML=s}
// 20/12: may nay het luot (5 gio / tuan) → tra may con luot (<95%) de tu gui sang
function hetLuot(d){const bay=Date.now()/1000-(d.lech||0);return (d.muc||[]).some(x=>x.dung>=100&&!(x.mo_lai&&bay>=x.mo_lai))}
function mayKhac(){const d=HM[TOI];if(!d||!hetLuot(d))return null;
 return DS_MAY.find(m=>{const x=HM[m.ma];return m.ma!==TOI&&x&&(x.muc||[]).length&&x.muc.every(y=>y.dung<95)})||null}
function hanMuc(moi){(DS_MAY.length?DS_MAY:[{ma:TOI,goc:G}]).forEach(m=>{if(moi&&m.ma!==TOI)return;
 fetch(m.goc+'/chat/api/han-muc'+(moi?'?moi=1':''),{cache:'no-store'}).then(r=>r.ok?r.json():null)
 .then(d=>{if(d&&d.bay_gio){d.lech=Date.now()/1000-d.bay_gio;HM[m.ma]=d;veHM()}}).catch(()=>{})})}
setInterval(()=>{if(!document.hidden)hanMuc()},180000);setInterval(veHM,30000);
$('#f').onsubmit=async ev=>{ev.preventDefault();const t=o.value.trim();if(!t&&!KEM.length||$('#nut').disabled)return;
 if(KEM.length){const n=$('#nut');n.disabled=true;n.textContent='Đang tải ảnh';await Promise.all(KEM.map(x=>x.cho));n.disabled=false;n.textContent='Gửi';
  const l=KEM.find(x=>x.loi);if(l){alert(l.loi.replace(/\.$/,'')+'. Bỏ ảnh đó hoặc chọn lại rồi gửi.');return}}
 const mk=!cid&&$('#mo').value!=='gemini'&&mayKhac();if(mk){let q='';if(KEM.length)try{q='&anh='+(await Promise.all(KEM.map(x=>x.blob?taiAnh(mk.goc,x.blob):fetch(x.url).then(r=>r.blob()).then(b=>taiAnh(mk.goc,b))))).join(',')}catch(l){alert('Chưa chuyển được ảnh sang '+mk.ma+'. Thử lại.');return}
  LS.removeItem(khoaNhap());try{sessionStorage.setItem('guiNgay',JSON.stringify({t,luc:Date.now()}))}catch(l){}location.href=mk.goc+'/chat?nhap='+encodeURIComponent(t)+q;return}
 const kem=KEM,anh=kem.map(x=>x.ten).join(',');
 $('#nut').disabled=true;
 if(!cid){noi.innerHTML='';noi._chat=1}const tam=document.createElement('div');tam.innerHTML=`<div class="tin ban tam">${anhHTML(kem.map(x=>x.url))}<span>${e(t)}</span></div>`;noi.appendChild(tam);k.scrollTop=k.scrollHeight;
 goi('/chat/api/gui',{id:cid||'',chu:t,anh,mo:$('#mo').value,nghi:$('#ng').value}).then(r=>r.json()).then(j=>{$('#nut').disabled=false;
  if(!j.id){tam.remove();alert(j.tb);if(!cid)veDs();return}
  KEM=KEM.filter(x=>!kem.includes(x));veKem();LS.removeItem(khoaNhap());if(o.value.trim()===t){o.value='';co();if(cam)o.blur()}
  if(cid!==j.id){cid=j.id;ds=[];history.replaceState(null,'','?c='+cid)}if(o.value)LS.setItem(khoaNhap(),o.value);mo()})
 .catch(()=>{tam.remove();$('#nut').disabled=false;alert('Không gửi được — kiểm mạng')})};
mo();soQuyet();hanMuc();
KEM=(new URLSearchParams(location.search).get('anh')||'').split(',').filter(x=>/^[0-9a-f]{12}\.jpg$/.test(x)).map(x=>({ten:x,url:G+'/chat/anh/'+x,cho:Promise.resolve()}));veKem();
// 30/12: chi tu gui khi chinh trang nay vua chuyen may (dau trong sessionStorage). Link tu ngoai chi dien san chu, khong bao gio tu gui.
{let x=null;try{x=JSON.parse(sessionStorage.getItem('guiNgay')||'null');sessionStorage.removeItem('guiNgay')}catch(l){}
 if(x&&Date.now()-x.luc<60000&&x.t===o.value.trim()&&(x.t||KEM.length)){history.replaceState(null,'',location.pathname);setTimeout(()=>$('#f').requestSubmit(),400)}}
"""


def trang(qua_internet: bool, admin: bool = True) -> bytes:
    import cum, web_app
    toi = cum.may_nay()["ma_may"]
    goc = f"/may/{toi}" if qua_internet else ""
    tt = trang_thai_dang_nhap(); canh = ""
    if not tt["co"]: canh = f'<div class="canh">Máy {toi} chưa cài Claude Code.</div>'
    elif not tt["dang_nhap"]: canh = (f'<div class="canh">Máy {toi} chưa đăng nhập Claude chạy nền. Ngồi ở máy {toi}, mở tệp '
                                     '<b>Dang nhap Claude nen</b> trên Desktop → bấm Authorize (1 lần).</div>')
    chon_mo = "".join(f'<option value="{k}"{" selected" if k == "sonnet" else ""}>{v}</option>' for k, v in MO_HINH.items())
    chon_ng = "".join(f'<option value="{k}"{" selected" if k == "medium" else ""}>Nghĩ {v.lower()}{" (tốn lượt)" if k in ("xhigh", "max") else ""}</option>' for k, v in MUC_NGHI.items())
    go = (f'<form class="go" id="f"><div class="hm" id="hm"></div><div class="chon"><select id="mo" aria-label="Model">{chon_mo}</select>'
          f'<select id="ng" aria-label="Mức suy nghĩ">{chon_ng}</select></div>'
          '<div class="kem" id="kem"></div><div class="hang"><label class="nut-anh" aria-label="Gửi ảnh">📷<input id="tep" type="file" accept="image/*" multiple></label><textarea id="o" rows="1" placeholder="Nhắn Claude…"></textarea><button id="nut">Gửi</button></div></form>')
    return web_app.khung("Chat", canh + '<div class="nho" role="status" id="taiChat"></div><div id="noi"><div class="tai">Đang tải…</div></div>', "chat", admin, qua_internet,
                         js=f"const GOC={json.dumps(goc)};const TOI={json.dumps(toi)};const TOI_DA_CHAT={TOI_DA_CHAY};" + JS_CHAT, css_them=CSS_CHAT,
                         dau_phai='<a id="moi" class="moi" href="?" hidden>＋ Mới</a>', sau_main=go)
