# -*- coding: utf-8 -*-
"""TAB "DIEN THOAI" tren web chung (08/12/2026) — KHOA HOI SUC: 10 may that nuoi lai nick bi shadowban/chet ben PC.

Nguon (CHI DOC):
- <app dien thoai>/data/trang_thai_ai.json     anh chup 10 giuong (app ghi moi lan quet)
- <app dien thoai>/data/nhat_ky_may.jsonl      su kien (nuoi, man la, vao/ra acc...)
- data/suc_khoe_nick/ung_vien_dien_thoai.json  buoc tiep tung nick nam vien + ung vien (suc_khoe_nick.py)
May khong cam dien thoai (M1) → co_dien_thoai() = False, web khong hien tab nay.
Khong in IP / server proxy / user Nord len web (chi nuoc).
"""
import os, json, time, html, datetime as dt

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)


def e(x): return html.escape(str(x if x is not None else ""))


def _jl(f, mac=None):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return mac


def thu_muc():
    for d in (os.environ.get("DIEN_THOAI_DIR"), r"C:\code\phone_tiktok", os.path.join(os.path.dirname(DA), "phone_tiktok")):
        if d and os.path.exists(os.path.join(d, "data", "du_lieu.json")): return d
    return None


def co_dien_thoai() -> bool: return thu_muc() is not None


def _su_kien(d, ngay=2, toi=15):
    tu = (dt.datetime.now() - dt.timedelta(days=ngay)).strftime("%Y-%m-%d %H:%M:%S"); ra = []
    try:
        for dong in open(os.path.join(d, "data", "nhat_ky_may.jsonl"), encoding="utf-8"):
            try: m = json.loads(dong)
            except ValueError: continue
            if m.get("luc", "") >= tu and m.get("loai") not in ("mo_mang", "khoa_mang"): ra.append(m)
    except OSError: pass
    return ra[-toi:]


TEN_SK = {"nuoi": "nuôi", "bo_luot": "bỏ lượt", "kiem_ip": "kiểm IP", "gan_proxy": "gắn proxy", "vao_acc": "vào acc", "ra_acc": "ra acc",
          "ghi_acc": "ghi acc", "gan_pc": "nối profile PC", "lenh_ai": "lệnh AI", "man_la": "màn lạ", "bi_dang_xuat": "BỊ ĐĂNG XUẤT",
          "vi_pham": "VI PHẠM", "lich_nuoi": "lịch nuôi"}


def _giuong_that(tt: dict) -> list[dict]:
    """Chi may THAT (serial USB). 09/12: du lieu app tung co MAY 11 = 127.0.0.1:6200
    (TCP/emulator) — khong phai dien thoai, lam web dem 11 giuong va app stream no mai."""
    return [g for g in (tt or {}).get("giuong", []) if ":" not in str(g.get("serial") or "")]


def tom_tat() -> dict:
    """So gon cho trang Ca cum / tong quan: giuong co nick, trong, dang nuoi, su co 24h, app mo khong."""
    d = thu_muc()
    if not d: return {}
    tt = _jl(os.path.join(d, "data", "trang_thai_ai.json"), {}) or {}
    g = _giuong_that(tt)
    co = [x for x in g if (x.get("acc") or {}).get("nick")]
    sk = _su_kien(d, 1, 500)
    return {"tong": len(g), "co_nick": len(co), "trong": len(g) - len(co),
            "bo_qua": len(tt.get("giuong", [])) - len(g),
            "app_mo": time.time() - tt.get("cap_nhat_ts", 0) < 300, "cap_nhat": tt.get("cap_nhat", ""),
            "nuoi_24h": sum(1 for m in sk if m.get("loai") == "nuoi"),
            "phut_24h": round(sum(m.get("giay", 0) for m in sk if m.get("loai") == "nuoi") / 60),
            "su_co_24h": sum(1 for m in sk if m.get("loai") in ("man_la", "can_nguoi", "bi_dang_xuat", "vi_pham")),
            "can_ban": len(may_ket(d))}


CAN_BAN = {"can_nguoi": "màn cần bạn bấm (điều khoản / captcha / xác minh)", "bi_dang_xuat": "nick bị đăng xuất",
           "vi_pham": "thông báo khoá / vi phạm tài khoản"}


def may_ket(d) -> dict:
    """serial → (loai, luc): luot nuoi gan nhat cua may dung vi can nguoi (lich tu dong bo qua may nay)."""
    cuoi = {}
    for m in _su_kien(d, 14, 100000):
        if m.get("loai") == "nuoi": cuoi[m.get("serial")] = m
    return {sr: (m["dung_vi"], m["luc"][5:16]) for sr, m in cuoi.items() if m.get("dung_vi") in CAN_BAN}


