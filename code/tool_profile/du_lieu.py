"""Đọc danh sách profile từ JSON hoặc Excel."""

from __future__ import annotations

from pathlib import Path
from typing import Any


class DongViec:
    def __init__(
        self,
        profile_id: int,
        email: str,
        ten_dang_nhap: str = "",
        mat_khau: str = "",
        mat_khau_outlook: str = "",
        email_khoi_phuc: str = "",
        refresh_token: str = "",
        client_id: str = "",
        cookie_tiktok: str = "",
    ) -> None:
        self.profile_id = profile_id
        self.email = email.strip()
        self.ten_dang_nhap = ten_dang_nhap.strip() or self.email
        self.mat_khau = mat_khau.strip()
        self.mat_khau_outlook = mat_khau_outlook.strip()
        # Mail khôi phục có SẴN của acc (vd shop gửi kèm, đuôi ngẫu nhiên @fviainboxes.com).
        # Có thì dùng thẳng; trống thì Phase 1 tự chế mail smvmail theo đuôi máy.
        self.email_khoi_phuc = email_khoi_phuc.strip()
        # 19/12: token shop (cot 5-6 file 8 cot) → doc thu Outlook bang IMAP, khong mo Outlook web (tool_profile/thu_token.py)
        self.refresh_token = refresh_token.strip()
        self.client_id = client_id.strip()
        # 20/12: cookie TikTok shop gui kem (cot 7 file 8 cot, co sessionid) → dang nhap thang, khong can ma
        self.cookie_tiktok = cookie_tiktok.strip()


def doc_danh_sach(tep: Path) -> list[DongViec]:
    if tep.suffix.lower() in {".xlsx", ".xlsm"}:
        return _doc_excel(tep)
    return _doc_json(tep)


def doc_url_web(tep: Path) -> str:
    """Địa chỉ web Phase 2. Để trống nếu file chưa có."""
    import json

    if not tep.is_file():
        return ""
    raw = json.loads(tep.read_text(encoding="utf-8"))
    if not isinstance(raw, dict):
        return ""
    return str(raw.get("url") or "").strip()


def kiem_hotmail(email: str) -> str:
    """Phần trước @ của mail Microsoft (@hotmail.com hoặc @outlook.com); mail khác thì ValueError.

    Outlook.com và hotmail.com cùng là Microsoft, đăng nhập chung một trang; mail khôi phục
    smvmail suy ra `<tên>@smvmail.com` dùng được cho cả hai (lô 03/12 có acc @outlook.com)."""
    thu, dau, mien = email.strip().partition("@")
    if dau != "@" or not thu or mien.lower() not in ("hotmail.com", "outlook.com"):
        raise ValueError(f"Cần mail @hotmail.com hoặc @outlook.com, nhận được: {email}")
    return thu


def duoi_mail_khoi_phuc() -> str:
    """Đuôi riêng của máy này, ghi ở data/cau_hinh.json khoá "duoi_mail_khoi_phuc" (chốt ở màn hỏi đáp).
    2–12 ký tự a-z 0-9. Chưa đặt / sai → ValueError (không tự chọn đuôi)."""
    import json
    import re

    tep = Path(__file__).resolve().parents[1] / "data" / "cau_hinh.json"
    duoi = ""
    if tep.is_file():
        duoi = str(json.loads(tep.read_text(encoding="utf-8")).get("duoi_mail_khoi_phuc") or "").strip().lower()
    if not re.fullmatch(r"[a-z0-9]{2,12}", duoi):
        raise ValueError(
            'Chưa đặt "duoi_mail_khoi_phuc" (2–12 chữ thường/số) trong data/cau_hinh.json — làm màn hỏi đáp trước.'
        )
    return duoi


def mail_nhan_ma(email: str) -> str:
    """ten@hotmail.com → ten<đuôi riêng>@smvmail.com (đuôi lấy từ data/cau_hinh.json)."""
    return f"{kiem_hotmail(email)}{duoi_mail_khoi_phuc()}@smvmail.com"


def _doc_json(tep: Path) -> list[DongViec]:
    import json

    raw = json.loads(tep.read_text(encoding="utf-8"))
    if isinstance(raw, dict):
        raw = raw.get("danh_sach") or raw.get("profiles") or []
    if not isinstance(raw, list):
        raise ValueError("JSON phải là một mảng, hoặc object có khóa danh_sach.")
    return [_dong(muc, i) for i, muc in enumerate(raw, start=1)]


def _doc_excel(tep: Path) -> list[DongViec]:
    from openpyxl import load_workbook

    so = load_workbook(tep, read_only=True, data_only=True)
    try:
        bang = so.active
        hang = bang.iter_rows(values_only=True)
        tieu_de = next(hang, None)
        if not tieu_de:
            raise ValueError("File Excel trống.")
        cot = {_ten_cot(o): i for i, o in enumerate(tieu_de) if _ten_cot(o)}
        cot_id = _cot(cot, "profile_id", "id")
        cot_mail = _cot(cot, "email", "mail")
        if cot_id is None or cot_mail is None:
            raise ValueError("Excel cần cột profile_id và email.")
        cot_ten = _cot(cot, "ten_dang_nhap", "username")
        cot_mk = _cot(cot, "mat_khau", "password")
        ket_qua = []
        for dong in hang:
            if dong is None or all(o is None or str(o).strip() == "" for o in dong):
                continue
            ket_qua.append(
                DongViec(
                    int(dong[cot_id]),
                    str(dong[cot_mail]).strip(),
                    _chu_o(dong, cot_ten),
                    _chu_o(dong, cot_mk),
                    _chu_o(dong, _cot(cot, "mat_khau_outlook")),
                    _chu_o(dong, _cot(cot, "email_khoi_phuc", "mail_khoi_phuc")),
                )
            )
        return ket_qua
    finally:
        so.close()


def _dong(muc: Any, so: int) -> DongViec:
    if not isinstance(muc, dict):
        raise ValueError(f"Dòng {so} không phải object.")
    pid = muc.get("profile_id", muc.get("id"))
    email = muc.get("email", muc.get("mail"))
    if pid is None or not email:
        raise ValueError(f"Dòng {so} thiếu profile_id hoặc email.")
    ten = str(muc.get("ten_dang_nhap") or muc.get("username") or "")
    mk = str(muc.get("mat_khau") if muc.get("mat_khau") is not None else muc.get("password") or "")
    mk_outlook = str(muc.get("mat_khau_outlook") or "")
    khoi_phuc = str(muc.get("email_khoi_phuc") or muc.get("mail_khoi_phuc") or "")
    return DongViec(int(pid), str(email), ten, mk, mk_outlook, khoi_phuc,
                    str(muc.get("refresh_token") or ""), str(muc.get("client_id") or ""),
                    str(muc.get("cookie_tiktok") or ""))


def _chu_o(dong: tuple, chi_so: int | None) -> str:
    if chi_so is None or chi_so >= len(dong) or dong[chi_so] is None:
        return ""
    return str(dong[chi_so]).strip()


def _ten_cot(o: Any) -> str:
    return str(o or "").strip().lower().replace(" ", "_")


def _cot(cot: dict[str, int], *ten: str) -> int | None:
    for mot in ten:
        if mot in cot:
            return cot[mot]
    return None
