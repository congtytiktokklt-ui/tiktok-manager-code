"""Phase 2: cùng profile, mở web và đăng nhập bằng Hotmail.

Mã 6 số lấy trong Outlook của chính profile. Mật khẩu không ghi vào nhật ký.
Xong việc thì trình duyệt vẫn mở.
"""

from __future__ import annotations

import json
import time
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlparse, urlunparse

from tool_profile.laya_nhan import NhanLaya
from tool_profile.mcp_client import LoiMayChu, MayChu, la_loi_proxy
from tool_profile.nhan_trang import Trang
from tool_profile.nhan_trang_p2 import (
    CAU_HOI,
    cach_xu_ly_chan,
    ghep_nhan,
    la_chan_dang_nhap,
    ly_do_loi,
    ma_moi,
    phan_loai,
    tach_ma_tiktok,
)

TRANG_HOP_THU = "https://outlook.live.com/mail/0/?culture=en-us"
CHO_MAIL_GIAY = 150
# Proxy chậm: mỗi file script Outlook có thể mất 90–110 giây.
CHO_OUTLOOK_GIAY = 120
CHO_TRANG_GIAY = 480
LOI_OUTLOOK_CHAM = f"Outlook không tải xong sau {CHO_OUTLOOK_GIAY} giây. Proxy quá chậm, nên đổi proxy cho profile này."

_JS_TRANG = """(() => {
  const chuan = (s) => (s || '').replace(/\\u2019/g, "'").replace(/\\u2018/g, "'");
  const moc = ["Verify it's really you", "Verify identity", "Save password?", "Choose how ads are shown"];
  const ung = [...document.querySelectorAll('div')].filter(e => {
    const t = chuan(e.innerText || '');
    return t.length > 20 && t.length < 1200 && moc.some(m => t.includes(m));
  });
  ung.sort((a, b) => chuan(a.innerText).length - chuan(b.innerText).length);
  const chinh = ung.length ? chuan(ung[0].innerText) : chuan((document.body && document.body.innerText) || '');
  return {
    url: location.href,
    title: document.title,
    text: chinh.slice(0, 2500),
    ids: [...document.querySelectorAll('input,button')].map(e => e.id).filter(Boolean)
  };
})()"""

_JS_O_TEN = """(() => {
  const o = document.querySelector('input[name="username"]')
    || [...document.querySelectorAll('input')].find(e => /email or username/i.test((e.placeholder || '') + ' ' + (e.getAttribute('aria-label') || '')));
  if (!o) return {ok:false};
  o.id = 'oTenPhase2';
  o.focus();
  return {ok:true, sel:'#oTenPhase2'};
})()"""

_JS_O_MK = """(() => {
  const o = document.querySelector('input[type="password"]');
  if (!o) return {ok:false};
  o.id = 'oMkPhase2';
  o.focus();
  return {ok:true, sel:'#oMkPhase2'};
})()"""

_JS_O_MA = """(() => {
  const o = [...document.querySelectorAll('input')].find(e => /6-digit|code/i.test((e.placeholder || '') + ' ' + (e.getAttribute('aria-label') || '')));
  if (!o) return {ok:false};
  o.id = 'oMaPhase2';
  o.focus();
  return {ok:true, sel:'#oMaPhase2'};
})()"""

_JS_EMAIL = """(() => {
  const ds = [...document.querySelectorAll('div,button,a,[role=button]')]
    .filter(e => {
      const t = (e.innerText || '').replace(/\\s+/g, ' ').trim();
      return /^Email\\b/.test(t) && t.includes('@') && t.length < 80;
    });
  if (!ds.length) return {ok:false};
  ds.sort((a, b) => a.innerText.length - b.innerText.length);
  ds[0].id = 'nutEmailP2';
  return {ok:true, sel:'#nutEmailP2'};
})()"""

_JS_GENERIC = """(() => {
  const khoi = [...document.querySelectorAll('div')].find(e => {
    const t = e.innerText || '';
    return t.includes('Generic ads') && t.includes('Select') && t.length < 280;
  });
  if (!khoi) return {ok:false};
  const nut = [...khoi.querySelectorAll('button,div,[role=button],span')].find(e => (e.innerText || '').trim() === 'Select');
  if (!nut) return {ok:false};
  nut.click();
  return {ok:true};
})()"""

# 01/12: 11 nick "Outlook chưa có thư mã mới" — cả trang chỉ có đúng 1 mã cũ, trong khi đầu hộp thư Focused hiện nhóm
# "Other Emails — TikTok" → thư mã mới bị Outlook xếp vào tab Other. Bấm tab theo tên để đọc cả Other rồi quay lại Focused.
_JS_TAB_HOP_THU = """((ten) => {
  const ds = [...document.querySelectorAll('[role=tab],button,[role=button]')]
    .filter(e => (e.innerText || e.getAttribute('aria-label') || '').trim().replace(/\\s+/g, ' ').startsWith(ten));
  if (!ds.length) return {ok:false};
  ds.sort((a, b) => (a.innerText || '').length - (b.innerText || '').length);
  ds[0].click();
  return {ok:true};
})"""