def _luong_hinh_rot(d, phut: int = 30) -> list[tuple[str, str]]:
    """May nao bi rot luong hinh (scrcpy) trong `phut` gan nhat; doc log app (chi doc)."""
    import re
    tep = os.path.join(d, "logs", "ung_dung.log")
    try:
        if time.time() - os.path.getmtime(tep) > 86400: return []
        dong = open(tep, encoding="utf-8", errors="replace").read().splitlines()[-500:]
    except OSError:
        return []
    # 09/12: chi tinh tu lan "Ket noi hinh" gan nhat (bo qua loi cu truoc khi restart app)
    for i in range(len(dong) - 1, -1, -1):
        if "luồng hình" in dong[i] and ("kết nối" in dong[i] or "k?t n?i" in dong[i]):
            dong = dong[i:]; break
    bay_gio = dt.datetime.now(); ra = {}
    for l in dong:
        m = re.match(r"\[(\d{2}):(\d{2}):(\d{2})\]", l)
        if not m: continue
        if "rớt hình" not in l and "Không lên hình" not in l: continue
        m2 = re.search(r"(MAY \d+)", l)
        if not m2: continue
        luc = bay_gio.replace(hour=int(m.group(1)), minute=int(m.group(2)), second=int(m.group(3)), microsecond=0)
        if 0 <= (bay_gio - luc).total_seconds() <= phut * 60:
            ra[m2.group(1)] = f"{m.group(1)}:{m.group(2)}"
    return sorted(ra.items())


