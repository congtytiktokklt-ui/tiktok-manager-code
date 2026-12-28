"""NOI vidIQ CHO GEMINI (28/12/2026, nguoi dung: "ket noi them cho no vidIQ di").
vidIQ goi mien phi: 150 diem/thang + 20 diem tang moi ngay (nhan luc 07:00 gio VN tro di), 1 lan tim kenh = 5 diem → ~4 lan/ngay.
May tu nhan diem tang ngay. Het diem / chua co khoa → tra [] va viec tim van chay nhu cu, KHONG lam hong luot nghien cuu.
Chi gui di TU KHOA CHU DE, khong gui ten du an, nick, email. Khoa CHI DOC, nam trong data/bi_mat/api_keys.json (khong chep sang may khac).

    py -X utf8 scripts/vidiq.py luu-khoa            # lay khoa nguoi dung vua COPY (clipboard) → luu, xoa clipboard, thu ket noi
    py -X utf8 scripts/vidiq.py kiem                # con bao nhieu diem (0 diem)
    py -X utf8 scripts/vidiq.py tim "tu khoa"       # thu 1 lan tim (5 diem)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import threading
import urllib.error
import urllib.request

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
URL = "https://mcp.vidiq.com/mcp"
OUT = os.path.join(DA, "data", "vidiq")
SO, LOG = os.path.join(OUT, "so.json"), os.path.join(OUT, "log.jsonl")
GIA_TIM = 5
NHO_NGAY = 7            # cung tu khoa trong 7 ngay → dung lai ket qua cu, khong tieu diem
NUOC = ["US", "GB", "CA", "AU", "NZ", "IE"]
SUB_TOI_DA = 100_000    # do 28/12: kenh lon hau het da co TikTok
_khoa = threading.Lock()


def _doc(p: str, mac):
    try:
        with open(p, encoding="utf-8-sig") as f: return json.load(f)
    except (OSError, ValueError): return mac


def _ghi(p: str, d) -> None:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def khoa_api() -> str:
    import cau_hinh_ai as ch
    return (os.environ.get("VIDIQ_API_KEY") or (_doc(ch.TEP_KHOA, {}) or {}).get("vidiq_api_key") or "").strip()


def _gui(viec: str, ts: dict | None, phien: str, khoa: str, ma: int | None = 1) -> tuple[dict, str]:
    than = {"jsonrpc": "2.0", "method": viec, **({"params": ts} if ts is not None else {}), **({"id": ma} if ma else {})}
    dau = {"Authorization": "Bearer " + khoa, "Content-Type": "application/json", "Accept": "application/json, text/event-stream",
           "User-Agent": "mcp-client/1.0", "MCP-Protocol-Version": "2025-03-26", **({"Mcp-Session-Id": phien} if phien else {})}
    with urllib.request.urlopen(urllib.request.Request(URL, json.dumps(than).encode(), dau), timeout=60) as r:
        chu, phien = r.read().decode("utf-8", "replace"), r.headers.get("Mcp-Session-Id") or phien
    if not ma: return {}, phien
    for dong in ([chu] if chu.lstrip().startswith("{") else [d[5:] for d in chu.splitlines() if d.startswith("data:")]):
        try: d = json.loads(dong)
        except ValueError: continue
        if d.get("id") == ma: return d, phien
    raise RuntimeError("vidIQ khong tra ket qua")


def goi(cong_cu: str, ts: dict | None = None) -> dict:
    """Goi 1 cong cu vidIQ. Loi → RuntimeError (khong bao gio kem khoa)."""
    khoa = khoa_api()
    if not khoa: raise RuntimeError("chua co khoa vidIQ")
    try:
        _, phien = _gui("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "mcp-client", "version": "1.0"}}, "", khoa)
        _gui("notifications/initialized", None, phien, khoa, None)
        d, _ = _gui("tools/call", {"name": cong_cu, "arguments": ts or {}}, phien, khoa, 2)
    except urllib.error.HTTPError as loi: raise RuntimeError("khoa vidIQ sai hoac da bi thu hoi" if loi.code in (401, 403) else f"vidIQ loi HTTP {loi.code}") from None
    except (OSError, ValueError) as loi: raise RuntimeError(f"khong noi duoc vidIQ ({type(loi).__name__})") from None
    if d.get("error"): raise RuntimeError("vidIQ: " + str(d["error"].get("message"))[:150])
    r = d.get("result") or {}
    chu = "\n".join(c.get("text") or "" for c in r.get("content") or [])
    if r.get("isError"): raise RuntimeError("vidIQ: " + chu[:200])
    if isinstance(r.get("structuredContent"), dict): return r["structuredContent"]
    try: return json.loads(chu)
    except ValueError: return {"chu": chu}


def con_diem(nhan: bool = True) -> int:
    """So diem con lai. Hom nay (gio UTC) chua nhan diem tang → nhan luon du con diem: bo qua ngay nao la mat ngay do."""
    n = int(goi("vidiq_balance").get("totalCredits") or 0)
    hn, so = dt.datetime.now(dt.timezone.utc).date().isoformat(), _doc(SO, {})
    if nhan and so.get("ngay_nhan") != hn:
        _ghi(SO, {**so, "ngay_nhan": hn})      # ghi truoc: loi hay khong thi hom nay cung chi xin 1 lan
        try:
            goi("vidiq_daily_credits_claim")
            n = int(goi("vidiq_balance").get("totalCredits") or 0)
        except RuntimeError as loi: print(f"  vidIQ chua nhan duoc diem tang: {loi}")      # diem cu van dung duoc
    return n


def _tom(k: dict) -> dict:
    return {"cid": k["channelId"], "handle": k.get("handle") or "", "ten": k.get("channelTitle") or "", "sub": k.get("subscriberCount"),
            "quoc_gia": k.get("country"), "ngach": k.get("niche"), "khong_lo_mat": k.get("isFaceless"),
            "short_30_ngay": k.get("shortVideoCount30d"), "view_short_30_ngay": k.get("shortViewCount30d"), "giay_tb": round(k.get("shortAvgDuration1y") or 0)}


def tim_kenh(tu_khoa: str, so: int = 50, tren_1_phut: bool = False) -> list[dict]:
    """Kenh Shorts tieng Anh dang song cho 1 chu de (5 diem). Chua co khoa / het diem / loi → [] kem dong bao."""
    q = re.sub(r"\s+", " ", re.sub(r"\bshorts?\b", " ", tu_khoa or "", flags=re.I)).strip()[:200]
    if not q or not khoa_api(): return []
    ma = q.lower() + ("|dai" if tren_1_phut else "")
    with _khoa:
        nho = _doc(os.path.join(OUT, "nho.json"), {})
        cu = nho.get(ma)
        if cu and cu["ngay"] >= (dt.date.today() - dt.timedelta(days=NHO_NGAY)).isoformat(): return cu["kenh"][:so]
        muc = {"luc": dt.datetime.now().isoformat(timespec="seconds"), "tu_khoa": q}
        try:
            n = con_diem()
            if n < GIA_TIM: raise RuntimeError(f"het diem hom nay (con {n})")
            d = goi("vidiq_channel_search", {"query": q, "channelType": ["short"], "languages": ["en"], "country": NUOC, "shortVideoCount1yMin": 30,
                                             "shortViewCount30dMin": 50000, "videoCountMin": 50, "subscriberCountMax": SUB_TOI_DA, "limit": 50,
                                             **({"shortAvgDuration1yMin": 60} if tren_1_phut else {})})
            ds = [_tom(k) for k in d.get("channels") or [] if k.get("channelId")]
            nho = {k: v for k, v in nho.items() if v["ngay"] >= (dt.date.today() - dt.timedelta(days=NHO_NGAY)).isoformat()}
            _ghi(os.path.join(OUT, "nho.json"), {**nho, ma: {"ngay": dt.date.today().isoformat(), "kenh": ds}})
            muc.update(so=len(ds), con_diem=n - GIA_TIM)
        except RuntimeError as loi: ds = []; muc["loi"] = str(loi)
        os.makedirs(OUT, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps(muc, ensure_ascii=False) + "\n")
    print(f"  vidIQ '{q}': " + (f"{len(ds)} kenh, con {muc['con_diem']} diem" if "loi" not in muc else muc["loi"]))
    return ds[:so]


def luu_khoa() -> int:
    """Nguoi dung copy khoa o vidIQ roi chay lenh nay: khong phai dan, khoa khong hien ra man hinh."""
    import cau_hinh_ai as ch
    ps = lambda l: subprocess.run(["powershell", "-NoProfile", "-Command", l], capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    k = ps("Get-Clipboard -Raw").strip()
    if not re.fullmatch(r"[\w.\-]{20,400}", k):
        print("Chưa thấy khoá trong bộ nhớ copy. Vào vidIQ bấm nút copy khoá rồi chạy lại lệnh này."); return 1
    ch.dam_bao_tep_mau(); d = _doc(ch.TEP_KHOA, None)
    if not isinstance(d, dict): print("Tệp khoá của máy đang hỏng, chưa lưu gì."); return 1
    os.environ["VIDIQ_API_KEY"] = k      # thu truoc, dung moi luu
    try: n = con_diem(nhan=False)
    except RuntimeError as loi: print(f"Khoá chưa dùng được: {loi}. Chưa lưu gì."); return 1
    _ghi(ch.TEP_KHOA, {**d, "vidiq_api_key": k}); ps("Set-Clipboard -Value ' '")
    print(f"XONG. Gemini đã nối vidIQ, còn {n} điểm (mỗi lần tìm 5 điểm)."); return 0


if __name__ == "__main__":
    for x in (sys.stdout, sys.stderr): x.reconfigure(encoding="utf-8")
    v = sys.argv[1] if len(sys.argv) > 1 else ""
    if v == "luu-khoa": sys.exit(luu_khoa())
    elif v == "kiem":
        try: print("Còn", con_diem(nhan=False), "điểm vidIQ")
        except RuntimeError as loi: print(loi); sys.exit(1)
    elif v == "tim" and len(sys.argv) > 2: print(json.dumps(tim_kenh(" ".join(sys.argv[2:]), 10), ensure_ascii=False, indent=1))
    else: print(__doc__)
