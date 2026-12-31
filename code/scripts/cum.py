"""CUM NHIEU MAY — moi may chay 1 Tiktok Manager rieng (nick rieng, acc Nord rieng), cung 1 bo code.

TU 06/12/2026: CAC MAY NGANG HANG, NHU NHAU, HOC HOI NHAU (khong con may chinh / may phu).
- Code + skill + bai hoc + tri thuc + prompt nhan vien AI: gop 3 chieu moi sang qua GitHub (scripts/kho_chung.py).
  May nao cung duoc sua code; sua khac cho → tu gop; sua trung cho → dung lai bao nguoi.
- Viec "CA CUM CHI CAN 1 MAY LAM" (tim kenh dem, nghien cuu chu de, giam doc tuan, day web Cloudflare...): khong gan cung
  cho may nao. Moi may deu co lich, toi gio thi hoi `phu_trach(viec)`: may DAU TIEN dang SONG theo thu tu
  (cum.json "phan_viec": {"viec": "M2"} neu co, roi M1, M2, M3...) lam, may khac bo qua. May do tat → may sau tu lam thay.
- Danh sach may lan truyen giua cac may (hop_ds_may): may moi bao danh voi BAT KY may nao la ca cum biet.
- Web chung: may phu trach "day_web" gom trang cua MOI may (/api/web-tinh) thanh 1 web Cloudflare (scripts/xuat_web_tinh.py).
Cac may noi chuyen qua web bang dieu khien (cong 8686, chi mang nha HOAC Tailscale 100.x) — khac mang thi cai Tailscale
(mang rieng ao mien phi, cung 1 tai khoan tren moi may), dia chi may = IP 100.x cua Tailscale.

Tep rieng tung may (KHONG dong bo, khong mang sang may khac):
  data/may.json  {"ma_may": "M1", "ten": "May 1"}   (truong "vai_tro" cu: bo qua)
  data/cum.json  {"may": [{"ma": "M1", "dia_chi": "100.x.y.z:8686"}, ...], "phan_viec": {}}  (tu lan truyen giua cac may)

Lenh:
  py -X utf8 scripts/cum.py                    # trang thai cum: may nao song, bao nhieu nick, phien ban code, ai phu trach gi
  py -X utf8 scripts/cum.py phu-trach <viec>   # in CO/KHONG; ma thoat 0 = may nay lam viec do, 9 = may khac lam (dung trong task: ... && ...)
  py -X utf8 scripts/cum.py hop-ds [--that]    # hoi cac may khac, them may moi vao data/cum.json
  py -X utf8 scripts/cum.py kenh               # so kenh cac may khac dang dung (de chong trung kenh)
  py -X utf8 scripts/cum.py dia-chi [--that]   # cap nhat dia chi MAY NAY trong cum.json (uu tien IP Tailscale 100.x) + bao moi may

Luat:
- Chong trung kenh: kho_kenh.kenh_trong_app() cong them kenh cua cac may khac (hoi qua mang; may tat → dung ban nho lan cuoi
  data/cum/kenh_may_khac.json). Gan kenh lech gio giua cac may (nick_moi lech 30 phut theo so may) de giam dung do.
- Moi acc Nord chi duoc them vao app cua MOT may (1 acc Nord = 1 phien mo cung luc).
"""
from __future__ import annotations

import hashlib

import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import time
import urllib.request


S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
CONG = 8686
TEP_MAY = os.path.join(DA, "data", "may.json")
TEP_CUM = os.path.join(DA, "data", "cum.json")
NHO_KENH = os.path.join(DA, "data", "cum", "kenh_may_khac.json")
SKILL = os.path.join(os.path.expanduser("~"), ".claude", "skills", "tiktok-manager-van-hanh")

