"""QUYEN XEM WEB QUA INTERNET (12/12) — xin vao / chu duyet / nho thiet bi. Thay cho ma email cua Cloudflare.

Nguoi dung muon: khong nhap ma, khong dang nhap moi lan; nguoi moi bam "Xin vao", chu bam Duyet.
- Thiet bi la (dien thoai, may tinh) vao congty.kienhieu.id.vn → trang "Xin vào" (go ten) → cookie ngau nhien
  (luu ~400 ngay) + yeu cau o trang thai "cho".
- Thiet bi co vai "chu" mo trang /quyen → Duyệt (xem) / Duyệt làm chủ / Từ chối / Thu hồi.
- Lan dau chua co chu nao: duyet bang lenh o may:  py -X utf8 scripts/web_quyen.py duyet <ma> --chu
Danh sach o data/web_quyen.json (chi luu BAM sha256 cua cookie, khong luu cookie that), dong bo sang moi may
trong cum qua Tailscale (web 8686 /api/quyen*), vi Cloudflare chia nguoi xem cho M1 hoac M2.

Lenh:
  py -X utf8 scripts/web_quyen.py                  danh sach thiet bi
  py -X utf8 scripts/web_quyen.py duyet <ma> [--chu]
  py -X utf8 scripts/web_quyen.py thu-hoi <ma>
"""
from __future__ import annotations

import hashlib
import html
import json
import os
import secrets
import so_an_toan
import sys
import threading
import time
import urllib.request

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
TEP = os.path.join(DA, "data", "web_quyen.json")
COOKIE = "tt_thiet_bi"
TOI_DA_CHO = 30          # chong spam: giu toi da 30 yeu cau dang cho (bo cai cu nhat)
_khoa = threading.Lock()
CHO_GUI = False          # lenh CLI: cho gui xong sang may khac roi moi thoat
_may_tat: dict[str, float] = {}   # dia_chi -> thoi diem mat ket noi (bo qua 30s)
e = html.escape


def bam(token: str) -> str:
    return hashlib.sha256(("tt-quyen|" + token).encode()).hexdigest()


_ban_tot: dict = {}   # 26/12: ban doc duoc gan nhat; tep dang ghi / hong thi dung ban nay, khong coi thiet bi da duyet la khach la


def _doc() -> dict:
    try: d = so_an_toan.doc(TEP, {})
    except (OSError, ValueError): return json.loads(json.dumps(_ban_tot.get(TEP) or {}))
    if isinstance(d, dict): _ban_tot[TEP] = json.loads(json.dumps(d)); return d
    return {}


def _ghi(d: dict) -> None: so_an_toan.ghi(TEP, d)


def _bot_cho(d: dict, tran: int = TOI_DA_CHO) -> None:
    """Giu toi da `tran` yeu cau dang cho, bo cai cu nhat. 30/12: ca luc gop tu may kia (truoc chi cat o may nhan → may kia giu mai)."""
    cho = sorted((k for k, v in d.items() if v.get("trang_thai") == "cho"), key=lambda k: d[k].get("xin_luc", 0))
    for k in cho[:max(0, len(cho) - tran)]: d.pop(k)


def hop_nhat(ds: dict) -> bool:
    """Gop ban ghi tu may khac: ban nao 'sua' moi hon thang. Tra True neu co doi."""
    doi = False
    with _khoa:
        d = _doc()
        for h, x in ds.items():
            if not isinstance(x, dict): continue
            if h not in d or x.get("sua", 0) > d[h].get("sua", 0): d[h] = x; doi = True
        if doi: _bot_cho(d)
        if doi: _ghi(d)
    return doi


def _may_khac() -> list[str]:
    try:
        import cum
        toi = cum.may_nay()["ma_may"]
        return [x["dia_chi"] for x in cum.ds_may(ca_may_nay=True) if x.get("ma") != toi and x.get("dia_chi")]
    except Exception: return []


def _day_sang_may_khac(ds: dict) -> None:
    def chay():
        for dc in _may_khac():
            if time.time() - _may_tat.get(dc, 0) < 30: continue
            try:
                rq = urllib.request.Request(f"http://{dc}/api/quyen-dong-bo", data=json.dumps(ds).encode(),
                                            headers={"Content-Type": "application/json"}, method="POST")
                urllib.request.urlopen(rq, timeout=4).read()
            except Exception:
                _may_tat[dc] = time.time()
    t = threading.Thread(target=chay, daemon=True); t.start()
    if CHO_GUI: t.join(15)