# Mã của từng dòng thư trong danh sách Outlook (không lấy khung đọc): đếm được thư mới mang đúng mã cũ.
_JS_DONG_MA = """(() => [...document.querySelectorAll('[role=option]')]
  .map(e => ((e.innerText || '').match(/(\\d{6}) is your 6-digit code/i) || [])[1])
  .filter(Boolean))()"""

_JS_MO_THU = """(() => {
  const ds = [...document.querySelectorAll('[role=option],[role=listitem],div')];
  const dong = ds.find(e => {
    const t = e.innerText || '';
    return t.includes('TikTok') && t.includes('6-digit code') && t.length < 400;
  });
  if (!dong) return {ok:false};
  dong.click();
  return {ok:true};
})()"""


@dataclass
class KetQua:
    profile_id: int
    email: str
    ok: bool
    chu: str
    anh: str = ""
    proxy_chet: bool = False


@dataclass
class _TienDo:
    ma_cu: set[str] = field(default_factory=set)
    dong_cu: Counter | None = None
    da_chup_thu: bool = False
    ma: str = ""
    da_reload: bool = False
    da_gui_sau_reload: bool = False
    chua_co_phien: int = 0
    # 19/12: doc ma TikTok bang token mail (IMAP) thay vi mo Outlook web: ham(sau_epoch) -> ma | None. None = cach cu.
    doc_ma: object = None
    t_gui: float = 0.0


def dang_nhap_web(
    may: MayChu,
    profile_id: int,
    email: str,
    mat_khau: str,
    url: str,
    thu_muc_log: Path,
    laya: NhanLaya | None = None,
    doc_ma=None,
) -> KetQua:
    thu_muc_log.mkdir(parents=True, exist_ok=True)
    nhat = _NhatKy(thu_muc_log / f"profile-{profile_id}.log")
    # O "Email or username": chay.py dua USERNAME TikTok vao day neu co (07/12, email bi chan "Maximum attempts").
    mail = email.strip()
    if not mat_khau:
        nhat.ghi("Thiếu mật khẩu")
        return KetQua(profile_id, email, False, "Thiếu mật khẩu. Thêm cột mat_khau vào file danh sách.")
    if not url.startswith("http"):
        nhat.ghi("Thiếu địa chỉ web")
        return KetQua(profile_id, email, False, "Chưa có địa chỉ web.")
    url = _ep_tieng_anh(url)
    nhat.ghi(f"Profile {profile_id} · đăng nhập {mail}")
    try:
        _mo_trang(may, profile_id, url, nhat)
        chu = _vong_trang(may, profile_id, mail, mat_khau, url, nhat, laya, doc_ma)
    except (LoiMayChu, TimeoutError, RuntimeError) as exc:
        chu_loi = str(exc).replace(mat_khau, "***") if mat_khau else str(exc)
        anh = _chup_loi(may, profile_id, thu_muc_log)
        nhat.ghi(f"Lỗi: {chu_loi}")
        if anh:
            nhat.ghi(f"Ảnh: {anh}")
        return KetQua(profile_id, email, False, chu_loi, str(anh or ""), la_loi_proxy(chu_loi))
    nhat.ghi(chu)
    return KetQua(profile_id, email, True, chu)


def _mo_trang(may: MayChu, profile_id: int, url: str, nhat: _NhatKy) -> None:
    nhat.ghi("Mở profile")
    if _dang_mo(may, profile_id):
        # Phase 1 vừa mở sẵn. Gọi browser_open lại thì app vẫn kiểm proxy thêm một lần,
        # mà Nord chặn cả tài khoản sau ~25 lần kiểm liền (lượt 137–236, 12/10).
        nhat.ghi("Profile đang mở, dùng tiếp")
    else:
        mo = may.json_tool("browser_open", {"profiles": [profile_id], "startUrl": url}, timeout=120)
        if isinstance(mo, dict):
            for dong in mo.get("results") or []:
                if dong.get("id") == profile_id and dong.get("ok") is False:
                    loi = str(dong.get("error") or "")
                    if "already running" in loi.lower():
                        nhat.ghi("Profile đang mở, dùng tiếp")
                        continue
                    raise RuntimeError(loi or "Không mở được profile")
    time.sleep(2)
    trang = _doc_trang(may, profile_id)
    host = _mau_host(url)
    if any(mot in (trang.url or "").lower() for mot in host) and phan_loai(trang) not in ("chua_ro", "dang_chuyen", "hop_thu"):
        nhat.ghi("Đang ở web, dùng tiếp trang hiện tại")
        return
    _goto(may, profile_id, url)


