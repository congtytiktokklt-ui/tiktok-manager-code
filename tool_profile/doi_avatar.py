"""Đổi avatar TikTok của profile Tiktok Manager, chỉ khi acc còn ảnh mặc định (luật người dùng 23/10).

Các bước trên web (dò 24/10, profile 95/94): trang /@handle → Edit profile → nạp ảnh vào ô input[type=file] trong form
(không hiện hộp chọn file của Windows) → hộp "Edit photo" (zoom, Cancel/Apply) → Apply: TikTok tải ảnh lên CDN
(`tos-…-avt-…`), nút Save bật → Save → form đóng là xong. Mở lại trang hồ sơ để đọc lại avatar.

TikTok khoá sửa hồ sơ một thời gian sau lần đổi @/tên/bio: 95 đổi hồ sơ 23/10 12:34, 24/10 09:30 lưu avatar báo
"Something went wrong"; 94 đổi từ 14/10 thì lưu được ngay.
"""

from __future__ import annotations

import time
from pathlib import Path

from tool_profile.doi_ho_so import (
    _SEL_LUU, _SEL_POPUP, KetQua, _doc_trang_ho_so, _huy, _JS_SAU_LUU, _mo_form, _mo_profile, _NhatKy, _username_dang_nhap,
)
from tool_profile.mcp_client import LoiMayChu, MayChu, la_loi_proxy

# avatarUri ảnh mặc định của TikTok (DB lưu dạng `musically-maliva-obj/1594805258216454`, có khi là URL chứa chuỗi này)
AVATAR_MAC_DINH = "1594805258216454"
CHO_ANH_GIAY = 30   # chờ ảnh tải lên CDN sau Apply
CHO_LUU_GIAY = 45   # chờ form đóng sau Save

_SEL_FILE = f"{_SEL_POPUP} input[type=file]"
_SEL_APPLY = 'button[data-tm-apply="1"]'

_JS_AVATAR_TRANG = "(x => x ? x.src : '')(document.querySelector('[data-e2e=\"user-avatar\"] img'))"
# Ảnh trong form: ảnh mặc định → blob: (vừa nạp, chưa Apply) → URL CDN (đã tải lên TikTok).
_JS_ANH_FORM = (f"[...document.querySelectorAll('{_SEL_POPUP} img')].map(x => x.src)"
                f".find(s => s && !s.includes('{AVATAR_MAC_DINH}')) || ''")
# Bấm theo chữ "Apply" thì app báo success mà TikTok không nhận (95, 24/10) → đánh dấu đúng nút đang hiện rồi bấm theo selector.
_JS_DANH_DAU_APPLY = """(() => {
  document.querySelectorAll('[data-tm-apply]').forEach(x => x.removeAttribute('data-tm-apply'));
  const b = [...document.querySelectorAll('button')].find(x => x.getBoundingClientRect().width > 0 && x.innerText.trim() === 'Apply');
  if (b) b.setAttribute('data-tm-apply', '1');
  return !!b;
})()"""


def doi_avatar(may: MayChu, pid: int, anh: Path, thu_muc_log: Path) -> KetQua:
    """Một profile. ok=True khi đã đổi, hoặc acc đã có avatar riêng từ trước (không đụng tới)."""
    nhat = _NhatKy(thu_muc_log / f"doi-avatar-{pid}.log")
    nhat.ghi(f"Profile {pid} · avatar {anh.name}")
    try:
        return _lam(may, pid, anh, nhat)
    except (LoiMayChu, TimeoutError, RuntimeError) as exc:
        anh_loi = _chup(may, pid, thu_muc_log / f"loi-doi-avatar-{pid}.jpg")
        nhat.ghi(f"Lỗi: {exc}")
        if anh_loi:
            nhat.ghi(f"Ảnh: {anh_loi}")
        return KetQua(pid, False, str(exc), str(anh_loi or ""), proxy_chet=la_loi_proxy(str(exc)))


def chay_mot_avatar(may: MayChu, pid: int, anh: Path, thu_muc_log: Path, nghi: float = 0) -> KetQua:
    """Đổi avatar → đóng êm → check_info để Tiktok Manager lưu avatar mới."""
    try:
        kq = doi_avatar(may, pid, anh, thu_muc_log)
    finally:
        may.dong_profile(pid)
        if nghi:
            time.sleep(nghi)  # giãn số lần mở qua Nord
    if kq.chu.startswith(("Đã đổi", "Đã bấm Save")):  # đã lưu (hoặc có thể đã lưu) → app đọc lại cho đúng thực tế
        song, _ = may.luu_tiktok(pid)
        if song is None:
            kq.chu += " Tiktok Manager chưa cập nhật (lỗi check_info), bấm Check trong app."
    return kq