def dong_bo_tu_may_khac() -> None:
    """Keo ca danh sach tu may khac (web_bang goi moi 2 phut) — may vua bat lai / lo mat lan day van khop."""
    for dc in _may_khac():
        if time.time() - _may_tat.get(dc, 0) < 30: continue
        try:
            with urllib.request.urlopen(f"http://{dc}/api/quyen", timeout=4) as r: hop_nhat(json.loads(r.read()) or {})
        except Exception:
            _may_tat[dc] = time.time()


def _cap_nhat(h: str, **gt) -> dict | None:
    with _khoa:
        d = _doc()
        if h not in d: return None
        d[h].update(gt); d[h]["sua"] = time.time(); _ghi(d); x = d[h]
    _day_sang_may_khac({h: x})
    return x


def tra(token: str) -> dict | None:
    """Ban ghi cua cookie; khong co o may nay → hoi may khac (thiet bi xin o may kia)."""
    if not token or len(token) > 100: return None
    h = bam(token)
    x = _doc().get(h)
    if x is None or x.get("trang_thai") == "cho":   # dang cho → co the may kia vua duyet
        for dc in _may_khac():
            if time.time() - _may_tat.get(dc, 0) < 30: continue
            try:
                with urllib.request.urlopen(f"http://{dc}/api/quyen?h={h}", timeout=3) as r: y = json.loads(r.read())
                if y: hop_nhat({h: y}); x = _doc().get(h); break
            except Exception:
                _may_tat[dc] = time.time()
    if x and x.get("trang_thai") == "duyet" and time.time() - x.get("lan_cuoi", 0) > 3600:
        with _khoa:
            d = _doc()
            if h in d: d[h]["lan_cuoi"] = time.time(); _ghi(d)   # khong dong bo (chi de xem)
    return x


# ---------- 12/12: admin dau tien = thiet bi xin vao tu CUNG MANG voi 1 may trong cum (nguoi dung ngoi canh may) ----------
_ip_nho: dict = {}


def ip_cong_may_nay() -> list[str]:
    if time.time() - _ip_nho.get("luc", 0) < 3600: return _ip_nho.get("ds", [])
    ds = []
    for url in ("https://1.1.1.1/cdn-cgi/trace", "https://[2606:4700:4700::1111]/cdn-cgi/trace"):
        try:
            with urllib.request.urlopen(url, timeout=5) as r:
                ds += [x[3:] for x in r.read().decode().splitlines() if x.startswith("ip=")]
        except Exception: pass
    _ip_nho.update(luc=time.time(), ds=ds)
    return ds


def ip_nha() -> list[str]:
    ds = list(ip_cong_may_nay())
    for dc in _may_khac():
        try:
            with urllib.request.urlopen(f"http://{dc}/api/ip-cong", timeout=4) as r: ds += json.loads(r.read())
        except Exception: pass
    return ds


def cung_mang(ip: str) -> bool:
    import ipaddress
    try: a = ipaddress.ip_address(ip)
    except ValueError: return False
    for x in ip_nha():
        try: b = ipaddress.ip_address(x)
        except ValueError: continue
        if a.version == b.version == 4 and a == b: return True
        if a.version == b.version == 6 and ipaddress.ip_network(f"{b}/64", strict=False) == ipaddress.ip_network(f"{a}/64", strict=False): return True
    return False


def co_admin() -> bool:
    return any(x.get("trang_thai") == "duyet" and x.get("vai") == "chu" for x in _doc().values())


def xin(ten: str, ip: str, ua: str) -> str:
    token = secrets.token_urlsafe(32); h = bam(token)
    x = {"ten": (ten or "").strip()[:40] or "Không tên", "trang_thai": "cho", "vai": "xem", "ip": ip, "ua": (ua or "")[:160],
         "xin_luc": time.time(), "sua": time.time(), "lan_cuoi": 0, "ma": h[:6]}
    with _khoa:
        d = _doc()
        cu = sorted((k for k, v in d.items() if ip and v.get("trang_thai") == "cho" and v.get("ip") == ip), key=lambda k: d[k].get("xin_luc", 0))
        for k in cu[:max(0, len(cu) - 2)]: d.pop(k)   # 1 dia chi mang chi giu 3 yeu cau → khong day duoc yeu cau cua nguoi khac ra
        _bot_cho(d, TOI_DA_CHO - 1); d[h] = x; _ghi(d)
    _day_sang_may_khac({h: x})
    if not co_admin() and cung_mang(ip): _cap_nhat(h, trang_thai="duyet", vai="chu", tu_dong="admin dau tien, cung mang may")
    return token


