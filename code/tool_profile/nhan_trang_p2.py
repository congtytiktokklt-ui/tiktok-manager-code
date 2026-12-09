"""Nhận bước Phase 2 từ chữ trên trang đăng nhập."""

from __future__ import annotations

import re
from collections import Counter

from tool_profile.nhan_trang import NGUONG_LAYA, Trang

CAU_HOI = {
    "buoc": {
        "type": "choice",
        "instructions": "Which step of the email login flow is this page? Use only the visible heading and buttons.",
        "criteria": {
            "chon_cach": "Log in to TikTok. A button Use phone / email / username.",
            "dang_nhap_sdt": "Phone number login. A link Log in with email or username.",
            "dien_mail": "Email or username and Password boxes with a Log in button, and no verify dialog.",
            "xac_thuc_cach": "Verify it's really you. Choose the Email method.",
            "nhap_ma": "Verify identity. Enter the 6-digit code and press Next.",
            "hop_thu": "Outlook inbox, possibly showing a TikTok code email.",
            "luu_mat_khau": "Save password? dialog with Never, Save, and No thanks.",
            "quang_cao": "Choose how ads are shown. Personalized ads and Generic ads, each with Select.",
            "xong": "Logged-in For You feed, no login form and no ads dialog.",
            "khac": "Any other page.",
        },
    }
}


def _chu_trang(trang: Trang) -> str:
    """TikTok dùng dấu nháy cong, luật so với dấu nháy thẳng."""
    return (trang.text or "").replace("\u2019", "'").replace("\u2018", "'")


def phan_loai(trang: Trang) -> str:
    chu = _chu_trang(trang)
    url = (trang.url or "").lower()
    title = trang.title or ""
    if _la_loi(chu):
        return "loi"
    if "Verify it's really you" in chu and "Verify identity" not in chu:
        return "xac_thuc_cach"
    if "Verify identity" in chu or ("Enter 6-digit code" in chu and "sent to" in chu.lower()):
        return "nhap_ma"
    if "Save password?" in chu:
        return "luu_mat_khau"
    if "Choose how ads are shown" in chu:
        return "quang_cao"
    if "Use phone / email / username" in chu and "Password" not in chu:
        return "chon_cach"
    if "Log in with email or username" in chu:
        return "dang_nhap_sdt"
    if "Email or username" in chu and ("Password" in chu or "Forgot password" in chu):
        return "dien_mail"
    if "outlook.live.com" in url and _la_hop_thu(chu, title):
        return "hop_thu"
    if _da_vao(url, chu):
        return "xong"
    if title == "Continue" or not chu.strip():
        return "dang_chuyen"
    return "chua_ro"


def ghep_nhan(luat: str, lua_laya: str | None, tin: float, trang: Trang, nguong: float = NGUONG_LAYA) -> str:
    if lua_laya and lua_laya != "khac" and tin >= nguong and neo_khop(lua_laya, trang):
        if luat == "chua_ro" or luat == lua_laya:
            return lua_laya
    return luat


def neo_khop(lua: str, trang: Trang) -> bool:
    chu = f"{trang.title}\n{_chu_trang(trang)}".lower()
    url = (trang.url or "").lower()
    if lua == "chon_cach":
        return "use phone / email / username" in chu
    if lua == "dang_nhap_sdt":
        return "log in with email or username" in chu
    if lua == "dien_mail":
        return "email or username" in chu and "password" in chu
    if lua == "xac_thuc_cach":
        return "verify it's really you" in chu
    if lua == "nhap_ma":
        return "verify identity" in chu or "6-digit code" in chu
    if lua == "hop_thu":
        return "outlook.live.com" in url
    if lua == "luu_mat_khau":
        return "save password?" in chu
    if lua == "quang_cao":
        return "choose how ads are shown" in chu
    if lua == "xong":
        return "/foryou" in url or "for you" in chu
    return False


def la_chan_dang_nhap(trang: Trang) -> bool:
    chu = _chu_trang(trang)
    return "Maximum number of attempts" in chu or "too many attempts" in chu.lower()


