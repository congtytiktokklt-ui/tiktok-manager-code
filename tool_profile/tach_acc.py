"""Tách acc dán hàng loạt, kiểm tra profile ID, ghi file danh sách cho chay.py."""

from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from tool_profile.du_lieu import kiem_hotmail
from tool_profile.mcp_client import MayChu

# Dòng dán: user|mk_tiktok|email|mk_outlook|refresh_token|client_id|. Chỉ lấy 4 cột đầu.
# Tách theo vị trí, không dò "@", vì mật khẩu cũng có thể chứa "@".
SO_COT = 4
KHOA_LUU = ("profile_id", "email", "ten_dang_nhap", "mat_khau", "mat_khau_outlook")


@dataclass
class Profile:
    id: int
    ten: str
    folder: str
    handle: str = ""
    # Tiktok Manager có cookie hoặc @handle TikTok, tức là profile đã có acc, không nạp acc mới.
    da_dang_nhap: bool = False


@dataclass
class QuanLi:
    """Profile trong Tiktok Manager. `loi` khác rỗng khi không đọc được, lúc đó bỏ qua kiểm tra ID."""

    profile: dict[int, Profile] = field(default_factory=dict)
    thung_rac: dict[int, str] = field(default_factory=dict)
    loi: str = ""

    @property
    def ok(self) -> bool:
        return not self.loi


def tach_acc(chu: str) -> tuple[list[dict[str, str]], list[str]]:
    """Mỗi dòng một acc. Trả acc đọc được và câu lỗi cho từng dòng hỏng."""
    acc: list[dict[str, str]] = []
    loi: list[str] = []
    for so, dong in enumerate(chu.splitlines(), start=1):
        if not dong.strip():
            continue
        cot = [o.strip() for o in dong.split("|")]
        if len(cot) < SO_COT:
            loi.append(f"Dòng {so}: cần ít nhất {SO_COT} cột user|mk_tiktok|email|mk_outlook, mới có {len(cot)}.")
            continue
        mot = {"ten_dang_nhap": cot[0], "mat_khau": cot[1], "email": cot[2], "mat_khau_outlook": cot[3]}
        sai = loi_truong(mot)
        if sai:
            loi.append(f"Dòng {so}: {sai}")
            continue
        acc.append(mot)
    return acc, loi


def loi_truong(acc: dict[str, Any]) -> str:
    """Lỗi đầu tiên ở các cột của acc, rỗng khi ổn."""
    email = _chu(acc.get("email"))
    try:
        kiem_hotmail(email)
    except ValueError:
        return f"cột email phải là mail @hotmail.com, đang là '{email}'."
    if not _chu(acc.get("mat_khau")):
        return "thiếu mật khẩu TikTok."
    if not _chu(acc.get("mat_khau_outlook")):
        return "thiếu mật khẩu Outlook."
    return ""


def kiem_tra(hang: list[dict[str, Any]], quan_li: QuanLi, cu: list[dict[str, Any]] | None = None) -> list[list[str]]:
    """Lỗi của từng dòng. `cu` là danh sách đang có trong file khi thêm vào, None khi ghi đè."""
    ids = [so_id(d.get("profile_id")) for d in hang]
    emails = [_chu(d.get("email")).lower() for d in hang]
    id_cu = {so_id(d.get("profile_id")) for d in cu or []} - {None}
    mail_cu = {_chu(d.get("email")).lower() for d in cu or []} - {""}
    theo_handle = {p.handle.lstrip("@").lower(): p for p in quan_li.profile.values() if p.handle}
    ket_qua: list[list[str]] = []
    for i, dong in enumerate(hang):
        loi: list[str] = []
        sai = loi_truong(dong)
        if sai:
            loi.append(sai[0].upper() + sai[1:])
        pid = ids[i]
        if pid is None:
            loi.append("Chưa có profile ID." if not _chu(dong.get("profile_id")) else "Profile ID phải là số nguyên dương.")
        else:
            trung = [j + 1 for j, khac in enumerate(ids) if khac == pid and j != i]
            if trung:
                loi.append(f"ID {pid} trùng với dòng {_ghep_so(trung)}.")
            if quan_li.ok and pid not in quan_li.profile:
                if pid in quan_li.thung_rac:
                    loi.append(f"Profile {pid} ({quan_li.thung_rac[pid]}) đang ở thùng rác Tiktok Manager.")
                else:
                    loi.append(f"Không có profile {pid} trong Tiktok Manager.")
            elif quan_li.ok and quan_li.profile[pid].da_dang_nhap:
                handle = quan_li.profile[pid].handle
                loi.append(f"Profile {pid} đã đăng nhập TikTok" + (f" ({handle})." if handle else "."))
            if pid in id_cu:
                loi.append(f"Profile {pid} đã có trong file danh sách.")
        if emails[i]:
            trung_mail = [j + 1 for j, khac in enumerate(emails) if khac == emails[i] and j != i]
            if trung_mail:
                loi.append(f"Email trùng với dòng {_ghep_so(trung_mail)}.")
            if emails[i] in mail_cu:
                loi.append("Email đã có trong file danh sách.")
        da_dung = theo_handle.get(_chu(dong.get("ten_dang_nhap")).lower())
        if da_dung and da_dung.id != pid:
            loi.append(f"Acc này đã đăng nhập ở profile {da_dung.id} ({da_dung.ten}).")
        ket_qua.append(loi)
    return ket_qua