def tim_ma(ma: str) -> str | None:
    ds = [h for h in _doc() if h.startswith(ma.lower())]
    return ds[0] if len(ds) == 1 else None


def doi(ma: str, hanh_dong: str) -> str:
    h = tim_ma(ma)
    if not h: return "Không thấy mã " + ma
    if hanh_dong == "duyet": _cap_nhat(h, trang_thai="duyet", vai="xem")
    elif hanh_dong == "chu": _cap_nhat(h, trang_thai="duyet", vai="chu")
    elif hanh_dong in ("tu_choi", "thu_hoi"): _cap_nhat(h, trang_thai="tu_choi")
    elif hanh_dong == "xoa":
        with _khoa:
            d = _doc(); d[h]["trang_thai"] = "xoa"; d[h]["sua"] = time.time(); _ghi(d); x = d[h]
        _day_sang_may_khac({h: x})
    else: return "Không rõ việc"
    return "ok"


def so_cho() -> int:
    return sum(1 for x in _doc().values() if x.get("trang_thai") == "cho")


# ---------- trang HTML (gon, tu dung CSS rieng — khong phu thuoc web_bang) ----------
CSS = ("body{font-family:system-ui,Segoe UI,Arial;background:#f4f6fa;margin:0;color:#1d2433}"
       ".hop{max-width:560px;margin:8vh auto;background:#fff;border-radius:14px;padding:28px;box-shadow:0 4px 24px #0001}"
       "h1{font-size:22px;margin:0 0 6px}p{color:#4a5568;line-height:1.5}input{width:100%;box-sizing:border-box;padding:12px;"
       "font-size:16px;border:1px solid #cbd5e0;border-radius:8px;margin:10px 0}button{padding:11px 16px;font-size:15px;border:0;"
       "border-radius:8px;background:#2563eb;color:#fff;cursor:pointer}button.phu{background:#e2e8f0;color:#1d2433}"
       "button.do{background:#dc2626}.ma{font:700 26px monospace;letter-spacing:3px;background:#eef2ff;padding:8px 14px;border-radius:8px;"
       "display:inline-block}table{width:100%;border-collapse:collapse;font-size:14px}td,th{padding:8px 6px;border-bottom:1px solid #edf2f7;"
       "text-align:left;vertical-align:top}small{color:#718096}form{display:inline}")


