"""WEB BANG DIEU KHIEN chay 24/24 (02/12/2026) — moi thu xem o 1 cho, co tab.

Mo http://localhost:8686 (may nay) hoac http://<IP may>:8686 (dien thoai cung wifi, khi chay --lan).
Tab: Tong quan (bang cong_ty) | Hom nay | Bao cao | Nhat ky (tasks/todo.md) | Bai hoc | Lich tu dong | So tay.
06/12: cac may NGANG HANG — dau trang co dai nut "🏢 Ca cum | 🖥 M1 | 🖥 M2..." (trang /ca-cum ve boi web_cum.py);
tab Bai hoc hien ca bai hoc may khac (tasks/lessons_<ma>.md); API /api/tom-tat + /api/web-tinh cho web chung Cloudflare.
- CHI DOC, khong ghi gi vao app. Chi phuc vu file trong danh sach trang (khong lo file lo_*.json, da_ban...).
- An email / mat khau / token truoc khi hien (phong ngua). Chi nhan may trong mang nha (IP noi bo).
- Bang cu hon 70 phut (thu ky moi gio bi lo) → tu chay lai scripts/cong_ty.py (toi da 1 lan / 10 phut).
- Lich task AI doc tu data/cong_ty/lich_ai.json (Claude cap nhat khi sua lich AI).
Tu chay khi dang nhap Windows: task "TiktokManager - web bang dieu khien" (pythonw, khong cua so).
Chay tay: py -X utf8 scripts/web_bang.py [--lan] [--cong 8686]
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import glob
import gzip
import hashlib
import html
import ipaddress
import json
import os
import re
import socket
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_tong_quan as wtq  # noqa: E402
import cho_duyet as cd  # noqa: E402  (08/12: viec can ban / AI theo doi)

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANG = os.path.join(DA, "data", "cong_ty", "bang_dieu_khien.html")
_khoa = threading.Lock()
_cache_task = {"luc": 0.0, "ds": []}
_khoa_tinh = threading.Lock()   # /api/web-tinh: 1 lan ve 1 luc
_khoa_task = threading.Lock()   # 1 luong nen doc task Windows 1 luc
_nho: dict = {}                 # 06/12: nho tam ket qua cham (trang chinh, hoi may khac) — xem nho_tam()
_khoa_nho = threading.Lock()
_khoa_moi: dict[str, threading.Lock] = {}
WEB_LOG = os.path.join(DA, "data", "web_log", "http.log")


def nho_tam(khoa: str, giay: int, ham):
    """Tra ket qua da nho neu con moi (< giay); cu thi tra ban cu NGAY va lam moi o luong nen;
    chua co thi chay ham va cho (single-flight theo khoa). Giup trang mo tuc thi."""
    with _khoa_nho:
        o = _nho.get(khoa)
        lk = _khoa_moi.setdefault(khoa, threading.Lock())
        if o and time.time() - o["luc"] < giay: return o["gt"]
        if o and not o["dang"]:
            o["dang"] = True
            def _nen():
                try:
                    with lk:
                        gt = ham()
                        with _khoa_nho: _nho[khoa] = {"luc": time.time(), "gt": gt, "dang": False}
                except Exception:
                    with _khoa_nho:
                        if khoa in _nho: _nho[khoa]["dang"] = False
            threading.Thread(target=_nen, daemon=True).start()
            return o["gt"]
        if o: return o["gt"]
    with lk:
        with _khoa_nho:
            o = _nho.get(khoa)
            if o and time.time() - o["luc"] < giay: return o["gt"]
        gt = ham()
        with _khoa_nho: _nho[khoa] = {"luc": time.time(), "gt": gt, "dang": False}
        return gt

TEN_TASK = wtq.TEN_TASK   # 06/12: dat o web_tong_quan de Tong quan cung dung
# Bao cao duoc phep xem (glob tu thu muc du an) — nhom → mau
NHOM_BAO_CAO = [   # 04/12: xep theo phong ban (tai_lieu/cong_ty/00_tong_quan.md muc 2)
    ("Trưởng ca sáng", "data/buoi_sang/bao_cao*.md"),
    ("Trưởng ca tối", "data/danh_gia_ngay/*.md"),
    ("Phòng Nội dung (chủ đề, kênh)", "data/nghien_cuu_chu_de/*.md"),
    ("Phòng Kỹ thuật (lỗi, bóp, Trùng)", "data/ky_thuat/*.md"),
    ("Phòng Nghiên cứu (R&D)", "data/nghien_cuu/*.md"),
    ("Phòng Tối ưu (tiêu đề, giờ đăng)", "data/toi_uu/*.md"),   # 08/12: truoc chua len web
    ("Giám đốc điều hành (tuần)", "data/bao_cao_tuan/*.md"),
    ("Tổng kết tháng", "data/bao_cao_thang/*.md"),
    ("Tình hình đăng bài", "data/tinh_hinh_dang_bai_*.md"),
    ("Khác", "data/bao_cao*.md"),
    ("Bảng điểm cả cụm (hằng ngày)", "data/cong_ty/bang_diem_cum.md"),
    ("Thư ký (tóm tắt cho AI)", "data/cong_ty/tom_tat.md"),
    ("Dọn nhẹ (Chủ nhật)", "data/don_rac/bao_cao_*.md"),
    ("Nick chết (tự tắt lịch)", "data/nick_chet/bao_cao_*.md"),
    ("Theo dõi bài đầu nick mới (shadow)", "data/bai_dau/bao_cao.md"),
    ("Cảnh báo canh app (mỗi giờ)", "data/canh_app/canh_bao_*.md"),
]
SO_TAY = ["tai_lieu/cong_ty/*.md"]
CHE_DO_TINH = [False]   # True khi xuat ban web tinh (Cloudflare): link bao cao tro toi file .html


def ten_bao_cao(rel: str) -> str:
    """Ten de doc cua bao cao = dong tieu de '# ...' dau file (cat 70 ky tu), khong co thi ten file.
    09/12: canh_bao_<ddmm>.md khong co tieu de -> dat ten theo ngay/gio cho de doc
    (truoc day web hien nguyen ten file canh_bao_0912.md)."""
    for d in doc(rel).splitlines()[:8]:
        if d.startswith("#"):
            t = an_nhay_cam(d.lstrip("# ").strip().replace("**", ""))
            if t: return t[:70] + ("…" if len(t) > 70 else "")
    base = os.path.basename(rel)
    m = re.match(r"canh_bao_(\d{2})(\d{2})\.md$", base)
    if m:
        try: ngay = dt.datetime.fromtimestamp(os.path.getmtime(os.path.join(DA, rel)))
        except OSError: ngay = None
        return (f"Cảnh báo canh app — {ngay:%d/%m %H:%M}" if ngay
                else f"Cảnh báo canh app — {m.group(1)}/{m.group(2)}")
    return base


def _web_dang_song(cong: int = 8686) -> bool:
    """Web tra loi tren cong nay khong (de khong bao 'loi' task web khi web van dang chay)."""
    try:
        with socket.create_connection(("127.0.0.1", cong), timeout=1):
            return True
    except OSError:
        return False


def link_xem_tinh(rel: str) -> str:
    return "xem/" + re.sub(r"[^A-Za-z0-9_.-]", "_", rel) + ".html"


def link_xem(rel: str) -> str:
    if CHE_DO_TINH[0]: return link_xem_tinh(rel)
    return "/xem?f=" + quote(rel)


# ---------- tien ich ----------
def doc(rel: str) -> str:
    try:
        with open(os.path.join(DA, rel), encoding="utf-8-sig", errors="replace") as f: return f.read()
    except OSError: return ""


def jdoc(rel: str, mac):
    try: return json.loads(doc(rel)) or mac
    except ValueError: return mac


_RE_AN = [
    (re.compile(r"(?i)((?:pass(?:word)?|mật khẩu|mat khau|\bmk|token|cookie|secret)\s*[:=]\s*)\S+"), r"\1•••"),
    (re.compile(r"\b([A-Za-z0-9._%+-]{1,64})@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b"), lambda m: m.group(1)[:2] + "•••@" + m.group(2)),
    (re.compile(r"\b[A-Za-z0-9_\-]{40,}\b"), "•••"),
    (re.compile(r"\b(?:100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7])|192\.168|10\.\d{1,3}|172\.(?:1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?::\d+)?\b"), "[địa chỉ máy]"),   # 26/12
]


def an_nhay_cam(s: str) -> str:
    for r, t in _RE_AN: s = r.sub(t, s)
    return s


def e(s) -> str:
    return html.escape(str(s), quote=True)


def _inline(s: str) -> str:
    s = e(s)
    s = re.sub(r"`([^`]+)`", r"<code>\1</code>", s)
    s = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", s)
    s = re.sub(r"(?<![\w*])\*([^*\n]+)\*(?!\w)", r"<i>\1</i>", s)
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"<u>\1</u>", s)
    return s


def md(text: str) -> str:
    """Markdown → HTML (du cho file nhat ky/bao cao: tieu de, danh sach long, bang, code)."""
    text = an_nhay_cam(text)
    ra, bang, code, para = [], [], None, []

    def xa_para():
        if para: ra.append("<p>" + "<br>".join(_inline(x) for x in para) + "</p>"); para.clear()

    def xa_bang():
        if not bang: return
        hang = [[c.strip() for c in r.strip().strip("|").split("|")] for r in bang if not re.match(r"^\s*\|?[\s:\-|]+\|?\s*$", r)]
        if hang:
            h = "".join(f"<th>{_inline(c)}</th>" for c in hang[0])
            b = "".join("<tr>" + "".join(f"<td>{_inline(c)}</td>" for c in r) + "</tr>" for r in hang[1:])
            ra.append(f'<div class="cuon"><table><thead><tr>{h}</tr></thead><tbody>{b}</tbody></table></div>')
        bang.clear()

    for dong in text.splitlines():
        if code is not None:
            if dong.strip().startswith("```"): ra.append("<pre>" + e("\n".join(code)) + "</pre>"); code = None
            else: code.append(dong)
            continue
        if dong.strip().startswith("```"): xa_para(); xa_bang(); code = []; continue
        if dong.strip().startswith("|"): xa_para(); bang.append(dong); continue
        xa_bang()
        m = re.match(r"^(#{1,6})\s+(.*)", dong)
        if m: xa_para(); n = min(len(m.group(1)) + 1, 6); ra.append(f"<h{n}>{_inline(m.group(2))}</h{n}>"); continue
        m = re.match(r"^(\s*)([-*+]|\d+[.)])\s+(.*)", dong)
        if m:
            xa_para(); lv = min(len(m.group(1).replace("\t", "  ")) // 2, 4)
            nd = m.group(3)
            nd = re.sub(r"^\[x\]\s*", "✅ ", nd); nd = re.sub(r"^\[ \]\s*", "⬜ ", nd)
            ra.append(f'<div class="li l{lv}">{_inline(nd)}</div>'); continue
        if not dong.strip(): xa_para(); continue
        para.append(dong)
    xa_para(); xa_bang()
    if code is not None: ra.append("<pre>" + e("\n".join(code)) + "</pre>")
    return "\n".join(ra)


def chia_muc(text: str, muc: str = "## ") -> list[tuple[str, str]]:
    """Tach file theo tieu de '## ' → [(tieu de, noi dung)]; phan dau (truoc muc dau) ten ''."""
    ra, ten, buf = [], "", []
    for d in text.splitlines():
        if d.startswith(muc):
            if buf or ten: ra.append((ten, "\n".join(buf)))
            ten, buf = d[len(muc):].strip(), []
        else: buf.append(d)
    ra.append((ten, "\n".join(buf)))
    return ra


def ds_bao_cao() -> list[tuple[str, str, float]]:
    """[(nhom, duong dan tuong doi, mtime)] cac file duoc phep xem, moi nhat truoc."""
    ra, thay = [], set()
    for nhom, mau in NHOM_BAO_CAO + [("Sổ tay", m) for m in SO_TAY] + [("Nhật ký", "tasks/todo.md"), ("Bài học", "tasks/lessons*.md")]:
        for f in glob.glob(os.path.join(DA, mau)):
            rel = os.path.relpath(f, DA).replace("\\", "/")
            if rel in thay: continue
            thay.add(rel); ra.append((nhom, rel, os.path.getmtime(f)))
    return sorted(ra, key=lambda x: -x[2])


def task_windows() -> list[dict]:
    """Trang thai task Windows TiktokManager* (cache 60 giay).
    06/12: goi PowerShell mat ~3,5 giay → het han thi tra ban cu NGAY, lam moi o luong nen (trang khong phai cho).
    Chua co ban nao (lan dau / xuat_web_tinh) thi moi cho."""
    if time.time() - _cache_task["luc"] < 60: return _cache_task["ds"]
    if _cache_task["luc"]:
        if _khoa_task.acquire(blocking=False):
            def _nen():
                try: _doc_task_windows()
                finally: _khoa_task.release()
            threading.Thread(target=_nen, daemon=True).start()
        return _cache_task["ds"]
    return _doc_task_windows()


def _doc_task_windows() -> list[dict]:
    ps = ("$r=@(); Get-ScheduledTask -TaskName 'TiktokManager*' | % { $i = $_ | Get-ScheduledTaskInfo; "
          "$r += [pscustomobject]@{ten=$_.TaskName; tt=[string]$_.State; "
          "cuoi=$(if($i.LastRunTime.Year -gt 2000){$i.LastRunTime.ToString('yyyy-MM-dd HH:mm')}else{''}); kq=[int64]$i.LastTaskResult; "
          "toi=$(if($i.NextRunTime){$i.NextRunTime.ToString('yyyy-MM-dd HH:mm')}else{''})} }; ConvertTo-Json -InputObject $r -Compress")
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True,
                             timeout=30, creationflags=0x08000000).stdout.decode("utf-8", "replace")
        ds = json.loads(out or "[]")
        ds = ds if isinstance(ds, list) else [ds]
    except (OSError, ValueError, subprocess.SubprocessError): ds = _cache_task["ds"]
    _cache_task.update(luc=time.time(), ds=ds)
    return ds


def kq_task(kq: int, tt: str) -> str:
    if tt == "Running" or kq == 267009: return '<span class="nhan xanh-d">đang chạy</span>'
    if kq == 0: return '<span class="nhan xanh">OK</span>'
    if kq == 267011: return '<span class="nhan xam">chưa chạy lần nào</span>'
    if kq == 267014: return '<span class="nhan vang">bị dừng giữa chừng (quá giờ)</span>'
    if kq == 2147946720: return '<span class="nhan xam">lượt trước còn chạy</span>'   # 0x800710E0: IgnoreNew bo luot trung
    if kq == 9: return '<span class="nhan xam">máy khác phụ trách</span>'   # cum.MA_NHUONG — khong phai loi
    return f'<span class="nhan do">lỗi ({kq})</span>'


def gio_dep(s: str) -> str:
    """'2026-12-02 07:00' → 'hôm nay 07:00' / 'mai 07:00' / '06/12 03:30'."""
    if not s: return "—"
    try: t = dt.datetime.strptime(s[:16].replace("T", " "), "%Y-%m-%d %H:%M")
    except ValueError: return e(s)
    hn = dt.date.today()
    if t.date() == hn: return "hôm nay " + t.strftime("%H:%M")
    if t.date() == hn + dt.timedelta(days=1): return "mai " + t.strftime("%H:%M")
    if t.date() == hn - dt.timedelta(days=1): return "hôm qua " + t.strftime("%H:%M")
    return t.strftime("%d/%m %H:%M")


def cron_toi(cron: str) -> str:
    """Lan chay toi cua cron 'm h dom * dow' (du cho lich AI) → 'YYYY-MM-DD HH:MM'.
    07/12: duyet theo NGAY roi gio/phut trong tap (truoc duyet tung phut ~57.600 vong moi task)."""
    try:
        m, h, dom, month, dow = cron.split()
        if month != "*" or (dom != "*" and dow != "*"): return ""
        
        tap = lambda v, n: list(range(n)) if v == "*" else sorted({int(a) for a in v.split(",")})
        ms, hs = tap(m, 60), tap(h, 24)
        bay = dt.datetime.now().replace(second=0, microsecond=0)
        for d in range(0, 40):
            ngay = (bay + dt.timedelta(days=d)).date()
            if dom != "*" and ngay.day not in tap(dom, 32): continue
            if dow != "*" and (ngay.weekday() + 1) % 7 not in tap(dow, 7): continue
            for hh in hs:
                for mm in ms:
                    t = dt.datetime.combine(ngay, dt.time(hh, mm))
                    if t > bay: return t.strftime("%Y-%m-%d %H:%M")
    except ValueError: pass
    return ""


def gio_tu_file(mau: str) -> str:
    ds = glob.glob(os.path.join(DA, mau)) if mau else []
    return dt.datetime.fromtimestamp(max(map(os.path.getmtime, ds))).strftime("%Y-%m-%d %H:%M") if ds else ""


# 06/12: file bao cao cua tung nhan vien AI → "lan cuoi" dung ca khi lich_ai.json chua ghi lai
FILE_AI = {
    "bao-cao-buoi-sang": "data/buoi_sang/bao_cao_chat_*.md", "danh-gia-cuoi-ngay": "data/danh_gia_ngay/*.md",
    "nghien-cuu-chu-de": "data/nghien_cuu_chu_de/*.md", "phong-ky-thuat": "data/ky_thuat/*.md",
    "doi-ho-so-nick-moi": "data/doi_ho_so/bao_cao_*.md", "phong-toi-uu-tieu-de-lich-dang": "data/toi_uu/*.md",
    "bao-cao-tuan": "data/bao_cao_tuan/*.md", "bao-cao-thang": "data/bao_cao_thang/*.md",
}


# 06/12: nhan vien AI lam viec CHUNG ca cum → chi 1 may lam; may khac chay 10 giay roi nghi (truoc: web hien "—" nhu chua chay)
VIEC_CUA_AI = {"nghien-cuu-chu-de": "nghien_cuu_chu_de", "phong-nghien-cuu": "phong_nghien_cuu",
               "phong-toi-uu-tieu-de-lich-dang": "toi_uu_tieu_de", "bao-cao-tuan": "bao_cao_tuan"}


def ai_lam_viec_ai(task_id: str) -> str:
    """'' = viec rieng may nay; con lai: cau ngan noi may nao lam (khong hoi mang, chi doc cum.json)."""
    viec = VIEC_CUA_AI.get(task_id)
    if not viec: return ""
    try:
        import cum
        ma = cum.may_nay()["ma_may"]
        if viec in cum.VIEC_CHU_DE and cum.chu_de_rieng(): return "máy này tự làm (chủ đề riêng)"
        if viec in getattr(cum, "tu_lam", lambda: [])(): return "máy này tự làm riêng (phòng thí nghiệm)"   # may chua co cum.tu_lam (07/12) van chay
        dau = cum.thu_tu_viec(viec)[0]
        return "máy này làm cho cả cụm" if dau == ma else f"{dau} làm cho cả cụm — máy này chỉ làm thay khi {dau} tắt"
    except Exception: return ""


def gio_ai(t: dict) -> tuple[str, str]:
    """(lan cuoi, lan toi) cua 1 task AI. Nhan ca khoa 'cron' lan 'cronExpression' (ban cu cua lich_ai.json)."""
    cuoi = max(gio_tu_file(t.get("file") or FILE_AI.get(t.get("taskId", ""), "")), iso_ve_gio(t.get("lastRunAt", "")))
    cron = t.get("cron") or t.get("cronExpression")
    toi = cron_toi(cron) if cron else iso_ve_gio(t.get("nextRunAt", ""))
    if toi and toi < dt.datetime.now().strftime("%Y-%m-%d %H:%M"): toi = ""
    return cuoi, toi


def iso_ve_gio(s: str) -> str:
    if not s: return ""
    try: return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
    except ValueError: return ""


# ---------- cac tab ----------
def tom_1_dong(s: str, toi_da: int = 110) -> str:
    """Cau dau (hoac toi_da ky tu) cua 1 doan dai — de hien 1 dong tren dien thoai."""
    s = " ".join(str(s or "").split())
    m = re.search(r"^(.{25,}?[.!?])\s", s)
    c = m.group(1) if m and len(m.group(1)) <= toi_da else s[:toi_da]
    return c + ("…" if len(c) < len(s) else "")


def _ngay_ngan(s) -> str:
    """'2026-12-09' -> '09/12' (cho de doc tren web)."""
    try: return dt.date.fromisoformat(str(s)[:10]).strftime("%d/%m")
    except (TypeError, ValueError): return str(s or "")


def the_viec(viec, de_xuat, tu_ngay, ma: str = "") -> str:
    """07/12: 1 viec can quyet — dong tom tat dam, bam mo de doc du + de xuat (truoc: moi viec dai 1 man hinh dien thoai)."""
    v = wtq.de_hieu(viec); d = wtq.de_hieu(de_xuat); ngan = tom_1_dong(v); ngay = e(_ngay_ngan(tu_ngay))
    nhan = f'<span class="nhan xanh-d">{e(ma)}</span> ' if ma else ""
    than = (f'<p>{e(v)}</p>' if ngan.rstrip("…") != v else "") + (f'<p><b>Claude đề xuất:</b> {e(d)}</p>' if d else "")
    return (f'<details class="viec"><summary><span>{nhan}{e(ngan)}<small>từ {ngay}</small></span></summary>{than}</details>'
            if than else f'<div class="viec"><b>{nhan}{e(v)}</b><small>từ {ngay}</small></div>')


def the_theo_doi(theo: dict, ma_cua=None) -> str:
    """08/12: viec AI dang tu lo / thi nghiem dang chay — gap lai, khong tinh la viec can ban."""
    if not theo: return ""
    the = "".join(the_viec(v.get("viec", k), v.get("de_xuat", ""), v.get("tu_ngay", ""), ma_cua(k, v) if ma_cua else "").replace('class="viec"', 'class="viec theo"')
                  for k, v in theo.items())
    return f'<details class="theo-doi"><summary>🤖 AI đang theo dõi ({len(theo)}) — không cần bạn làm gì</summary>{the}</details>'


def tab_hom_nay() -> str:
    hn = dt.date.today()
    mau_ngay = re.compile(rf"(?<!\d)0?{hn.day}/{hn.month:02d}(?!\d)")
    # can quyet — chu de hieu (bo ten script/file/lenh: phan M1 06/12)
    # 08/12: chi viec CAN BAN; viec AI tu theo doi / thi nghiem dang chay gap rieng (scripts/cho_duyet.py)
    cho, theo = cd.chia(jdoc("data/cho_duyet.json", {}) or {})
    cq = "".join(the_viec(v.get("viec", k), v.get("de_xuat", ""), v.get("tu_ngay", "")) for k, v in cho.items())
    cq = (cq + '<p class="gt">Muốn làm / không làm: nhắn cho Claude, ví dụ "duyệt việc đổi kênh UK" hoặc "bỏ việc đó".</p>') if cq \
        else '<div class="trong">Không có việc nào cần bạn quyết 🎉</div>'
    cq += the_theo_doi(theo)
    # viec may (Windows) hom nay
    hang = []
    for t in sorted(task_windows(), key=lambda x: x.get("cuoi") or ""):
        ten = t["ten"].replace("TiktokManager - ", "")
        if not (t.get("cuoi") or "").startswith(hn.isoformat()) and t.get("kq") != 267009: continue
        hang.append(f"<tr><td>{e(TEN_TASK.get(ten, ten))}</td><td>{gio_dep(t.get('cuoi'))}</td><td>{kq_task(t.get('kq', -1), t.get('tt', ''))}</td><td>{gio_dep(t.get('toi'))}</td></tr>")
    may = f'<div class="cuon"><table><thead><tr><th>Việc</th><th>Chạy lúc</th><th>Kết quả</th><th>Lần tới</th></tr></thead><tbody>{"".join(hang)}</tbody></table></div>' if hang else '<div class="trong">Chưa có việc máy nào chạy hôm nay</div>'
    # viec AI hom nay
    ai_h = []
    for t in jdoc("data/cong_ty/lich_ai.json", {}).get("ds", []):
        cuoi, toi = gio_ai(t); ai_lam = ai_lam_viec_ai(t.get("taskId", ""))
        ten = e(t.get('title') or t.get('taskId'))
        if ai_lam[:1] == "M": continue   # may khac lam viec chung → khong tinh la viec hom nay cua may nay
        if cuoi.startswith(hn.isoformat()): ai_h.append(f'<tr><td>{ten}</td><td><span class="nhan xanh">đã chạy</span> {gio_dep(cuoi)[8:]}</td></tr>')
        elif toi.startswith(hn.isoformat()) and t.get("enabled"): ai_h.append(f'<tr><td>{ten}</td><td><span class="nhan xam">sẽ chạy</span> {gio_dep(toi)[8:]}</td></tr>')
    ai = f'<div class="cuon"><table><tbody>{"".join(ai_h)}</tbody></table></div>' if ai_h else '<div class="trong">Không có</div>'
    # nhat ky hom nay: muc co ngay hom nay + dong le "- 02/12 ..." trong muc cu; chi mo muc moi nhat
    nk = []
    for ten, nd in chia_muc(doc("tasks/todo.md")):
        if ten and mau_ngay.search(ten.split("—")[0]): nk.append((_inline(wtq.de_hieu(ten)), md_de_hieu(nd)))
        else:
            le = [d for d in nd.splitlines() if re.match(r"^\s*[-*]\s*", d) and mau_ngay.search(d[:16])]
            if le: nk.append((f"Ghi thêm: {_inline(wtq.de_hieu(ten or 'đầu sổ'))}", md_de_hieu("\n".join(le))))
    nk.reverse()
    nhat_ky = "".join(f'<details{" open" if i == 0 else ""}><summary>{t}</summary>{n}</details>' for i, (t, n) in enumerate(nk)) \
        or '<div class="trong">Chưa ghi gì hôm nay</div>'
    # bao cao hom nay
    bc = [(n, r) for n, r, m in ds_bao_cao() if dt.date.fromtimestamp(m) == hn and n not in ("Sổ tay", "Nhật ký", "Bài học")]
    bao = "".join(f'<a class="the-link" href="{link_xem(r)}">📄 {e(ten_bao_cao(r))}<small>{e(n)}</small></a>' for n, r in bc) or '<div class="trong">Chưa có báo cáo hôm nay</div>'
    # phien AI dang giu viec (scripts/khoa_viec.py, phan M1 06/12) — chi hien khi co
    try:
        import khoa_viec
        giu_ds = khoa_viec._doc()
    except Exception: giu_ds = []
    giu = ""
    if giu_ds:
        giu_h = "".join(f"<tr><td>{e(x.get('phien', ''))}</td><td>{e(wtq.de_hieu(x.get('viec', '')))}</td><td>{len(x.get('nick', []))} nick</td><td>{e(str(x.get('tu', ''))[11:16])}→{e(str(x.get('het', ''))[11:16])}</td></tr>" for x in giu_ds)
        giu = (f'<div class="khoi"><h2>🔒 Phiên AI đang làm gì</h2><div class="cuon"><table><thead><tr><th>Phiên</th><th>Đang làm</th><th>Nick</th><th>Giờ</th></tr></thead><tbody>{giu_h}</tbody></table></div>'
               '<p class="gt">Mỗi phiên AI "giữ chỗ" trước khi sửa nick/lịch/code, để 2 phiên không làm đè lên nhau.</p></div>')
    return f"""