# Code: thu muc/tep goc trong du an, chung cho moi may (kho_chung.py gop). Khong co data rieng, khong mat khau.
CODE = ["scripts", "tool_profile", "tai_lieu", "tac_vu_ai", "chay.py", "chay.md", "doi_ho_so.py", "nhap_acc.py", "requirements.txt", "CLAUDE.md", "AGENTS.md"]
BO_QUA = ("__pycache__", ".pytest_cache", ".pyc", ".bak", ".log")
# Tri thuc chung (may nao cung tao/sua duoc): kho_chung.py gop 3 chieu theo tung khoa (may kia SUA khoa nao thi nhan khoa do).
# kho_kenh_duyet.json thi GOP rieng (hop danh sach duyet, "bo" thang).
TRI_THUC = [
    "data/danh_gia_chu_de.json", "data/tu_khoa_tim_kenh.json", "data/thu_chu_de.json",
    "data/tim_link_99/danh_gia.jsonl", "data/tim_link_99/kenh_dat_gon.jsonl", "data/tim_link_99/key_xong.jsonl",
    "data/tim_link_2110/danh_gia.jsonl", "data/tim_link_2110/link_BO.json",
    "data/tich_xanh_2210/ket_qua.jsonl", "data/tich_xanh_2210/quyet_dinh.json", "data/chuoi_99/ok_5cd.json",
    "data/nord_thanh_pho_us.json", "data/sheet_tt_us/nord_host_city.json",
    "data/antigravity/chu_de_moi.json",   # 14/12: chu de Antigravity (M2) de xuat → may chu nghien_cuu_chu_de nhan (antigravity.nhan_chu_de_moi)
    "data/gemini_yt/da_xem.json", "data/gemini_yt/hang_doi.json",
    "data/nghien_cuu/san_kenh_no_moi_nhat.json",
    "data/cham_kenh/mo_hinh.json", "data/cham_kenh/kenh.json", "data/cham_kenh/ma_ngach.json", "data/cham_kenh/da_dang.json",   # 28/12: diem kenh nguon, may nao cham thi may kia dung
    "data/dieu_tiet/noi_khung_kq.json",   # 31/12: ket luan nhom thu noi khung (M1 ghi, M2 doc — mo_khung.py)
    "data/kho_kenh_nhan_sua.json",   # 18/12: nhan chu de sua tay cua kho kenh — dung chung (truoc moi may 1 ban)
]
GOP = ["data/kho_kenh_duyet.json"]
# Tri thuc CO CHU: chi may phu trach viec do ghi; may khac nhan NGUYEN BAN cua may phu trach (khong gop tung khoa —
# tranh ban cu cua may khac de len). Viec chuyen may (may cu tat) → may moi tiep tuc tu ban da nhan.
CHU_TRI_THUC = {"data/thu_chu_de.json": "nghien_cuu_chu_de", "data/danh_gia_chu_de.json": "nghien_cuu_chu_de",
                "data/tu_khoa_tim_kenh.json": "nghien_cuu_chu_de"}


def _json(f, mac):
    try:
        with open(f, encoding="utf-8") as t: return json.load(t)
    except (OSError, ValueError): return mac


def may_nay() -> dict:
    m = _json(TEP_MAY, {})
    m.setdefault("ma_may", "M1"); m.setdefault("ten", f"Máy {m['ma_may'][1:] or 1}")
    return m


def so_may(ma: str) -> int:
    """'M2' → 2 (sai dang → 999, xep cuoi)."""
    try: return int(str(ma)[1:])
    except ValueError: return 999


def ds_may(ca_may_nay=False) -> list[dict]:
    """Cac may trong cum.json, xep theo so (M1, M2, M3...)."""
    ma = may_nay()["ma_may"]
    ds = [x for x in _json(TEP_CUM, {}).get("may", []) if ca_may_nay or x.get("ma") != ma]
    return sorted(ds, key=lambda x: so_may(x.get("ma")))


# ---------- ai phu trach viec chung (ngang hang, tu thay nhau) ----------
_CACHE_SONG: dict = {}


def hoi_may(m: dict, cho=4) -> dict | None:
    """/api/may cua 1 may khac (cache 3 phut). None = khong tra loi (tat / mat mang)."""
    k = m.get("dia_chi"); c = _CACHE_SONG.get(k)
    if c and time.time() - c[0] < (180 if c[1] else 6): return c[1]
    try: tt = json.loads(_lay(k, "/api/may", cho))
    except Exception: tt = None
    _CACHE_SONG[k] = (time.time(), tt)
    return tt


def thu_tu_viec(viec: str) -> list[str]:
    """Thu tu may duoc giao 1 viec chung: may ghi trong cum.json "phan_viec" truoc, roi M1, M2, M3..."""
    ds = [x.get("ma") for x in ds_may(ca_may_nay=True)] or [may_nay()["ma_may"]]
    if may_nay()["ma_may"] not in ds: ds.append(may_nay()["ma_may"])
    uu = (_json(TEP_CUM, {}).get("phan_viec") or {}).get(viec)
    return ([uu] if uu in ds else []) + [x for x in ds if x != uu]


# CHU DE RIENG (06/12, nguoi dung: "may nay lam chu de khac may ben kia"): may co "chu_de_rieng": true trong data/may.json (06/12 chieu: = PHONG THI NGHIEM, cam giong may khac, 100% nick test)
# tu lam viec chu de/kenh cho NICK CUA MINH (trong so chu de, chu de thu, tu khoa, tim kenh) va KHONG nhan tep chu de
# cua may khac qua kho chung; cac may con lai bo qua may do khi chia viec chu de. Kho kenh duyet + tri thuc khac van gop chung.
VIEC_CHU_DE = {"nghien_cuu_chu_de", "tim_kenh"}


