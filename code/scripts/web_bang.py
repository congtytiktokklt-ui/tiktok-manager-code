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
import html
import ipaddress
import json
import os
import re
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, urlparse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_tong_quan as wtq  # noqa: E402

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BANG = os.path.join(DA, "data", "cong_ty", "bang_dieu_khien.html")
CU_QUA = 70 * 60
_lan_chay_cuoi = [0.0]
_khoa = threading.Lock()
_cache_task = {"luc": 0.0, "ds": []}
_cache_trang = {}   # 06/12: khoa -> (luc, bytes) — trang chinh / ca-cum nho 30 giay (moi lan ve ton 0,6–2,5s)
_khoa_cache = threading.Lock()


def _nho(khoa: str, ham, giay: int = 30) -> bytes:
    with _khoa_cache:
        c = _cache_trang.get(khoa)
        if c and time.time() - c[0] < giay: return c[1]
    b = ham()
    with _khoa_cache: _cache_trang[khoa] = (time.time(), b)
    return b
_khoa_tinh = threading.Lock()   # /api/web-tinh: 1 lan ve 1 luc

TEN_TASK = {
    "buoi sang 7h": "Buổi sáng (quét follower, view, gắn kênh, kho)",
    "canh app moi gio": "Canh app (mỗi giờ)",
    "dieu tiet bai 8h10 13h10": "Điều tiết bài nick bị bóp",
    "lam moi app 6h40": "Làm mới app (tắt/mở lại)",
    "nick moi moi gio": "Nick mới (mỗi giờ)",
    "sao luu CN 3h30": "Sao lưu (Chủ nhật)",
    "soi toan bo CN": "Soi toàn bộ Studio (Chủ nhật)",
    "thu ky moi gio": "Thư ký cập nhật bảng (mỗi giờ)",
    "tim kenh dem": "Tìm kênh (đêm)",
    "kho chung 6h00": "Kho chung (gộp code + tri thức + bài học các máy)",
    "kho chung 6h15": "Kho chung (gộp code + tri thức + bài học các máy)",
    "soi 0view 8h20": "Soi nick 0 view (tự dừng / bật lại)",
    "web bang dieu khien": "Web bảng điều khiển này",
    "don rac CN 4h30": "Dọn nhẹ (Chủ nhật, chỉ chuyển vào lưu trữ)",
}
# Bao cao duoc phep xem (glob tu thu muc du an) — nhom → mau
NHOM_BAO_CAO = [   # 04/12: xep theo phong ban (tai_lieu/cong_ty/00_tong_quan.md muc 2)
    ("Trưởng ca sáng", "data/buoi_sang/bao_cao*.md"),
    ("Trưởng ca tối", "data/danh_gia_ngay/*.md"),
    ("Phòng Nội dung (chủ đề, kênh)", "data/nghien_cuu_chu_de/*.md"),
    ("Phòng Kỹ thuật (lỗi, bóp, Trùng)", "data/ky_thuat/*.md"),
    ("Phòng Nghiên cứu (R&D)", "data/nghien_cuu/*.md"),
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
    """Ten de doc cua bao cao = dong tieu de '# ...' dau file (cat 70 ky tu), khong co thi ten file."""
    for d in doc(rel).splitlines()[:8]:
        if d.startswith("#"):
            t = an_nhay_cam(d.lstrip("# ").strip().replace("**", ""))
            if t: return t[:70] + ("…" if len(t) > 70 else "")
    return os.path.basename(rel)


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


def lam_moi_neu_cu() -> None:
    try: tuoi = time.time() - os.path.getmtime(BANG)
    except OSError: tuoi = CU_QUA + 1
    with _khoa:
        if tuoi < CU_QUA or time.time() - _lan_chay_cuoi[0] < 600: return
        _lan_chay_cuoi[0] = time.time()
    py = sys.executable.replace("pythonw.exe", "python.exe")
    subprocess.Popen([py, "-X", "utf8", os.path.join(DA, "scripts", "cong_ty.py")], cwd=DA,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=0x08000000)


def task_windows() -> list[dict]:
    """Trang thai task Windows TiktokManager* (cache 60 giay)."""
    if time.time() - _cache_task["luc"] < 60: return _cache_task["ds"]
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
    """Lan chay toi cua cron 'm h dom * dow' (du cho lich AI) → 'YYYY-MM-DD HH:MM'."""
    try:
        m, h, dom, _, dow = cron.split()
        ok = lambda v, x: v == "*" or x in {int(a) for a in v.split(",")}
        t = dt.datetime.now().replace(second=0, microsecond=0) + dt.timedelta(minutes=1)
        for _ in range(60 * 24 * 40):
            if ok(m, t.minute) and ok(h, t.hour) and ok(dom, t.day) and ok(dow, (t.weekday() + 1) % 7):
                return t.strftime("%Y-%m-%d %H:%M")
            t += dt.timedelta(minutes=1)
    except ValueError: pass
    return ""


def gio_tu_file(mau: str) -> str:
    ds = glob.glob(os.path.join(DA, mau)) if mau else []
    return dt.datetime.fromtimestamp(max(map(os.path.getmtime, ds))).strftime("%Y-%m-%d %H:%M") if ds else ""


def gio_ai(t: dict) -> tuple[str, str]:
    """(lan cuoi, lan toi) cua 1 task AI."""
    cuoi = gio_tu_file(t.get("file", "")) or iso_ve_gio(t.get("lastRunAt", ""))
    toi = cron_toi(t["cron"]) if t.get("cron") else iso_ve_gio(t.get("nextRunAt", ""))
    if toi and toi < dt.datetime.now().strftime("%Y-%m-%d %H:%M"): toi = ""
    return cuoi, toi


def iso_ve_gio(s: str) -> str:
    if not s: return ""
    try: return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone().strftime("%Y-%m-%d %H:%M")
    except ValueError: return ""


# ---------- cac tab ----------
def tab_hom_nay() -> str:
    hn = dt.date.today()
    mau_ngay = re.compile(rf"(?<!\d)0?{hn.day}/{hn.month:02d}(?!\d)")
    # can quyet (day du)
    cho = jdoc("data/cho_duyet.json", {})
    # 06/12: chu de hieu (bo ten script/file/lenh) cho nguoi dung khong biet code
    cq = "".join(f'<div class="viec"><b>{e(wtq.de_hieu(v.get("viec", k)))}</b><small>Đề xuất: {e(wtq.de_hieu(v.get("de_xuat", "")))} · từ {e(v.get("tu_ngay", ""))}</small></div>' for k, v in cho.items()) \
        or '<div class="trong">Không có việc nào cần bạn quyết 🎉</div>'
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
        cuoi, toi = gio_ai(t)
        if cuoi.startswith(hn.isoformat()): ai_h.append(f"<tr><td>{e(t.get('title'))}</td><td>đã chạy {gio_dep(cuoi)}</td></tr>")
        elif toi.startswith(hn.isoformat()) and t.get("enabled"): ai_h.append(f"<tr><td>{e(t.get('title'))}</td><td>sẽ chạy {gio_dep(toi)}</td></tr>")
    ai = f'<div class="cuon"><table><tbody>{"".join(ai_h)}</tbody></table></div>' if ai_h else '<div class="trong">Không có</div>'
    # nhat ky hom nay: muc co ngay hom nay + dong le "- 02/12 ..." trong muc cu
    nk = []
    for ten, nd in chia_muc(doc("tasks/todo.md")):
        # 06/12: gap tung muc (truoc day tab Hom nay dai ~22 man hinh dien thoai), chi mo muc moi nhat
        if ten and mau_ngay.search(ten.split("—")[0]): nk.append(f"<details><summary>{_inline(ten)}</summary>" + md_de_hieu(nd) + "</details>")
        else:
            le = [d for d in nd.splitlines() if re.match(r"^\s*[-*]\s*", d) and mau_ngay.search(d[:16])]
            if le: nk.append(md_de_hieu("\n".join(le)))
    nk = list(reversed(nk))
    if nk and nk[0].startswith("<details>"): nk[0] = "<details open>" + nk[0][len("<details>"):]
    nhat_ky = "".join(nk) or '<div class="trong">Chưa ghi gì hôm nay</div>'
    # bao cao hom nay
    bc = [(n, r) for n, r, m in ds_bao_cao() if dt.date.fromtimestamp(m) == hn and n not in ("Sổ tay", "Nhật ký", "Bài học")]
    bao = "".join(f'<a class="the-link" href="{link_xem(r)}">📄 {e(ten_bao_cao(r))}<small>{e(n)} · {e(os.path.basename(r))}</small></a>' for n, r in bc) or '<div class="trong">Chưa có báo cáo hôm nay</div>'
    # 06/12: phien AI nao dang giu viec gi (scripts/khoa_viec.py) — de thay cac phien co giam len nhau khong
    try:
        import khoa_viec
        giu_ds = khoa_viec._doc()
    except Exception: giu_ds = []
    giu_h = "".join(f"<tr><td>{e(x['phien'])}</td><td>{e(x['viec'])}</td><td>{len(x.get('nick', []))} nick</td><td>{e(x['tu'][11:16])}→{e(x['het'][11:16])}</td></tr>" for x in giu_ds)
    giu_k = (f'<div class="cuon"><table><thead><tr><th>Phiên</th><th>Đang làm</th><th>Nick</th><th>Giờ</th></tr></thead><tbody>{giu_h}</tbody></table></div>'
             if giu_h else '<div class="trong">Không phiên AI nào đang giữ việc</div>')
    return f"""
<div class="khoi"><h2>🙋 Cần bạn quyết <span class="dem">{len(cho)}</span></h2>{cq}</div>
<div class="khoi"><h2>🔒 Phiên AI đang làm gì</h2>{giu_k}<small class="mo">Mỗi phiên AI phải "giữ chỗ" trước khi sửa nick/lịch/code, để 2 phiên không làm đè lên nhau.</small></div>
<div class="khoi"><h2>📝 Hôm nay đã làm gì (nhật ký)</h2>{nhat_ky}</div>
<div class="khoi"><h2>📄 Báo cáo hôm nay</h2><div class="luoi-link">{bao}</div></div>
<div class="khoi"><h2>🤖 Nhân viên AI hôm nay</h2>{ai}</div>
<div class="khoi"><h2>⚙️ Việc máy tự chạy hôm nay</h2>{may}</div>"""


def tab_bao_cao() -> str:
    nhom: dict[str, list] = {}
    for n, r, m in ds_bao_cao():
        if n in ("Sổ tay", "Nhật ký", "Bài học"): continue
        nhom.setdefault(n, []).append((r, m))
    ra = []
    for n, _ in NHOM_BAO_CAO:
        if n not in nhom: continue
        items = "".join(f'<a class="the-link" href="{link_xem(r)}">📄 {e(ten_bao_cao(r))}<small>{dt.datetime.fromtimestamp(m).strftime("%d/%m %H:%M")} · {e(os.path.basename(r))}</small></a>' for r, m in nhom[n][:20])
        ra.append(f'<div class="khoi"><h2>{e(n)}</h2><div class="luoi-link">{items}</div></div>')
    return "".join(ra) or '<div class="trong">Chưa có báo cáo</div>'



def md_de_hieu(text: str) -> str:
    """06/12: nhat ky cho NGUOI DUNG: bo ten script/file/lenh tung dong (giu dau dong markdown), roi ve nhu md()."""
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
    ra = [f'<details{" open" if i < 3 else ""}><summary>{_inline(t)}</summary>{md_de_hieu(n)}</details>' for i, (t, n) in enumerate(muc)]
    return '<div class="khoi"><h2>📓 Nhật ký công việc <small>(mới nhất trên cùng)</small></h2><input class="loc" placeholder="🔍 Tìm trong nhật ký..." oninput="loc(this)">' + "".join(ra) + "</div>"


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
        khac.append(f'<div class="khoi"><h2>💡 Bài học của máy {e(ma)} <small>({len(mk)} bài, tự về mỗi sáng)</small></h2><input class="loc" placeholder="🔍 Tìm..." oninput="loc(this)">{ds_m}</div>')
    return f'<div class="khoi"><h2>💡 Bài học máy này (mỗi lần sai → 1 luật)</h2>{ra}<h3>Bài học đầu tiên</h3>{dau}</div>' + "".join(khac)


def tab_lich() -> str:
    hang = []
    for t in sorted(task_windows(), key=lambda x: x.get("toi") or "9"):
        ten = t["ten"].replace("TiktokManager - ", "")
        hang.append(f"<tr><td>{e(TEN_TASK.get(ten, ten))}</td><td>{gio_dep(t.get('cuoi'))}</td><td>{kq_task(t.get('kq', -1), t.get('tt', ''))}</td><td>{gio_dep(t.get('toi'))}</td></tr>")
    may = f'<div class="cuon"><table><thead><tr><th>Việc máy</th><th>Lần cuối</th><th>Kết quả</th><th>Lần tới</th></tr></thead><tbody>{"".join(hang)}</tbody></table></div>'
    lai = jdoc("data/cong_ty/lich_ai.json", {})
    bat, xong = [], []
    for t in lai.get("ds", []):
        cuoi, toi = gio_ai(t)
        dong = f"<tr><td>{e(t.get('title'))}<small>{e(t.get('schedule', ''))}</small></td><td>{gio_dep(cuoi)}</td><td>{gio_dep(toi) if t.get('enabled') else '—'}</td></tr>"
        (bat if t.get("enabled") else xong).append((toi or "9", dong))
    th = "<thead><tr><th>Nhân viên AI</th><th>Lần cuối</th><th>Lần tới</th></tr></thead>"
    ai = f'<div class="cuon"><table>{th}<tbody>{"".join(d for _, d in sorted(bat))}</tbody></table></div>'
    cu = f'<details><summary>Việc hẹn 1 lần đã xong / đã tắt ({len(xong)})</summary><div class="cuon"><table>{th}<tbody>{"".join(d for _, d in xong)}</tbody></table></div></details>'
    return f'<div class="khoi"><h2>🤖 Nhân viên AI (Claude)</h2>{ai}{cu}<small class="mo">Giờ "lần cuối" lấy theo file báo cáo mới nhất; việc hẹn 1 lần theo danh sách lúc {e(lai.get("cap_nhat", "?"))}</small></div><div class="khoi"><h2>⚙️ Việc máy (Windows)</h2>{may}</div>'


def tab_so_tay() -> str:
    ra = []
    for mau in SO_TAY:
        for i, f in enumerate(sorted(glob.glob(os.path.join(DA, mau)))):
            rel = os.path.relpath(f, DA).replace("\\", "/")
            nd = doc(rel)
            m = re.match(r"#\s+(.*)", nd)
            ra.append(f'<details{" open" if i == 0 else ""}><summary>{_inline(m.group(1) if m else os.path.basename(rel))}</summary>{md(nd)}</details>')
    return '<div class="khoi"><h2>📘 Sổ tay công ty</h2>' + "".join(ra) + "</div>"


def tab_cum() -> str:
    """Cum nhieu may: moi may 1 dong (song/tat, nick, bat lich, follower, loi 24h, phien ban code)."""
    import cum
    ds = cum.tong_quan_ca_cum()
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
            'Xem gộp mọi máy (cần quyết, báo cáo, bài học): <a href="' + ("../../index.html" if CHE_DO_TINH[0] else "/ca-cum") + '">🏢 Cả cụm</a></small></div>')