def _vong_trang(
    may: MayChu,
    profile_id: int,
    mail: str,
    mat_khau: str,
    url: str,
    nhat: _NhatKy,
    laya: NhanLaya | None,
    doc_ma=None,
) -> str:
    host = _mau_host(url)
    han = time.time() + CHO_TRANG_GIAY
    tien = _TienDo(doc_ma=doc_ma)
    lap = {"loai": "", "so": 0}
    while time.time() < han:
        _roi_outlook_neu_can(may, profile_id, host)
        trang = _doc_trang(may, profile_id)
        loai, ghi_laya = _nhan(trang, laya)
        if loai != lap["loai"]:
            dong = f"Trang: {loai} · {trang.title}"
            if ghi_laya:
                dong += f" · {ghi_laya}"
            nhat.ghi(dong)
            lap = {"loai": loai, "so": 0}
        else:
            lap["so"] += 1
        if loai == "xong":
            if _phien_tiktok(may, profile_id) is not False:
                return "Đã đăng nhập. Giữ profile mở."
            tien.chua_co_phien += 1
            if tien.chua_co_phien > 2:
                raise RuntimeError("Vào trang chủ TikTok nhưng chưa đăng nhập (TikTok không nhận phiên).")
            nhat.ghi("Trang chủ TikTok nhưng chưa đăng nhập, mở trang đăng nhập")
            _goto(may, profile_id, url)
            continue
        if la_chan_dang_nhap(trang):
            cach = cach_xu_ly_chan(tien.da_reload, tien.da_gui_sau_reload)
            if cach == "dung":
                raise RuntimeError(ly_do_loi(trang))
            if cach == "reload":
                tien.da_reload = True
                nhat.ghi("Quá số lần đăng nhập, tải lại rồi đăng nhập thêm một lần")
                _goto(may, profile_id, url)
                continue
            loai = "dien_mail"
        elif loai == "loi":
            raise RuntimeError(ly_do_loi(trang))
        if loai == "hop_thu":
            _roi_outlook_neu_can(may, profile_id, host)
            _goto(may, profile_id, url)
            continue
        if loai == "dang_chuyen":
            if lap["so"] > 25:
                raise TimeoutError("Trang đứng ở bước chuyển.")
            time.sleep(1)
            continue
        if loai == "chua_ro":
            if lap["so"] >= 3:
                raise TimeoutError(f"Không nhận ra trang: {trang.title}")
            time.sleep(1)
            continue
        if lap["so"] >= 3:
            raise TimeoutError(f"Kẹt ở bước {loai}.")
        try:
            _lam(may, profile_id, loai, mail, mat_khau, host, nhat, tien)
        except RuntimeError as exc:
            nhat.ghi(str(exc))
        _cho_doi(may, profile_id, loai, laya)
    raise TimeoutError("Hết giờ mà chưa đăng nhập xong.")


def _lam(
    may: MayChu,
    profile_id: int,
    loai: str,
    mail: str,
    mat_khau: str,
    host: tuple[str, ...],
    nhat: _NhatKy,
    tien: _TienDo,
) -> None:
    if loai == "chon_cach":
        nhat.ghi("Chọn đăng nhập bằng phone / email / username")
        _bam_chu(may, profile_id, "Use phone / email / username")
    elif loai == "dang_nhap_sdt":
        nhat.ghi("Chuyển sang email hoặc username")
        _bam_chu(may, profile_id, "Log in with email or username")
    elif loai == "dien_mail":
        tien.ma = ""
        if tien.da_reload:
            tien.da_gui_sau_reload = True
        nhat.ghi("Điền Hotmail và mật khẩu")
        _dien_o(may, profile_id, _JS_O_TEN, mail, "Không thấy ô email hoặc username")
        _dien_o(may, profile_id, _JS_O_MK, mat_khau, "Không thấy ô mật khẩu")
        _bam_dang_nhap(may, profile_id)
    elif loai == "xac_thuc_cach" and tien.doc_ma:
        # 19/12: co token mail → khong can chup ma cu trong Outlook web; loc thu theo gio gui
        tien.ma = ""
        tien.t_gui = time.time()
        tien.da_chup_thu = True
        nhat.ghi("Chọn nhận mã qua Email (sẽ đọc thư bằng token, không mở Outlook)")
        _eval_ok(may, profile_id, _JS_EMAIL, "Không thấy cách xác minh Email")
    elif loai == "xac_thuc_cach":
        tien.ma = ""
        tien.ma_cu, tien.dong_cu = _chup_ma_cu(may, profile_id, host, nhat)
        tien.da_chup_thu = True
        nhat.ghi("Chọn nhận mã qua Email")
        _eval_ok(may, profile_id, _JS_EMAIL, "Không thấy cách xác minh Email")
    elif loai == "nhap_ma":
        if not tien.ma and tien.doc_ma:
            nhat.ghi("Chờ thư mã TikTok (đọc bằng token)")
            try:
                ma = tien.doc_ma(tien.t_gui or time.time() - 120)
            except Exception as exc:  # noqa: BLE001 — token hong → quay ve doc Outlook web
                ma = None
                nhat.ghi(f"Token mail lỗi: {str(exc)[:120]}")
            if ma:
                tien.ma = ma
                nhat.ghi("Đã lấy mã (token)")
            else:
                nhat.ghi("Token chưa thấy thư mã → đọc Outlook web như cũ")
                tien.doc_ma = None
                tien.da_chup_thu = False
        if not tien.da_chup_thu:
            tien.ma_cu, tien.dong_cu = _chup_ma_cu(may, profile_id, host, nhat)
            tien.da_chup_thu = True
        if not tien.ma:
            tien.ma = _lay_ma(may, profile_id, host, nhat, tien.ma_cu, tien.dong_cu)
        nhat.ghi("Nhập mã")
        _dien_o(may, profile_id, _JS_O_MA, tien.ma, "Không thấy ô nhập mã")
        _bam_chu(may, profile_id, "Next")
    elif loai == "luu_mat_khau":
        nhat.ghi("Bỏ qua lưu mật khẩu")
        if not _bam_neu(may, profile_id, "Never", "No thanks"):
            try:
                may.goi(
                    "browser_call",
                    {"profile": profile_id, "method": "keypress", "args": ["Escape"]},
                    timeout=20,
                )
            except LoiMayChu:
                nhat.ghi("Không tắt được hộp lưu mật khẩu")
    elif loai == "quang_cao":
        nhat.ghi("Chọn Generic ads")
        _eval_ok(may, profile_id, _JS_GENERIC, "Không thấy nút Select của Generic ads")