def chu_de_rieng(tt: dict | None = None) -> bool:
    """True = may nay (hoac may co tong quan `tt`) giu bo chu de rieng."""
    return bool((tt if tt is not None else may_nay()).get("chu_de_rieng"))


def tu_lam(tt: dict | None = None) -> list:
    """Viec chung ma may nay (hoac may co tong quan `tt`) TU LAM cho rieng minh (may.json "tu_lam", 07/12)."""
    return list((tt if tt is not None else may_nay()).get("tu_lam") or [])


def con_day_github(ma: str, phut: int = 50) -> bool:
    """25/12: web may kia khong tra loi CHUA chac la may tat (mat mang noi bo, web dang khoi dong lai). kho_chung chay 30 phut/lan
    nen neu chinh may do vua day len GitHub thi no con song → dung lam trung viec. Khong hoi duoc GitHub → False (nhu cu: lam thay)."""
    k = "git:" + ma; c = _CACHE_SONG.get(k)
    if c and time.time() - c[0] < 600: return c[1]
    song = False; kho = os.path.join(DA, "data", "kho_chung", "git")
    try:
        chay = dict(cwd=kho, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20,
                    env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        r = subprocess.run(["git", "fetch", "-q", "--no-tags", "origin", f"+refs/heads/may-{ma}:refs/song/{ma}"], **chay)
        if r.returncode == 0:   # nhanh co ca commit gop cua may khac → chi tinh commit do CHINH may do tao
            r = subprocess.run(["git", "log", "-1", "--format=%ct", f"--author=Tiktok {ma} ", f"refs/song/{ma}"], **chay)
            song = r.stdout.strip().isdigit() and time.time() - int(r.stdout) < phut * 60
    except (OSError, subprocess.SubprocessError): pass
    _CACHE_SONG[k] = (time.time(), song)
    return song


def ai_phu_trach(viec: str, can: str | None = None, cho=4) -> str:
    """Ma may dau tien dang SONG (va co kha nang `can` neu dat) theo thu_tu_viec. May nay luon coi la song."""
    ma = may_nay()["ma_may"]; theo_ma = {x.get("ma"): x for x in ds_may(ca_may_nay=True)}
    if viec in VIEC_CHU_DE and chu_de_rieng(): return ma   # chu de rieng: tu lo cho minh
    if viec in tu_lam(): return ma   # 07/12: may.json "tu_lam" — may nay tu lam viec do cho rieng minh
    for x in thu_tu_viec(viec):
        if x == ma:
            if not can or tong_quan_may_nay().get(can): return ma
            continue
        tt = hoi_may(theo_ma[x], cho) if x in theo_ma else None
        if tt and viec in VIEC_CHU_DE and chu_de_rieng(tt): continue   # may do chi lo chu de cua no
        if tt and viec in tu_lam(tt): continue   # may do tu lam rieng → khong lam cho ca cum
        if tt and (not can or tt.get(can)): return x
        if tt is None and not can and x in theo_ma and con_day_github(x): return x   # mat lien lac nhung may do van chay
    return ""


def phu_trach(viec: str, can: str | None = None) -> bool:
    """True = may nay lam viec chung `viec` luc nay (may dung truoc trong thu tu dang tat → may nay lam thay)."""
    return ai_phu_trach(viec, can) == may_nay()["ma_may"]


def la_may_chinh() -> bool:
    """CU (truoc 06/12). Giu de code cu khong vo: = may nay phu trach viec 'chung'."""
    return phu_trach("chung")


TAILSCALE = ipaddress.ip_network("100.64.0.0/10")


def ip_hop_le(ip: str) -> bool:
    """IP duoc noi chuyen voi cum / xem web: mang nha, may nay, hoac Tailscale (100.64.0.0/10)."""
    try: x = ipaddress.ip_address(ip)
    except ValueError: return False
    return x.is_private or x.is_loopback or x in TAILSCALE


def dia_chi_may_hop_le(dia_chi) -> bool:
    """25/12: 'ip:cong' cua MAY KHAC trong cum: IP mang nha / Tailscale, khong nhan localhost, ten mien, IP ngoai Internet."""
    ip, _, cong = str(dia_chi or "").rpartition(":")
    return ip_hop_le(ip) and not ipaddress.ip_address(ip).is_loopback and cong.isascii() and cong.isdigit() and 0 < int(cong) < 65536


def ip_tailscale() -> str | None:
    """IP Tailscale 100.x cua may nay (None neu chua cai / chua dang nhap Tailscale)."""
    exe = shutil.which("tailscale") or r"C:\Program Files\Tailscale\tailscale.exe"
    if os.path.exists(exe):
        try:
            r = subprocess.run([exe, "ip", "-4"], capture_output=True, text=True, errors="replace", timeout=8)
            for d in r.stdout.split():
                if ip_hop_le(d) and ipaddress.ip_address(d) in TAILSCALE: return d
        except (OSError, subprocess.SubprocessError): pass
    try:   # du phong: doc dia chi cac card mang
        for x in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            if ipaddress.ip_address(x[4][0]) in TAILSCALE: return x[4][0]
    except OSError: pass
    return None


def ip_mang_nha() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("192.168.1.1", 9)); return s.getsockname()[0]   # khong gui goi nao, chi hoi Windows dung card mang nao
    except OSError: return "127.0.0.1"
    finally: s.close()