<div class="khoi"><h2>🙋 Cần bạn quyết <span class="dem">{len(cho)}</span></h2>{cq}</div>
<div class="khoi"><h2>📄 Báo cáo hôm nay <small>({len(bc)})</small></h2><div class="luoi-link">{bao}</div></div>
<div class="khoi danh-muc"><h2>📝 Hôm nay đã làm gì <small>(bấm từng dòng để xem chi tiết)</small></h2>{nhat_ky}</div>
{giu}
<div class="khoi"><h2>🤖 Nhân viên AI hôm nay</h2>{ai}</div>
<div class="khoi"><h2>⚙️ Việc máy tự chạy hôm nay</h2>{may}</div>"""


def tab_bao_cao() -> str:
    nhom: dict[str, list] = {}
    for n, r, m in ds_bao_cao():
        if n in ("Sổ tay", "Nhật ký", "Bài học"): continue
        nhom.setdefault(n, []).append((r, m))
    hn = dt.date.today(); ra = []
    for n, _ in NHOM_BAO_CAO:
        if n not in nhom: continue
        ds = nhom[n]; moi = dt.date.fromtimestamp(ds[0][1]) == hn
        the = lambda r, m: (f'<a class="the-link" href="{link_xem(r)}">📄 {e(ten_bao_cao(r))}'
                            f'<small>{gio_dep(dt.datetime.fromtimestamp(m).strftime("%Y-%m-%d %H:%M"))}</small></a>')
        dau = "".join(the(r, m) for r, m in ds[:6])
        them = (f'<details><summary>Cũ hơn ({len(ds[6:20])})</summary><div class="luoi-link">{"".join(the(r, m) for r, m in ds[6:20])}</div></details>') if len(ds) > 6 else ""
        ra.append(f'<details class="khoi gap"{" open" if moi else ""}><summary><h2>{e(n)} <small>· {len(ds)} bài · mới nhất {gio_dep(dt.datetime.fromtimestamp(ds[0][1]).strftime("%Y-%m-%d %H:%M"))}</small></h2></summary>'
                  f'<div class="luoi-link">{dau}</div>{them}</details>')
    dau = '<div class="khoi"><input class="loc" placeholder="🔍 Tìm báo cáo..." oninput="locBC(this)"><p class="gt">Nhóm có báo cáo hôm nay mở sẵn. Bấm tên nhóm để mở / gập.</p></div>'
    return dau + ("".join(ra) or '<div class="trong">Chưa có báo cáo</div>') + """<script>function locBC(o){const q=o.value.toLowerCase().trim();document.querySelectorAll('#t-baocao details.gap').forEach(d=>{let co=0;d.querySelectorAll('.the-link').forEach(a=>{const ok=!q||a.textContent.toLowerCase().includes(q);a.style.display=ok?'':'none';co+=ok});d.style.display=co?'':'none';if(q&&co)d.open=true})}</script>"""


def md_de_hieu(text: str) -> str:
    """06/12 (M1): nhat ky cho NGUOI DUNG: bo ten script/file/lenh tung dong (giu dau dong markdown), roi ve nhu md()."""
    ra = []
    for d in (text or "").splitlines():
        if d.lstrip().startswith("|") or d.startswith("```"): ra.append(d); continue
        m = re.match(r"^(\s*(?:[-*]|#+|\d+\.)?\s*)(.*)$", d)
        than = wtq.de_hieu(m.group(2)).replace("``", "")
        ra.append((m.group(1) + re.sub(r"`\s*`", "", than)) if than else "")
    return md("\n".join(ra))


def tab_nhat_ky() -> str:
    muc = [(t, n) for t, n in chia_muc(doc("tasks/todo.md")) if t]
    muc.reverse()
    ra = [f'<details{" open" if i < 1 else ""}><summary>{_inline(wtq.de_hieu(t))}</summary>{md_de_hieu(n)}</details>' for i, (t, n) in enumerate(muc)]
    return ('<div class="khoi danh-muc"><h2>📓 Nhật ký công việc <small>(mới nhất trên cùng · ' + str(len(muc)) + ' mục)</small></h2>'
            '<input class="loc" placeholder="🔍 Tìm trong nhật ký..." oninput="loc(this)">' + "".join(ra) + "</div>")


def tab_bai_hoc() -> str:
    phan = chia_muc(doc("tasks/lessons.md"))
    dau = md(phan[0][1]) if phan else ""
    muc = [(t, n) for t, n in phan[1:]][::-1]
    ra = "".join(f'<details{" open" if i < 5 else ""}><summary>{_inline(t)}</summary>{md(n)}</details>' for i, (t, n) in enumerate(muc))
    # 06/12: bai hoc cac may khac (kho_chung.py mang ve tasks/lessons_<ma>.md) — may nay hoc cua may kia
    khac = []
    for f in sorted(glob.glob(os.path.join(DA, "tasks", "lessons_*.md"))):
        ma = os.path.basename(f)[8:-3]
        mk = [(t, n) for t, n in chia_muc(doc(f"tasks/lessons_{ma}.md"))[1:]][::-1]
        if not mk: continue
        ds_m = "".join(f'<details><summary>{_inline(t)}</summary>{md(n)}</details>' for t, n in mk[:30])
        khac.append(f'<div class="khoi danh-muc"><h2>💡 Bài học của máy {e(ma)} <small>({len(mk)} bài, tự về mỗi sáng)</small></h2><input class="loc" placeholder="🔍 Tìm..." oninput="loc(this)">{ds_m}</div>')
    return (f'<div class="khoi danh-muc"><h2>💡 Bài học máy này <small>(mỗi lần sai → 1 luật · {len(muc)} bài)</small></h2>'
            f'<input class="loc" placeholder="🔍 Tìm bài học..." oninput="loc(this)">{ra}<details><summary>Cách ghi bài học</summary>{dau}</details></div>' + "".join(khac))


def tab_lich() -> str:
    """22/12: viet lai trong web_lich.py (gio, ten, mo ta lay tu tac_vu_cum.json; viec AI tu tac_vu_ai.json)."""
    import cum, web_lich as wl
    nay = dt.datetime.now(); ma = cum.may_nay()["ma_may"]
    def phu_trach(viec):
        try: return cum.thu_tu_viec(viec)[0]
        except Exception: return ma
    ai, tat = wl.viec_ai(nay, ma, phu_trach)
    return wl.ve(wl.gom(task_windows(), cum.so_may(ma), nay, _web_dang_song()), ai, tat, nay, gio_dep)


def tab_so_tay() -> str:
    ra = []
    for mau in SO_TAY:
        for i, f in enumerate(sorted(glob.glob(os.path.join(DA, mau)))):
            rel = os.path.relpath(f, DA).replace("\\", "/")
            nd = doc(rel)
            m = re.match(r"#\s+(.*)", nd)
            ra.append(f'<details{" open" if i == 0 else ""}><summary>{_inline(m.group(1) if m else os.path.basename(rel))}</summary>{md(nd)}</details>')
    return '<div class="khoi danh-muc"><h2>📘 Sổ tay công ty</h2><input class="loc" placeholder="🔍 Tìm trong sổ tay..." oninput="loc(this)">' + "".join(ra) + "</div>"


def tab_cum() -> str:
    """Cum nhieu may: moi may 1 dong (song/tat, nick, bat lich, follower, loi 24h, phien ban code)."""
    import cum
    ds = nho_tam("tong_quan_ca_cum", 60, cum.tong_quan_ca_cum) if not CHE_DO_TINH[0] else cum.tong_quan_ca_cum()
    pbs = collections.Counter(x.get("phien_ban_code") for x in ds if x.get("song"))
    lech = len(pbs) > 1   # cac may song dang chay 2 phien ban code khac nhau
    hang, tong = [], {"nick_doc": 0, "bat_lich": 0, "tong_fl": 0, "tang_fl_1n": 0, "ok24": 0, "loi24": 0}
    for x in ds:
        cs = x.get("chi_so", {}) or {}
        for k in tong: tong[k] += cs.get(k) or 0
        if not x.get("song"):
            hang.append(f'<tr><td><b>{e(x.get("ma_may"))}</b><small>{e(x.get("dia_chi"))}</small></td><td><span class="nhan do">tắt / không trả lời</span></td><td colspan="5"></td></tr>'); continue
        pb = x.get("phien_ban_code")
        cu = lech
        hang.append(f'<tr><td><b>{e(x.get("ma_may"))}</b> {e(x.get("ten", ""))}<small>{e(x.get("dia_chi"))}</small></td>'
                    f'<td><span class="nhan {"vang" if cu else "xanh"}">{"khác máy kia" if cu else "khớp"}</span><small>{e(pb)} · {e(x.get("luc", ""))}</small></td>'
                    f'<td>{cs.get("nick_doc", "?")}</td><td>{cs.get("bat_lich", "?")}</td><td>{cs.get("tong_fl", "?")}<small>+{cs.get("tang_fl_1n", "?")} hôm qua</small></td>'
                    f'<td>{cs.get("ok24", "?")} / <span style="color:var(--do)">{cs.get("loi24", "?")}</span></td><td>{cs.get("ram_pct", "?")}% · {cs.get("o_trong_gb", "?")} GB</td></tr>')
    th = "<thead><tr><th>Máy</th><th>Code</th><th>Nick</th><th>Bật lịch</th><th>Follower</th><th>Đăng 24h ok/lỗi</th><th>RAM · ổ trống</th></tr></thead>"
    cong = f'<tr><td><b>CẢ CỤM</b></td><td></td><td><b>{tong["nick_doc"]}</b></td><td><b>{tong["bat_lich"]}</b></td><td><b>{tong["tong_fl"]}</b><small>+{tong["tang_fl_1n"]}</small></td><td><b>{tong["ok24"]} / {tong["loi24"]}</b></td><td></td></tr>' if len(ds) > 1 else ""
    return (f'<div class="khoi"><h2>🖥 Cụm máy <small>({len(ds)} máy)</small></h2><div class="cuon"><table>{th}<tbody>{"".join(hang)}{cong}</tbody></table></div>'
            '<small class="mo">Các máy ngang hàng, mỗi máy nuôi nick riêng. "khác máy kia" = phiên bản code hai máy đang lệch nhau. '
            'Xem gộp mọi máy (cần quyết, báo cáo, bài học): <a href="' + ("../../index.html" if CHE_DO_TINH[0] else "/app") + '">🏢 Cả cụm</a></small></div>')


# 02/12 soat: tim kenh doi 23:00 → 18:30 de task 21:30 duyet ngay trong toi
def tab_tong() -> str:
    """04/12: tong quan ve tu so_lieu.json; chua co file → hien bang cu (iframe)."""
    nd = wtq.tab_tong_quan(cd.chia(jdoc("data/cho_duyet.json", {}) or {})[0])
    if nd: return nd
    if not CHE_DO_TINH[0]: return '<div class="khoi">Chưa có số liệu, máy tự tính lại mỗi giờ.</div>'
    return '<iframe id="khung" src="bang.html" title="Bảng tổng quan"></iframe>'


def tab_video_view() -> str:
    import web_video
    return web_video.tab_video()


# (ma, bieu tuong, ten, ham, tai_sau) — 07/12: tab nang (nhat ky, bai hoc, so tay ~165 KB) tai khi mo lan dau
TABS = [("tong", "📊", "Tổng quan", tab_tong, False), ("homnay", "📅", "Hôm nay", tab_hom_nay, False),
        ("video", "🎬", "Video & View", tab_video_view, False), ("lich", "⏰", "Lịch tự động", tab_lich, False),
        ("baocao", "📄", "Báo cáo", tab_bao_cao, False), ("nhatky", "📓", "Nhật ký", tab_nhat_ky, True),
        ("baihoc", "💡", "Bài học", tab_bai_hoc, True), ("sotay", "📘", "Sổ tay", tab_so_tay, True),
        ("cum", "🖥", "Cụm máy", tab_cum, False), ("giaithich", "❓", "Giải thích", wtq.tab_giai_thich, False)]
try:   # 08/12: may cam dien thoai (khoa hoi suc) → them tab Dien thoai
    import web_dien_thoai as wdt
    if wdt.co_dien_thoai(): TABS.insert(4, ("dienthoai", "📱", "Điện thoại", wdt.tab_dien_thoai, False))
except Exception: pass
CHINH = {"tong": "Tổng quan", "homnay": "Hôm nay", "video": "Video", "lich": "Lịch"}   # thanh duoi dien thoai
MO_TA = {"baocao": "Báo cáo các phòng, mới nhất trước", "nhatky": "Mọi việc đã làm, có ô tìm",
         "baihoc": "Mỗi lần sai → 1 luật (cả máy khác)", "sotay": "Cách công ty chạy, quy trình",
         "cum": "Các máy trong cụm, số từng máy", "giaithich": "Đọc web thế nào, từ khó",
         "dienthoai": "Khoa hồi sức: 10 máy thật nuôi lại nick"}

CSS = """
:root{--nen:#f3f4f6;--the:#fff;--chu:#111827;--mo:#6b7280;--vien:#e5e7eb;--nhan:#2563eb;--nhan-nhat:#eff6ff;--xanh:#16a34a;--do:#dc2626;--vang:#b45309;--code:#f3f4f6;
--bo:14px;--cao-day:64px;--bong:0 1px 2px rgba(0,0,0,.05),0 1px 3px rgba(0,0,0,.06)}
@media (prefers-color-scheme:dark){:root{--nen:#0b0d12;--the:#151922;--chu:#e8eaef;--mo:#9aa3b2;--vien:#262c38;--nhan:#60a5fa;--nhan-nhat:#172235;--xanh:#22c55e;--do:#f87171;--vang:#fbbf24;--code:#1d2230;--bong:none}}
*{box-sizing:border-box;-webkit-tap-highlight-color:transparent}
html{scroll-padding-top:70px}
body{margin:0;background:var(--nen);color:var(--chu);font:15px/1.55 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;-webkit-text-size-adjust:100%}
a{color:var(--nhan)}
button,select{font:inherit;color:inherit}
/* ---- dau trang ---- */
header.top{position:sticky;top:0;z-index:20;background:color-mix(in srgb,var(--the) 92%,transparent);backdrop-filter:saturate(1.4) blur(8px);-webkit-backdrop-filter:saturate(1.4) blur(8px);border-bottom:1px solid var(--vien)}
.hang1{display:flex;align-items:center;gap:10px;max-width:1200px;margin:0 auto;padding:8px 16px;min-height:56px}
.logo{font-size:22px;line-height:1;text-decoration:none}
.ten{min-width:0;flex:1;display:flex;flex-direction:column;line-height:1.25}
.ten b{font-size:16px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.ten small{color:var(--mo);font-size:12.5px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.chon-may{appearance:none;-webkit-appearance:none;border:1px solid var(--vien);background:var(--nen) url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='10' height='6'%3E%3Cpath d='M0 0l5 6 5-6z' fill='%236b7280'/%3E%3C/svg%3E") no-repeat right 10px center;border-radius:10px;padding:0 28px 0 10px;height:38px;font-size:14px;font-weight:600;cursor:pointer;max-width:130px}
.nut-icon{flex:none;width:40px;height:40px;border-radius:10px;border:1px solid var(--vien);background:var(--the);cursor:pointer;font-size:18px;display:grid;place-items:center}
.nut-icon:active{transform:scale(.95)}.nut-icon.quay{animation:quay .8s linear infinite}
@keyframes quay{to{transform:rotate(360deg)}}
nav.tabs{display:none;max-width:1200px;margin:0 auto;padding:0 10px;gap:2px;overflow-x:auto;scrollbar-width:none}nav.tabs::-webkit-scrollbar{display:none}
nav.tabs a{flex:none;padding:10px 10px;border-bottom:2px solid transparent;color:var(--mo);text-decoration:none;white-space:nowrap;font-weight:500;font-size:14.5px}
nav.tabs a:hover{color:var(--chu)}nav.tabs a.on{color:var(--nhan);border-color:var(--nhan)}
nav.may{display:flex;gap:6px;max-width:1200px;margin:0 auto;padding:0 16px 8px;overflow-x:auto;scrollbar-width:none}
nav.may a{flex:none;padding:6px 12px;border-radius:999px;border:1px solid var(--vien);color:var(--chu);text-decoration:none;font-size:13.5px;background:var(--the)}
nav.may a.on{background:var(--nhan);border-color:var(--nhan);color:#fff}
/* ---- thanh duoi (dien thoai) ---- */
nav.day{position:fixed;left:0;right:0;bottom:0;z-index:20;display:flex;background:var(--the);border-top:1px solid var(--vien);padding-bottom:env(safe-area-inset-bottom)}
nav.day a,nav.day button{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:2px;height:var(--cao-day);border:0;background:none;color:var(--mo);text-decoration:none;font-size:11.5px;font-weight:600;cursor:pointer;position:relative}
nav.day .bt{font-size:21px;line-height:1;filter:grayscale(.6);opacity:.75}
nav.day .on{color:var(--nhan)}nav.day .on .bt{filter:none;opacity:1}
nav.day .on:before{content:"";position:absolute;top:0;left:28%;right:28%;height:3px;border-radius:0 0 3px 3px;background:var(--nhan)}
.so-hieu{position:absolute;top:7px;left:calc(50% + 6px);min-width:18px;height:18px;padding:0 5px;border-radius:9px;background:var(--do);color:#fff;font-size:11px;line-height:18px;text-align:center}
nav.tabs .so-hieu{position:static;display:inline-block;margin-left:4px;vertical-align:1px}
/* ---- bang "Them" ---- */
.man{position:fixed;inset:0;z-index:30;background:rgba(0,0,0,.4);display:flex;align-items:flex-end;justify-content:center}
.man[hidden]{display:none}
.tam{background:var(--the);width:100%;max-width:520px;border-radius:18px 18px 0 0;padding:8px 12px calc(16px + env(safe-area-inset-bottom));max-height:85vh;overflow:auto;animation:len .18s ease-out}
@keyframes len{from{transform:translateY(30px);opacity:.5}}
.tam .keo{width:40px;height:4px;border-radius:2px;background:var(--vien);margin:6px auto 10px}
.tam h3{margin:4px 6px 8px;font-size:13px;color:var(--mo);font-weight:600;text-transform:uppercase;letter-spacing:.04em}
.tam a{display:flex;align-items:center;gap:12px;padding:13px 10px;border-radius:12px;color:var(--chu);text-decoration:none;font-size:16px}
.tam a:active,.tam a:hover{background:var(--nen)}.tam a.on{background:var(--nhan-nhat);color:var(--nhan);font-weight:600}
.tam a .bt{font-size:20px;width:28px;text-align:center}.tam a small{display:block;color:var(--mo);font-size:12.5px}
/* ---- noi dung ---- */
main{max-width:1200px;margin:0 auto;padding:14px 16px calc(var(--cao-day) + 28px)}
.tab{display:none}.tab.on{display:block;animation:hien .15s ease-out}@keyframes hien{from{opacity:.4}}
.khoi{background:var(--the);border:1px solid var(--vien);border-radius:var(--bo);padding:16px;margin-bottom:12px;box-shadow:var(--bong);min-width:0}
h2{font-size:16.5px;margin:0 0 10px;line-height:1.35}h2 small{color:var(--mo);font-weight:400;font-size:13px}h3{font-size:15px;margin:16px 0 6px}h4,h5,h6{font-size:14px;margin:10px 0 4px}
p{margin:6px 0}.li{padding:3px 0 3px 16px;position:relative}.li:before{content:"";position:absolute;left:4px;top:.75em;width:5px;height:5px;border-radius:50%;background:var(--mo)}
.l1{margin-left:16px}.l2{margin-left:32px}.l3{margin-left:44px}.l4{margin-left:56px}
code{background:var(--code);padding:1px 5px;border-radius:5px;font-size:.88em;word-break:break-word}pre{background:var(--code);padding:10px;border-radius:10px;overflow-x:auto;font-size:13px}
.cuon{overflow-x:auto;-webkit-overflow-scrolling:touch;margin:0 -4px;padding:0 4px}
table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:8px;border-bottom:1px solid var(--vien);vertical-align:top}
th{color:var(--mo);font-weight:600;font-size:12.5px;white-space:nowrap}tbody tr:last-child td{border-bottom:0}
td small{display:block;color:var(--mo);font-size:12px}
details>summary{cursor:pointer;font-weight:600;list-style:none;padding:10px 0;display:flex;gap:8px;align-items:flex-start}
details>summary::-webkit-details-marker{display:none}
details>summary:before{content:"";flex:none;width:8px;height:8px;margin-top:.5em;border-right:2px solid var(--mo);border-bottom:2px solid var(--mo);transform:rotate(-45deg);transition:transform .15s}
details[open]>summary:before{transform:rotate(45deg)}
.khoi>details,.danh-muc>details{border-top:1px solid var(--vien)}
details.khoi>summary{padding:0}details.khoi>summary h2{margin:0;flex:1}details.khoi[open]>summary{margin-bottom:10px}
.viec{border:1px solid var(--vien);border-left:4px solid var(--vang);padding:10px 12px;margin:8px 0;background:var(--nen);border-radius:10px}.viec b{display:block}.viec small{display:block;color:var(--mo);margin-top:4px;font-size:13px;font-weight:400}
details.viec>summary{padding:0;font-weight:600}.viec.theo{border-left-color:var(--vien)}details.theo-doi{margin-top:10px}details.theo-doi>summary{color:var(--mo);font-size:14px;cursor:pointer}details.viec[open]>summary{margin-bottom:6px}details.viec p{font-size:14px}
.dem{background:var(--do);color:#fff;border-radius:10px;padding:0 8px;font-size:13px;vertical-align:2px}
.nhan{display:inline-block;padding:1px 9px;border-radius:999px;font-size:12px;font-weight:600;white-space:nowrap}
.xanh{background:color-mix(in srgb,var(--xanh) 14%,transparent);color:var(--xanh)}.xanh-d{background:color-mix(in srgb,var(--nhan) 14%,transparent);color:var(--nhan)}
.do{background:color-mix(in srgb,var(--do) 14%,transparent);color:var(--do)}.xam{background:color-mix(in srgb,var(--mo) 14%,transparent);color:var(--mo)}.vang{background:color-mix(in srgb,var(--vang) 16%,transparent);color:var(--vang)}
.luoi-link{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:8px}
.the-link{display:block;padding:12px;border:1px solid var(--vien);border-radius:12px;color:var(--chu);text-decoration:none;background:var(--the)}
.the-link:hover{border-color:var(--nhan)}.the-link:active{background:var(--nen)}.the-link small{display:block;color:var(--mo);font-size:12.5px;margin-top:2px}
.trong{color:var(--mo);padding:8px 0}.mo{color:var(--mo)}
.loc{width:100%;height:44px;padding:0 14px;border:1px solid var(--vien);border-radius:12px;background:var(--nen);color:var(--chu);font-size:16px;margin:2px 0 8px}
.loc:focus{outline:2px solid var(--nhan);outline-offset:-1px}
iframe{width:100%;border:0;min-height:80vh;display:block;background:var(--nen)}
.nut{display:inline-flex;align-items:center;gap:6px;min-height:40px;padding:8px 14px;border-radius:10px;border:1px solid var(--vien);background:var(--the);color:var(--chu);text-decoration:none;font-weight:600;cursor:pointer}
.nut-chinh{background:var(--nhan);border-color:var(--nhan);color:#fff}.lk{font-weight:600;text-decoration:none;white-space:nowrap}
.dang-tai{color:var(--mo);padding:30px 0;text-align:center}
.ve{display:inline-flex;align-items:center;gap:6px;min-height:40px;color:var(--nhan);text-decoration:none;font-weight:600}
.dau-xem{display:flex;align-items:center;gap:10px;max-width:900px;margin:0 auto;padding:6px 16px;min-height:56px}
.dau-xem b{flex:1;min-width:0;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
main.xem{max-width:900px;padding-bottom:40px}
.tip{position:fixed;z-index:40;pointer-events:none;background:var(--chu);color:var(--the);padding:5px 9px;border-radius:8px;font-size:13px;font-weight:600;white-space:nowrap;transform:translate(-50%,-120%)}
.bao{position:fixed;left:50%;bottom:calc(var(--cao-day) + 16px);transform:translateX(-50%);z-index:40;background:var(--chu);color:var(--the);padding:9px 16px;border-radius:999px;font-size:14px;box-shadow:0 4px 14px rgba(0,0,0,.2)}
:focus-visible{outline:2px solid var(--nhan);outline-offset:2px}
/* the so: giai thich an, bam moi hien */
.the-so.co-gt{cursor:pointer;position:relative}.the-so.co-gt:after{content:"?";position:absolute;top:10px;right:10px;width:18px;height:18px;border-radius:50%;border:1px solid var(--vien);color:var(--mo);font-size:11px;line-height:16px;text-align:center}
.the-so .gt{display:none}.the-so.mo-rong .gt{display:block}
/* ---- may tinh: tab tren, khong thanh duoi ---- */
@media (min-width:900px){nav.tabs{display:flex;flex-wrap:wrap;row-gap:0}nav.day{display:none}main{padding-bottom:48px}.bao{bottom:24px}}
/* ---- dien thoai: bang nhieu cot thanh the ---- */
@media (max-width:640px){
 body{font-size:15px}main{padding:10px 10px calc(var(--cao-day) + 24px)}.khoi{padding:14px;border-radius:12px}
 .hang1{padding:6px 10px;gap:8px}.ten b{font-size:15px}
 table.the,table.the tbody,table.the tr,table.the td{display:block;width:100%}
 table.the thead{display:none}
 table.the tr{border:1px solid var(--vien);border-radius:12px;padding:8px 12px;margin:8px 0;background:var(--the)}
 table.the td{display:flex;justify-content:space-between;align-items:baseline;gap:14px;padding:4px 0;border:0;text-align:right}
 table.the td:before{content:attr(data-nhan);color:var(--mo);font-size:13px;text-align:left;flex:none;max-width:52%}
 table.the td:first-child{display:block;text-align:left;font-weight:600;font-size:15px;padding-bottom:6px;margin-bottom:2px;border-bottom:1px solid var(--vien)}
 table.the td:first-child:before{display:none}
 table.the td small{display:inline;margin-left:6px}
 table.the td.dai{display:block;text-align:left}
 table.the td.dai:before{display:block;max-width:none;margin-bottom:2px}
 table.the td:empty{display:none}
 .cuon{margin:0;padding:0}
 .luoi-link{grid-template-columns:1fr}
}
""" + wtq.CSS_THEM + """
.the-so .gt{display:none}.the-so.mo-rong .gt{display:block}
"""

JS = r"""
const $=(s,r=document)=>r.querySelector(s),$$=(s,r=document)=>[...r.querySelectorAll(s)];
const CHINH=['tong','homnay','video','lich'];
function mo(id,giuCuon){if(!$('#t-'+id))id='tong';
 $$('.tab').forEach(t=>t.classList.toggle('on',t.id=='t-'+id));
 $$('[data-t]').forEach(a=>a.classList.toggle('on',a.dataset.t==id&&!a.classList.contains('lk')&&!a.classList.contains('nut')));
 const nt=$('#nut-them');if(nt)nt.classList.toggle('on',!CHINH.includes(id));
 if(location.hash.slice(1)!=id)history.replaceState(null,'','#'+id);
 const a=$('nav.tabs a[data-t="'+id+'"]');document.title=(a?a.textContent.replace(/\d+$/,'').trim()+' · ':'')+'Công ty TikTok';
 dongThem();taiLuoi(id);theHoa($('#t-'+id));if(!giuCuon)scrollTo(0,0);}
document.addEventListener('click',ev=>{const a=ev.target.closest('a[data-t]');if(a&&$('#t-'+a.dataset.t)){ev.preventDefault();mo(a.dataset.t)}
 const c=ev.target.closest('.the-so.co-gt');if(c)moRong(c);
 const g=ev.target.closest('.cot-g');if(g)tip(g,ev);else anTip();});
document.addEventListener('keydown',ev=>{if(ev.key=='Escape')dongThem();const c=ev.target.closest&&ev.target.closest('.the-so.co-gt');if(c&&ev.key=='Enter')moRong(c)});
function moRong(c){c.classList.toggle('mo-rong');c.setAttribute('aria-expanded',c.classList.contains('mo-rong'))}
/* bang "Them" */
function moThem(){const m=$('#man-them');if(m){m.hidden=false;const a=$('.tam a.on',m)||$('.tam a',m);a&&a.focus({preventScroll:true})}}
function dongThem(){const m=$('#man-them');if(m)m.hidden=true}
/* tab nang: tai khi mo lan dau */
function taiLuoi(id,lai){const s=$('#t-'+id);if(!s||!s.dataset.luoi||(s.dataset.xong&&!lai))return;s.dataset.xong=1;
 fetch(s.dataset.luoi,{cache:'no-cache'}).then(r=>r.ok?r.text():Promise.reject()).then(t=>{const o=moDang(s);s.innerHTML=t;datMo(s,o);sauVe(s)})
 .catch(()=>{s.dataset.xong='';if(!lai)s.innerHTML='<div class="khoi trong">Không tải được. <button class="nut" onclick="taiLuoi(\''+id+'\')">Thử lại</button></div>'})}
/* bang tran man hinh → the tren dien thoai (do khi tab dang hien) */
function theHoa(r){(r.querySelectorAll?[...r.querySelectorAll('table')]:[]).forEach(t=>{if(t.dataset.da||!t.offsetWidth)return;t.dataset.da=1;
 const h=[...t.querySelectorAll('thead th')].map(x=>x.textContent.trim());if(h.length<3||innerWidth>640)return;
 const nhieu=h.length>=5;  /* 09/12: 5+ cot -> the tren dien thoai ca khi bang "vua" (truoc bi bop cot) */
 if(!nhieu&&t.scrollWidth<=t.parentElement.clientWidth+2)return;t.classList.add('the');
 t.querySelectorAll('tbody tr').forEach(tr=>[...tr.children].forEach((td,i)=>{td.dataset.nhan=h[i]||'';if((td.textContent||'').trim().length>60)td.classList.add('dai')}))})}
document.addEventListener('toggle',ev=>theHoa(ev.target),true);
function sauVe(r){theHoa(r)}
/* bieu do: cham de xem so */
let _tip;function tip(g,ev){const t=$('title',g);if(!t)return;anTip();_tip=document.createElement('div');_tip.className='tip';_tip.textContent=t.textContent;
 const b=g.getBoundingClientRect();_tip.style.left=Math.min(innerWidth-60,Math.max(60,ev.clientX||b.left+b.width/2))+'px';_tip.style.top=(b.top+8)+'px';document.body.appendChild(_tip);setTimeout(anTip,2500)}
function anTip(){if(_tip){_tip.remove();_tip=null}}
/* gio cap nhat tuong doi */
function tuoi(){$$('[data-luc]').forEach(e=>{const p=Math.round((Date.now()/1000-(+e.dataset.luc))/60);
 e.textContent='số liệu '+(p<1?'vừa xong':p<60?p+' phút trước':p<1440?Math.floor(p/60)+' giờ trước':Math.floor(p/1440)+' ngày trước');e.classList.toggle('cu',p>120)})}
function bao(t){const b=document.createElement('div');b.className='bao';b.textContent=t;document.body.appendChild(b);setTimeout(()=>b.remove(),1800)}
/* giu muc dang mo khi ve lai */
function moDang(r){return $$('details',r).map(x=>x.open)}
function datMo(r,o){$$('details',r).forEach((x,i)=>{if(i<o.length)x.open=o[i]})}
/* cap nhat ngam: khong tai lai trang, giu tab / cuon / muc mo / chu dang go */
let _dang=false;
function moi(bam){if(_dang||(!bam&&(document.hidden||(document.activeElement&&document.activeElement.tagName=='INPUT'))))return;
 _dang=true;const n=$('#nut-moi');if(n)n.classList.add('quay');
 fetch(location.pathname,{cache:'no-cache'}).then(r=>r.ok?r.text():Promise.reject()).then(t=>{
  const d=new DOMParser().parseFromString(t,'text/html'),y=scrollY,h=(location.hash||'#tong').slice(1);
  $$('main .tab').forEach(s=>{const m=d.getElementById(s.id);if(!m)return;
   if(s.dataset.luoi){if(s.dataset.xong&&s.id=='t-'+h)taiLuoi(h,true);return}
   const o=moDang(s);s.innerHTML=m.innerHTML;datMo(s,o);sauVe(s)});
  ['.ten small','nav.day','nav.tabs'].forEach(q=>{const a=$(q),b=d.querySelector(q);if(a&&b)a.innerHTML=b.innerHTML});
  mo(h,true);scrollTo(0,y);tuoi();window._lan=Date.now();if(bam)bao('Đã cập nhật')})
 .catch(()=>{if(bam)bao('Không cập nhật được — thử lại sau')}).finally(()=>{_dang=false;if(n)n.classList.remove('quay')})}
function loc(o){const q=o.value.toLowerCase().trim();o.parentNode.querySelectorAll('details').forEach(d=>{const ok=!q||d.textContent.toLowerCase().includes(q);d.style.display=ok?'':'none';if(q&&ok)d.open=true})}
const f=document.getElementById('khung');function cao(){try{f.style.height=f.contentDocument.documentElement.scrollHeight+'px'}catch(x){}}
if(f){f.onload=cao;setInterval(cao,2000)}
history.scrollRestoration='manual';sauVe(document);mo((location.hash||'#tong').slice(1)||'tong');tuoi();window._lan=Date.now();
addEventListener('hashchange',()=>mo(location.hash.slice(1)||'tong'));
setInterval(tuoi,30000);setInterval(()=>moi(false),300000);
document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-(window._lan||0)>300000)moi(false)});
"""

JS_XEM = r"""
const $$=(s,r=document)=>[...r.querySelectorAll(s)];
function theHoa(r){(r.querySelectorAll?[...r.querySelectorAll('table')]:[]).forEach(t=>{if(t.dataset.da||!t.offsetWidth)return;t.dataset.da=1;
 const h=[...t.querySelectorAll('thead th')].map(x=>x.textContent.trim());if(h.length<3||innerWidth>640)return;
 const nhieu=h.length>=5;  /* 09/12: 5+ cot -> the tren dien thoai ca khi bang "vua" (truoc bi bop cot) */
 if(!nhieu&&t.scrollWidth<=t.parentElement.clientWidth+2)return;t.classList.add('the');
 t.querySelectorAll('tbody tr').forEach(tr=>[...tr.children].forEach((td,i)=>{td.dataset.nhan=h[i]||'';if((td.textContent||'').trim().length>60)td.classList.add('dai')}))})}
document.addEventListener('toggle',ev=>theHoa(ev.target),true);
theHoa(document);
"""


FAVICON = ("data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 16 16%27%3E"
           "%3Ctext y=%2714%27 font-size=%2714%27%3E%F0%9F%8F%A2%3C/text%3E%3C/svg%3E")


def trang(than: str, tieu_de: str = "Công ty TikTok") -> bytes:
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">
<meta name="theme-color" content="#ffffff" media="(prefers-color-scheme: light)"><meta name="theme-color" content="#151922" media="(prefers-color-scheme: dark)">
<meta name="apple-mobile-web-app-capable" content="yes"><meta name="mobile-web-app-capable" content="yes">
<link rel="icon" href="{FAVICON}"><title>{e(tieu_de)}</title><style>{CSS}</style></head><body>{than}</body></html>""".encode("utf-8")


def _cac_may() -> tuple[str, str, list[tuple[str, str, bool]]]:
    """(ma may nay, ten, [(nhan, link, dang_xem)]) cho o chon may — link giong web_cum.thanh_may (song / tinh)."""
    try:
        import cum
        m = cum.may_nay(); ds = cum.ds_may(ca_may_nay=True)
    except Exception: return "", "", []
    ma = m["ma_may"]
    if CHE_DO_TINH[0]:
        lk_cum = "../../index.html"; lk = lambda x: f"../{x['ma']}/index.html"
    else:
        lk_cum = "/ca-cum"; lk = lambda x: "/" if x.get("ma") == ma or not x.get("dia_chi") else f"http://{x['dia_chi']}/"
    ra = [("🏢 Cả cụm", lk_cum, False)] + [(f"🖥 {x.get('ma')}", lk(x), x.get("ma") == ma) for x in ds] if len(ds) > 1 else []
    return ma, m.get("ten", ""), ra


def trang_chinh() -> bytes:
    try: luc = os.path.getmtime(BANG); cn = dt.datetime.fromtimestamp(luc).strftime("%H:%M %d/%m")
    except OSError: luc, cn = time.time(), "?"
    so_cho = len(cd.chia(jdoc("data/cho_duyet.json", {}) or {})[0])
    hieu = lambda k: f'<span class="so-hieu">{so_cho}</span>' if k == "homnay" and so_cho else ""
    tabs = "".join(f'<a href="#{k}" data-t="{k}">{b} {e(t)}{hieu(k)}</a>' for k, b, t, _, _ in TABS)
    noi = []
    for k, _, _, ham, sau in TABS:
        if sau and not CHE_DO_TINH[0]:   # tai khi mo lan dau (web tinh Cloudflare: ve san het)
            noi.append(f'<section class="tab" id="t-{k}" data-luoi="/tab/{k}"><div class="dang-tai">Đang tải…</div></section>'); continue
        try: nd = ham()
        except Exception as loi:  # 1 tab hong khong lam sap ca trang
            nd = f'<div class="khoi">Tab lỗi: {e(loi)}</div>'
        noi.append(f'<section class="tab" id="t-{k}">{nd}</section>')
    ma, ten_may, may = _cac_may()
    chon = (f'<select class="chon-may" aria-label="Chọn máy" onchange="location.href=this.value">'
            + "".join(f'<option value="{e(l)}"{" selected" if o else ""}>{e(n)}</option>' for n, l, o in may) + "</select>") if may else ""
    day = "".join(f'<a href="#{k}" data-t="{k}"><span class="bt">{b}</span>{e(CHINH[k])}{hieu(k)}</a>' for k, b, _, _, _ in TABS if k in CHINH)
    them = "".join(f'<a href="#{k}" data-t="{k}"><span class="bt">{b}</span><span>{e(t)}<small>{e(MO_TA.get(k, ""))}</small></span></a>'
                   for k, b, t, _, _ in TABS if k not in CHINH)
    them_may = "".join(f'<a href="{e(l)}"><span class="bt">{n[:2]}</span><span>{e(n[2:].strip())}{" (đang xem)" if o else ""}</span></a>' for n, l, o in may)
    than = f"""<header class="top"><div class="hang1"><a class="logo" href="#tong" data-t="tong" aria-label="Về Tổng quan">🏢</a>
<div class="ten"><b>{e(ma + " · " + ten_may) if ma else "Công ty TikTok"}</b><small><span data-luc="{luc:.0f}">số liệu {cn}</span></small></div>
{chon}<button class="nut-icon" id="nut-moi" onclick="moi(true)" title="Cập nhật ngay" aria-label="Cập nhật ngay">↻</button></div>
<nav class="tabs" aria-label="Các mục">{tabs}</nav></header>
<main>{"".join(noi)}</main>
<nav class="day" aria-label="Mục chính">{day}<button id="nut-them" type="button" onclick="moThem()" aria-haspopup="dialog"><span class="bt">☰</span>Thêm</button></nav>
<div class="man" id="man-them" hidden onclick="if(event.target===this)dongThem()" role="dialog" aria-modal="true" aria-label="Các mục khác">
<div class="tam"><div class="keo"></div><h3>Các mục khác</h3>{them}{f"<h3>Xem máy khác</h3>{them_may}" if them_may else ""}</div></div>
<script>{JS}</script>"""
    return trang(than, "Công ty TikTok" + (f" · {ma}" if ma else ""))


def trang_xem(rel: str) -> bytes | None:
    cho_phep = {r for _, r, _ in ds_bao_cao()}
    if rel not in cho_phep: return None
    ve = "../index.html#baocao" if CHE_DO_TINH[0] else "/#baocao"
    # 06/12: mo link o tab moi thi history.back() khong lam gi → co link that, con lich su thi quay lai (giu vi tri cu)
    lui = "" if CHE_DO_TINH[0] else ' onclick="if(history.length>1&&document.referrer){history.back();return false}"'
    ten = ten_bao_cao(rel)
    try: luc = gio_dep(dt.datetime.fromtimestamp(os.path.getmtime(os.path.join(DA, rel))).strftime("%Y-%m-%d %H:%M"))
    except OSError: luc = ""
    than = (f'<header class="top"><div class="dau-xem"><a class="ve" href="{ve}"{lui}>← Quay lại</a><b>{e(ten)}</b></div></header>'
            f'<main class="xem"><div class="khoi"><p class="gt">{e(luc)} · {e(os.path.basename(rel))}</p>{md(doc(rel))}</div></main><script>{JS_XEM}</script>')
    return trang(than, ten)


# ---------- 11/12: WEB QUA INTERNET (Cloudflare Tunnel, domain rieng, nhieu may cung 1 duong ham) ----------
# Yeu cau qua duong ham co header Cf-Connecting-Ip (cloudflared o chinh may nay → IP 127.0.0.1).
# Luat: BAT BUOC da dang nhap Cloudflare Access (header Cf-Access-Authenticated-User-Email, + nam trong
# cau_hinh "web_email_cho_phep" neu co); CHAN /api/* va /tom-tat; "/" → Ca cum; trang tung may o /may/<ma>/...
# (may khac → chuyen tiep qua Tailscale). Link tuyet doi trong HTML duoc viet lai cho dung tien to /may/<ma>/.
import re as _re

TEN_MIEN_WEB = "congty.kienhieu.id.vn"
DUONG_GOP = {"/video": "/nick?nhom=no", "/muc/video": "/nick?nhom=no", "/muc/tong": "/app"}   # 25/12: trang da gop, link cu van dung
DUONG_WEB_CU = ("/", "/index.html", "/bang", "/ca-cum")   # 23/12 nguoi dung "don di": bo web kieu cu, link cu dua ve /app


def _nguon_hop_le(origin: str | None) -> bool:
    """16/12 phan bien: chan trang web LA (vd trang mo trong trinh duyet nick TikTok, may la trong wifi) gui POST
    vao web nay (chat chay claude, lenh, quyen). Trinh duyet LUON gui Origin khi POST; script / may cum (urllib) khong gui → cho qua."""
    if origin is None: return True
    try: host = (urlparse(origin).hostname or "").lower()
    except ValueError: return False
    if not host: return False   # Origin "null" (iframe sandbox, file://)
    if host == "localhost" or host == TEN_MIEN_WEB: return True
    try: ip = ipaddress.ip_address(host)
    except ValueError: return False
    return ip.is_loopback or ip.is_private or ip in ipaddress.ip_network("100.64.0.0/10")


def _ip_tin(ip) -> bool:
    """23/12: noi bo = chinh may nay, Tailscale, may trong cum. Wifi nha KHONG con la noi bo (may la chung wifi tung vao thang quyen admin)."""
    return ip.is_loopback or ip in ipaddress.ip_network("100.64.0.0/10") or _ip_cum(ip)


def _ip_cum(ip) -> bool:
    return str(ip) in {str(dc).rsplit(":", 1)[0] for dc in _may_cum().values()}


def _may_cum() -> dict:
    try:
        import cum
        return {x["ma"]: x.get("dia_chi", "") for x in cum.ds_may(ca_may_nay=True)}
    except Exception: return {}


def viet_lai_link(b: bytes, ma_trang: str) -> bytes:
    """Doi link tuyet doi cua trang may `ma_trang` sang dang /may/<ma>/... (giu /ca-cum, /may/)."""
    t = b.decode("utf-8", "replace")
    for ma, dc in _may_cum().items():
        if dc: t = t.replace(f"http://{dc}/", f"/may/{ma}/")
    t = _re.sub(r'((?:href|src|data-luoi)=["\'])/(?!may/|ca-cum)', lambda m: f"{m.group(1)}/may/{ma_trang}/", t)
    return t.encode("utf-8")


def _la_tep_video(u) -> bool: return u.path == "/xem-video" and bool(parse_qs(u.query).get("tep"))


class XuLy(BaseHTTPRequestHandler):
    def setup(self):
        super().setup()
        try: self.request.settimeout(30)
        except Exception: pass

    def _qua_net(self) -> bool:
        """Khach vao tu Internet: qua duong ham (Cf) hoac may ban chuyen tiep /may/<ma> (X-Qua-Cum). Chi de VE trang, khong de kiem quyen."""
        return bool(self.headers.get("Cf-Connecting-Ip")) or self.headers.get("X-Qua-Cum") == "1"

    def _gui(self, ma: int, noi_dung: bytes, kieu: str = "text/html; charset=utf-8") -> None:
        # 06/12: nen gzip (trang chinh ~215 KB → ~40 KB) cho dien thoai / may xa qua Tailscale mo nhanh
        app_moi = kieu.startswith("text/html") and b'<nav class="tab">' in noi_dung and b"data-viet-lai" not in noi_dung   # 12/12: trang khung app moi — link da dung, khong viet lai (tru /muc/: noi dung bang cu)
        if getattr(self, "_ma_trang", None) and kieu.startswith("text/html") and not app_moi: noi_dung = viet_lai_link(noi_dung, self._ma_trang)
        if getattr(self, "_ma_trang", None) and kieu.startswith("text/html") and not app_moi and b"<body" in noi_dung:
            # 12/12: bo het nut noi (che bam tren iPhone) — trang cu qua Internet chi them 1 thanh tinh "← Về app" o dau trang
            i = noi_dung.find(b">", noi_dung.find(b"<body")) + 1
            noi_dung = (noi_dung[:i] + '<div style="padding:calc(8px + env(safe-area-inset-top)) 12px 8px;background:#2563eb"><a href="/app" '
                        'style="color:#fff;font:600 15px system-ui;text-decoration:none">← Về app</a></div>'.encode() + noi_dung[i:])
        if kieu.startswith("text/html") and b"</head>" in noi_dung and b'rel="manifest"' not in noi_dung:   # 12/12: cai web nhu app
            try:
                import web_man_hinh
                noi_dung = noi_dung.replace(b"</head>", web_man_hinh.DAU_TRANG.encode() + b"</head>", 1)
            except Exception: pass
        nen = len(noi_dung) > 2048 and "gzip" in (self.headers.get("Accept-Encoding") or "") and not kieu.startswith(("application/zip", "image/", "video/"))
        # 07/12: ETag — tu cap nhat 5 phut / bam ↻ ma trang khong doi thi tra 304 (khong gui lai ~40 KB)
        tag = '"' + hashlib.md5(noi_dung).hexdigest()[:20] + '"' if ma == 200 else ""
        if tag and self.headers.get("If-None-Match") == tag:
            self.send_response(304); self.send_header("ETag", tag); self.send_header("Cache-Control", "no-cache"); self.end_headers(); return
        if nen: noi_dung = gzip.compress(noi_dung, 5)
        self.send_response(ma)
        self.send_header("Content-Type", kieu)
        self.send_header("Cache-Control", "no-cache")
        if tag: self.send_header("ETag", tag)
        if nen: self.send_header("Content-Encoding", "gzip")
        self.send_header("Vary", "Accept-Encoding")
        self.send_header("Content-Length", str(len(noi_dung)))
        self.end_headers()
        self.wfile.write(noi_dung)

    def _loi_may_kia(self, ma: str, loi: Exception) -> None:
        """02/01: may kia bao 403/404 thi chuyen nguyen, khong bien thanh 502 (Cloudflare thay 502 bang trang "Bad gateway", nguoi dung tuong web sap).
        May kia im that → 503 kem trang tieng Viet tu tai lai; loi goi du lieu (/api/) van nhan chu ngan."""
        code = getattr(loi, "code", None)
        if isinstance(code, int) and 400 <= code < 500:
            try: b, k = loi.read(), loi.headers.get("Content-Type") or "text/plain; charset=utf-8"
            except Exception: b, k = str(code).encode(), "text/plain; charset=utf-8"
            return self._gui(code, b, k)
        chu = f"Máy {ma} đang bận hoặc đang cập nhật"
        if "/api/" in self.path: return self._gui(503, chu.encode(), "text/plain; charset=utf-8")
        self._gui(503, f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta http-equiv="refresh" content="6"><title>{chu}</title></head>'
                  f'<body style="font:17px system-ui;text-align:center;padding:20vh 20px"><p><b>{chu}.</b></p><p>Trang tự tải lại sau vài giây.</p><p><a href="/app">‹ Về app</a></p></body></html>'.encode())

    def _gui_tep(self, duong: str | None, kieu: str) -> None:
        """02/01: gui tep lon tung khuc, co Range: video phat ngay, tua duoc, iPhone moi chiu phat. Truoc day doc ca tep, dien thoai tai het moi xem."""
        try: f = open(duong, "rb")
        except (OSError, TypeError): return self._gui(404, "Không có video này".encode(), "text/plain; charset=utf-8")
        with f:
            st = os.fstat(f.fileno()); n = st.st_size; tag = f'"{st.st_mtime_ns:x}-{n:x}"'; dau, cuoi, ma = 0, n - 1, 200
            m = re.fullmatch(r"bytes=(\d*)-(\d*)", (self.headers.get("Range") or "").strip())
            if m and (m[1] or m[2]) and self.headers.get("If-Range", tag) == tag:
                ma = 206
                if m[1]: dau, cuoi = int(m[1]), min(int(m[2]), n - 1) if m[2] else n - 1
                else: dau = max(0, n - int(m[2]))
                if dau >= n or cuoi < dau:
                    self.send_response(416); self.send_header("Content-Range", f"bytes */{n}"); self.send_header("Content-Length", "0"); self.end_headers(); return
            self.send_response(ma)
            if ma == 206: self.send_header("Content-Range", f"bytes {dau}-{cuoi}/{n}")
            for k, v in (("Content-Type", kieu), ("Content-Length", str(cuoi - dau + 1)), ("Accept-Ranges", "bytes"), ("ETag", tag), ("Cache-Control", "private, max-age=86400")): self.send_header(k, v)
            self.end_headers(); f.seek(dau); con = cuoi - dau + 1
            try:
                while con > 0:
                    b = f.read(min(262144, con))
                    if not b: break
                    self.wfile.write(b); con -= len(b)
            except OSError: pass   # nguoi xem tua / dong trang: trinh duyet tu cat duong nay
            if con: self.close_connection = True

    def _chuyen_tep(self, dc: str, con: str) -> None:
        """02/01: video o may kia: nhan toi dau chuyen toi do, giu nguyen Range (truoc day may nay keo het tep roi moi gui byte dau)."""
        from duong_noi import mo
        td = {"X-Qua-Cum": "1", "X-Vai": str(self._vai or "")} if self._qua_net() else {}
        td.update({k: self.headers[k] for k in ("Range", "If-Range") if self.headers.get(k)})
        try: r = mo(dc, con, 25, td)
        except Exception as loi: return self._gui(502, f"Máy kia không trả lời ({type(loi).__name__})".encode(), "text/plain; charset=utf-8")
        with r:
            self.send_response(r.status)
            for k in ("Content-Type", "Content-Length", "Content-Range", "Accept-Ranges", "ETag", "Cache-Control"):
                if r.headers.get(k): self.send_header(k, r.headers[k])
            self.end_headers()
            try:
                while b := r.read1(262144): self.wfile.write(b)
            except Exception: self.close_connection = True   # dut giua chung: trinh duyet tu xin tiep phan con thieu

    def _cookie(self) -> str:
        from http.cookies import SimpleCookie
        try:
            c = SimpleCookie(self.headers.get("Cookie") or "")
            import web_quyen
            return c[web_quyen.COOKIE].value if web_quyen.COOKIE in c else ""
        except Exception: return ""

    def _chuyen(self, toi: str, cookie: str = "") -> None:
        self.send_response(303); self.send_header("Location", toi)
        if cookie: self.send_header("Set-Cookie", cookie)
        self.send_header("Cache-Control", "no-store"); self.send_header("Content-Length", "0"); self.end_headers()

    @staticmethod
    def _la_ghi_chu(u) -> bool: return u.path.lower().rstrip("/") in ("/ghichu", "/ghi-chu", "/app/api/ghi-chu")

    def _ghi_chu(self, u) -> None:
        """31/12: 1 link chung /ghichu, ai cung xem va ghi. Ghi chu rieng + muc Đã xoá: chi admin."""
        import web_ghi_chu as gc, web_quyen
        x = web_quyen.tra(self._cookie()) if self.headers.get("Cf-Connecting-Ip") else {"trang_thai": "duyet", "vai": self.headers.get("X-Vai") if self._qua_net() else "chu"}
        quen = bool(x and x.get("trang_thai") == "duyet" and x.get("vai")); ad = quen and x["vai"] == "chu"
        if "/api/" in u.path.lower(): return self._gui(200, json.dumps(gc.cho_admin() if ad else gc.cho_khach(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        return self._gui(200, gc.trang(ad, self._qua_net()) if quen else gc.trang_khach())

    def do_POST(self):  # noqa: N802
        """12/12: xin vao / duyet quyen (form) + dong bo danh sach quyen giua cac may (noi bo)."""
        try:
            ip = ipaddress.ip_address(self.client_address[0])
            if not _ip_tin(ip): return self._gui(403, b"403", "text/plain")
        except ValueError: return self._gui(403, b"403", "text/plain")
        if not _nguon_hop_le(self.headers.get("Origin")):   # 16/12: chong trang la gui lenh (CSRF)
            return self._gui(403, b"403 origin", "text/plain")
        self._ma_trang = None; self._vai = None
        n = int(self.headers.get("Content-Length") or 0)
        u = urlparse(self.path); net = bool(self.headers.get("Cf-Connecting-Ip"))
        import web_quyen
        if n > 65536:   # 25/12: chi anh chat duoc to, va phai la admin roi moi doc
            import web_chat
            x = web_quyen.tra(self._cookie()) if net else {"trang_thai": "duyet", "vai": "chu"}
            if not re.fullmatch(r"(/may/[A-Za-z0-9]+)?/chat/api/anh", u.path) or n > web_chat.ANH_BYTE or not (x and x.get("trang_thai") == "duyet" and x.get("vai") == "chu"):
                self.close_connection = True
                return self._gui(413, json.dumps({"tb": "Ảnh quá lớn (tối đa 8 MB)"}).encode(), "application/json")
        than = self.rfile.read(n)
        if u.path == "/api/quyen-dong-bo":
            if net: return self._gui(403, b"403", "text/plain")
            try: web_quyen.hop_nhat(json.loads(than))
            except ValueError: return self._gui(400, b"400", "text/plain")
            return self._gui(200, b"ok", "text/plain")
        if net and (u.path.startswith("/may/") or u.path.startswith("/chat")):   # 12/12: chat — chi admin, chuyen tiep sang may duoc chon
            x = web_quyen.tra(self._cookie())
            if not (x and x.get("trang_thai") == "duyet" and x.get("vai") == "chu"):
                return self._gui(403, "Chỉ admin.".encode(), "text/plain; charset=utf-8")
        if u.path.startswith("/may/"):
            phan = u.path[5:].split("/", 1); ma = phan[0]; con = "/" + (phan[1] if len(phan) > 1 else "")
            import cum
            if ma != cum.may_nay()["ma_may"]:
                dc = _may_cum().get(ma)
                if not dc: return self._gui(404, b"404", "text/plain")
                try:
                    import urllib.request as _ur
                    rq = _ur.Request(f"http://{dc}{con}", data=than, method="POST",
                                     headers={"Content-Type": self.headers.get("Content-Type", "application/x-www-form-urlencoded")})
                    with _ur.urlopen(rq, timeout=30) as r: return self._gui(200, r.read(), r.headers.get("Content-Type", "application/json"))
                except Exception as loi: return self._gui(502, json.dumps({"tb": f"Máy {ma} không trả lời ({type(loi).__name__})"}).encode(), "application/json")
            u = urlparse(con)
        if u.path == "/chat/api/anh":
            import web_chat as wc
            try: r = {"ten": wc.luu_anh(than)}
            except ValueError as loi: r = {"tb": str(loi)}
            return self._gui(200, json.dumps(r, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        if u.path in ("/app/api/ghi-chu", "/api/ghi-chu-dong-bo"):   # 31/12: trang ghi chu — ghi: ai cung duoc (nguoi dung chon); dong bo: chi may trong cum
            import web_ghi_chu as gc
            try: d = json.loads(than)
            except ValueError: d = None
            if not isinstance(d, dict): return self._gui(400, b"400", "text/plain")
            if u.path == "/api/ghi-chu-dong-bo":
                if net or not _ip_cum(ip): return self._gui(403, b"403", "text/plain")
                gc.hop_nhat(d); return self._gui(200, b"ok", "text/plain")
            x = web_quyen.tra(self._cookie()) if net else {"trang_thai": "duyet", "vai": "chu", "ten": "noi_bo"}
            quen = bool(x and x.get("trang_thai") == "duyet"); ad = quen and x.get("vai") == "chu"
            if not quen and gc.qua_nhanh(self.headers.get("Cf-Connecting-Ip") or ""): return self._gui(429, b"429", "text/plain")
            return self._gui(200, json.dumps(gc.lam(d, (x.get("ten") or "admin") if quen else "Khách", ad), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        f = {k: v[0] for k, v in parse_qs(than.decode("utf-8", "replace")).items()}
        if u.path in ("/app/api/quyet", "/app/api/lenh", "/app/api/gemini-duyet", "/app/api/gemini-them-viec", "/app/api/thong-bao", "/app/api/key", "/app/api/nang-cap-lui"):   # 12/12: web nhieu quyen — CHI ADMIN (noi bo = tin cay)
            ai = "noi_bo"
            if net:
                x = web_quyen.tra(self._cookie())
                if not (x and x.get("trang_thai") == "duyet" and x.get("vai") == "chu"):
                    return self._gui(403, "Chỉ admin.".encode(), "text/plain; charset=utf-8")
                ai = x.get("ten") or x.get("ma") or "admin"
            if u.path in ("/app/api/gemini-duyet", "/app/api/gemini-them-viec"):
                import web_app as wa
                r = (wa.gemini_duyet(f.get("cid", ""), f.get("quyet", ""), ai)
                     if u.path == "/app/api/gemini-duyet"
                     else wa.gemini_them_viec(f.get("kieu", "chu_de"), f.get("noi_dung", ""), ai))
                return self._gui(200, json.dumps(r, ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/nang-cap-lui":   # 25/12: quay lai truoc ban nang cap dem
                import nang_cap
                return self._gui(200, json.dumps(nang_cap.bam(f.get("ma", ""), True, lui=True), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/key":   # 25/12: ghi so test / them key
                import web_key
                return self._gui(200, json.dumps(web_key.luu(f), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/thong-bao":   # 23/12: dien thoai dang ky nhan thong bao day, gui luon 1 tin thu
                import thong_bao as tb
                loi = tb.dang_ky(f.get("endpoint", ""), f.get("p256dh", ""), f.get("auth", ""), ai)
                if not loi and not tb.gui(*__import__("loi_bao").tin_thu(), chi=f.get("endpoint", ""))[0]: loi = "Đã lưu nhưng gửi tin thử chưa được."
                return self._gui(200, json.dumps({"ok": not loi, "tb": loi}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
            import web_lenh
            r = (web_lenh.quyet(f.get("ma", ""), f.get("y", ""), f.get("ghi", "")[:500], ai) if u.path == "/app/api/quyet"
                 else web_lenh.chay(f.get("ma", ""), ai))
            return self._gui(200, json.dumps(r, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        if u.path in ("/app/api/gemini-chat-gui", "/app/api/gemini-chat-dung", "/app/api/gemini-chat-xoa"):   # 25/12: chat tu do voi Gemini — chi admin
            if net:
                x = web_quyen.tra(self._cookie())
                if not (x and x.get("trang_thai") == "duyet" and x.get("vai") == "chu"):
                    return self._gui(403, "Chỉ admin.".encode(), "text/plain; charset=utf-8")
            import web_chat_gemini as wg
            return self._gui(200, json.dumps(wg.api(u.path[len(wg.API):], f), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        if u.path in ("/chat/api/gui", "/chat/api/dung"):
            import web_chat as wc
            if u.path == "/chat/api/dung": return self._gui(200, json.dumps({"tb": wc.dung(f.get("id", ""), f.get("bo_cho") == "1")}).encode(), "application/json")   # 20/12: bo_cho = bo tin dang xep hang
            cid, tb = wc.gui(f.get("id") or None, f.get("chu", ""), f.get("mo", "sonnet"), f.get("nghi", "medium"), f.get("anh", "").split(","), "" if net else f.get("che_do", ""))
            return self._gui(200, json.dumps({"id": cid if tb == "ok" else None, "tb": tb}, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        if u.path == "/xin-vao" and net:
            cu = web_quyen.tra(self._cookie())
            if cu and cu.get("trang_thai") != "xoa": return self._chuyen("/")   # 13/12: thiet bi da xoa → cho xin lai (truoc: ket mai o trang xin)
            tk = web_quyen.xin(f.get("ten", ""), self.headers.get("Cf-Connecting-Ip", ""), self.headers.get("User-Agent", ""))
            return self._chuyen("/", f"{web_quyen.COOKIE}={tk}; Max-Age=34560000; Path=/; Secure; HttpOnly; SameSite=Lax")
        if u.path == "/quyen":
            if net:
                x = web_quyen.tra(self._cookie())
                if not (x and x.get("trang_thai") == "duyet" and x.get("vai") == "chu"):
                    return self._gui(403, "Chỉ admin được đồng ý / thu hồi quyền.".encode(), "text/plain; charset=utf-8")
            web_quyen.doi(f.get("ma", ""), f.get("viec", ""))
            return self._chuyen("/quyen")
        return self._gui(404, b"404", "text/plain")

    def do_GET(self):  # noqa: N802
        try:
            ip = ipaddress.ip_address(self.client_address[0])
            # may nay, Tailscale 100.64.0.0/10, may trong cum; vao bang IP wifi nha → dua sang ten mien (co kiem thiet bi)
            if not _ip_tin(ip): return self._chuyen(f"https://{TEN_MIEN_WEB}/app") if ip.is_private else self._gui(403, b"403", "text/plain")
        except ValueError: return self._gui(403, b"403", "text/plain")
        self._ma_trang = None; self._vai = None
        u = urlparse(self.path)
        if u.path.startswith("/g/"): return self._chuyen("/ghichu")   # link kieu cu
        if self._la_ghi_chu(u): return self._ghi_chu(u)   # 31/12: truoc buoc kiem quyen — ai cung xem va ghi duoc, khong can duyet (nguoi dung chon)
        if not self.headers.get("Cf-Connecting-Ip") and self.headers.get("X-Qua-Cum") == "1":   # 13/12: may ban chuyen tiep (da kiem quyen ben do)
            self._vai = self.headers.get("X-Vai") or None
            if self._vai != "chu" and (u.path in ("/quyen", "/quyen-so", "/tom-tat", "/lenh") or u.path.startswith(("/api/", "/may/", "/man-hinh", "/chat"))):   # 23/12: kiem lai o may nhan
                return self._gui(403, b"403", "text/plain")
        if self.headers.get("Cf-Connecting-Ip"):   # 11/12: vao tu Internet qua duong ham Cloudflare
            # 12/12: thiet bi phai duoc chu duyet (scripts/web_quyen.py) — khong dung ma email Cloudflare nua
            import web_quyen, web_man_hinh
            if u.path in web_man_hinh.DUONG_PWA:   # 12/12: tep cai web nhu app — cong khai, vo hai
                return self._gui(200, web_man_hinh.tep_pwa(u.path), web_man_hinh.DUONG_PWA[u.path])
            x = web_quyen.tra(self._cookie())
            if u.path == "/quyen-trang-thai":   # 12/12: trang cho hoi 2 giay/lan
                return self._gui(200, json.dumps({"tt": (x or {}).get("trang_thai")}).encode(), "application/json")
            if not x or x.get("trang_thai") != "duyet":
                if u.path != "/": return self._chuyen("/")
                return self._gui(200, web_quyen.trang_cho(x) if x else web_quyen.trang_xin())
            self._vai = x.get("vai")
            if ("man-hinh" in u.path or "/chat" in u.path or u.path.endswith("/lenh") or "/app/api/lenh" in u.path or "/app/api/gemini-" in u.path) and self._vai != "chu":
                return self._gui(403, "Chỉ admin được xem màn hình.".encode(), "text/plain; charset=utf-8")
            if u.path == "/quyen-so":
                return self._gui(200, json.dumps({"n": web_quyen.so_cho() if self._vai == "chu" else 0}).encode(), "application/json")
            if u.path == "/quyen":
                return self._gui(200, web_quyen.trang_quyen()) if self._vai == "chu" else self._gui(403, "Chỉ admin được đồng ý / thu hồi quyền.".encode(), "text/plain; charset=utf-8")
            if u.path.startswith("/api/") or u.path == "/tom-tat":
                return self._gui(403, b"403", "text/plain")
            try:
                import cum
                toi = cum.may_nay()["ma_may"]
            except Exception: toi = ""
            if u.path in DUONG_WEB_CU: return self._chuyen("/app")
            if u.path.startswith("/may/"):
                phan = u.path[5:].split("/", 1); ma = phan[0]; con = "/" + (phan[1] if len(phan) > 1 else "")
                con += ("?" + u.query) if u.query else ""
                cp = "/" + (phan[1] if len(phan) > 1 else "")   # 16/12 audit: kiem quyen LAI sau khi bo tien to /may/<ma>
                # 23/12: /may/M2/may/M1/quyen va /may/M2//quyen lot qua (may kia chuyen tiep nguoc, coi la noi bo) → chi cho duong sach
                if cp.startswith(("//", "/may/")) or cp.startswith("/api/") or cp == "/tom-tat" or (cp in ("/quyen", "/quyen-so", "/app/api/cong-viec") and self._vai != "chu"):
                    return self._gui(403, b"403", "text/plain")   # truoc: /may/M1/api/dang-ky, /may/M2/quyen lot qua
                if cp in DUONG_WEB_CU: return self._chuyen("/app")
                if ma != toi:
                    dc = _may_cum().get(ma)
                    if not dc: return self._gui(404, f"Không có máy {ma}".encode(), "text/plain; charset=utf-8")
                    if _la_tep_video(urlparse(con)): return self._chuyen_tep(dc, con)
                    try:
                        import urllib.request as _ur
                        # 13/12: bao may kia "khach vao tu Internet" de trang ve dung tien to /may/<ma> (chat M2 truoc bi lac sang M1)
                        from duong_noi import lay
                        b, kieu = lay(dc, con, 25, {"X-Qua-Cum": "1", "X-Vai": str(self._vai or "")})
                    except Exception as loi:
                        return self._loi_may_kia(ma, loi)
                    self._ma_trang = ma
                    return self._gui(200, b, kieu)
                self._ma_trang = toi
                u = urlparse(con)
            else:
                self._ma_trang = toi
        elif u.path.startswith("/may/"):
            try:
                import cum
                toi = cum.may_nay()["ma_may"]
            except Exception: toi = ""
            phan = u.path[5:].split("/", 1); ma = phan[0]; con = "/" + (phan[1] if len(phan) > 1 else "")
            con += ("?" + u.query) if u.query else ""
            if ma != toi:
                if con.startswith(("//", "/may/")) or not ip.is_loopback: return self._gui(403, b"403", "text/plain")   # 23/12: khong lam cau noi cho may khac
                dc = _may_cum().get(ma)
                if not dc: return self._gui(404, f"Không có máy {ma}".encode(), "text/plain; charset=utf-8")
                if _la_tep_video(urlparse(con)): return self._chuyen_tep(dc, con)
                try:
                    import urllib.request as _ur
                    from duong_noi import lay
                    b, kieu = lay(dc, con, 25)
                except Exception as loi:
                    return self._loi_may_kia(ma, loi)
                self._ma_trang = ma
                return self._gui(200, b, kieu)
            u = urlparse(con)
        if u.path in DUONG_WEB_CU or u.path in DUONG_GOP: return self._chuyen(DUONG_GOP.get(u.path, "/app"))
        moi = _hoi_ban_moi(u, self._qua_net(), getattr(self, "_vai", None))
        if moi: return self._gui(200, *moi)
        if u.path in ("/nghien-cuu/chat", "/app/api/gemini-chat-ds", "/app/api/gemini-chat-cuoc"):   # 25/12: chat tu do voi Gemini
            net = self._qua_net()
            if net and getattr(self, "_vai", None) != "chu": return self._gui(403, b"403", "text/plain")
            import web_chat_gemini as wg
            if u.path == "/nghien-cuu/chat": return self._gui(200, wg.trang(net))
            return self._gui(200, json.dumps(wg.api(u.path[len(wg.API):], {k: v[0] for k, v in parse_qs(u.query).items()}), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        if u.path in ("/app/api/nang-cap", "/app/api/nang-cap-anh", "/app/api/cong-viec"):   # 25/12: ban nang cap may tu soan dem — chi admin
            if self._qua_net() and getattr(self, "_vai", None) != "chu": return self._gui(403, b"403", "text/plain")
            if u.path == "/app/api/cong-viec":
                import dieu_phoi_viec
                return self._gui(200, json.dumps(dieu_phoi_viec.bang(an_nhay_cam), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            import nang_cap
            if u.path == "/app/api/nang-cap": return self._gui(200, json.dumps(nang_cap.cho_web(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            q = parse_qs(u.query); b = nang_cap.anh(q.get("ma", [""])[0], q.get("ten", [""])[0])
            return self._gui(200, b, "image/jpeg") if b else self._gui(404, b"404", "text/plain")
        if self._la_ghi_chu(u): return self._ghi_chu(u)   # vao bang /may/<ma>/ghichu
        if u.path in ("/thi-dua", "/app/api/thi-dua"):   # 29/12: ti so hai may; ?rieng=1 = so tho may nay (may kia goi)
            if u.path == "/app/api/thi-dua":
                import thi_dua
                return self._gui(200, json.dumps(thi_dua.rieng_nho() if parse_qs(u.query).get("rieng") else thi_dua.cho_web(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            import web_thi_dua
            net = self._qua_net()
            return self._gui(200, web_thi_dua.trang((not net) or getattr(self, "_vai", None) == "chu", net))
        if u.path in ("/app", "/chi-tiet", "/app/api/nay", "/app/api/hom-nay", "/can-quyet", "/them", "/app/api/live", "/app/api/do", "/nghien-cuu",
                      "/app/api/thi-nghiem", "/app/api/chu-de", "/app/api/phat-hien", "/app/api/key", "/app/api/kiem-soat", "/app/api/lo", "/app/api/gemini", "/app/api/han-muc", "/app/api/thong-bao"):   # 12/12: app dien thoai
            import web_app as wa
            net = self._qua_net(); ad = (not net) or getattr(self, "_vai", None) == "chu"
            if u.path == "/app/api/live": return self._gui(200, json.dumps(wa.live(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/thong-bao":
                if not ad: return self._gui(403, b"403", "text/plain")
                import thong_bao as tb
                return self._gui(200, json.dumps({"khoa": tb.khoa_cong()}).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/gemini" and not ad: return self._gui(403, b"403", "text/plain")   # 22/12: co thong tin cau hinh may
            if u.path == "/app/api/gemini": return self._gui(200, json.dumps(wa.gemini_dang_chay() if parse_qs(u.query).get("gon") else wa.du_lieu_gemini(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/kiem-soat":   # 25/12: ngach dang lam + nick beta; ?rieng=1 = so tho may nay (may kia goi)
                import kiem_soat, web_do
                r = web_do._nho_tam("kiem_soat_rieng", 1800, kiem_soat.rieng) if parse_qs(u.query).get("rieng") else kiem_soat.cho_web()
                return self._gui(200, json.dumps(r, ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/key":
                import key_beta
                return self._gui(200, json.dumps(key_beta.cho_web(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/phat-hien":   # 25/12: ?rieng=1 = so tho may nay (may kia goi), khong co = da gop ca cum
                import phat_hien
                return self._gui(200, json.dumps(phat_hien.rieng() if parse_qs(u.query).get("rieng") else phat_hien.cho_web(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path in ("/app/api/thi-nghiem", "/app/api/chu-de", "/app/api/lo"):
                import web_do
                ham = {"/app/api/thi-nghiem": web_do.thi_nghiem, "/app/api/chu-de": web_do.chu_de, "/app/api/lo": web_do.lo_nick}[u.path]
                return self._gui(200, json.dumps(ham(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/han-muc":   # 20/12: han muc Claude may nay tren trang Hom nay (chi admin)
                if not ad: return self._gui(403, b"403", "text/plain")
                import han_muc_claude as hm
                return self._gui(200, json.dumps(hm.lay(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/nghien-cuu": return self._gui(200, wa.trang_nghien_cuu(ad, net), "text/html; charset=utf-8")
            if u.path in ("/app/api/nay", "/app/api/hom-nay"):
                import web_nay
                return self._gui(200, json.dumps(web_nay.may_nay() if u.path == "/app/api/nay" else web_nay.phan(parse_qs(u.query).get("phan", [""])[0]), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/app/api/do": return self._gui(200, json.dumps(wa.chuoi_do(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            if u.path == "/chi-tiet" and parse_qs(u.query).get("muc") == ["chu-de"]:
                import web_chu_de
                return self._gui(200, web_chu_de.trang_so(ad, net))
            return self._gui(200, {"/app": wa.trang_hom_nay, "/chi-tiet": wa.trang_chi_tiet, "/can-quyet": wa.trang_can_quyet, "/them": wa.trang_them}[u.path](ad, net))
        if u.path in ("/nick", "/app/api/nick"):   # 23/12: trang rieng tung nick
            import web_nick
            net = self._qua_net(); ad = (not net) or getattr(self, "_vai", None) == "chu"
            if u.path == "/nick" and parse_qs(u.query).get("muc") == ["ra-soat"]:   # 25/12: tach khoi tab Nghien cuu
                import web_chu_de
                return self._gui(200, web_chu_de.trang_ra_soat(ad, net))
            if u.path == "/nick": return self._gui(200, web_nick.trang(ad, net, any(parse_qs(u.query).get(k) for k in ("id", "tim"))))
            q = parse_qs(u.query); pid = q.get("id", [""])[0]
            try: d = web_nick.xem_ngay(int(pid)) if q.get("xem") and pid.isdigit() and len(pid) < 10 else (web_nick.so(int(pid)) or {}) if pid.isdigit() and len(pid) < 10 else {"ds": web_nick.tim(q.get("tim", [""])[0])}
            except Exception as loi: return self._gui(500, json.dumps({"loi": type(loi).__name__}).encode(), "application/json")
            return self._gui(200, json.dumps(d, ensure_ascii=False).encode(), "application/json; charset=utf-8")
        if u.path == "/lenh":   # 12/12: lenh nhanh (admin — cong Internet da chan vai xem)
            import web_app as wa
            return self._gui(200, wa.trang_lenh(self._qua_net()))
        if u.path.startswith("/muc/"):   # 12/12: muc bang cu trong khung app
            import web_app as wa
            net = self._qua_net(); ad = (not net) or getattr(self, "_vai", None) == "chu"
            b = wa.trang_muc(u.path[5:], ad, net)
            return self._gui(200, b) if b else self._gui(404, "Không có mục này".encode())
        if u.path == "/chat/api/han-muc":   # 20/12: % han muc goi Claude may nay (5 gio / tuan) — o go tin trang chat
            import han_muc_claude as hm
            moi = parse_qs(u.query).get("moi") == ["1"]   # vua chat xong → so moi (toi thieu 20 giay/lan)
            return self._gui(200, json.dumps(hm.lay(20 if moi else hm.NHO_GIAY), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        if u.path.startswith("/chat/anh/"):   # 25/12: anh da gui trong chat (cong Internet da chan vai khac admin)
            import web_chat as wc
            b = wc.doc_anh(u.path[10:])
            return self._gui(200, b, "image/jpeg") if b else self._gui(404, b"404", "text/plain")
        if u.path in ("/chat", "/chat/api/ds", "/chat/api/cuoc"):   # 12/12: chat voi Claude cua may nay
            import web_chat as wc
            if u.path == "/chat":
                # 13/12: duong ham chia khach ngau nhien M1/M2 — "/chat" (khong qua /may/) roi vao may chua dang nhap Claude → chuyen sang may kia
                if self.headers.get("Cf-Connecting-Ip") and not self.path.startswith("/may/") and not wc.trang_thai_dang_nhap()["dang_nhap"]:
                    try:
                        import cum
                        khac = [x["ma"] for x in cum.ds_may() if x.get("ma")]
                        if khac: return self._chuyen(f"/may/{khac[0]}/chat")
                    except Exception: pass
                return self._gui(200, wc.trang(self._qua_net()))
            if u.path == "/chat/api/ds": return self._gui(200, json.dumps(wc.danh_sach(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
            q = parse_qs(u.query); tu = q.get("tu", [""])[0]; wc._xem[q.get("id", [""])[0]] = time.time()   # 20/12: tu = dien thoai da co bao nhieu tin → chi tra phan moi
            return self._gui(200, json.dumps(wc.cho_doi(q.get("id", [""])[0], int(tu) if tu.isdigit() else None, q.get("dau", [""])[0]), ensure_ascii=False).encode(), "application/json; charset=utf-8")
        if u.path in ("/man-hinh", "/man-hinh.jpg", "/man-hinh/ds-profile", "/man-hinh/profile.jpg", "/man-hinh/so-man") or u.path in __import__("web_man_hinh").DUONG_PWA:
            import web_man_hinh as wm
            if u.path in wm.DUONG_PWA: return self._gui(200, wm.tep_pwa(u.path), wm.DUONG_PWA[u.path])
            if u.path == "/man-hinh": return self._gui(200, wm.trang(self._qua_net(), True))
            if u.path == "/man-hinh/so-man": return self._gui(200, json.dumps(wm.so_man_hinh()).encode(), "application/json")
            if u.path == "/man-hinh/ds-profile": return self._gui(200, json.dumps(wm.ds_profile()).encode(), "application/json")
            if u.path == "/man-hinh.jpg" and parse_qs(u.query).get("rong"):   # 02/01: xem truc tiep — cho toi khi man hinh doi moi tra hinh
                q = {k: v[0] for k, v in parse_qs(u.query).items()}
                try: b = wm.khung_hinh(q.get("mh", "1"), q["rong"], q.get("sau", ""))
                except Exception as loi: return self._gui(500, f"Không chụp được: {loi}".encode(), "text/plain; charset=utf-8")
                return self._gui(200, b, "image/jpeg")
            if u.path == "/man-hinh.jpg":
                try: return self._gui(200, wm.chup_man_hinh(int((parse_qs(u.query).get("mh", ["1"])[0] or "1")[:2]) if (parse_qs(u.query).get("mh", ["1"])[0] or "1")[:2].isdigit() else 1), "image/jpeg")
                except Exception as loi: return self._gui(500, f"Không chụp được: {loi}".encode(), "text/plain; charset=utf-8")
            b = wm.chup_profile(parse_qs(u.query).get("id", [""])[0])
            return self._gui(200, b, "image/jpeg") if b else self._gui(404, "Không chụp được profile này".encode(), "text/plain; charset=utf-8")
        if u.path == "/quyen-so" and not self.headers.get("Cf-Connecting-Ip"):
            import web_quyen
            return self._gui(200, json.dumps({"n": web_quyen.so_cho()}).encode(), "application/json")
        if u.path == "/quyen" and not self.headers.get("Cf-Connecting-Ip"):   # mang noi bo = tin cay
            import web_quyen
            return self._gui(200, web_quyen.trang_quyen())
        if u.path == "/api/ip-cong" and not self.headers.get("Cf-Connecting-Ip"):
            import web_quyen
            return self._gui(200, json.dumps(web_quyen.ip_cong_may_nay()).encode(), "application/json")
        if u.path == "/api/quyen" and not self.headers.get("Cf-Connecting-Ip"):
            import web_quyen
            h = (parse_qs(u.query).get("h", [""])[0])
            gt = web_quyen._doc().get(h) if h else web_quyen._doc()   # khong h → ca danh sach (dong bo)
            return self._gui(200, json.dumps(gt).encode(), "application/json; charset=utf-8")
        if u.path == "/xem":
            b = trang_xem(parse_qs(u.query).get("f", [""])[0])
            return self._gui(200, b) if b else self._gui(404, "Không xem được file này".encode())
        if u.path == "/xem-video":   # 30/12: xem video tu lam truoc khi dang (scripts/gui_video.py), chi admin. Khong nam duoi /chat de web phu tra duoc ngay
            if self._qua_net() and getattr(self, "_vai", None) != "chu": return self._gui(403, "Chỉ admin được xem video.".encode(), "text/plain; charset=utf-8")
            import gui_video
            ma = parse_qs(u.query).get("ma", [""])[0].rstrip(" .,;:!?)…")   # 02/01: link chep tu chat dinh dau cau
            if _la_tep_video(u): return self._gui_tep(gui_video.duong(ma), "video/mp4")
            b = gui_video.trang(ma)
            return self._gui(200, b) if b else self._gui(404, "Không có video này".encode(), "text/plain; charset=utf-8")
        if u.path == "/tom-tat":
            return self._gui(200, an_nhay_cam(doc("data/cong_ty/tom_tat.md")).encode("utf-8"), "text/plain; charset=utf-8")
        # --- API cho cum nhieu may (scripts/cum.py), chi mang nha / Tailscale ---
        if u.path.startswith("/api/"):
            try:
                import cum
                if u.path == "/api/may":
                    return self._gui(200, json.dumps(cum.tong_quan_may_nay(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
                if u.path == "/api/thong-bao":   # 23/12: khoa + danh sach nhan thong bao, CHI may trong cum
                    import thong_bao as tb
                    if not _ip_cum(ip): return self._gui(403, b"403", "text/plain")
                    return self._gui(200, json.dumps({**tb._doc(), "gan": tb.gan_day_may_nay()}).encode(), "application/json; charset=utf-8")
                if u.path == "/api/ghi-chu":   # 31/12: so ghi chu, CHI may trong cum
                    import web_ghi_chu as gc
                    return self._gui(200, json.dumps(gc._doc(), ensure_ascii=False).encode(), "application/json; charset=utf-8") if _ip_cum(ip) else self._gui(403, b"403", "text/plain")
                if u.path == "/api/kenh":
                    return self._gui(200, json.dumps({"ma_may": cum.may_nay()["ma_may"], "kenh": cum.kenh_cua_may_nay()}).encode(), "application/json; charset=utf-8")
                if u.path == "/api/nord-server":   # 10/12: server Nord da tung dung — may khac doc de khong chon trung
                    return self._gui(200, json.dumps({"ma_may": cum.may_nay()["ma_may"], "hosts": cum.host_nord_cua_may_nay()}).encode(), "application/json; charset=utf-8")
                if u.path == "/api/cum":
                    return self._gui(200, json.dumps(cum._json(cum.TEP_CUM, {}), ensure_ascii=False).encode(), "application/json; charset=utf-8")
                if u.path == "/api/dang-ky":   # 06/12: may nao cung nhan bao danh (ngang hang)
                    q = parse_qs(u.query)
                    kq = cum.dang_ky(q.get("ma", [""])[0], self.client_address[0], q.get("cong", [str(cum.CONG)])[0])
                    return self._gui(200, kq.encode(), "text/plain; charset=utf-8")
                if u.path == "/api/tom-tat":
                    import web_cum
                    return self._gui(200, json.dumps(web_cum.tom_tat_may_nay(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
                if u.path == "/api/web-tinh":   # trang tinh cua may nay (zip) cho may day web chung gom
                    with _khoa_tinh:
                        return self._gui(200, cum.web_tinh_zip(), "application/zip")
            except Exception as loi:
                return self._gui(500, f"loi: {type(loi).__name__}".encode(), "text/plain")
        self._gui(404, b"404", "text/plain")

    def log_message(self, fmt, *a):
        try:
            msg = fmt % a if a else str(fmt)
            if not any(f" {code} " in msg for code in ("400", "401", "403", "404", "413", "500", "502", "503")) and "code " not in msg:
                return
            os.makedirs(os.path.dirname(WEB_LOG), exist_ok=True)
            if os.path.exists(WEB_LOG) and os.path.getsize(WEB_LOG) > 2_000_000:
                os.replace(WEB_LOG, WEB_LOG + ".cu")
            with open(WEB_LOG, "a", encoding="utf-8") as f:
                f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {self.address_string()} {msg}\n")
        except Exception:
            pass


# ---------- 29/12: web dang giu chat thi khong khoi dong lai duoc (chat dut) → truoc day sua web qua chat ma nguoi dung khong thay gi, co khi 3 gio.
# Nay cum.khoi_dong_lai_web mo them 1 web PHU chay code moi (chi may nay, cong 8687); web chinh giu chat, con trang xem thi lay tu web phu.
# Het chat → khoi dong lai that, web phu bi tat cung luc. Web phu hong / tat → web chinh tu tra bang ban cu, khong mat trang.
CONG_PHU, TEP_BAN_MOI = 8687, os.path.join(DA, "data", "web_ban_moi.txt")
GIU_O_CHINH = ("/chat", "/nghien-cuu/chat", "/app/api/gemini", "/app/api/live", "/app/api/lenh", "/app/api/thong-bao", "/lenh", "/man-hinh", "/quyen", "/api/")   # can trang thai dang nam trong web chinh
_la_web_chinh = False   # chi main() bat; web thu (thu_web.py) va web phu khong chuyen tiep


def _hoi_ban_moi(u, net: bool, vai) -> tuple[bytes, str] | None:
    if not _la_web_chinh or u.path.startswith(GIU_O_CHINH) or _la_tep_video(u): return None
    try:
        if time.time() - os.path.getmtime(TEP_BAN_MOI) > 40: return None   # web phu ghi 10 giay/lan khi con song
        from duong_noi import lay
        return lay(f"127.0.0.1:{CONG_PHU}", u.path + ("?" + u.query if u.query else ""), 25, {"X-Qua-Cum": "1", "X-Vai": str(vai or "")} if net else None)
    except Exception: return None


def tinh_san_nghien_cuu(gemini: bool = True) -> None:
    """01/01: moi muc trang Nghien cuu phai co so san (tinh lan dau 4-17 giay, dien thoai thay trang trong). Web chinh, web phu, thu_web.py dung chung."""
    import kiem_soat, phat_hien, web_app, web_do
    for ham in (web_do.chu_de, web_do.thi_nghiem, phat_hien.cho_web, kiem_soat.cho_web) + ((web_app.du_lieu_gemini,) if gemini else ()):
        try: ham()
        except (Exception, SystemExit): pass


def _chay_phu(sv) -> None:
    """Web phu: tinh san so roi moi bao "san sang"; tu tat sau 13 gio phong khi khong ai tat."""
    def lam_nong():
        import thi_dua, web_do, web_nay
        for ham in (web_nay.lam_moi, thi_dua.cho_web, web_do.nap_tieu_de, lambda: tinh_san_nghien_cuu(False), task_windows):
            try: ham()
            except (Exception, SystemExit): pass
        het = time.time() + 13 * 3600; lan = 0
        while time.time() < het:
            try:
                with open(TEP_BAN_MOI, "w", encoding="utf-8") as f: f.write(str(os.getpid()))
            except OSError: pass
            time.sleep(10); lan += 1
            if lan % 6 == 0:
                try: web_nay.lam_moi()
                except (Exception, SystemExit): pass
            if lan % 180 == 0: threading.Thread(target=tinh_san_nghien_cuu, args=(False,), daemon=True).start()   # 30 phut/lan; o nen de nhip 10 giay khong dut
        sv.shutdown()
    threading.Thread(target=lam_nong, daemon=True).start()
    sv.serve_forever()


class _MayChuWeb(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lan", action="store_true", help="cho dien thoai / may khac cung wifi xem")
    ap.add_argument("--cong", type=int, default=8686)
    ap.add_argument("--phu", action="store_true", help="web phu chay code moi trong luc web chinh con giu chat")
    a = ap.parse_args()
    if a.phu: return _chay_phu(_MayChuWeb(("127.0.0.1", CONG_PHU), XuLy))
    try: sv = _MayChuWeb(("0.0.0.0" if a.lan else "127.0.0.1", a.cong), XuLy)
    except OSError:
        if sys.stdout: print(f"Cổng {a.cong} đang có web khác chạy (có thể web bảng đã chạy rồi).")
        return
    if sys.stdout: print(f"Bảng điều khiển: http://localhost:{a.cong}", flush=True)
    global _la_web_chinh
    _la_web_chinh = True
    try: os.remove(TEP_BAN_MOI)   # vua khoi dong = da la ban moi
    except OSError: pass
    def _giu_nong():   # 16/12: chi dong bo quyen web; bo dung lai trang web cu moi 2 phut (dung theo yeu cau khi mo /)
        lan = 0
        try:
            import web_do
            web_do.nap_tieu_de()   # 23/12: chu de cua tieu de cu da xep san → khong tinh lai 16 giay
        except Exception: pass
        while True:
            if lan % 4 == 0:   # 23/12: 8 phut/lan tinh san so trang Hom nay → mo app la co ngay
                try:
                    import web_app
                    web_app.live()
                    web_app.kiem_gemini()
                except (Exception, SystemExit): pass
            if lan % 16 == 0:   # 23/12: 32 phut/lan tinh san trang Nghien cuu (lan dau 9–11 giay)
                tinh_san_nghien_cuu()
            lan += 1
            try:
                import web_quyen
                web_quyen.dong_bo_tu_may_khac()   # 12/12: quyen xem web khop giua cac may
            except Exception: pass
            try:
                import thong_bao
                thong_bao.dong_bo()
            except Exception: pass
            time.sleep(120)
    def _so_moi():   # 25/12: so ca cum nhung san trong trang; 1 phut/lan → hai may tra so gan nhu nhau
        import web_nay
        while True:
            try: web_nay.lam_moi()
            except (Exception, SystemExit): pass
            time.sleep(60)
    threading.Thread(target=task_windows, daemon=True).start()   # 29/12: nap san → mo trang Lich lan dau khong phai cho PowerShell 3–5 giay
    threading.Thread(target=_giu_nong, daemon=True).start()
    threading.Thread(target=__import__("web_ghi_chu").giu_khop, daemon=True).start()   # 31/12
    threading.Thread(target=_so_moi, daemon=True).start()
    sv.serve_forever()


if __name__ == "__main__":
    main()