def _nhan(trang: Trang, bo: NhanLaya | None) -> tuple[str, str]:
    luat = phan_loai(trang)
    if bo is None or not bo.san_sang:
        return luat, ""
    lua, tin = bo.hoi(trang, CAU_HOI, "phase2")
    chot = ghep_nhan(luat, lua, tin, trang)
    if not lua:
        ghi = "Laya: không rõ"
    else:
        ghi = f"Laya: {lua} ({tin:.2f})"
        if chot != lua:
            ghi += f", dùng {chot}"
    return chot, ghi


def _dien_o(may: MayChu, profile_id: int, script: str, chu: str, loi: str) -> None:
    ket = may.eval_js(profile_id, script)
    if not isinstance(ket, dict) or not ket.get("ok") or not ket.get("sel"):
        raise RuntimeError(loi)
    may.goi(
        "browser_call",
        {"profile": profile_id, "method": "fill", "args": [str(ket["sel"]), chu]},
        timeout=30,
    )


def _bam_dang_nhap(may: MayChu, profile_id: int) -> None:
    try:
        may.goi("browser_click", {"profile": profile_id, "selector": "button[data-e2e='login-button']"})
    except LoiMayChu:
        _bam_chu(may, profile_id, "Log in")


def _chup_ma_cu(may: MayChu, profile_id: int, host: tuple[str, ...], nhat: _NhatKy) -> tuple[set[str], Counter | None]:
    """Mã cũ (giá trị) + số dòng thư mỗi mã. Có mã cũ mà chưa đọc được dòng thư nào thì trả None cho phần đếm
    (danh sách chưa hiện hết, đếm sai sẽ nhận nhầm mã cũ là mới)."""
    tab = _tab_web(_ds_tab(may, profile_id), host)
    _sang_outlook(may, profile_id, tai_lai=True)
    # Chưa đọc được hộp thư thì không biết mã nào là cũ, nên dừng trước khi bấm gửi mã.
    if not _cho_hop_thu(may, profile_id, nhat):
        raise TimeoutError(LOI_OUTLOOK_CHAM)
    ma = set(tach_ma_tiktok(_doc_trang(may, profile_id).text))
    dong = _doc_dong_ma(may, profile_id)
    for _ in range(3):
        if dong or not ma:
            break
        time.sleep(1)
        dong = _doc_dong_ma(may, profile_id)
    dong_cu = Counter(dong) if (dong or not ma) and dong is not None else None
    ma |= set(dong or [])
    nhat.ghi(f"Outlook đang có {len(ma)} mã cũ" + (f", {len(dong)} dòng thư mã" if dong else ""))
    if tab is not None:
        may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab]})
    return ma, dong_cu


def _doc_dong_ma(may: MayChu, profile_id: int) -> list[str] | None:
    try:
        ds = may.eval_js(profile_id, _JS_DONG_MA)
    except LoiMayChu:
        return None
    return [str(x) for x in ds] if isinstance(ds, list) else None