def ip_cum() -> str:
    """Dia chi may nay cho cum: co Tailscale thi dung IP 100.x (chay duoc khac mang), khong thi IP mang nha."""
    return ip_tailscale() or ip_mang_nha()


def doi_dia_chi(that=False) -> int:
    """Ghi lai dia chi MAY NAY trong cum.json (vd vua cai Tailscale), roi bao cho MOI may khac."""
    ip = ip_cum(); ma = may_nay()["ma_may"]; moi = f"{ip}:{CONG}"
    d = _json(TEP_CUM, {}); ds = d.setdefault("may", [])
    x = next((m for m in ds if m.get("ma") == ma), None)
    print(f"Máy này {ma}: IP Tailscale {ip_tailscale() or 'CHƯA CÓ'} | IP mạng nhà {ip_mang_nha()} → dùng {moi}")
    if x and x.get("dia_chi") == moi: print("Đã đúng, không cần đổi."); return 0
    print(f"  cum.json: {x.get('dia_chi') if x else '(chưa có dòng)'} → {moi}")
    if not that: print("(THỬ) thêm --that để ghi."); return 0
    if x: x["dia_chi"] = moi
    else: ds.append({"ma": ma, "dia_chi": moi})
    _ghi_cum(d)
    print("Đã ghi data/cum.json.")
    bao_danh()
    return 0


def _ghi_cum(d: dict) -> None:
    for x in d.get("may", []): x.pop("chinh", None)   # bo truong cu (truoc 06/12)
    d["may"] = sorted(d.get("may", []), key=lambda x: so_may(x.get("ma")))
    os.makedirs(os.path.dirname(TEP_CUM), exist_ok=True)
    tam = TEP_CUM + ".tam"
    with open(tam, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, TEP_CUM)


def bao_danh(dia_chi_may_khac: list[str] | None = None) -> None:
    """Bao ma + cong may nay cho cac may khac (may kia tu ghi IP that cua may nay vao cum.json cua no)."""
    ma = may_nay()["ma_may"]
    for dc in dia_chi_may_khac or [x["dia_chi"] for x in ds_may()]:
        try: print(f"  báo {dc}:", _lay(dc, f"/api/dang-ky?ma={ma}&cong={CONG}").decode())
        except Exception as loi: print(f"  [!] chưa báo được {dc} ({type(loi).__name__}) — máy đó sẽ biết khi hợp danh sách lần sau")


def hop_ds_may(that=False, cho=4) -> list[str]:
    """Hoi /api/cum cua moi may dang biet, them may MOI vao cum.json (dong cua may nao thi tin chinh may do:
    dia chi do may do tu bao, khong de dia chi may khac bang tin don). Tra ve ma cac may moi them."""
    d = _json(TEP_CUM, {}); ds = d.setdefault("may", []); co = {x.get("ma") for x in ds}
    ma_toi = may_nay()["ma_may"]; them = []
    for m in [x for x in ds if x.get("ma") != ma_toi]:
        try: ds_kia = json.loads(_lay(m["dia_chi"], "/api/cum", cho)).get("may", [])
        except Exception: continue
        for x in ds_kia:
            ma = x.get("ma")
            if not ma or ma == ma_toi: continue
            if ma not in co and not (re.fullmatch(r"M\d{1,3}", str(ma)) and dia_chi_may_hop_le(x.get("dia_chi"))):
                print(f"  [!] bỏ qua máy lạ {str(ma)[:20]!r}: mã hoặc địa chỉ không hợp lệ"); continue
            if ma not in co:   # may da biet: giu dia chi minh dang goi duoc, khong doi theo tin don
                ds.append({"ma": ma, "dia_chi": x.get("dia_chi")}); co.add(ma); them.append(ma)
    if them:
        print(f"Máy mới nghe từ các máy khác: {them}")
        if that: _ghi_cum(d)
    return them


def _lay(dia_chi: str, duong: str, cho=6) -> bytes:
    from duong_noi import lay
    return lay(dia_chi, duong, cho)[0]