def doc_file(tep: Path) -> list[dict[str, Any]]:
    """Danh sách đang có. File chưa tồn tại thì rỗng."""
    if not tep.is_file():
        return []
    raw = json.loads(tep.read_text(encoding="utf-8") or "[]")
    if not isinstance(raw, list) or not all(isinstance(d, dict) for d in raw):
        raise ValueError(f"{tep.name} không phải mảng JSON các object.")
    return raw


def dong_luu(dong: dict[str, Any]) -> dict[str, Any]:
    """Một dòng đúng khóa và thứ tự mà chay.py đọc."""
    gia_tri = {k: _chu(dong.get(k)) for k in KHOA_LUU}
    gia_tri["profile_id"] = so_id(dong.get("profile_id"))
    return gia_tri


def ghi_file(tep: Path, danh_sach: list[dict[str, Any]]) -> None:
    """Ghi qua file tạm rồi thay, để file không bị cụt nếu đang ghi mà tắt."""
    tep.parent.mkdir(parents=True, exist_ok=True)
    tam = tep.with_name(tep.name + ".tam")
    tam.write_text(json.dumps(danh_sach, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    os.replace(tam, tep)


def doc_quan_li(tep_endpoint: Path) -> QuanLi:
    """Đọc profile và thùng rác từ Tiktok Manager. Lỗi gì cũng trả QuanLi có `loi`."""
    try:
        may = MayChu(tep_endpoint)
        folder = {f["id"]: str(f.get("name") or "") for f in may.json_tool("folders_list", {})["folders"]}
        profile: dict[int, Profile] = {}
        while True:
            trang = may.json_tool("profiles_list", {"limit": 200, "offset": len(profile)})
            moi = trang["profiles"]
            for p in moi:
                handle = str(p.get("handle") or "")
                profile[int(p["id"])] = Profile(
                    int(p["id"]),
                    str(p.get("name") or ""),
                    folder.get(p.get("folderId"), ""),
                    handle,
                    bool(handle or p.get("hasCookie")),
                )
            if not moi or len(profile) >= int(trang["total"]):
                break
        rac = may.json_tool("profiles_list_trash", {})["profiles"]
        return QuanLi(profile, {int(p["id"]): str(p.get("name") or "") for p in rac})
    except Exception as exc:
        return QuanLi(loi=f"Không đọc được Tiktok Manager ({exc}). Mở app rồi bấm Tải lại.")


def so_id(gia_tri: Any) -> int | None:
    if isinstance(gia_tri, bool):
        return None
    if isinstance(gia_tri, int):
        return gia_tri if gia_tri > 0 else None
    chu = _chu(gia_tri)
    if chu.isascii() and chu.isdigit() and int(chu) > 0:
        return int(chu)
    return None


def _chu(gia_tri: Any) -> str:
    return "" if gia_tri is None else str(gia_tri).strip()


def _ghep_so(so: list[int]) -> str:
    return ", ".join(str(mot) for mot in so)