def _trang(than: str, tieu: str, lam_moi: int = 0) -> bytes:
    meta = f'<meta http-equiv="refresh" content="{lam_moi}">' if lam_moi else ""
    return (f'<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            f'{meta}<title>{e(tieu)}</title><style>{CSS}</style></head><body><div class="hop">{than}</div></body></html>').encode("utf-8")


def trang_xin() -> bytes:
    return _trang('<h1>👋 Xin vào web Công ty TikTok</h1><p>Thiết bị này chưa có quyền. Đặt tên để admin nhận ra '
                  '(vd: <i>Điện thoại Tú</i>, <i>Laptop văn phòng</i>) rồi bấm <b>Xin vào</b> — giống gửi kết bạn. '
                  'Admin đồng ý xong thiết bị được nhớ, không phải làm lại.</p>'
                  '<form method="post" action="/xin-vao"><input name="ten" maxlength="40" placeholder="Tên thiết bị" required autofocus>'
                  '<button>Xin vào</button></form>', "Xin vào")


def trang_cho(x: dict) -> bytes:
    if x.get("trang_thai") == "xoa": return trang_xin()   # 12/12: thiet bi da xoa → xin lai (truoc: trang cho tu tai lai 2s/lan mai mai)
    if x.get("trang_thai") == "tu_choi":
        return _trang("<h1>⛔ Thiết bị này không được vào</h1><p>Admin đã từ chối hoặc thu hồi quyền.</p>", "Không được vào")
    return _trang(f'<h1>⏳ Đã gửi yêu cầu</h1><p>Thiết bị <b>{e(x.get("ten", ""))}</b> đang chờ admin đồng ý.</p>'
                  f'<p>Mã của thiết bị này:</p><p><span class="ma">{e(x.get("ma", ""))}</span></p><p>Đọc mã này cho admin để so trước khi bấm đồng ý.</p>'
                  '<p><small>Admin bấm đồng ý là trang tự vào (kiểm 2 giây/lần).</small></p>'
                  "<script>setInterval(()=>fetch('/quyen-trang-thai',{cache:'no-store'}).then(r=>r.json()).then(j=>{"
                  "if(j.tt==='duyet')location.href='/';else if(j.tt==='tu_choi'||j.tt==='xoa')location.reload()}).catch(()=>{}),2000)</script>", "Chờ đồng ý")


def _gio(t: float) -> str:
    return time.strftime("%H:%M %d/%m", time.localtime(t)) if t else "—"


def trang_quyen() -> bytes:
    d = _doc()
    def nut(ma, viec, chu, lop="", hoi=""):
        chan = f' onsubmit="return confirm(\'{e(hoi)}\')"' if hoi else ""
        return (f'<form method="post" action="/quyen"{chan}><input type="hidden" name="ma" value="{e(ma)}"><input type="hidden" name="viec" value="{viec}">'
                f'<button class="{lop}" style="padding:6px 10px;font-size:13px;margin:2px">{chu}</button></form>')
    hang = {"cho": [], "duyet": [], "tu_choi": []}
    for h, x in sorted(d.items(), key=lambda kv: -kv[1].get("xin_luc", 0)):
        tt = x.get("trang_thai")
        if tt not in hang: continue
        ma = x.get("ma", h[:6])
        mo_ta = (f'<b>{e(x.get("ten", ""))}</b><br><small>xin {_gio(x.get("xin_luc", 0))}'
                 f' · {e(x.get("ip", ""))}' + (f' · vào gần nhất {_gio(x.get("lan_cuoi", 0))}' if tt == "duyet" else "") + "</small>")
        hoi = f"Admin ra lệnh được cho máy. Chỉ đồng ý khi mã {ma} đúng là mã trên thiết bị đó."
        if tt == "cho":
            mo_ta += f'<br>Mã <b style="font:700 18px monospace;letter-spacing:2px">{e(ma)}</b> <small>phải giống mã trên thiết bị đang xin</small>'
            nutx = nut(ma, "duyet", "✅ Đồng ý") + nut(ma, "chu", "👑 Đồng ý + cho làm admin", "phu", hoi) + nut(ma, "tu_choi", "Từ chối", "do")
        elif tt == "duyet":
            nutx = ("👑 admin " if x.get("vai") == "chu" else "👁 xem " + nut(ma, "chu", "Cho làm admin", "phu", hoi)) + nut(ma, "thu_hoi", "Thu hồi", "do")
        else: nutx = nut(ma, "duyet", "Cho vào lại", "phu") + nut(ma, "xoa", "Xoá", "phu")
        hang[tt].append(f"<tr><td>{mo_ta}</td><td style='text-align:right'>{nutx}</td></tr>")
    khoi = ""
    for k, tieu in (("cho", "⏳ Yêu cầu mới"), ("duyet", "✅ Đang có quyền"), ("tu_choi", "⛔ Đã từ chối / thu hồi")):
        if hang[k] or k != "tu_choi":
            khoi += f"<h3>{tieu} ({len(hang[k])})</h3><table>{''.join(hang[k]) or '<tr><td><small>(trống)</small></td></tr>'}</table>"
    return _trang('<p><a href="/">← Về web</a></p><h1>👥 Ai được vào web</h1>'
                  '<p><small>Admin = được đồng ý / thu hồi người khác.</small></p>' + khoi +   # 16/12: script vao than (truoc bi dua nham vao <title>)
                  "<script>let n0=null;setInterval(()=>fetch('/quyen-so',{cache:'no-store'}).then(r=>r.json()).then(j=>{"
                  "if(n0!==null&&j.n!==n0)location.reload();n0=j.n}).catch(()=>{}),3000)</script>", "Duyệt quyền")


def main() -> None:
    global CHO_GUI
    CHO_GUI = True
    a = sys.argv[1:]
    if a[:1] == ["duyet"] and len(a) > 1: print(doi(a[1], "chu" if "--chu" in a else "duyet")); return
    if a[:1] == ["thu-hoi"] and len(a) > 1: print(doi(a[1], "thu_hoi")); return
    d = _doc()
    if not d: print("(chưa có thiết bị nào xin vào)"); return
    for h, x in sorted(d.items(), key=lambda kv: -kv[1].get("xin_luc", 0)):
        print(f'{x.get("ma", h[:6]).upper()}  {x.get("trang_thai"):8} {x.get("vai", ""):4} {x.get("ten", "")}  (xin {_gio(x.get("xin_luc", 0))}, {x.get("ip", "")})')


if __name__ == "__main__":
    main()