# ---------- phia may tra loi (web_bang goi) ----------
def kenh_cua_may_nay() -> list[str]:
    """Kenh YouTube dang nam trong lich app may nay (giong kho_kenh.kenh_trong_app, chua cong may khac)."""
    import db_app
    c = db_app.ket_noi(); ra = set()
    for (u,) in c.execute("select youtube_url from profile_schedules where youtube_url is not null and youtube_url != ''"):
        ra.add(u.strip().lower())
    return sorted(ra)


def host_nord_cua_may_nay() -> list[str]:
    """Server Nord da tung dung o may nay (ke ca profile da xoa) — may khac hoi de khong chon trung server/IP.
    16/12: + server dien thoai (boxphone) cua may nay — truoc do 12/12 dien thoai M2 trung IP voi nick PC (8 voi M1, 4 voi M2)."""
    import db_app
    c = db_app.ket_noi()
    return sorted({r[0].strip().lower() for r in c.execute(
        "select distinct proxy_host from profiles where proxy_host is not null and proxy_host != '' "
        "and proxy_host like '%nordvpn.com'")} | host_nord_dien_thoai())


# 16/12: app dien thoai (C:\code\phone_tiktok) chi co o may cam dien thoai; may khac → tap rong
TEP_DT = os.environ.get("DT_DU_LIEU", r"C:\code\phone_tiktok\data\du_lieu.json")
TEP_DT_DA_DUNG = os.path.join(DA, "data", "server_dien_thoai_da_dung.json")


def host_nord_dien_thoai() -> set[str]:
    """Server Nord dien thoai may nay DANG dung + DA TUNG dung (IP da ra ngoai thi khong cho PC dung lai).
    Doc du_lieu.json cua app dien thoai (chi doc host, khong doc mat khau), cong don vao data/server_dien_thoai_da_dung.json."""
    cu = set(_json(TEP_DT_DA_DUNG, []) or [])
    moi = set()
    try:
        with open(TEP_DT, encoding="utf-8") as f:
            for m in (json.load(f).get("may") or {}).values():
                p = (m or {}).get("proxy") or {}
                h = str(p.get("server") or p.get("host") or "").split(":")[0].strip().lower()
                if "nordvpn.com" in h: moi.add(h)
    except (OSError, ValueError, AttributeError):
        pass
    if moi - cu:
        try:
            tam = TEP_DT_DA_DUNG + ".tmp"
            with open(tam, "w", encoding="utf-8") as f: json.dump(sorted(cu | moi), f, indent=1)
            os.replace(tam, TEP_DT_DA_DUNG)
        except OSError:
            pass
    return cu | moi


def tong_quan_may_nay() -> dict:
    chi = {}
    try:
        with open(os.path.join(DA, "data", "cong_ty", "chi_so.jsonl"), encoding="utf-8") as f:
            dong = [x for x in f if x.strip()]
        chi = json.loads(dong[-1]) if dong else {}
    except (OSError, ValueError): pass
    m = {k: v for k, v in may_nay().items() if k != "vai_tro"}
    try:
        import cho_duyet; m["cho_quyet"] = len(cho_duyet.chia()[0])   # 24/12: tin tong ket sang nhac viec con cho
    except Exception: pass
    return {**m, "phien_ban_code": phien_ban_code(), "chi_so": chi, "luc": time.strftime("%Y-%m-%d %H:%M"),
            "co_the_day_web": co_the_day_web(), "co_web_tinh": True}


def co_the_day_web() -> bool:
    """May nay day duoc web len Cloudflare: da bat trong data/cloudflare.json va lan day gan nhat khong loi dang nhap."""
    ch = _json(os.path.join(DA, "data", "cloudflare.json"), {})
    if not ch.get("bat") or not ch.get("du_an"): return False
    ld = _json(os.path.join(DA, "data", "web_tinh", "lan_day.json"), {})
    return ld.get("ok", True) is not False or time.time() - ld.get("luc", 0) > 6 * 3600   # loi dang nhap → nhuong 6 tieng roi thu lai


TEP_CHO_RANH = os.path.join(DA, "data", "web_cho_ranh.txt")


def la_ban_nhap() -> bool:
    """25/12: dang chay trong ban nhap cua nang_cap.py (ma rieng nhung CHUNG thu muc data) → cam day kho, tat web that, gui tin."""
    return os.environ.get("TTM_TU_DONG") == "nhap" or "nang_cap_nhap" in DA.replace("\\", "/").split("/")


