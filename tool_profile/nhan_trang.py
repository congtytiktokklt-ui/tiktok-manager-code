"""Nhận bước Phase 1 từ chữ trên trang, và ghép với câu trả lời của Laya."""

from __future__ import annotations

import re
from dataclasses import dataclass

# Checkpoint CPU đang quá thận trọng: trang đúng trong ảnh chỉ được khoảng 0.3–0.7.
NGUONG_LAYA = 0.25


@dataclass
class Trang:
    url: str
    title: str
    text: str
    ids: set[str]


def phan_loai(trang: Trang) -> str:
    """Bước theo đúng câu trên ảnh Phase 1. Không đoán khi câu không khớp."""
    chu = trang.text or ""
    url = (trang.url or "").lower()
    title = trang.title or ""
    ids = trang.ids

    la_ms = any(host in url for host in ("account.live.com", "account.microsoft.com", "login.live.com", "login.microsoft"))
    if "smvmail.com" in url:
        return "smvmail"
    if _la_loi_mang(chu):
        return "loi_mang"
    # Lỗi dưới ô mật khẩu vẫn nằm trên trang "Enter your password", nên phải xét trước nhap_mk.
    if _la_loi(chu, title):
        return "loi"
    if "Enter your password" in chu or "Enter password" in title:
        return "nhap_mk"
    # "Enter your code" trong thư Outlook không phải ô nhập mã.
    if (
        "codeEntry-0" in ids
        or "iOttText" in ids
        or title == "Enter your code"
        or ("Enter your code" in chu and (la_ms or not url))
    ):
        return "nhap_ma"
    if title.startswith("Add an email address") or ("Add an email address" in chu and "outlook.live.com" not in url):
        return "them_mail"
    if title.startswith("Almost there") or ("Almost there" in chu and "Send a code to" in chu):
        return "gui_ma"
    if "already part of your security info" in chu:
        return "da_co"
    if (
        "Let's protect your account" in chu
        or "Help protect your account" in chu
        or "Add another way to verify" in chu
        or title.startswith("Let's protect your account")
        or title.startswith("Help protect your account")
    ):
        return "bao_ve"
    if "Is your security info still accurate" in chu or title.startswith("Is your security info still accurate"):
        return "xac_nhan"
    # Thư TikTok trong Outlook cũng có câu "Verify your email" (250, 16/10) → bỏ qua khi đang ở hộp thư.
    if ("Verify your email" in chu and "outlook.live.com" not in url) or "proof-confirmation-email-input" in ids:
        return "xac_nhan_mail"
    if "We're updating our terms" in chu:
        return "dieu_khoan"
    if "A quick note about your Microsoft account" in chu or title == "Microsoft account notice":
        return "thong_bao"
    if "There's a temporary problem" in chu:
        return "loi_tam"
    if "Stay signed in?" in chu:
        return "o_lai"
    if "View basic information about your account" in chu:
        return "tai_khoan"
    # Đăng nhập xong (qua "Use your password") có khi về trang chủ tài khoản (profile 352, 03/12).
    if la_ms and (title.startswith("Microsoft account") and "notice" not in title.lower()):
        return "tai_khoan"
    # Trang giới thiệu account.microsoft.com (lúc chưa đăng nhập, vòng xoay "Sign in to manage your account"):
    # nhập mật khẩu xong Microsoft có khi đưa về đây (198, 16/10).
    if "Sign In or Create Your Account Today" in title:
        return "gioi_thieu"
    if "Sign in another way" in chu or title.startswith("Sign in another way"):
        return "cach_khac"
    # Trang cuối "Additional security options" có khi mời tạo passkey → phải xét trước passkey,
    # không thì bị kẹt ở bước passkey dù đã thêm mail xong (profile 355, 03/12).
    if "Additional security options" in title or "Additional security options" in chu:
        return "chua_ro"
    if "fido" in url or "passkey" in chu.lower():
        return "passkey"
    if "usernameEntry" in ids or "i0116" in ids or "Email, phone, or Skype" in chu or "Email or phone number" in chu:
        return "can_dang_nhap"
    if "outlook.live.com/mail" in url and _la_hop_thu(chu, title):
        if "Microsoft account security info" in chu or "security info was" in chu.lower():
            return "xong"
        return "hop_thu"
    if title == "Continue" or not chu.strip():
        return "dang_chuyen"
    return "chua_ro"


def ghep_nhan(luat: str, lua_laya: str | None, tin: float, trang: Trang, nguong: float = NGUONG_LAYA) -> str:
    """Laya chỉ được quyết khi luật chưa nhận ra trang và câu trên trang khớp nhãn.

    Luật khớp một câu trên ảnh thì giữ luật, kể cả khi Laya chọn nhãn khác.
    """
    if lua_laya and lua_laya != "khac" and tin >= nguong and neo_khop(lua_laya, trang):
        if luat == "chua_ro" or luat == lua_laya:
            return lua_laya
    return luat


