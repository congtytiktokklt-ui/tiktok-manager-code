"""HAN MUC CLAUDE (20/12) — goi Claude cua MAY NAY da dung bao nhieu % (phien 5 gio + tuan) va may gio mo lai.
Nguoi dung (dien thoai): "them cai quota vao web, toi khong biet het luc nao ca" → web chat hien ngay tren o go tin.

Lay bang lenh co san cua Claude Code `claude -p /usage` — chay tai may, KHONG goi model (0 luot, ~3 giay);
--no-session-persistence: khong de tep phien; --strict-mcp-config: khong bat MCP. Nho 2 phut: data/han_muc_claude.json.
Moi may 1 tai khoan Claude rieng → moi may tu doc so cua minh (web hoi qua /may/<ma>/chat/api/han-muc).
Chay tay: py -X utf8 scripts/han_muc_claude.py [--moi]
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
import threading
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TEP = os.path.join(DA, "data", "han_muc_claude.json")
NHO_GIAY = 120       # so cu hon → doc lai
CACH_THU = 20        # 2 lan chay /usage cach nhau toi thieu (ke ca khi loi)
THANG = {m: i + 1 for i, m in enumerate("jan feb mar apr may jun jul aug sep oct nov dec".split())}
THU = ("T2", "T3", "T4", "T5", "T6", "T7", "CN")
# "Current session: 46% used · resets Dec 20, 7:10pm (Asia/Bangkok)" | "Current week (all models): 20% used · resets Dec 25, 11pm (...)"
# ban moi (2.1.34x) chen giua: "33% used · 2h 9m of 5h · resets ..." / "51% used · day 6 of 7 · resets ..." → cho phep chu bat ky truoc "resets"
DONG = re.compile(r"^[ \t]*Current (session|week)(?:[ \t]*\(([^)\n]*)\))?[ \t]*:[ \t]*(\d+(?:\.\d+)?)[ \t]*%[ \t]*used(?:[^\n]*?\bresets[ \t]+([^\n]+))?[^\n]*$", re.I | re.M)
_khoa = threading.Lock()
_lan_thu = [0.0]


def _gio_mo(chu: str, bay_gio: dt.datetime) -> float | None:
    """'Dec 20, 7:10pm (Asia/Bangkok)' | '7:10pm' | 'Dec 25, 11pm' → timestamp (gio cua may nay = gio Claude in ra)."""
    m = re.search(r"(?:([A-Za-z]{3})[a-z]*\.?\s+(\d{1,2}),?\s+(?:at\s+)?)?(\d{1,2})(?::(\d{2}))?\s*([ap])\.?m", chu or "", re.I)
    if not m: return None
    thang, ngay, gio, phut, ap = m.groups()
    try:
        t = bay_gio.replace(hour=int(gio) % 12 + (12 if ap.lower() == "p" else 0), minute=int(phut or 0), second=0, microsecond=0)
        if thang and thang.lower() in THANG:
            t = t.replace(month=THANG[thang.lower()], day=int(ngay))
            if t < bay_gio - dt.timedelta(days=2): t = t.replace(year=t.year + 1)   # thang 12 → moc thang 1 nam sau
        elif t < bay_gio - dt.timedelta(minutes=5): t += dt.timedelta(days=1)
        return t.timestamp()
    except ValueError: return None


def doc_chu(chu: str) -> list[dict]:
    """Chu cua /usage → [{ma, ten, dung (%), mo_lai (ts|None)}]."""
    bay_gio, ra = dt.datetime.now(), []
    for loai, nhom, pt, moc in DONG.findall(chu or ""):
        if loai.lower() == "session": ma, ten = "phien", "5 giờ"
        elif not nhom or "all" in nhom.lower(): ma, ten = "tuan", "Tuần"
        else: ma, ten = "tuan_" + re.sub(r"\W+", "_", nhom.lower()).strip("_"), f"Tuần ({nhom})"
        ra.append({"ma": ma, "ten": ten, "dung": float(pt), "mo_lai": _gio_mo(moc, bay_gio) if moc else None})
    return ra


def _chay() -> dict:
    import cum
    from web_chat import tim_claude
    kq = {"luc": time.time(), "may": cum.may_nay()["ma_may"], "muc": []}
    cl = tim_claude()
    if not cl:
        kq["loi"] = "máy chưa cài Claude Code"; return kq
    try:
        r = subprocess.run([cl, "-p", "/usage", "--output-format", "json", "--no-session-persistence", "--strict-mcp-config"],
                           cwd=DA, capture_output=True, timeout=60, stdin=subprocess.DEVNULL,
                           creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except (OSError, subprocess.SubprocessError) as loi:
        kq["loi"] = f"không chạy được /usage: {loi}"[:200]; return kq
    ra, chu = r.stdout.decode("utf-8", "replace"), ""
    for dong in reversed(ra.splitlines()):
        if dong.startswith("{"):
            try: chu = json.loads(dong).get("result") or ""; break
            except ValueError: pass
    kq["muc"] = doc_chu(chu)
    if not kq["muc"]:   # chua dang nhap / doi mau chu / mat mang → bao 1 dong cho web
        kq["loi"] = " ".join((chu or ra or r.stderr.decode("utf-8", "replace")).split())[:200] or "không đọc được /usage"
    return kq


def _doc_tep() -> dict | None:
    try:
        with open(TEP, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return None


def _chu_gio(ts: float | None) -> str:
    if not ts: return ""
    t, h = dt.datetime.fromtimestamp(ts), dt.date.today()
    if t.date() == h: return t.strftime("%H:%M")
    if t.date() == h + dt.timedelta(days=1): return t.strftime("%H:%M") + " mai"
    return f"{t:%H:%M} {THU[t.weekday()]} {t:%d/%m}"


def lay(toi_da_tuoi: float = NHO_GIAY, cho: bool = False) -> dict:
    """So han muc (nho toi_da_tuoi giay). Dang co luong khac doc /usage → tra so cu ngay, khong cho.
    cho=True (luong nen cua chat, tinh "ton bao nhieu %"): doi khoa + bo gioi han CACH_THU."""
    cu = _doc_tep()
    if not (cu and 0 <= time.time() - cu.get("luc", 0) < toi_da_tuoi) and (cho or time.time() - _lan_thu[0] >= CACH_THU):
        if _khoa.acquire(blocking=False) if cu and not cho else _khoa.acquire(timeout=70):
            try:
                cu2 = _doc_tep()
                if cu2 and 0 <= time.time() - cu2.get("luc", 0) < toi_da_tuoi: cu = cu2   # luong khac vua doc xong
                else:
                    _lan_thu[0] = time.time()
                    moi = _chay()
                    if moi["muc"] or not cu:
                        os.makedirs(os.path.dirname(TEP), exist_ok=True)
                        tam = TEP + ".tam"
                        with open(tam, "w", encoding="utf-8") as f: json.dump(moi, f, ensure_ascii=False)
                        os.replace(tam, TEP)
                        cu = moi
                    else: cu = dict(cu, loi=moi.get("loi"))   # lan nay loi → giu so cu (web hien "so luc …")
            finally: _khoa.release()
    d = dict(cu or {"luc": 0, "muc": [], "loi": "chưa có số"})
    d["muc"] = [dict(x, mo_lai_chu=_chu_gio(x.get("mo_lai"))) for x in d.get("muc") or []]
    d["bay_gio"] = time.time()
    return d


def muc_5h(d: dict) -> tuple[float, float] | None:
    """(% da dung, moc mo lai) cua phien 5 gio — de tinh 1 cau chat ton bao nhieu."""
    x = next((x for x in d.get("muc") or [] if x.get("ma") == "phien"), None)
    return (x["dung"], x.get("mo_lai") or 0) if x else None


if __name__ == "__main__":
    d = lay(0 if "--moi" in sys.argv else NHO_GIAY)
    print(f"Hạn mức Claude máy {d.get('may', '?')} (số lúc {dt.datetime.fromtimestamp(d['luc']):%H:%M %d/%m}):" if d.get("luc") else "Hạn mức Claude:")
    for x in d["muc"]: print(f"  {x['ten']}: {x['dung']:g}% đã dùng" + (f" · mở lại {x['mo_lai_chu']}" if x["mo_lai_chu"] else ""))
    if d.get("loi"): print("  ⚠", d["loi"])