def chat_dang_chay() -> int:
    """Dem ca chat dang cho. Neu khong chac web co ranh thi thu lai."""
    import urllib.error, urllib.request
    try:
        with urllib.request.urlopen("http://127.0.0.1:8686/chat/api/ds", timeout=10) as r:
            n = sum(1 for x in json.loads(r.read() or b"[]") if x.get("dang_chay") or x.get("vi_tri"))
        try:   # 25/12: ca chat Gemini dang tra loi (web ban cu chua co duong nay → bo qua)
            with urllib.request.urlopen("http://127.0.0.1:8686/app/api/gemini-chat-ds", timeout=10) as r:
                n += sum(1 for x in json.loads(r.read())["ds"] if x.get("dang_chay"))
        except (urllib.error.HTTPError, ValueError, KeyError, TypeError): pass
        return n
    except Exception as loi:
        # Tu choi ket noi thuong do web chua bat. Timeout chua chac la web da tat.
        if isinstance(loi, urllib.error.URLError) and isinstance(loi.reason, ConnectionRefusedError):
            return 0
        return -1


def mo_web_phu() -> None:
    """Tat web phu cu (neu co) roi mo web phu bang code moi nhat. Xem web_bang._hoi_ban_moi."""
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ? { $_.CommandLine -like '*web_bang.py*--phu*' } | % { Stop-Process -Id $_.ProcessId -Force }")
    try: subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, timeout=40, creationflags=0x08000000)
    except (OSError, subprocess.SubprocessError): pass
    pyw = os.path.join(os.path.dirname(sys.executable), "pythonw.exe"); lenh = [pyw if os.path.exists(pyw) else sys.executable, "-X", "utf8", os.path.join(S, "web_bang.py"), "--phu"]
    for co in (0x08000000 | 0x01000000, 0x08000000):   # tach khoi job cua task; khong duoc thi mo thuong
        try: subprocess.Popen(lenh, cwd=DA, creationflags=co, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); return
        except OSError: continue


def khoi_dong_lai_web(cho_ranh: bool = True) -> str:
    """Tat web 8686 dang chay (pythonw web_bang.py) roi bat lai task Windows — de web dung code moi sau khi kho_chung ghi.
    20/12: dang co chat web chay → KHONG tat ngang (chat dut giua chung); hen tien trinh nen doi het chat roi moi khoi dong lai."""
    if la_ban_nhap(): return "bản nháp không được khởi động lại web thật"
    if cho_ranh and chat_dang_chay():
        mo_web_phu()   # 29/12: trang xem dung ban moi ngay, chi phan chat phai doi
        try:
            if time.time() - os.path.getmtime(TEP_CHO_RANH) < 180: return "web đang có chat chạy → trang xem đã dùng bản mới, phần chat nạp khi hết chat"   # tien trinh doi cham tep nay 20 giay/lan
        except OSError: pass
        with open(TEP_CHO_RANH, "w", encoding="utf-8") as f: f.write(time.strftime("%d/%m %H:%M"))
        py = sys.executable.replace("pythonw.exe", "python.exe")
        lenh = [py, "-X", "utf8", os.path.join(S, "cum.py"), "web-khi-ranh"]
        try: subprocess.Popen(lenh, cwd=DA, creationflags=0x08000000 | 0x01000000, close_fds=True)   # khong cua so + tach khoi job cua task
        except OSError: subprocess.Popen(lenh, cwd=DA, creationflags=0x08000000, close_fds=True)
        return "web đang có chat chạy → trang xem dùng bản mới sau khoảng 20 giây, phần chat nạp khi hết chat"
    ps = ("Get-CimInstance Win32_Process -Filter \"Name like 'python%'\" | ? { $_.CommandLine -like '*web_bang.py*' -and $_.CommandLine -notlike '*idlelib*' } | "
          "% { Stop-Process -Id $_.ProcessId -Force }; Start-Sleep 2; Start-ScheduledTask -TaskName 'TiktokManager - web bang dieu khien'; 'ok'")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True, errors="replace",
                           timeout=60, creationflags=0x08000000)
        return "đã khởi động lại web 8686" if "ok" in r.stdout else f"chưa khởi động lại được web: {r.stderr.strip()[:200]}"
    except (OSError, subprocess.SubprocessError) as loi: return f"chưa khởi động lại được web: {loi}"


def web_tinh_zip(cho=300) -> bytes:
    """Trang web tinh cua MAY NAY (zip) cho may phu trach day web gom. Ve trong tien trinh rieng (khong dung trang thai web dang chay)."""
    ra = os.path.join(DA, "data", "web_tinh", "may_nay.zip")
    try:   # 06/12: ve lai moi lan ton ~6s → dung ban < 10 phut (may day web goi 2 tieng/lan, khong can tuoi hon)
        if time.time() - os.path.getmtime(ra) < 600:
            with open(ra, "rb") as f: return f.read()
    except OSError: pass
    r = subprocess.run([sys.executable.replace("pythonw.exe", "python.exe"), "-X", "utf8", os.path.join(S, "xuat_web_tinh.py"), "--zip-may-nay", ra],
                       cwd=DA, capture_output=True, timeout=cho, creationflags=0x08000000)
    if r.returncode != 0 or not os.path.exists(ra): raise RuntimeError("ve web tinh loi: " + (r.stderr or b"").decode("utf-8", "replace")[-300:])
    with open(ra, "rb") as f: return f.read()