def _lay_ma(
    may: MayChu, profile_id: int, host: tuple[str, ...], nhat: _NhatKy, da_co: set[str], dong_cu: Counter | None = None
) -> str:
    nhat.ghi("Chờ mã mới trong Outlook")
    tab = _tab_web(_ds_tab(may, profile_id), host)
    _sang_outlook(may, profile_id, tai_lai=False)
    han = time.time() + CHO_MAIL_GIAY
    # Chỉ tải lại khi hộp thư đã hiện một lúc. Tải lại lúc Outlook còn đang tải sẽ cắt ngang
    # các file script, proxy chậm thì Outlook không bao giờ tải xong.
    hien_tu: float | None = None
    da_tai = False
    lan_xem_other = time.time()
    while time.time() < han:
        trang = _doc_trang(may, profile_id)
        ma = ma_moi(trang.text, da_co, _doc_dong_ma(may, profile_id) if dong_cu is not None else None, dong_cu)
        if ma:
            nhat.ghi("Đã lấy mã" + (" (TikTok gửi lại đúng mã cũ)" if ma in da_co else ""))
            if tab is not None:
                may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab]})
            return ma
        da_tai = _hop_thu_da_tai(trang.text)
        if da_tai and time.time() - lan_xem_other > 12:   # 01/12: xem cả tab Other (chỉ so giá trị mã, không đếm dòng)
            lan_xem_other = time.time()
            ma = _xem_tab_other(may, profile_id, da_co)
            if ma:
                nhat.ghi("Đã lấy mã ở tab Other")
                if tab is not None:
                    may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab]})
                return ma
        if not da_tai:
            hien_tu = None
            _tat_banner_cookie(may, profile_id)
        elif hien_tu is None:
            hien_tu = time.time()
        elif time.time() - hien_tu > 30:
            may.eval_js(profile_id, _JS_MO_THU)
            _sang_outlook(may, profile_id, tai_lai=True)
            hien_tu = None
        time.sleep(2)
    if not da_tai:
        raise TimeoutError(LOI_OUTLOOK_CHAM)
    _ghi_chan_doan(may, profile_id, nhat, trang.text)
    raise TimeoutError("Outlook chưa có thư mã mới.")


def _xem_tab_other(may: MayChu, profile_id: int, da_co: set[str]) -> str | None:
    """Bấm tab Other, đọc mã mới (chỉ mã CHƯA có lúc chụp), rồi bấm lại Focused. Không có tab Other → None."""
    try:
        if not (may.eval_js(profile_id, f"{_JS_TAB_HOP_THU}('Other')") or {}).get("ok"):
            return None
        time.sleep(3)
        trang = _doc_trang(may, profile_id)
        toan = may.eval_js(profile_id, "(() => (document.body && document.body.innerText) || '')()")
        ma = ma_moi(trang.text + "\n" + (toan if isinstance(toan, str) else ""), da_co, _doc_dong_ma(may, profile_id), None)
        may.eval_js(profile_id, f"{_JS_TAB_HOP_THU}('Focused')")
        time.sleep(1)
        return ma
    except LoiMayChu:
        return None


def _ghi_chan_doan(may: MayChu, profile_id: int, nhat: _NhatKy, chu: str) -> None:
    """Thư mã có trên màn hình mà tool không thấy (250, 324 ngày 15/10): ghi tab và chữ đã đọc để tìm lý do."""
    try:
        tabs = _ds_tab(may, profile_id)
        nhat.ghi("Tab: " + " | ".join(
            f"{tab.get('index')}{'*' if tab.get('active') else ''} {str(tab.get('url') or '')[:70]}" for tab in tabs
        ))
        toan = may.eval_js(profile_id, "(() => (document.body && document.body.innerText) || '')()")
    except LoiMayChu as exc:
        nhat.ghi(f"Không đọc được tab/trang để chẩn đoán: {exc}")
        return
    toan = toan if isinstance(toan, str) else ""
    nhat.ghi(f"Tool đọc {len(chu)} ký tự: {' '.join(chu.split())[:300]}")
    nhat.ghi(f"Cả trang {len(toan)} ký tự, mã trong cả trang: {tach_ma_tiktok(toan)}")


def _sang_outlook(may: MayChu, profile_id: int, tai_lai: bool) -> None:
    tab = _tim_tab(_ds_tab(may, profile_id), ("outlook.live.com",))
    if tab is None:
        may.goi("browser_call", {"profile": profile_id, "method": "newTab", "args": [TRANG_HOP_THU]}, timeout=40)
        return
    may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab]})
    if tai_lai:
        _goto(may, profile_id, TRANG_HOP_THU)


def _cho_hop_thu(may: MayChu, profile_id: int, nhat: _NhatKy | None = None) -> bool:
    han = time.time() + CHO_OUTLOOK_GIAY
    da_bam_dong_y = False
    while time.time() < han:
        if _hop_thu_da_tai(_doc_trang(may, profile_id).text):
            return True
        if _tat_banner_cookie(may, profile_id) and not da_bam_dong_y:
            da_bam_dong_y = True
            if nhat is not None:
                nhat.ghi("Outlook hiện hộp đồng ý cookie, đã bấm Accept all")
        time.sleep(1)
    return False


def _hop_thu_da_tai(chu: str) -> bool:
    """Màn hình logo lúc Outlook đang tải không có các chữ này."""
    return any(moc in chu for moc in ("Inbox", "New mail", "Hộp thư đến"))