def cach_xu_ly_chan(da_reload: bool, da_gui: bool) -> str:
    """Lần đầu tải lại rồi đăng nhập một lần. Lần gửi đó vẫn bị thì dừng."""
    if not da_reload:
        return "reload"
    if not da_gui:
        return "dien"
    return "dung"


def ly_do_loi(trang: Trang) -> str:
    chu = trang.text or ""
    if _la_banned(chu):
        return "Tài khoản bị TikTok khoá (Your account was banned) — acc chết, cần đổi acc khác."
    if "Incorrect account or password" in chu or "incorrect password" in chu.lower():
        return "Sai tài khoản hoặc mật khẩu."
    if la_chan_dang_nhap(trang):
        return "Bị chặn vì thử đăng nhập quá nhiều lần."
    if _la_captcha(chu):
        return "Trang hỏi captcha. Tool không giải captcha."
    return "Trang báo lỗi: " + " ".join(chu.split())[:240]


def tach_ma_tiktok(chu: str) -> list[str]:
    """Mã trong thư Outlook. Thư cũ dạng 'is your TikTok code' không lấy."""
    thay: list[str] = []
    for mau in (r"(\d{6}) is your 6-digit code", r"Your 6-digit code is:\s*(\d{6})"):
        for khop in re.finditer(mau, chu or "", re.IGNORECASE):
            ma = khop.group(1)
            if ma not in thay:
                thay.append(ma)
    return thay


def ma_moi(chu: str, da_co: set[str], dong: list[str] | None = None, dong_cu: Counter | None = None) -> str | None:
    """Mã chưa có lúc chụp hộp thư. `dong` = mã của từng dòng thư trong danh sách Outlook (role=option).

    TikTok có khi gửi lại đúng mã cũ (250 ngày 16/10: 472265 ở cả thư hôm qua lẫn thư 9:53; 149 ngày 12/10):
    khi đó mã cũ được tính là mới nếu số DÒNG THƯ mang mã đó tăng. Không đếm chữ cả trang: tool có lúc mở thư
    cũ ra khung đọc (`_JS_MO_THU`), chữ có thêm mã cũ dù không có thư mới. Outlook không gộp hai thư này
    thành một hội thoại (ảnh 250). `dong_cu` None = lúc chụp không đọc được dòng thư → chỉ so giá trị.
    """
    for ma in tach_ma_tiktok(chu) + (dong or []):
        if ma not in da_co:
            return ma
    if dong and dong_cu is not None:
        for ma, so in Counter(dong).items():
            if dong_cu.get(ma, 0) >= 1 and so > dong_cu[ma]:
                return ma
    return None


def _la_loi(chu: str) -> bool:
    if "Incorrect account or password" in chu or "incorrect password" in chu.lower():
        return True
    if "Maximum number of attempts" in chu or "too many attempts" in chu.lower():
        return True
    if _la_banned(chu):
        return True
    return _la_captcha(chu)


def _la_banned(chu: str) -> bool:
    """TikTok hien hop thoai "Your account was banned" de len trang dang nhap (form login van o duoi).
    Truoc day bi nhan nham la dien_mail roi lap 3 lan -> "Ket o buoc dien_mail". Acc da bi khoa san = acc chet,
    khong dang nhap duoc, khong retry."""
    return "your account was banned" in (chu or "").lower()


def _la_captcha(chu: str) -> bool:
    thuong = chu.lower()
    return any(moc in thuong for moc in ("verify you are human", "drag the puzzle", "captcha", "solve the puzzle"))


def _la_hop_thu(chu: str, title: str) -> bool:
    return any(moc in chu for moc in ("Inbox", "New mail", "Hộp thư đến")) or "Outlook" in title or "Mail" in title


def _da_vao(url: str, chu: str) -> bool:
    if "/login" in url:
        return False
    if "Log in to TikTok" in chu or "Email or username" in chu:
        return False
    return "/foryou" in url or ("For You" in chu and "tiktok.com" in url)