def _tep_code():
    for goc in CODE:
        p = os.path.join(DA, goc)
        if os.path.isfile(p): yield goc
        for r, ds_thu_muc, ds_tep in os.walk(p):
            ds_thu_muc[:] = [d for d in ds_thu_muc if d not in BO_QUA]
            for t in ds_tep:
                if t.endswith(BO_QUA): continue
                yield os.path.relpath(os.path.join(r, t), DA).replace("\\", "/")


def phien_ban_code() -> str:
    h = hashlib.sha1()
    for rel in sorted(_tep_code()):
        # 08/12: bo khac biet xuong dong (M1 CRLF / M2 LF) — truoc day 2 may cung noi dung van bao "khac code"
        h.update(rel.encode()); h.update(open(os.path.join(DA, rel), "rb").read().replace(b"\r\n", b"\n"))
    return h.hexdigest()[:10]


# ---------- phia may hoi ----------
def kenh_may_khac(cho=4) -> set[str]:
    """Kenh cac may khac dang dung. May khong tra loi → dung ban nho lan cuoi (an toan hon la coi nhu trong)."""
    nho = _json(NHO_KENH, {})
    for m in ds_may():
        try:
            nho[m["ma"]] = {"luc": time.strftime("%Y-%m-%d %H:%M"), "kenh": json.loads(_lay(m["dia_chi"], "/api/kenh", cho))["kenh"]}
        except Exception as loi:
            print(f"  [cum] {m['ma']} khong tra loi ({type(loi).__name__}) → dung ban nho {nho.get(m['ma'], {}).get('luc', 'KHONG CO')}", file=sys.stderr)
    if nho:
        os.makedirs(os.path.dirname(NHO_KENH), exist_ok=True)
        json.dump(nho, open(NHO_KENH, "w", encoding="utf-8"), ensure_ascii=False)
    return {u for v in nho.values() for u in v.get("kenh", [])}


def tong_quan_ca_cum(cho=4) -> list[dict]:
    ra = []
    for m in ds_may(ca_may_nay=True):
        if m.get("ma") == may_nay()["ma_may"]: ra.append({**tong_quan_may_nay(), "song": True, "dia_chi": m.get("dia_chi")}); continue
        try: ra.append({**json.loads(_lay(m["dia_chi"], "/api/may", cho)), "song": True, "dia_chi": m["dia_chi"]})
        except Exception as loi: ra.append({"ma_may": m.get("ma"), "dia_chi": m.get("dia_chi"), "song": False, "loi": type(loi).__name__})
    if not ra: ra.append({**tong_quan_may_nay(), "song": True, "dia_chi": "(chưa có data/cum.json)"})
    return ra


def dang_ky(ma: str, ip: str, cong: str) -> str:
    """BAT KY may nao: ghi (hoac cap nhat IP) 1 may vao cum.json. Chi nhan ma dang M<so>, IP mang nha/Tailscale (web da loc).
    IP lay tu ket noi that (khong tin IP may kia tu khai)."""
    import re
    if not re.fullmatch(r"M\d{1,3}", ma or "") or not str(cong).isdigit(): return "sai ma may (vd M2)"
    if ma == may_nay()["ma_may"]: return f"{ma} là chính máy này"
    d = _json(TEP_CUM, {}); ds = d.setdefault("may", [])
    if not any(m.get("ma") == may_nay()["ma_may"] for m in ds): ds.append({"ma": may_nay()["ma_may"], "dia_chi": f"{ip_cum()}:{CONG}"})
    x = next((m for m in ds if m.get("ma") == ma), None)
    dia_chi = f"{ip}:{cong}"
    if x and x.get("dia_chi") == dia_chi: return f"{ma} đã có ({dia_chi})"
    if x: x["dia_chi"] = dia_chi
    else: ds.append({"ma": ma, "dia_chi": dia_chi})
    _ghi_cum(d)
    return f"đã ghi {ma} = {dia_chi}"