# 02/12 soat: tim kenh doi 23:00 → 18:30 de task 21:30 duyet ngay trong toi
def tab_tong() -> str:
    """04/12: tong quan ve tu so_lieu.json; chua co file → hien bang cu (iframe)."""
    nd = wtq.tab_tong_quan(jdoc("data/cho_duyet.json", {}))
    if nd: return nd
    src = "bang.html" if CHE_DO_TINH[0] else "/bang"
    return f'<iframe id="khung" src="{src}" title="Bảng tổng quan"></iframe>'


def tab_video_view() -> str:
    import web_video
    return web_video.tab_video()


TABS = [("tong", "📊 Tổng quan", tab_tong), ("video", "🎬 Video & View", tab_video_view), ("homnay", "📅 Hôm nay", tab_hom_nay), ("lich", "⏰ Lịch tự động", tab_lich),
        ("baocao", "📄 Báo cáo", tab_bao_cao), ("nhatky", "📓 Nhật ký", tab_nhat_ky), ("baihoc", "💡 Bài học", tab_bai_hoc),
        ("sotay", "📘 Sổ tay", tab_so_tay), ("cum", "🖥 Cụm máy", tab_cum), ("giaithich", "❓ Giải thích", wtq.tab_giai_thich)]

CSS = """
:root{--nen:#f4f5f7;--the:#fff;--chu:#1d2433;--mo:#6b7280;--vien:#e5e7eb;--nhan:#2563eb;--xanh:#16a34a;--do:#dc2626;--vang:#ca8a04;--code:#f1f5f9}
@media (prefers-color-scheme:dark){:root{--nen:#0f1115;--the:#181b22;--chu:#e6e8ee;--mo:#9aa3b2;--vien:#2a2f3a;--nhan:#60a5fa;--xanh:#22c55e;--do:#f87171;--vang:#facc15;--code:#222733}}
*{box-sizing:border-box}body{margin:0;background:var(--nen);color:var(--chu);font:15px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif}
header{position:sticky;top:0;z-index:5;background:var(--the);border-bottom:1px solid var(--vien)}
.dau{display:flex;align-items:center;gap:8px;padding:10px 16px 4px}.dau b{font-size:17px}.dau small{color:var(--mo);margin-left:auto;font-size:12px}
nav{display:flex;gap:4px;overflow-x:auto;padding:4px 12px 0;scrollbar-width:none}nav::-webkit-scrollbar{display:none}
nav a{flex:none;padding:8px 12px;border-bottom:3px solid transparent;color:var(--mo);text-decoration:none;white-space:nowrap;font-weight:500}
nav a.on{color:var(--nhan);border-color:var(--nhan)}
nav.may{padding-top:0;border-bottom:1px solid var(--vien)}nav.may a{padding:4px 10px;font-size:13px;border-bottom-width:2px}
main{max-width:1200px;margin:0 auto;padding:12px 16px 40px}.tab{display:none}.tab.on{display:block}
.khoi{background:var(--the);border:1px solid var(--vien);border-radius:12px;padding:14px 16px;margin-bottom:12px}
h2{font-size:16px;margin:0 0 10px}h2 small{color:var(--mo);font-weight:400}h3{font-size:15px;margin:14px 0 6px}h4,h5,h6{font-size:14px;margin:10px 0 4px}
p{margin:6px 0}.li{padding:2px 0 2px 14px;position:relative}.li:before{content:"•";position:absolute;left:2px;color:var(--mo)}
.l1{margin-left:16px}.l2{margin-left:32px}.l3{margin-left:48px}.l4{margin-left:64px}
code{background:var(--code);padding:1px 5px;border-radius:4px;font-size:13px;word-break:break-word}pre{background:var(--code);padding:10px;border-radius:8px;overflow-x:auto;font-size:13px}
.cuon{overflow-x:auto}table{border-collapse:collapse;width:100%;font-size:14px}th,td{text-align:left;padding:7px 8px;border-bottom:1px solid var(--vien);vertical-align:top}th{color:var(--mo);font-weight:500}
td small{display:block;color:var(--mo);font-size:12px}
details{border-top:1px solid var(--vien);padding:8px 0}details>summary{cursor:pointer;font-weight:600;list-style:none}details>summary:before{content:"▸ ";color:var(--mo)}details[open]>summary:before{content:"▾ "}
.viec{border-left:4px solid var(--vang);padding:6px 10px;margin:6px 0;background:var(--code);border-radius:6px}.viec small{display:block;color:var(--mo)}
.dem{background:var(--do);color:#fff;border-radius:10px;padding:0 8px;font-size:13px}
.nhan{padding:1px 8px;border-radius:10px;font-size:12px;white-space:nowrap}.xanh{background:#16a34a22;color:var(--xanh)}.xanh-d{background:#2563eb22;color:var(--nhan)}.do{background:#dc262622;color:var(--do)}.xam{background:#6b728022;color:var(--mo)}.vang{background:#ca8a0422;color:var(--vang)}
.luoi-link{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:8px}
.the-link{display:block;padding:10px;border:1px solid var(--vien);border-radius:8px;color:var(--chu);text-decoration:none}.the-link:hover{border-color:var(--nhan)}.the-link small{display:block;color:var(--mo)}
.trong{color:var(--mo);padding:6px 0}.mo{color:var(--mo)}
.loc{width:100%;padding:9px 12px;border:1px solid var(--vien);border-radius:8px;background:var(--nen);color:var(--chu);font-size:15px;margin-bottom:6px}
iframe{width:100%;border:0;min-height:80vh;display:block;background:var(--nen)}
.ve{display:inline-block;margin-bottom:10px;color:var(--nhan);text-decoration:none}
@media (max-width:600px){.dau b{font-size:15px}.dau small{max-width:110px;text-align:right}main{padding:10px 10px 40px}.khoi{padding:12px}body{font-size:14px}}
""" + wtq.CSS_THEM

