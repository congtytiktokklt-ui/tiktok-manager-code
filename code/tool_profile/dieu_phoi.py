"""DIEU PHOI TRINH DUYET dung chung cho moi script (01/12/2026).

Thay cho khoa "moi luc chi 1 luot mo profile hang loat" (toan may): truoc khi goi `browser_open`, script
xin CHO theo TAI KHOAN PROXY (acc Nord) cua profile. Luat van giu nguyen (CLAUDE.md / skill):
  - moi tai khoan proxy chi 1 profile mo mot luc (Nord chan ca tai khoan neu mo nhieu);
  - tong trinh duyet mo <= toi_da_trinh_duyet (data/cong_ty/cau_hinh.json, mac dinh 10), tinh ca profile
    nguoi dung mo tay va profile app dang mo (profiles.is_running);
  - gap 407 / "Proxy die" → ca may nghi 15 phut moi mo tiep.
Nho vay nhieu viec (dang nhap, nuoi, soi Studio, an video...) chay SONG SONG tren cac acc Nord khac nhau
thay vi cho nhau ca tieng.

Duoc goi tu dong trong tool_profile/mcp_client.MayChu.goi va scripts/mcp.call khi ten tool la
browser_open / browser_close — script khong can sua. Tat bang bien moi truong DIEU_PHOI=0.
Cho: data/dieu_phoi/cho_*.json (1 file / tai khoan proxy dang co profile mo). Xem: py -X utf8 -m tool_profile.dieu_phoi
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import msvcrt
import os
import re
import sqlite3
import sys
import time
from contextlib import contextmanager
from pathlib import Path

DU_AN = Path(__file__).resolve().parents[1]
GOC = DU_AN / "data" / "dieu_phoi"
TEP_NGHI = GOC / "nghi_den.txt"
NGHI_SAU_407 = 15 * 60
CHO_TOI_DA_MAC_DINH = 45 * 60      # cho cho toi da 45 phut roi bao loi
TUOI_KHONG_CHAY = 180               # cho da 3 phut ma app bao profile khong chay → coi nhu da dong
# 17/12: tien trinh mo bi giet ngang (khong kip browser_close) → trinh duyet MO COI giu cho acc Nord hang gio
# (M2 #514 soi_chi_so_studio 2,7 gio, chan dang nhap nick moi). Chu da chet + giu > 20 phut → tu dong trinh duyet, tra cho.
# Tru viec CO Y de mo cho tien trinh khac / nguoi dung xem (doc_bio --mo, goi tay mcp.py).
TUOI_MO_COI = 20 * 60
VIEC_DE_MO = {"doc_bio.py", "mcp.py"}


class HetCho(RuntimeError):
    """Cho mai khong co cho trong."""


def bat() -> bool:
    return os.environ.get("DIEU_PHOI", "1") != "0"


def _db() -> sqlite3.Connection:
    goc = Path(os.environ.get("APPDATA", "")) / "tiktokmanager"
    d = goc
    f = goc / "datadir.txt"
    if f.exists():
        x = f.read_text(encoding="utf-8-sig").splitlines()[:1]
        x = x[0].strip().strip('"').strip("'") if x else ""
        if x: d = Path(x)
    return sqlite3.connect(f"{(d / 'profiles.db').resolve().as_uri()}?mode=ro", uri=True, timeout=10)


def toi_da() -> int:
    try: return max(1, int(json.loads((DU_AN / "data" / "cong_ty" / "cau_hinh.json").read_text(encoding="utf-8")).get("toi_da_trinh_duyet", 10)))
    except (OSError, ValueError, TypeError): return 10


def _song(pid: int) -> bool:
    k = ctypes.windll.kernel32
    h = k.OpenProcess(0x1000, False, int(pid))   # PROCESS_QUERY_LIMITED_INFORMATION
    if not h: return False
    ma = ctypes.c_ulong()
    ok = k.GetExitCodeProcess(h, ctypes.byref(ma)); k.CloseHandle(h)
    return bool(ok) and ma.value == 259           # STILL_ACTIVE


def khoa_cua(profile: int) -> str:
    """Tai khoan proxy cua profile (acc Nord) → ten cho. Khong proxy → rieng theo profile."""
    try:
        con = _db()
        try: r = con.execute("select proxy_username from profiles where id=?", (int(profile),)).fetchone()
        finally: con.close()
    except (sqlite3.Error, ValueError): r = None
    u = (r[0] if r else "") or ""
    return ("nord_" + hashlib.sha1(u.encode()).hexdigest()[:10]) if u else f"rieng_{profile}"


def _tep_nghi(khoa: str | None = None) -> Path:
    return (GOC / f"nghi_den_{khoa}.txt") if khoa else TEP_NGHI


def _doc_nghi(khoa: str | None = None) -> float:
    """Moc thoi gian nghi (lay max giua nghi toan may va nghi rieng cua acc proxy)."""
    moc = 0.0
    for f in ([TEP_NGHI, _tep_nghi(khoa)] if khoa else [TEP_NGHI]):
        try:
            if f.exists(): moc = max(moc, float(f.read_text(encoding="utf-8").strip()))
        except (OSError, ValueError):
            pass
    return moc


def _dang_chay_va_khoa() -> dict[int, str]:
    """{profile_id: khoa_proxy} cho moi profile dang chay trong DB — 1 cau SQL duy nhat."""
    try:
        con = _db()
        try:
            con.execute("PRAGMA busy_timeout=10000")
            rows = con.execute("select id, proxy_username from profiles where is_running=1 and deleted_at is null").fetchall()
        finally:
            con.close()
        return {int(p): (("nord_" + hashlib.sha1(u.encode()).hexdigest()[:10]) if u else f"rieng_{p}") for p, u in rows}
    except sqlite3.Error:
        return {}


def _dang_chay() -> set[int]:
    return set(_dang_chay_va_khoa())


@contextmanager
def _mutex():
    GOC.mkdir(parents=True, exist_ok=True)
    fd = os.open(GOC / ".mutex", os.O_RDWR | os.O_CREAT)
    try:
        for _ in range(600):
            try: msvcrt.locking(fd, msvcrt.LK_NBLCK, 1); break
            except OSError: time.sleep(0.1)
        else: raise HetCho("khong lay duoc mutex dieu phoi (60 giay)")
        try: yield
        finally:
            os.lseek(fd, 0, 0); msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
    finally: os.close(fd)


def _cac_cho(dang: set[int]) -> dict[str, dict]:
    """Doc cho dang giu, xoa cho chet (tien trinh chu da tat, hoac profile khong chay da > 3 phut). Goi trong mutex."""
    ra = {}
    for f in GOC.glob("cho_*.json"):
        try: x = json.loads(f.read_text(encoding="utf-8"))
        except (OSError, ValueError): x = {}
        chay = x.get("profile") in dang
        # profile con mo → cho van giu (ke ca khi tien trinh mo da thoat, vd doc_bio --mo roi tien trinh khac dung/dong)
        chet = not x or (not chay and (not _song(x.get("pid", 0)) or time.time() - x.get("luc", 0) > TUOI_KHONG_CHAY))
        if chet:
            try: f.unlink()
            except OSError: pass
        else: ra[f.stem[4:]] = x
    return ra


def la_mo_coi(x: dict | None) -> bool:
    """Cho do tien trinh DA CHET giu qua TUOI_MO_COI (profile van mo) — tru viec co y de mo."""
    return bool(x) and x.get("viec") not in VIEC_DE_MO and not _song(x.get("pid", 0)) \
        and time.time() - x.get("luc", 0) > TUOI_MO_COI


def _dong_mo_coi(x: dict) -> None:
    """Dong trinh duyet mo coi (goi tho, khong qua dieu phoi) roi tra cho. Goi NGOAI mutex."""
    p = x.get("profile")
    print(f"[điều phối] #{p} mở mồ côi {int((time.time() - x.get('luc', 0)) // 60)} phút "
          f"({x.get('viec')} pid {x.get('pid')} đã tắt) → đóng trình duyệt, trả chỗ", flush=True)
    try:
        from tool_profile.mcp_client import MayChu
        tep = Path(os.environ.get("APPDATA", "")) / "tiktokmanager" / "mcp-endpoint.json"
        MayChu(tep)._goi_tho("browser_close", {"profiles": [p]}, 60)
    except Exception as exc:
        print(f"[điều phối] đóng #{p} lỗi: {exc}", flush=True)
    tha([p])


def _viec() -> str:
    return os.path.basename(sys.argv[0] or "?")


def giu(profiles, viec: str | None = None, cho_toi_da: float = CHO_TOI_DA_MAC_DINH) -> None:
    """Xin cho cho tung profile truoc browser_open (cho neu dang ban). Profile da giu boi chinh tien trinh nay → qua luon."""
    if not bat(): return
    viec = viec or _viec()
    da_giu: list[int] = []
    try:
        for p in profiles:
            p = int(p); k = khoa_cua(p); bat_dau = time.time(); da_bao = False
            while True:
                ly_do = ""; mo_coi = None
                with _mutex():
                    nghi = _doc_nghi(k)
                    dang_khoa = _dang_chay_va_khoa()
                    dang = set(dang_khoa)
                    cho = _cac_cho(dang)
                    cua_minh = cho.get(k)
                    trong_cho = {c.get("profile") for c in cho.values()}
                    ban_tay = {dang_khoa[x]: x for x in dang - trong_cho}   # profile mo tay / app mo
                    if (cua_minh and cua_minh.get("profile") == p) or (not cua_minh and ban_tay.get(k) == p):
                        (GOC / f"cho_{k}.json").write_text(json.dumps({"pid": os.getpid(), "profile": p, "viec": viec, "luc": time.time()}), encoding="utf-8")
                        return_ok = True
                    elif time.time() < nghi:
                        return_ok, ly_do = False, f"acc {k} đang nghỉ sau lỗi 407 tới {time.strftime('%H:%M', time.localtime(nghi))}"
                    elif cua_minh:
                        return_ok, ly_do = False, f"acc proxy đang bận ({cua_minh.get('viec')} mở #{cua_minh.get('profile')})"
                        if la_mo_coi(cua_minh): mo_coi = cua_minh
                    elif k in ban_tay:
                        return_ok, ly_do = False, f"acc proxy đang bận (#{ban_tay[k]} đang mở ngoài điều phối)"
                    else:
                        so_mo = len(cho) + len(dang - trong_cho)
                        if so_mo < toi_da():
                            (GOC / f"cho_{k}.json").write_text(json.dumps({"pid": os.getpid(), "profile": p, "viec": viec, "luc": time.time()}), encoding="utf-8")
                            return_ok = True
                        else: return_ok, ly_do = False, f"đã mở {so_mo}/{toi_da()} trình duyệt"
                if return_ok:
                    da_giu.append(p)
                    break
                if mo_coi:
                    _dong_mo_coi(mo_coi); continue
                if time.time() - bat_dau > cho_toi_da: raise HetCho(f"#{p}: chờ {int(cho_toi_da // 60)} phút vẫn không có chỗ ({ly_do})")
                if not da_bao: print(f"[điều phối] #{p} chờ chỗ: {ly_do}", flush=True); da_bao = True
                time.sleep(5)
    except Exception:
        if da_giu: tha(da_giu)
        raise


def tha(profiles) -> None:
    """Tra cho sau browser_close / dong em."""
    if not bat(): return
    ps = {int(p) for p in profiles}
    with _mutex():
        for f in GOC.glob("cho_*.json"):
            try: x = json.loads(f.read_text(encoding="utf-8"))
            except (OSError, ValueError): continue
            if x.get("profile") in ps:   # dong profile nao thi tra cho cua profile do (ai mo cung vay)
                try: f.unlink()
                except OSError: pass


def bao_407(profile=None, khoa: str | None = None) -> None:
    """Gap 407 / Proxy die → nghi 15 phut theo acc Nord (hoac toan may neu khong ro profile)."""
    GOC.mkdir(parents=True, exist_ok=True)
    k = khoa or (khoa_cua(profile) if profile is not None else None)
    _tep_nghi(k).write_text(str(time.time() + NGHI_SAU_407), encoding="utf-8")
    nhan = f"acc {k}" if k else "toàn máy"
    print(f"[điều phối] Gặp lỗi proxy 407 → {nhan} nghỉ mở profile 15 phút", flush=True)


def cho_het_nghi(viec: str = "", profile=None) -> None:
    """16/12: lenh qua proxy (proxy_refresh, schedule_trigger, post_video) cho het 15 phut nghi sau 407 roi moi goi."""
    if not bat(): return
    k = khoa_cua(profile) if profile is not None else None
    nghi = _doc_nghi(k)
    con = nghi - time.time()
    if con > 0:
        nhan = f"acc {k}" if k else "máy"
        print(f"[điều phối] {viec}: {nhan} đang nghỉ sau lỗi 407 tới {time.strftime('%H:%M', time.localtime(nghi))} → chờ {int(con // 60) + 1} phút", flush=True)
        time.sleep(min(con, NGHI_SAU_407) + 1)


def la_loi_407(chu: str) -> bool:
    """Chi bat loi proxy that (bai hoc 01/12: '407' tran trong so view/cong/id lam dung nham)."""
    c = chu or ""
    return "stream has been aborted" in c or "Proxy die" in c or bool(re.search(r"(?i)(proxy|http|status).{0,30}(?<![0-9])407(?![0-9])", c))


def profiles_trong(tham_so: dict) -> list:
    v = tham_so.get("profiles", tham_so.get("profile"))
    if v is None: return []
    return [x for x in (v if isinstance(v, list) else [v]) if str(x).isdigit()]


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with _mutex():
        dang = _dang_chay(); cho = _cac_cho(dang)
    print(f"Tối đa {toi_da()} trình duyệt | app báo đang chạy: {sorted(dang)}")
    for k, x in cho.items():
        print(f"  {k}: #{x['profile']} — {x['viec']} (pid {x['pid']}, {int(time.time() - x['luc'])} giây)"
              + (" — MỒ CÔI, lượt mở sau sẽ tự đóng" if la_mo_coi(x) else ""))
    for f in sorted(GOC.glob("nghi_den*.txt")):
        try:
            moc = float(f.read_text(encoding="utf-8").strip())
            if moc > time.time(): print("ĐANG NGHỈ sau 407:", f.stem, "tới", time.strftime("%H:%M", time.localtime(moc)))
        except (OSError, ValueError): pass