def _lam(may: MayChu, pid: int, anh: Path, nhat: _NhatKy) -> KetQua:
    if not anh.is_file():
        return KetQua(pid, False, f"Không có file ảnh {anh}.")
    _mo_profile(may, pid, nhat)
    username = _username_dang_nhap(may, pid)
    if not username:
        return KetQua(pid, False, "TikTok chưa đăng nhập ở profile này (không đọc được username).")
    _doc_trang_ho_so(may, pid, username)
    hien = _avatar_trang(may, pid)
    if AVATAR_MAC_DINH not in hien:  # DB chỉ mới tới lần Check gần nhất → luôn xem lại trên trang trước khi đổi
        nhat.ghi(f"Đã có avatar riêng ({hien[:80]}), không đổi")
        return KetQua(pid, True, "Đã có avatar riêng từ trước, không đổi.", username=username)
    nhat.ghi(f"@{username} còn ảnh mặc định → mở form")
    _mo_form(may, pid)
    may.goi("browser_upload", {"profile": pid, "files": [str(anh)], "selector": _SEL_FILE}, timeout=60)
    nhat.ghi("Đã nạp ảnh, bấm Apply")
    _bam_apply(may, pid)
    nhat.ghi("Ảnh đã lên TikTok, bấm Save")
    may.goi("browser_click", {"profile": pid, "selector": _SEL_LUU})
    loi = _cho_luu(may, pid)
    if loi:
        _huy(may, pid)
        nhat.ghi(f"TikTok từ chối lưu: {loi}")
        return KetQua(pid, False, f"TikTok từ chối lưu: {loi}", username=username)
    # Tải lại ngay sau Save thì TikTok còn trả ảnh cũ (96, 24/10: trang hiện ảnh mặc định, check_info đã thấy ảnh mới)
    for _ in range(3):
        time.sleep(5)
        _doc_trang_ho_so(may, pid, username)
        moi = _avatar_trang(may, pid)
        if AVATAR_MAC_DINH not in moi:
            break
    else:
        return KetQua(pid, False, "Đã bấm Save, TikTok không báo lỗi nhưng trang chưa hiện ảnh mới.", username=username)
    nhat.ghi(f"Avatar mới: {moi[:90]}")
    return KetQua(pid, True, "Đã đổi avatar.", username=username)


def _avatar_trang(may: MayChu, pid: int) -> str:
    han = time.monotonic() + 15
    while True:
        src = may.eval_js(pid, _JS_AVATAR_TRANG)
        if isinstance(src, str) and src.startswith("http"):
            return src
        if time.monotonic() > han:
            raise TimeoutError("Không đọc được avatar trên trang hồ sơ")
        time.sleep(1)


def _bam_apply(may: MayChu, pid: int) -> None:
    """Chờ hộp Edit photo, bấm Apply, chờ ảnh lên CDN (src không còn là blob:)."""
    han = time.monotonic() + 15
    while not may.eval_js(pid, _JS_DANH_DAU_APPLY):
        if time.monotonic() > han:
            raise TimeoutError("Nạp ảnh xong mà không thấy hộp Edit photo (nút Apply)")
        time.sleep(1)
    may.goi("browser_click", {"profile": pid, "selector": _SEL_APPLY})
    han = time.monotonic() + CHO_ANH_GIAY
    while True:
        src = may.eval_js(pid, _JS_ANH_FORM)
        if isinstance(src, str) and src.startswith("http"):
            return
        if time.monotonic() > han:
            raise TimeoutError("Bấm Apply rồi mà ảnh chưa tải lên TikTok")
        time.sleep(1)


def _cho_luu(may: MayChu, pid: int) -> str:
    """'' khi form đóng (đã lưu); chữ lỗi khi TikTok báo lỗi hoặc hiện hộp thoại lạ (không tự bấm gì thêm)."""
    han = time.monotonic() + CHO_LUU_GIAY
    while time.monotonic() < han:
        time.sleep(1.5)
        s = may.eval_js(pid, _JS_SAU_LUU)
        if not isinstance(s, dict):
            continue
        if s.get("toast"):
            return " ".join(s["toast"])[:160]
        if s.get("hop"):
            return "hộp thoại lạ: " + s["hop"][0].get("chu", "")[:140]
        if not s.get("popup"):
            return ""
    return f"form chưa đóng sau {CHO_LUU_GIAY} giây"


def _chup(may: MayChu, pid: int, tep: Path) -> Path | None:
    try:
        return may.chup(pid, tep)
    except LoiMayChu:
        return None