JS = """
function mo(id){document.querySelectorAll('.tab').forEach(t=>t.classList.toggle('on',t.id==id));
document.querySelectorAll('nav a').forEach(a=>a.classList.toggle('on',a.dataset.t==id));history.replaceState(null,'','#'+id);}
document.querySelectorAll('nav a').forEach(a=>a.onclick=ev=>{ev.preventDefault();mo(a.dataset.t);scrollTo(0,0)});
mo((location.hash||'#tong').slice(1)||'tong');
onhashchange=()=>{mo(location.hash.slice(1)||'tong');scrollTo(0,0)};
function loc(o){const q=o.value.toLowerCase();o.parentNode.querySelectorAll('details').forEach(d=>{const ok=!q||d.textContent.toLowerCase().includes(q);d.style.display=ok?'':'none';if(q&&ok)d.open=true})}
const f=document.getElementById('khung');function cao(){try{f.style.height=f.contentDocument.documentElement.scrollHeight+'px'}catch(x){}}
if(f){f.onload=cao;setInterval(cao,2000)}
setTimeout(()=>{if(!document.activeElement||document.activeElement.tagName!='INPUT')location.reload()},300000);
"""


def trang(than: str, tieu_de: str = "Công ty TikTok") -> bytes:
    return f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 16 16%27%3E%3Ctext y=%2714%27 font-size=%2714%27%3E%F0%9F%8F%A2%3C/text%3E%3C/svg%3E">