def tab_dien_thoai() -> str:
    d = thu_muc()
    if not d: return '<div class="khoi">Máy này không cắm điện thoại.</div>'
    tt = _jl(os.path.join(d, "data", "trang_thai_ai.json"), {}) or {}
    uv = _jl(os.path.join(DA, "data", "suc_khoe_nick", "ung_vien_dien_thoai.json"), {}) or {}
    buoc = {x["pid"]: x for x in uv.get("dang_nam_vien", [])}
    tg = tom_tat()
    ds_g = _giuong_that(tt)
    bo_qua = len(tt.get("giuong", [])) - len(ds_g)
    rot = _luong_hinh_rot(d)
    may_that = {g.get("may") for g in ds_g}
    rot = [(m, t) for m, t in rot if m in may_that]   # bỏ MAY 11 đã xoá / máy không còn
    ghi_chu = ""
    if bo_qua:
        ghi_chu += (f'<p class="gt" style="color:var(--vang)">⚠️ Dữ liệu app có thêm {bo_qua} thiết bị lạ (TCP/emulator) — '
                    f'web chỉ tính {len(ds_g)} máy thật. Bấm "Xóa máy" trong app cho thiết bị đó.</p>')
    khong_kn = [g for g in ds_g if g.get("pin") is None]
    if khong_kn:
        ghi_chu += (f'<p class="gt" style="color:var(--do)">⚠️ {len(khong_kn)} máy không kết nối ADB (app đang ẩn): '
                    + ", ".join(g.get("may", "") for g in khong_kn)
                    + ' — cắm lại + bấm "Allow USB debugging" để máy hiện lại.</p>')
    if rot:
        ghi_chu += ('<p class="gt" style="color:var(--do)">⚠️ Luồng hình rớt ' + f'{30} phút qua: '
                    + ", ".join(f"{m} ({t})" for m, t in rot)
                    + ' — bấm "Dừng hình" nếu không xem trực tiếp.</p>')
    tuoi = int(time.time() - tt.get("cap_nhat_ts", 0)) if tt else None
    app = ('<span class="nhan xanh">app đang mở</span>' if tg.get("app_mo") else
           f'<span class="nhan do">app tắt</span> <small>số liệu lúc {e(tt.get("cap_nhat", "?"))}</small>')
    lich = tt.get("lich_nuoi") or {}
    lich_txt = (f'Lịch nuôi hằng ngày: <b>{e(", ".join(lich.get("gio", [])))}</b> · {e(lich.get("phut", ""))} phút/máy'
                if lich.get("bat") else "Lịch nuôi hằng ngày: <b>tắt</b>")
    dau = (f'<div class="khoi"><h2>📱 Khoa hồi sức điện thoại</h2>'
           f'<p>{app} · <b>{tg.get("co_nick", 0)}/{tg.get("tong", 0)}</b> giường có nick · {tg.get("trong", 0)} trống · '
           f'24h: <b>{tg.get("nuoi_24h", 0)}</b> lượt nuôi ({tg.get("phut_24h", 0)} phút)'
           + (f' · <span style="color:var(--do)">{tg["su_co_24h"]} sự cố</span>' if tg.get("su_co_24h") else "")
           + (f' · <b style="color:var(--do)">⛔ {tg["can_ban"]} máy cần bạn xem</b>' if tg.get("can_ban") else "")
           + f'</p>{ghi_chu}<p class="gt">{lich_txt}. Nick bị shadowban/chết nặng bên PC được đăng nhập vào máy thật, lướt xem theo ngách như người thật '
           'để TikTok tin lại; không đăng bài khi đang nằm viện. Máy Nord chạy so le chung hàng chờ với trình duyệt PC.</p></div>')
    hang = []
    ket = may_ket(d)
    for g in ds_g:
        a = g.get("acc") or {}; sk = g.get("suc_khoe_pc") or {}; n7 = g.get("nuoi_7_ngay") or {}; px = g.get("proxy") or {}
        b = buoc.get(a.get("pid_pc")) or {}
        mang = (f'{e((px.get("loai") or "").upper())} {e(px.get("nuoc", ""))}' if px else '<span style="color:var(--do)">chưa gắn proxy</span>')
        ip_nuoc = (g.get("ip_cuoi") or {}).get("nuoc")
        if ip_nuoc and px and ip_nuoc != (px.get("nuoc") or ip_nuoc): mang += f' <span style="color:var(--do)">IP ra {e(ip_nuoc)}!</span>'
        nick = (f'@{e(str(a["nick"]).lstrip("@"))}<small>#{e(a.get("pid_pc") or "chưa nối PC")} · vào {e(a.get("ngay_vao", ""))}</small>' if a.get("nick")
                else '<span class="mo">(giường trống)</span>')
        suc = (f'{e(sk.get("den", ""))} {e(sk.get("nhan", ""))}<small>{e(b.get("buoc", ""))}</small>' if a.get("nick") else "")
        if g.get("serial") in ket:
            lo, luc = ket[g["serial"]]
            suc = f'<span style="color:var(--do)">⛔ {e(CAN_BAN[lo])}</span><small>{e(luc)} · mở app xem màn hình máy này; lịch tự bỏ qua máy tới khi bạn xử lý</small>' + suc
        hang.append(f'<tr><td><b>{e(g.get("may"))}</b><small>{e(g.get("den", ""))} {e(g.get("tinh_trang", ""))}</small></td><td>{nick}</td><td>{suc}</td>'
                    f'<td>{n7.get("so_luot", 0)} lượt · {n7.get("phut", 0)} ph<small>{n7.get("tim", 0)} tim · gần nhất {e((n7.get("gan_nhat") or "—")[5:16])}'
                    f'{(" · ĐANG nuôi") if g.get("nuoi_dang") else ""}</small></td><td>{mang}<small>{e(g.get("mui_gio", ""))} · {e(g.get("ngon_ngu", ""))}</small></td>'
                    f'<td>{e(g.get("pin", "?"))}%</td></tr>')
    th = "<thead><tr><th>Máy</th><th>Nick</th><th>Sức khoẻ · bước tiếp</th><th>Nuôi 7 ngày</th><th>Mạng</th><th>Pin</th></tr></thead>"
    bang = f'<div class="khoi"><h2>🛏 {len(ds_g)} giường</h2><div class="cuon"><table>{th}<tbody>{"".join(hang)}</tbody></table></div></div>'
    ds_uv = uv.get("ung_vien", [])
    li = "".join(f'<li>#{e(u["pid"])} @{e(str(u.get("nick", "")).lstrip("@"))} · {e(u.get("fl") if u.get("fl") is not None else "?")} fl · {e(u.get("tinh_trang", ""))} '
                 f'{e(u.get("so_ngay", ""))} ngày<small> {e(u.get("ly_do", ""))}</small></li>' for u in ds_uv[:10])
    ung = (f'<div class="khoi"><h2>🚑 Nick nên vào viện <small>({len(ds_uv)} nick · chấm lúc {e(uv.get("luc", "?"))})</small></h2>'
           f'<ul>{li or "<li>Chưa có (nick ngâm/chết đủ 3 ngày, lịch PC tắt)</li>"}</ul>'
           '<small class="mo">Đưa vào viện = đăng nhập nick trên điện thoại. Bác sĩ AI chỉ ĐỀ XUẤT qua "Cần bạn quyết", bạn duyệt mới làm.</small></div>')
    sk_ds = _su_kien(d)
    sk_li = "".join(f'<li><small>{e(m["luc"][5:16])}</small> {e(m.get("may", ""))} <b>{e(TEN_SK.get(m.get("loai"), m.get("loai")))}</b> '
                    f'{e(m.get("nick", ""))} {e(m.get("ly_do") or m.get("man") or "")}'
                    + (f' · {round(m.get("giay", 0) / 60)} ph, {m.get("so_video", 0)} video{", " + str(m.get("so_ngach", 0)) + " đúng ngách" if m.get("so_ngach") else ""}' if m.get("loai") == "nuoi" else "")
                    + "</li>" for m in reversed(sk_ds))
    nk = f'<div class="khoi"><h2>📋 Sự kiện 2 ngày</h2><ul>{sk_li or "<li>Chưa có</li>"}</ul></div>'
    return dau + bang + ung + nk
