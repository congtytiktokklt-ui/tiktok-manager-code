"""CUM NHIEU MAY (02/12/2026) — moi may chay 1 Tiktok Manager rieng (nick rieng, acc Nord rieng), cung 1 bo code.

Hinh dung: 1 chuoi cua hang. MAY CHINH = tru so (giu code goc, tim + duyet kenh, nghien cuu chu de, giam doc tuan).
MAY PHU = chi nhanh (nuoi nick cua minh, sang nao cung lay code + tri thuc moi tu tru so).
Cac may noi chuyen qua web bang dieu khien (cong 8686, chi mang nha HOAC Tailscale 100.x) — khac mang thi cai Tailscale
(mang rieng ao mien phi, cung 1 tai khoan tren moi may), dia chi may = IP 100.x cua Tailscale.

Tep rieng tung may (KHONG dong bo, khong mang sang may khac):
  data/may.json  {"ma_may": "M1", "ten": "May chinh", "vai_tro": "chinh"|"phu"}   (thieu → coi la M1 / chinh)
  data/cum.json  {"may": [{"ma": "M1", "dia_chi": "192.168.1.105:8686"}, {"ma": "M2", "dia_chi": "..."}]}  (giong nhau o moi may)

Lenh:
  py -X utf8 scripts/cum.py                    # trang thai cum: may nao song, bao nhieu nick, phien ban code
  py -X utf8 scripts/cum.py dong-bo            # (may phu) THU: so code + tri thuc voi may chinh, in tep se doi
  py -X utf8 scripts/cum.py dong-bo --that     # lam that: sao luu tep cu → data/sao_luu_code/<moc>/, ghi tep moi
  py -X utf8 scripts/cum.py kenh               # so kenh cac may khac dang dung (de chong trung kenh)
  py -X utf8 scripts/cum.py dia-chi [--that]   # cap nhat dia chi MAY NAY trong cum.json (uu tien IP Tailscale 100.x)

Luat:
- SUA CODE CHI O MAY CHINH. May phu bi ghi de moi sang (task "dong bo cum 6h20"); ban sao luu nam trong data/sao_luu_code/.
- Chong trung kenh: kho_kenh.kenh_trong_app() cong them kenh cua cac may khac (hoi qua mang; may tat → dung ban nho lan cuoi
  data/cum/kenh_may_khac.json). Gan kenh lech gio giua cac may (nick_moi may phu chay phut :30) de giam dung do.
- Moi acc Nord chi duoc them vao app cua MOT may (1 acc Nord = 1 phien mo cung luc).
"""
from __future__ import annotations

import hashlib
import io
import ipaddress
import json
import os
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
import zipfile

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
CONG = 8686
TEP_MAY = os.path.join(DA, "data", "may.json")
TEP_CUM = os.path.join(DA, "data", "cum.json")
NHO_KENH = os.path.join(DA, "data", "cum", "kenh_may_khac.json")
SKILL = os.path.join(os.path.expanduser("~"), ".claude", "skills", "tiktok-manager-van-hanh")

# Code: thu muc/tep goc trong du an duoc dong bo (may chinh → may phu). Khong co data rieng, khong mat khau.
CODE = ["scripts", "tool_profile", "tai_lieu", "chay.py", "chay.md", "doi_ho_so.py", "nhap_acc.py", "requirements.txt", "CLAUDE.md"]
BO_QUA = ("__pycache__", ".pyc", ".bak", ".log")
# Tri thuc chung (may chinh tao ra): ghi de. kho_kenh_duyet.json thi GOP (may phu cung co the duyet them).
TRI_THUC = [
    "data/danh_gia_chu_de.json", "data/tu_khoa_tim_kenh.json",
    "data/tim_link_99/danh_gia.jsonl", "data/tim_link_99/key_xong.jsonl",
    "data/tim_link_2110/danh_gia.jsonl", "data/tim_link_2110/link_BO.json",
    "data/tich_xanh_2210/ket_qua.jsonl", "data/chuoi_99/ok_5cd.json",
    "data/nord_thanh_pho_us.json", "data/sheet_tt_us/nord_host_city.json",
]
GOP = ["data/kho_kenh_duyet.json"]
# Bai hoc may chinh: luu ban rieng, khong de len bai hoc cua may phu
BAI_HOC_CHINH = ("tasks/lessons.md", "tasks/lessons_may_chinh.md")


def _json(f, mac):
    try:
        with open(f, encoding="utf-8") as t: return json.load(t)
    except (OSError, ValueError): return mac


def may_nay() -> dict:
    m = _json(TEP_MAY, {})
    m.setdefault("ma_may", "M1"); m.setdefault("ten", "Máy chính"); m.setdefault("vai_tro", "chinh")
    return m


def la_may_chinh() -> bool:
    return may_nay()["vai_tro"] == "chinh"


def ds_may(ca_may_nay=False) -> list[dict]:
    ma = may_nay()["ma_may"]
    return [x for x in _json(TEP_CUM, {}).get("may", []) if ca_may_nay or x.get("ma") != ma]