<title>{e(tieu_de)}</title><style>{CSS}</style></head><body>{than}</body></html>""".encode("utf-8")


def trang_chinh() -> bytes:
    try: cn = dt.datetime.fromtimestamp(os.path.getmtime(BANG)).strftime("%H:%M %d/%m")
    except OSError: cn = "?"
    nav = "".join(f'<a href="#{k}" data-t="{k}">{e(t)}</a>' for k, t, _ in TABS)
    noi = []
    for k, _, ham in TABS:
        try: nd = ham()
        except Exception as loi:  # 1 tab hong khong lam sap ca trang
            nd = f'<div class="khoi">Tab lỗi: {e(loi)}</div>'
        noi.append(f'<section class="tab" id="{k}">{nd}</section>')
    try:
        import cum
        import web_cum
        m = cum.may_nay(); ten_may = f' · {m["ma_may"]} {m["ten"]}'
        ds_m = [{"ma": x.get("ma"), "dia_chi": x.get("dia_chi")} for x in cum.ds_may(ca_may_nay=True)]
        thanh = f'<nav class="may">{web_cum.thanh_may(ds_m, CHE_DO_TINH[0], m["ma_may"], tu_trang_may=True)}</nav>' if len(ds_m) > 1 else ""
    except Exception: ten_may, thanh = "", ""
    than = f"""<header><div class="dau"><b>🏢 Công ty TikTok{e(ten_may)}</b><small>cập nhật {cn} · tự tải lại 5 phút</small></div>{thanh}<nav>{nav}</nav></header>