def _gop_duyet(cu: dict, moi: dict) -> dict:
    # 25/12: mo_lai {cid: ly do cu} = kenh da xem lai theo luat moi va cho qua → may kia khong keo ly do cu ve nua (bo vi ly do KHAC thi van bo)
    mo = {**cu.get("mo_lai", {}), **moi.get("mo_lai", {})}
    bo = {c: l for c, l in {**cu.get("bo", {}), **moi.get("bo", {})}.items() if c not in mo or mo[c] != l}
    return {"ok": sorted((set(cu.get("ok", [])) | set(moi.get("ok", []))) - set(bo)), "bo": bo, **({"mo_lai": mo} if mo else {})}


def dong_bo(that=False) -> int:
    print("Lệnh `dong-bo` (máy chính đè máy phụ) đã BỎ từ 06/12 — các máy ngang hàng, dùng: py -X utf8 scripts/kho_chung.py [--that]")
    return 0


VIEC_CHUNG = ["tim_kenh", "nghien_cuu_chu_de", "phong_nghien_cuu", "toi_uu_tieu_de", "bao_cao_tuan", "day_web"]
# 20/12: ma thoat khi may khac phu trach. Truoc la 1 → trung loi that, web/tom tat bao "LOI 1" nham moi ngay.
# Van khac 0 nen "phu-trach X && ..." van dung lai. cong_ty.py / web_bang.py / canh_gac.py doc 9 = nhuong, khong phai loi.
MA_NHUONG = 9


def main(a):
    if a and a[0] == "dong-bo": return dong_bo("--that" in a)
    if a and a[0] == "dia-chi": return doi_dia_chi("--that" in a)
    if a and a[0] == "hop-ds": hop_ds_may("--that" in a); return 0
    if a and a[0] == "phu-trach":
        if len(a) < 2: print("cần tên việc, vd: cum.py phu-trach tim_kenh"); return 2
        can = "co_the_day_web" if a[1] == "day_web" else None
        ai = ai_phu_trach(a[1], can); toi = may_nay()["ma_may"]
        for _ in range(3):   # 26/12: sap lam THAY may dung truoc → hoi lai 3 lan cach 1 phut (dem kho_chung nghi, web kia co the chi dang khoi dong lai)
            if ai != toi or thu_tu_viec(a[1])[0] == toi or a[1] in tu_lam() or "--ngay" in a: break
            time.sleep(60); _CACHE_SONG.clear(); ai = ai_phu_trach(a[1], can)
        print(f"{'CO' if ai == toi else 'KHONG'} — việc {a[1]}: máy {ai or '(không máy nào làm được)'} phụ trách" + ("" if ai == toi else f", máy này ({toi}) bỏ qua")
              + (" (máy này TỰ LÀM RIÊNG cho nick của mình — xem lời dặn)" if a[1] in tu_lam() else ""))
        return 0 if ai == toi else MA_NHUONG
    if a and a[0] == "kenh":
        k = kenh_may_khac(); print(f"Kênh các máy khác đang dùng: {len(k)}"); return 0
    if a and a[0] == "khoi-dong-lai-web": print(khoi_dong_lai_web()); return 0   # 20/12: co chat dang chay → tu doi
    if a and a[0] == "web-khi-ranh":   # 20/12: tien trinh nen — doi het chat web (2 lan kiem lien, max 12 tieng) roi khoi dong lai
        het, ranh = time.time() + 12 * 3600, 0
        while time.time() < het and ranh < 2:
            try: os.utime(TEP_CHO_RANH)   # con song: lan sau khong hen trung; chet thi 3 phut sau duoc hen lai
            except OSError: pass
            ranh = 0 if chat_dang_chay() else ranh + 1
            if ranh < 2: time.sleep(20)
        if ranh >= 2:
            print(khoi_dong_lai_web(cho_ranh=False))
        else:
            print("Web vẫn bận hoặc chưa kiểm tra được sau 12 giờ, giữ nguyên các cuộc chat.")
        try: os.remove(TEP_CHO_RANH)
        except OSError: pass
        return 0
    m = may_nay(); print(f"Máy này: {m['ma_may']} ({m['ten']}) | code {phien_ban_code()} | các máy NGANG HÀNG")
    for x in tong_quan_ca_cum():
        cs = x.get("chi_so", {})
        if x.get("song"): print(f"  {x.get('ma_may')} {x.get('dia_chi')}: SỐNG | code {x.get('phien_ban_code')} | nick {cs.get('nick_doc', '?')} | bật lịch {cs.get('bat_lich', '?')} | fl {cs.get('tong_fl', '?')}")
        else: print(f"  {x.get('ma_may')} {x.get('dia_chi')}: KHÔNG TRẢ LỜI ({x.get('loi')})")
    print("Việc chung (1 máy làm cho cả cụm, máy đó tắt → máy sau tự làm):")
    for v in VIEC_CHUNG:
        print(f"  {v}: {ai_phu_trach(v, 'co_the_day_web' if v == 'day_web' else None) or '(chưa máy nào làm được)'}")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