# Outlook thỉnh thoảng bật hộp "We and our ... partners process data" (đồng ý cookie) che hộp thư;
# tải lại không mất, phải bấm "Accept all" mới vào được (lỗi khách 26/11). Tự bấm giúp.
_JS_DONG_Y_COOKIE = """(() => {
  const q = document.querySelector(
    '#wcpConsentBannerAcceptButton,#onetrust-accept-btn-handler,'
    + 'button[title="Accept all"],button[aria-label="Accept all"]');
  if (q) { q.click(); return true; }
  const nhan = ['accept all', 'allow all', 'i accept', 'chấp nhận tất cả', 'đồng ý tất cả'];
  const nut = [...document.querySelectorAll('button,[role=button],a,input[type=submit],input[type=button]')]
    .find(e => nhan.includes(((e.innerText || e.value || '').replace(/\\s+/g, ' ').trim().toLowerCase())));
  if (nut) { nut.click(); return true; }
  return false;
})()"""


def _tat_banner_cookie(may: MayChu, profile_id: int) -> bool:
    """Bấm 'Accept all' cho hộp đồng ý cookie của Outlook nếu đang hiện. True nếu vừa bấm."""
    try:
        return may.eval_js(profile_id, _JS_DONG_Y_COOKIE) is True
    except LoiMayChu:
        return False


def _roi_outlook_neu_can(may: MayChu, profile_id: int, host: tuple[str, ...]) -> None:
    tabs = _ds_tab(may, profile_id)
    dang_xem = next((tab for tab in tabs if tab.get("active")), None)
    if not dang_xem or "outlook.live.com" not in str(dang_xem.get("url") or ""):
        return
    tab = _tab_web(tabs, host)
    if tab is not None:
        may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab]})


def _eval_ok(may: MayChu, profile_id: int, script: str, loi: str) -> None:
    ket = may.eval_js(profile_id, script)
    if not isinstance(ket, dict) or not ket.get("ok"):
        raise RuntimeError(loi)
    if ket.get("sel"):
        may.goi("browser_click", {"profile": profile_id, "selector": str(ket["sel"])})


def _bam_neu(may: MayChu, profile_id: int, *nhan: str) -> bool:
    for mot in nhan:
        try:
            _bam_chu(may, profile_id, mot)
            return True
        except RuntimeError:
            continue
    return False


def _bam_chu(may: MayChu, profile_id: int, nhan: str) -> None:
    """Bấm phần tử đúng chữ. Ưu tiên nút thật, rồi click bằng trình duyệt."""
    script = (
        "(() => {"
        f" const nhan = {json.dumps(nhan)};"
        " const ds = [...document.querySelectorAll('button,a,input[type=submit],[role=\"button\"],[role=\"link\"],[data-e2e],div,span')]"
        "   .filter(e => {"
        "     const t = ((e.innerText || e.value || '').replace(/\\s+/g, ' ').trim());"
        "     return t === nhan || (t.endsWith(nhan) && t.length < nhan.length + 8);"
        "   });"
        " if (!ds.length) return {ok:false};"
        " const diem = (e) => {"
        "   let d = 0;"
        "   if (e.getAttribute('data-e2e')) d += 4;"
        "   const role = e.getAttribute('role') || '';"
        "   if (role === 'link' || role === 'button') d += 3;"
        "   if (e.tagName === 'BUTTON' || e.tagName === 'A' || e.type === 'submit') d += 2;"
        "   const r = e.getBoundingClientRect();"
        "   if (r.width > 20 && r.height > 10) d += 1;"
        "   return d;"
        " };"
        " ds.sort((a, b) => diem(b) - diem(a));"
        " ds[0].id = 'nutPhase2';"
        " return {ok:true, sel:'#nutPhase2'};"
        "})()"
    )
    ket = may.eval_js(profile_id, script)
    if not isinstance(ket, dict) or not ket.get("ok") or not ket.get("sel"):
        raise RuntimeError(f"Không thấy nút {nhan}")
    may.goi("browser_click", {"profile": profile_id, "selector": str(ket["sel"])})


def _cho_doi(may: MayChu, profile_id: int, loai_cu: str, laya: NhanLaya | None) -> None:
    han = time.time() + 20
    while time.time() < han:
        time.sleep(1)
        if _nhan(_doc_trang(may, profile_id), laya)[0] != loai_cu:
            return


_JS_PHIEN = """(() => {
  try {
    const x = new XMLHttpRequest();
    x.open('GET', '/passport/web/account/info/?aid=1459', false);
    x.withCredentials = true;
    x.send();
    const j = JSON.parse(x.responseText);
    return {ok: true, ten: (j.data && j.data.username) || ''};
  } catch (e) {
    return {ok: false};
  }
})()"""


def _phien_tiktok(may: MayChu, profile_id: int) -> bool | None:
    """TikTok có nhận phiên đăng nhập không; None khi không hỏi được.

    Không dựa vào chữ trên trang: /foryou mở được cả khi chưa đăng nhập (profile 109, 10/10).
    """
    try:
        kq = may.eval_js(profile_id, _JS_PHIEN)
    except LoiMayChu:
        return None
    if not isinstance(kq, dict) or not kq.get("ok"):
        return None
    return bool(kq.get("ten"))