<main>{"".join(noi)}</main><script>{JS}</script>"""
    return trang(than)


def trang_xem(rel: str) -> bytes | None:
    cho_phep = {r for _, r, _ in ds_bao_cao()}
    if rel not in cho_phep: return None
    ve = "../index.html#baocao" if CHE_DO_TINH[0] else "javascript:history.back()"
    return trang(f'<main><a class="ve" href="{ve}">← Quay lại</a><div class="khoi"><h2>{e(rel)}</h2>{md(doc(rel))}</div></main>', os.path.basename(rel))


class XuLy(BaseHTTPRequestHandler):
    def _gui(self, ma: int, noi_dung: bytes, kieu: str = "text/html; charset=utf-8") -> None:
        self.send_response(ma)
        self.send_header("Content-Type", kieu)
        self.send_header("Cache-Control", "no-store")
        if len(noi_dung) > 4096 and "gzip" in (self.headers.get("Accept-Encoding") or "") and not kieu.startswith("application/zip"):
            noi_dung = gzip.compress(noi_dung, 5)   # 06/12: 265KB -> ~40KB (dien thoai / Tailscale)
            self.send_header("Content-Encoding", "gzip")
        self.send_header("Content-Length", str(len(noi_dung)))
        self.end_headers()
        self.wfile.write(noi_dung)

    def do_GET(self):  # noqa: N802
        try:
            ip = ipaddress.ip_address(self.client_address[0])
            # mang nha, may nay, hoac Tailscale 100.64.0.0/10 (may phu / dien thoai khac mang)
            if not (ip.is_private or ip.is_loopback or ip in ipaddress.ip_network("100.64.0.0/10")):
                return self._gui(403, b"Chi xem trong mang nha / Tailscale", "text/plain")
        except ValueError: return self._gui(403, b"403", "text/plain")
        u = urlparse(self.path)
        if u.path in ("/", "/index.html"):
            lam_moi_neu_cu(); return self._gui(200, _nho("chinh", trang_chinh))
        if u.path == "/bang":
            try:
                with open(BANG, "rb") as f: return self._gui(200, f.read().replace(b'<meta http-equiv="refresh" content="600">', b""))
            except OSError: return self._gui(503, "Đang tạo bảng lần đầu, chờ 1 phút rồi tải lại...".encode())
        if u.path == "/xem":
            b = trang_xem(parse_qs(u.query).get("f", [""])[0])
            return self._gui(200, b) if b else self._gui(404, "Không xem được file này".encode())
        if u.path == "/ca-cum":
            import web_cum
            return self._gui(200, _nho("ca_cum", lambda: web_cum.trang_ca_cum(web_cum.ds_song(), tinh=False), 20))
        if u.path == "/tom-tat":
            return self._gui(200, an_nhay_cam(doc("data/cong_ty/tom_tat.md")).encode("utf-8"), "text/plain; charset=utf-8")
        # --- API cho cum nhieu may (scripts/cum.py), chi mang nha / Tailscale ---
        if u.path.startswith("/api/"):
            try:
                import cum
                if u.path == "/api/may":
                    return self._gui(200, json.dumps(cum.tong_quan_may_nay(), ensure_ascii=False).encode(), "application/json; charset=utf-8")
                if u.path == "/api/kenh":
                    return self._gui(200, json.dumps({"ma_may": cum.may_nay()["ma_may"], "kenh": cum.kenh_cua_may_nay()}).encode(), "application/json; charset=utf-8")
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

    def log_message(self, *a):
        pass


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--lan", action="store_true", help="cho dien thoai / may khac cung wifi xem")
    ap.add_argument("--cong", type=int, default=8686)
    a = ap.parse_args()
    try: sv = ThreadingHTTPServer(("0.0.0.0" if a.lan else "127.0.0.1", a.cong), XuLy)
    except OSError:
        if sys.stdout: print(f"Cổng {a.cong} đang có web khác chạy (có thể web bảng đã chạy rồi).")
        return
    if sys.stdout: print(f"Bảng điều khiển: http://localhost:{a.cong}", flush=True)
    sv.serve_forever()


if __name__ == "__main__":
    main()