def may_chinh() -> dict | None:
    """May co vai tro chinh trong cum.json (truong 'chinh': true), mac dinh may dau danh sach."""
    ds = ds_may(ca_may_nay=True)
    return next((x for x in ds if x.get("chinh")), ds[0] if ds else None)


TAILSCALE = ipaddress.ip_network("100.64.0.0/10")


def ip_hop_le(ip: str) -> bool:
    """IP duoc noi chuyen voi cum / xem web: mang nha, may nay, hoac Tailscale (100.64.0.0/10)."""
    try: x = ipaddress.ip_address(ip)
    except ValueError: return False
    return x.is_private or x.is_loopback or x in TAILSCALE


def ip_tailscale() -> str | None:
    """IP Tailscale 100.x cua may nay (None neu chua cai / chua dang nhap Tailscale)."""
    exe = shutil.which("tailscale") or r"C:\Program Files\Tailscale\tailscale.exe"
    if os.path.exists(exe):
        try:
            r = subprocess.run([exe, "ip", "-4"], capture_output=True, text=True, timeout=8)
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
    """Ghi lai dia chi MAY NAY trong cum.json (vd vua cai Tailscale). May phu con bao lai may chinh."""
    ip = ip_cum(); ma = may_nay()["ma_may"]; moi = f"{ip}:{CONG}"
    d = _json(TEP_CUM, {}); ds = d.setdefault("may", [])
    x = next((m for m in ds if m.get("ma") == ma), None)
    print(f"Máy này {ma}: IP Tailscale {ip_tailscale() or 'CHƯA CÓ'} | IP mạng nhà {ip_mang_nha()} → dùng {moi}")
    if x and x.get("dia_chi") == moi: print("Đã đúng, không cần đổi."); return 0
    print(f"  cum.json: {x.get('dia_chi') if x else '(chưa có dòng)'} → {moi}")
    if not that: print("(THỬ) thêm --that để ghi."); return 0
    if x: x["dia_chi"] = moi
    else: ds.append({"ma": ma, "dia_chi": moi, **({"chinh": True} if la_may_chinh() else {})})
    json.dump(d, open(TEP_CUM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Đã ghi data/cum.json.")
    mc = may_chinh()
    if not la_may_chinh() and mc:
        try: print("Báo máy chính:", _lay(mc["dia_chi"], f"/api/dang-ky?ma={ma}&cong={CONG}").decode())
        except Exception as loi: print(f"[!] Chưa báo được máy chính ({loi}) → sửa tay dòng {ma} trong data/cum.json máy chính")
    return 0


def _lay(dia_chi: str, duong: str, cho=6) -> bytes:
    with urllib.request.urlopen(f"http://{dia_chi}{duong}", timeout=cho) as r: return r.read()


# ---------- phia may tra loi (web_bang goi) ----------
def kenh_cua_may_nay() -> list[str]:
    """Kenh YouTube dang nam trong lich app may nay (giong kho_kenh.kenh_trong_app, chua cong may khac)."""
    import db_app
    c = db_app.ket_noi(); ra = set()
    for (u,) in c.execute("select youtube_url from profile_schedules where youtube_url is not null and youtube_url != ''"):
        ra.add(u.strip().lower())
    return sorted(ra)


def tong_quan_may_nay() -> dict:
    chi = {}
    try:
        with open(os.path.join(DA, "data", "cong_ty", "chi_so.jsonl"), encoding="utf-8") as f:
            dong = [x for x in f if x.strip()]
        chi = json.loads(dong[-1]) if dong else {}
    except (OSError, ValueError): pass
    return {**may_nay(), "phien_ban_code": phien_ban_code(), "chi_so": chi, "luc": time.strftime("%Y-%m-%d %H:%M")}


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
        h.update(rel.encode()); h.update(open(os.path.join(DA, rel), "rb").read())
    return h.hexdigest()[:10]


def goi_dong_bo() -> bytes:
    """Zip code + tri thuc + skill (chi may chinh phat). Khong co data/lo_*, da_ban, may.json, cum.json, .mcp.json."""
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
        for rel in _tep_code(): z.write(os.path.join(DA, rel), "code/" + rel)
        for rel in TRI_THUC + GOP + [BAI_HOC_CHINH[0]]:
            if os.path.exists(os.path.join(DA, rel)): z.write(os.path.join(DA, rel), "tri_thuc/" + rel)
        for r, _, ds_tep in os.walk(SKILL):
            for t in ds_tep:
                f = os.path.join(r, t); z.write(f, "skill/" + os.path.relpath(f, SKILL).replace("\\", "/"))
        z.writestr("phien_ban.txt", phien_ban_code())
    return b.getvalue()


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
    """May chinh: ghi (hoac cap nhat IP) 1 may phu vao cum.json. Chi nhan ma dang M<so>, IP mang nha/Tailscale (web da loc)."""
    import re
    if not re.fullmatch(r"M\d{1,3}", ma or "") or not str(cong).isdigit(): return "sai ma may (vd M2)"
    d = _json(TEP_CUM, {}); ds = d.setdefault("may", [])
    if not ds: ds.append({"ma": may_nay()["ma_may"], "dia_chi": f"127.0.0.1:{CONG}", "chinh": True})
    x = next((m for m in ds if m.get("ma") == ma), None)
    dia_chi = f"{ip}:{cong}"
    if x and x.get("dia_chi") == dia_chi: return f"{ma} đã có ({dia_chi})"
    if x: x["dia_chi"] = dia_chi
    else: ds.append({"ma": ma, "dia_chi": dia_chi})
    json.dump(d, open(TEP_CUM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return f"đã ghi {ma} = {dia_chi}"


def _gop_duyet(cu: dict, moi: dict) -> dict:
    bo = {**cu.get("bo", {}), **moi.get("bo", {})}
    return {"ok": sorted((set(cu.get("ok", [])) | set(moi.get("ok", []))) - set(bo)), "bo": bo}


def dong_bo(that=False) -> int:
    if la_may_chinh(): print("Đây là MÁY CHÍNH — không lấy code từ máy khác."); return 0
    mc = may_chinh()
    if not mc: print("Chưa có data/cum.json → không biết máy chính ở đâu."); return 1
    try:   # danh sach may: lay ban cua may chinh (co may moi bao danh), giu dong cua may nay
        ds = json.loads(_lay(mc["dia_chi"], "/api/cum")).get("may", [])
        ma = may_nay()["ma_may"]; cu = _json(TEP_CUM, {})
        cua_toi = [x for x in cu.get("may", []) if x.get("ma") == ma]
        moi = {**cu, "may": [x for x in ds if x.get("ma") != ma] + cua_toi}
        if ds and moi != cu:
            print(f"Danh sách máy cập nhật: {[x['ma'] for x in moi['may']]}")
            if that: json.dump(moi, open(TEP_CUM, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    except Exception as loi: print(f"[!] Không lấy được danh sách máy: {loi}")
    try: goi = _lay(mc["dia_chi"], "/api/goi-dong-bo", cho=120)
    except Exception as loi: print(f"Không lấy được gói từ máy chính {mc['dia_chi']}: {loi}"); return 1
    z = zipfile.ZipFile(io.BytesIO(goi))
    pb = z.read("phien_ban.txt").decode()
    doi = []   # (dich tuyet doi, du lieu moi)
    for ten in z.namelist():
        if ten.endswith("/") or ten == "phien_ban.txt": continue
        loai, rel = ten.split("/", 1)
        if loai == "code": dich = os.path.join(DA, rel)
        elif loai == "skill": dich = os.path.join(SKILL, rel)
        elif rel == BAI_HOC_CHINH[0]: dich = os.path.join(DA, BAI_HOC_CHINH[1])
        else: dich = os.path.join(DA, rel)
        moi = z.read(ten)
        if loai == "tri_thuc" and rel in GOP:
            moi = json.dumps(_gop_duyet(_json(dich, {}), json.loads(moi)), ensure_ascii=False, indent=1).encode("utf-8")
        cu = open(dich, "rb").read() if os.path.exists(dich) else None
        if cu != moi: doi.append((dich, moi))
    print(f"Máy chính {mc['dia_chi']} phiên bản {pb} | máy này {phien_ban_code()} | {len(doi)} tệp khác")
    for d, _ in doi[:40]: print("  ~", os.path.relpath(d, DA) if d.startswith(DA) else d)
    if not that or not doi:
        if doi: print("(THỬ) thêm --that để ghi.")
        return 0
    moc = os.path.join(DA, "data", "sao_luu_code", time.strftime("%Y%m%d_%H%M%S"))
    for d, moi in doi:
        if os.path.exists(d):
            sl = os.path.join(moc, os.path.relpath(d, DA) if d.startswith(DA) else os.path.join("_skill", os.path.relpath(d, SKILL)))
            os.makedirs(os.path.dirname(sl), exist_ok=True); shutil.copy2(d, sl)
        os.makedirs(os.path.dirname(d), exist_ok=True)
        tam = d + ".tam"
        open(tam, "wb").write(moi); os.replace(tam, d)
    print(f"Đã ghi {len(doi)} tệp. Bản cũ: {moc}")
    return 0


def main(a):
    if a and a[0] == "dong-bo": return dong_bo("--that" in a)
    if a and a[0] == "dia-chi": return doi_dia_chi("--that" in a)
    if a and a[0] == "kenh":
        k = kenh_may_khac(); print(f"Kênh các máy khác đang dùng: {len(k)}"); return 0
    m = may_nay(); print(f"Máy này: {m['ma_may']} ({m['ten']}, {m['vai_tro']}) | code {phien_ban_code()}")
    for x in tong_quan_ca_cum():
        cs = x.get("chi_so", {})
        if x.get("song"): print(f"  {x.get('ma_may')} {x.get('dia_chi')}: SỐNG | code {x.get('phien_ban_code')} | nick {cs.get('nick_doc', '?')} | bật lịch {cs.get('bat_lich', '?')} | fl {cs.get('tong_fl', '?')}")
        else: print(f"  {x.get('ma_may')} {x.get('dia_chi')}: KHÔNG TRẢ LỜI ({x.get('loi')})")
    return 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