def _dang_mo(may: MayChu, profile_id: int) -> bool:
    """Profile đang chạy chưa. Hỏi không được thì coi như chưa mở (để browser_open lo)."""
    try:
        thong_tin = may.json_tool("profiles_get", {"profile": profile_id}, timeout=30)
    except LoiMayChu:
        return False
    return bool(isinstance(thong_tin, dict) and thong_tin.get("running"))


def _goto(may: MayChu, profile_id: int, url: str) -> None:
    may.goi(
        "browser_goto",
        {"profile": profile_id, "url": url, "waitUntil": "domcontentloaded"},
        timeout=60,
    )


def _doc_trang(may: MayChu, profile_id: int) -> Trang:
    loi: LoiMayChu | None = None
    for _ in range(3):
        try:
            gia_tri = may.eval_js(profile_id, _JS_TRANG) or {}
            if not isinstance(gia_tri, dict):
                gia_tri = {}
            return Trang(
                url=str(gia_tri.get("url") or ""),
                title=str(gia_tri.get("title") or ""),
                text=str(gia_tri.get("text") or ""),
                ids=set(gia_tri.get("ids") or []),
            )
        except LoiMayChu as exc:
            loi = exc
            time.sleep(1)
    assert loi is not None
    raise loi


def _ds_tab(may: MayChu, profile_id: int) -> list[dict]:
    raw = may.json_tool("browser_call", {"profile": profile_id, "method": "listTabs", "args": []})
    if isinstance(raw, dict):
        raw = raw.get("result") or raw.get("tabs") or []
    if not isinstance(raw, list):
        return []
    return [tab for tab in raw if isinstance(tab, dict)]


def _tim_tab(tabs: list[dict], mau: tuple[str, ...]) -> int | None:
    for tab in tabs:
        url = str(tab.get("url") or "")
        if any(mot in url for mot in mau):
            return int(tab["index"])
    return None


def _tab_web(tabs: list[dict], host: tuple[str, ...]) -> int | None:
    for tab in tabs:
        if tab.get("active") and _la_web(tab, host):
            return int(tab["index"])
    for tab in reversed(tabs):
        if _la_web(tab, host):
            return int(tab["index"])
    return None


def _la_web(tab: dict, host: tuple[str, ...]) -> bool:
    return any(mot in str(tab.get("url") or "") for mot in host)


def _ep_tieng_anh(url: str) -> str:
    """Profile để ngôn ngữ khác thì nút TikTok không còn chữ tiếng Anh."""
    tach = urlparse(url)
    if "tiktok.com" not in tach.netloc.lower():
        return url
    cap = [(k, v) for k, v in parse_qsl(tach.query, keep_blank_values=True) if k != "lang"]
    cap.append(("lang", "en"))
    return urlunparse(tach._replace(query=urlencode(cap)))


def _mau_host(url: str) -> tuple[str, ...]:
    host = urlparse(url).netloc.lower()
    if host.startswith("www."):
        return (host, host[4:])
    return (host,)


def _chup_loi(may: MayChu, profile_id: int, thu_muc: Path) -> Path | None:
    try:
        return may.chup(profile_id, thu_muc / f"loi-profile-{profile_id}.jpg")
    except LoiMayChu:
        return None


class _NhatKy:
    def __init__(self, tep: Path) -> None:
        self._tep = tep
        tep.parent.mkdir(parents=True, exist_ok=True)

    def ghi(self, chu: str) -> None:
        dong = f"{time.strftime('%H:%M:%S')} {chu}"
        print(dong, flush=True)
        with self._tep.open("a", encoding="utf-8") as tep:
            tep.write(dong + "\n")


# ---------- 20/12: ĐĂNG NHẬP BẰNG COOKIE TikTok shop gửi kèm (cột 7 file 8 cột, có sessionid) ----------
_COOKIE_HTTP_ONLY = {
    "sessionid", "sessionid_ss", "sid_tt", "sid_guard", "uid_tt", "uid_tt_ss", "sid_ucp_v1", "ssid_ucp_v1",
    "odin_tt", "cmpl_token", "multi_sids", "tt_chain_token", "passport_auth_status", "passport_auth_status_ss",
}
# Hỏi TikTok tài khoản đang đăng nhập (XHR đồng bộ: browser_eval không cần chờ Promise)
_JS_TAI_KHOAN = r"""(() => { try {
  const x = new XMLHttpRequest();
  x.open('GET', '/passport/web/account/info/?aid=1459&app_name=tiktok_web', false);
  x.withCredentials = true; x.send();
  const j = JSON.parse(x.responseText || '{}'); const d = j.data || {};
  return JSON.stringify({u: d.username || '', m: j.message || '', ma: d.error_code || ''});
} catch (e) { return JSON.stringify({loi: String(e)}); } })()"""