def neo_khop(lua: str, trang: Trang) -> bool:
    """Mốc chữ tối thiểu. Laya không được bấm khi trang không có mốc này."""
    chu = f"{trang.title}\n{trang.text}".lower()
    url = (trang.url or "").lower()
    ids = trang.ids
    if lua == "bao_ve":
        return "protect your account" in chu or "another way to verify" in chu
    if lua == "them_mail":
        return "add an email address" in chu
    if lua == "nhap_ma":
        return (
            "enter your code" in chu
            or "enter the code" in chu
            or "codeEntry-0" in ids
            or "iOttText" in ids
        )
    if lua == "xac_nhan":
        return "security info still accurate" in chu or "looks good" in chu
    if lua == "xac_nhan_mail":
        return "verify your email" in chu or "proof-confirmation-email-input" in ids
    if lua == "xong":
        return "outlook.live.com/mail" in url and "security info" in chu
    if lua == "hop_thu":
        return "outlook.live.com/mail" in url and any(moc in chu for moc in ("inbox", "hộp thư", "new mail"))
    if lua == "smvmail":
        return "smvmail.com" in url
    if lua == "can_dang_nhap":
        return "sign in" in chu or "email or phone" in chu or "usernameEntry" in ids or "i0116" in ids
    return False


def ly_do_loi(trang: Trang) -> str:
    chu = trang.text or ""
    loi_mk = _loi_mat_khau(chu)
    if loi_mk:
        return loi_mk
    if "We couldn't find an account" in chu or "couldn't find a Microsoft account" in chu:
        return "Không thấy tài khoản Microsoft này."
    if "Enter your password" in chu or "Enter password" in (trang.title or ""):
        return "Trang hỏi mật khẩu. Phase 1 chỉ đi khi profile đã đăng nhập."
    if "That code is incorrect" in chu:
        return "Mã không đúng."
    if "code has expired" in chu or "code expired" in chu:
        return "Mã đã hết hạn."
    if "doesn't match our records" in chu or "does not match the one" in chu:
        return "Mail xác nhận không khớp mail Microsoft đang lưu."
    if "can't be reached" in chu or "ERR_PROXY" in chu or "ERR_TUNNEL" in chu:
        return "Không mở được trang. Kiểm tra proxy của profile."
    return "Trang báo lỗi: " + " ".join(chu.split())[:240]


_MAU_MA = (r"VERIFICATION CODE\s+(\d{6})", r"Security code:\s*(\d{6})")


def tach_ma(chu: str) -> str | None:
    for mau in _MAU_MA:
        khop = re.search(mau, chu or "", re.IGNORECASE)
        if khop:
            return khop.group(1)
    return None


def tach_cac_ma(chu: str) -> list[str]:
    """Mọi mã trên trang theo thứ tự xuất hiện: hộp thư smvmail hiện cả mã của các lần chạy trước."""
    return [ma for mau in _MAU_MA for ma in re.findall(mau, chu or "", re.IGNORECASE)]


def _la_loi_mang(chu: str) -> bool:
    """Trang lỗi của Chrome khi máy chủ hoặc proxy không phản hồi (profile 112, 122: HTTP 504, 10/10)."""
    chu = chu.replace("’", "'")
    return any(
        moc in chu
        for moc in ("This page isn't working", "This site can't be reached", "took too long to respond", "HTTP ERROR 5")
    )


def _loi_mat_khau(chu: str) -> str:
    """Microsoft từ chối mật khẩu. Điền lại cùng mật khẩu chỉ làm tài khoản bị khóa lâu hơn."""
    chu = chu.replace("’", "'")
    if chu.strip() == "Too Many Requests":
        # Trang trắng chỉ một dòng, hiện ngay sau khi nhập mật khẩu (186, 205, 227 ngày 13/10): Microsoft giới hạn IP proxy.
        return "Microsoft chặn theo IP proxy (Too Many Requests, HTTP 429) sau bước mật khẩu. Đổi proxy hoặc chờ vài giờ rồi chạy lại."
    if "Password sign-in isn't available" in chu:
        # Có thể chỉ là tạm thời: profile 102 bị báo câu này, sau đó đăng nhập tay vẫn được.
        return "Microsoft tạm không cho đăng nhập bằng mật khẩu (Password sign-in isn't available). Đăng nhập tay hoặc chạy lại sau."
    if "too many times with an incorrect account or password" in chu:
        # Có thể tính theo IP proxy / profile, không chỉ theo acc: acc mới ở profile 92 bị báo ngay lần điền đầu (10/10).
        return (
            "Microsoft chặn vì có quá nhiều lần đăng nhập sai (có thể từ IP proxy hoặc profile này, không hẳn do acc). "
            "Đổi proxy hoặc chờ rồi mới chạy lại."
        )
    if "account or password is incorrect" in chu or "password is incorrect" in chu:
        return "Sai mật khẩu Outlook. Kiểm tra mat_khau_outlook."
    return ""


def _la_loi(chu: str, title: str) -> bool:
    if _loi_mat_khau(chu):
        return True
    if "We couldn't find an account" in chu or "couldn't find a Microsoft account" in chu:
        return True
    if "That code is incorrect" in chu or "code has expired" in chu or "code expired" in chu:
        return True
    if "doesn't match our records" in chu or "does not match the one" in chu:
        return True
    if "can't be reached" in chu or "ERR_PROXY" in chu or "ERR_TUNNEL" in chu:
        return True
    return False


def _la_hop_thu(chu: str, title: str) -> bool:
    co_hop_thu = any(moc in chu for moc in ("Inbox", "Hộp thư đến", "New mail", "Thư mới"))
    # Câu của trang đăng nhập/xác minh chỉ loại khi không thấy hộp thư: thư TikTok trong Inbox cũng có
    # "Verify your email" (250, 16/10).
    if not co_hop_thu and any(moc in chu for moc in ("Verify your email", "Stay signed in?", "Email or phone number")):
        return False
    return co_hop_thu or "Outlook" in title or "Mail" in title