def _tach_cookie(chuoi: str) -> list[dict]:
    """'a=b; c=d' (hoặc JSON kiểu Cookie-Editor) → cookie cho setCookie của app (wauto).
    20/12 thử trên app: domain PHẢI không có dấu chấm đầu ("tiktok.com" → app lưu thành .tiktok.com; ".tiktok.com" → "Failed to
    create cookie"). Có expires (không có = cookie phiên, mất khi đóng trình duyệt); SameSite=None thì bắt buộc secure."""
    chuoi = (chuoi or "").strip()
    het = int(time.time()) + 180 * 86400
    goc = []
    if chuoi.startswith("["):
        try:
            goc = [(c["name"], str(c.get("value", "")), str(c.get("domain") or "tiktok.com"), bool(c.get("httpOnly")))
                   for c in json.loads(chuoi) if isinstance(c, dict) and c.get("name")]
        except ValueError:
            goc = []
    if not goc:
        for phan in chuoi.split(";"):
            if "=" in phan:
                ten, gt = (x.strip() for x in phan.split("=", 1))
                if ten:
                    goc.append((ten, gt, "tiktok.com", ten in _COOKIE_HTTP_ONLY))
    return [{"name": ten, "value": gt, "domain": dm.lstrip(".") or "tiktok.com", "path": "/", "secure": True,
             "httpOnly": ho, "sameSite": "None", "expires": het} for ten, gt, dm, ho in goc]


def dang_nhap_cookie(may: MayChu, profile_id: int, cookie: str, ten_mong: str, thu_muc_log: Path) -> KetQua:
    """Nạp cookie TikTok của shop vào trình duyệt profile → mở tiktok.com → hỏi TikTok đang đăng nhập nick nào.
    Đúng nick = xong, KHÔNG cần mật khẩu/mã/Outlook. Cookie chết hoặc là nick khác → trả lỗi để chay.py thử cách sau."""
    thu_muc_log.mkdir(parents=True, exist_ok=True)
    nhat = _NhatKy(thu_muc_log / f"profile-{profile_id}.log")
    ds = _tach_cookie(cookie)
    if not any(c["name"] == "sessionid" for c in ds):
        return KetQua(profile_id, ten_mong, False, "Cookie shop không có sessionid.")
    nhat.ghi(f"Profile {profile_id} · đăng nhập bằng COOKIE shop ({len(ds)} cookie) · mong @{ten_mong}")
    tk: dict = {}
    try:
        _mo_trang(may, profile_id, "https://www.tiktok.com/", nhat)
        hong = []
        for c in ds:
            try:
                kq = may.json_tool("browser_call", {"profile": profile_id, "method": "setCookie", "args": [c]}, timeout=30)
                if isinstance(kq, dict) and (kq.get("result") or {}).get("ok") is False:
                    hong.append(c["name"])
            except LoiMayChu:
                hong.append(c["name"])
        nhat.ghi(f"Nạp {len(ds) - len(hong)}/{len(ds)} cookie" + (f" (hỏng: {', '.join(hong[:6])})" if hong else ""))
        if "sessionid" in hong:
            raise RuntimeError("không nạp được cookie sessionid")
        _goto(may, profile_id, "https://www.tiktok.com/")
        time.sleep(4)
        for _ in range(3):
            raw = may.eval_js(profile_id, _JS_TAI_KHOAN, timeout=40)
            try:
                tk = json.loads(raw) if isinstance(raw, str) else (raw if isinstance(raw, dict) else {})
            except ValueError:
                tk = {}
            if tk.get("u") or tk.get("ma") or tk.get("m") == "error":
                break
            time.sleep(3)
    except (LoiMayChu, TimeoutError, RuntimeError) as exc:
        anh = _chup_loi(may, profile_id, thu_muc_log)
        nhat.ghi(f"Lỗi: {exc}")
        return KetQua(profile_id, ten_mong, False, f"Cookie: {exc}", str(anh or ""), la_loi_proxy(str(exc)))
    u = str(tk.get("u") or "").lower().lstrip("@")
    mong = (ten_mong or "").lower().lstrip("@")
    if not u:
        nhat.ghi(f"Cookie shop không còn đăng nhập ({json.dumps(tk, ensure_ascii=False)[:120]})")
        return KetQua(profile_id, ten_mong, False, f"Cookie shop chết/hết hạn ({tk.get('m') or tk.get('loi') or 'không thấy tài khoản'}).")
    if mong and "@" not in mong and u != mong:
        nhat.ghi(f"Cookie là nick @{u}, KHÁC @{mong} → xoá cookie TikTok vừa nạp")
        try:
            may.goi("browser_call", {"profile": profile_id, "method": "clearCookies", "args": [".tiktok.com"]}, timeout=30)
        except LoiMayChu:
            pass
        return KetQua(profile_id, ten_mong, False, f"Cookie shop là nick khác (@{u}).")
    nhat.ghi(f"Đã đăng nhập bằng cookie shop: @{u}")
    return KetQua(profile_id, ten_mong, True, f"Đăng nhập bằng cookie shop (@{u}), không cần mã.")
