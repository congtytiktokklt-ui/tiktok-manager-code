"""Đổi tên hiển thị, @username và bio TikTok của profile Tiktok Manager.

Đọc bảng người dùng dán (TSV hoặc bảng `|`) hoặc JSON. Mỗi profile: mở trang hồ sơ,
mở form Edit profile, chỉ điền ô khác giá trị mới, chờ TikTok kiểm @ còn trống, Save,
rồi mở lại trang hồ sơ để đọc lại 3 trường.
"""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from tool_profile.mcp_client import LoiMayChu, MayChu, la_loi_proxy

TRANG_CHU = "https://www.tiktok.com/foryou?lang=en"
CHO_FORM_GIAY = 15
CHO_KIEM_USERNAME_GIAY = 15
CHO_NUT_GIAY = 40
CHO_LUU_GIAY = 45

_USERNAME = re.compile(r"^[a-z0-9._]{2,24}$")
# Nút trên hộp xác nhận TikTok có thể hiện sau khi bấm Save (đổi @ chỉ được 30 ngày/lần).
_NUT_XAC_NHAN = ("Confirm", "Set username", "Change username", "Change", "Save", "OK", "Continue")
# Chỉ dò trong thông báo / hộp thoại khác, không dò trong form: form luôn có dòng "once every 7 days".
_CHU_LOI_LUU = (
    "once every 30 days",
    "try again later",
    "too many",
    "couldn't",
    "something went wrong",
    "isn’t available",
    "isn't available",
)

# Lỗi tạm khi lưu: bấm Confirm lại được.
_CHU_THU_LAI = ("something went wrong", "please try again")

_SEL_POPUP = '[data-e2e="edit-profile-popup"]'
_SEL_MO_FORM = 'button[data-e2e="edit-profile-entrance"]'
_SEL_USERNAME = '[data-e2e="edit-profile-popup"] [data-e2e="edit-profile-username-input"] input'
_SEL_TEN = '[data-e2e="edit-profile-popup"] [data-e2e="edit-profile-name-input"] input'
_SEL_BIO = '[data-e2e="edit-profile-popup"] textarea[data-e2e="edit-profile-bio-input"]'
_SEL_THEO_TRUONG = {
    "username": '[data-e2e="edit-profile-popup"] [data-e2e="edit-profile-username-input"] input',
    "ten": '[data-e2e="edit-profile-popup"] [data-e2e="edit-profile-name-input"] input',
    "bio": '[data-e2e="edit-profile-popup"] textarea[data-e2e="edit-profile-bio-input"]',
}
_SEL_LUU = '[data-e2e="edit-profile-popup"] button[data-e2e="edit-profile-save"]'
_SEL_HUY = '[data-e2e="edit-profile-popup"] button[data-e2e="edit-profile-cancel"]'


@dataclass
class HoSo:
    profile_id: int
    ten: str
    username: str
    bio: str


@dataclass
class KetQua:
    profile_id: int
    ok: bool
    chu: str
    anh: str = ""
    username: str = ""
    proxy_chet: bool = False


# ---------- Đọc và kiểm tra dữ liệu ----------


def doc_bang(tep: Path) -> list[HoSo]:
    """TSV / bảng `|` có dòng tiêu đề (Profile, Tên, @username, Bio), hoặc JSON."""
    chu = tep.read_text(encoding="utf-8-sig")
    if tep.suffix.lower() == ".json":
        return _doc_json(json.loads(chu))
    return doc_chu_bang(chu)


def doc_chu_bang(chu: str) -> list[HoSo]:
    dong = [d for d in chu.splitlines() if d.strip() and not re.fullmatch(r"[\s|:\-]+", d)]
    if not dong:
        return []
    tach = (lambda d: d.split("\t")) if "\t" in dong[0] else _tach_ong
    tieu_de = [_chuan_cot(o) for o in tach(dong[0])]
    cot = {
        "profile": _tim_cot(tieu_de, "profile", "profile_id", "id"),
        "ten": _tim_cot(tieu_de, "tên", "ten", "name", "nickname", "tên hiển thị"),
        "username": _tim_cot(tieu_de, "@username", "username", "user", "@"),
        "bio": _tim_cot(tieu_de, "bio", "tiểu sử"),
    }
    thieu = [ten for ten, so in cot.items() if so is None]
    if thieu:
        raise ValueError("Dòng tiêu đề thiếu cột: " + ", ".join(thieu) + " (cần Profile, Tên, @username, Bio)")
    ket_qua = []
    for so, d in enumerate(dong[1:], start=2):
        o = [x.strip() for x in tach(d)]
        if len(o) <= max(cot.values()):
            raise ValueError(f"Dòng {so} thiếu cột: {d.strip()[:60]}")
        try:
            pid = int(o[cot["profile"]])
        except ValueError as exc:
            raise ValueError(f"Dòng {so}: profile không phải số ({o[cot['profile']]})") from exc
        ket_qua.append(HoSo(pid, o[cot["ten"]], _chuan_username(o[cot["username"]]), o[cot["bio"]]))
    return ket_qua


def kiem_tra(ds: list[HoSo]) -> list[str]:
    """Lỗi chặn chạy. TikTok đếm độ dài theo UTF-16 (emoji tính 2–3)."""
    loi = []
    for h in ds:
        if not _USERNAME.fullmatch(h.username) or h.username.endswith(".") or ".." in h.username:
            loi.append(f"Profile {h.profile_id}: @{h.username} không hợp lệ (2–24 ký tự a-z, 0-9, _ hoặc ., không kết thúc bằng .)")
        if not h.ten.strip():
            loi.append(f"Profile {h.profile_id}: thiếu tên")
        elif do_dai_tiktok(h.ten) > 30:
            loi.append(f"Profile {h.profile_id}: tên dài {do_dai_tiktok(h.ten)}/30")
        if do_dai_tiktok(h.bio) > 80:
            loi.append(f"Profile {h.profile_id}: bio dài {do_dai_tiktok(h.bio)}/80")
    for ten, gia_tri in (("profile", [h.profile_id for h in ds]), ("@username", [h.username for h in ds])):
        trung = sorted({str(x) for x in gia_tri if gia_tri.count(x) > 1})
        if trung:
            loi.append(f"Trùng {ten}: " + ", ".join(trung))
    return loi


def do_dai_tiktok(chu: str) -> int:
    return len(chu.encode("utf-16-le")) // 2


def _doc_json(raw: Any) -> list[HoSo]:
    if isinstance(raw, dict):
        raw = raw.get("profiles") or raw.get("danh_sach") or []
    if not isinstance(raw, list):
        raise ValueError("JSON phải là mảng, hoặc object có khóa profiles.")
    ket_qua = []
    for so, muc in enumerate(raw, start=1):
        if not isinstance(muc, dict):
            raise ValueError(f"Phần tử {so} không phải object.")
        nguon = muc.get("de_xuat") if isinstance(muc.get("de_xuat"), dict) else muc
        pid = muc.get("profile_id", muc.get("profile", muc.get("id")))
        if pid is None:
            raise ValueError(f"Phần tử {so} thiếu profile_id.")
        ket_qua.append(
            HoSo(int(pid), str(nguon.get("ten") or nguon.get("name") or ""), _chuan_username(str(nguon.get("username") or "")), str(nguon.get("bio") or ""))
        )
    return ket_qua


def _tach_ong(d: str) -> list[str]:
    o = d.strip().split("|")
    if o and not o[0].strip():
        o = o[1:]
    if o and not o[-1].strip():
        o = o[:-1]
    return o


def _chuan_cot(o: str) -> str:
    return re.sub(r"\s+", " ", o.strip().lower())


def _tim_cot(tieu_de: list[str], *ten: str) -> int | None:
    for mot in ten:
        if mot in tieu_de:
            return tieu_de.index(mot)
    return None


def _chuan_username(chu: str) -> str:
    return chu.strip().lstrip("@").strip().lower()


# ---------- Đổi trên TikTok ----------


def doi_mot(may: MayChu, ho_so: HoSo, thu_muc_log: Path, chi_kiem: bool = False) -> KetQua:
    """Một profile. chi_kiem: điền form để TikTok kiểm @, rồi Cancel, không lưu."""
    pid = ho_so.profile_id
    nhat = _NhatKy(thu_muc_log / f"doi-ho-so-{pid}.log")
    nhat.ghi(f"Profile {pid} · @{ho_so.username} · {ho_so.ten}")
    try:
        return _lam(may, ho_so, nhat, chi_kiem)
    except (LoiMayChu, TimeoutError, RuntimeError) as exc:
        anh = _chup_loi(may, pid, thu_muc_log)
        nhat.ghi(f"Lỗi: {exc}")
        if anh:
            nhat.ghi(f"Ảnh: {anh}")
        return KetQua(pid, False, str(exc), str(anh or ""), proxy_chet=la_loi_proxy(str(exc)))


def _lam(may: MayChu, ho_so: HoSo, nhat: _NhatKy, chi_kiem: bool) -> KetQua:
    pid = ho_so.profile_id
    _mo_profile(may, pid, nhat)
    username_cu = _username_dang_nhap(may, pid)
    if not username_cu:
        raise RuntimeError("TikTok chưa đăng nhập ở profile này (không đọc được username).")
    cu = _doc_trang_ho_so(may, pid, username_cu)
    api = _doc_api_ho_so(may, pid)   # 12/12: trang co the con ban cu → API la so that (tranh doi lai cai da doi, ten khoa 7 ngay)
    if api.get("username"):
        cu.update({k: api[k] for k in ("username", "ten", "bio")})
    nhat.ghi(f"Hiện tại{' (API)' if api.get('username') else ''}: @{cu['username']} · {cu['ten']!r} · bio {cu['bio']!r}")
    can = _truong_can_doi(cu, ho_so)
    if not can:
        nhat.ghi("Đã đúng sẵn, không đổi")
        return KetQua(pid, True, f"Đã đúng sẵn (@{ho_so.username}), không đổi.", username=ho_so.username)

    _mo_form(may, pid)
    form = _cho_form_on_dinh(may, pid, cu)
    tat = [ten for ten, khoa in (("username", "u_tat"), ("ten", "ten_tat"), ("bio", "bio_tat")) if ten in can and form.get(khoa)]
    # Ô bị khoá (người bán vừa đổi @/tên trước khi giao acc, 382/630 ngày 23/10): vẫn lưu phần còn lại, báo chưa xong.
    ghi_chu = []
    if "username" in tat:
        can.remove("username")
        ghi_chu.append("@ chưa đổi được: ô đang khóa (TikTok chỉ cho đổi @ 30 ngày/lần).")
        nhat.ghi(ghi_chu[-1])
    if "ten" in tat:
        can.remove("ten")
        ghi_chu.append("Tên chưa đổi được: ô đang khóa (TikTok chỉ cho đổi tên 7 ngày/lần).")
        nhat.ghi(ghi_chu[-1])
    if not can:
        _huy(may, pid)
        return KetQua(pid, False, " ".join(ghi_chu) + " Không còn gì để đổi, chưa lưu.", username=cu["username"])

    if "username" in can:
        # 05/12: @ da co nguoi dung (12/40 nick toi 04/12 hong vi vay, khong ai lam lai) → tu thu toi da 4 bien the
        goc = ho_so.username
        for ung in [goc] + _bien_the_username(goc, pid):
            ho_so.username = ung
            for lan in range(3):
                if lan:
                    time.sleep(3 * lan)
                may.goi("browser_type", {"profile": pid, "selector": _SEL_USERNAME, "value": ho_so.username})
                trang_thai, chu = _cho_kiem_username(may, pid, ho_so.username)
                nhat.ghi(f"Kiểm @{ho_so.username}: {trang_thai} {chu}".rstrip())
                if trang_thai in ("trong", "khong_dung_duoc"):
                    break
            if trang_thai != "khong_dung_duoc":
                break
        if trang_thai == "trong" and ho_so.username != goc:
            nhat.ghi(f"@{goc} đã có người dùng → dùng @{ho_so.username}")
        if trang_thai != "trong":
            _huy(may, pid)
            ly_do = (chu or "TikTok chưa trả lời").rstrip(".")
            if trang_thai == "khong_dung_duoc":
                return KetQua(pid, False, f"@{ho_so.username} không dùng được: {ly_do}. Chưa lưu gì.")
            return KetQua(pid, False, f"TikTok chưa kiểm được @{ho_so.username} sau 3 lần ({ly_do}), có thể do mạng chậm. Chưa lưu gì, chạy lại profile này sau.")
    if "ten" in can:
        may.goi("browser_type", {"profile": pid, "selector": _SEL_TEN, "value": ho_so.ten})
    if "bio" in can:
        may.goi("browser_type", {"profile": pid, "selector": _SEL_BIO, "value": ho_so.bio})
    time.sleep(1)
    form = _doc_form(may, pid)
    lech = [ten for ten in can if not _giong(form.get(ten), getattr(ho_so, ten))]
    if lech:
        nhat.ghi("Gõ lại: " + ", ".join(lech))
        for ten in lech:
            may.goi("browser_type", {"profile": pid, "selector": _SEL_THEO_TRUONG[ten], "value": getattr(ho_so, ten)})
        time.sleep(1.5)
        form = _doc_form(may, pid)
        lech = [ten for ten in can if not _giong(form.get(ten), getattr(ho_so, ten))]
    if lech:
        for ten in lech:
            nhat.ghi(f"Form {ten}: {form.get(ten)!r} ≠ {getattr(ho_so, ten)!r}")
        _huy(may, pid)
        raise RuntimeError("Điền form không khớp ở: " + ", ".join(lech) + ". Chưa lưu gì.")

    if chi_kiem:
        _huy(may, pid)
        phan = f"@{ho_so.username} còn trống" if "username" in can else f"@{ho_so.username} là @ hiện tại"
        nhat.ghi(f"Chỉ kiểm: {phan}, đã Cancel")
        return KetQua(pid, True, f"Chỉ kiểm: {phan}; sẽ đổi {', '.join(can)}. Chưa lưu.", username=ho_so.username)

    nhat.ghi("Bấm Save (" + ", ".join(can) + ")")
    _luu(may, pid, nhat)
    moi = _cho_ket_qua(may, pid, ho_so, can)
    nhat.ghi(f"Sau khi lưu{' (API)' if moi.get('nguon') == 'api' else ''}: @{moi['username']} · {moi['ten']!r} · bio {moi['bio']!r}")
    sai = [ten for ten in can if not _giong(moi.get(ten), getattr(ho_so, ten))]
    if sai:
        return KetQua(pid, False, "Đã bấm Save nhưng TikTok chưa nhận: " + ", ".join(sai) + ".", username=moi["username"])
    chu = f"Đã đổi {', '.join(can)} → @{moi['username']}."
    if ghi_chu:
        chu += " " + " ".join(ghi_chu)
    # 14/12: nick moi bi TikTok khoa ten 7 ngay (13/12: 38/40 nick) — khong phai loi; ghi ten_cho de 7 ngay sau doi tiep
    chi_khoa_ten = bool(ghi_chu) and all(g.startswith("Tên chưa đổi") for g in ghi_chu)
    if chi_khoa_ten:
        ghi_ten_cho(pid, ho_so)
    return KetQua(pid, not ghi_chu or chi_khoa_ten, chu, username=moi["username"])


TEP_TEN_CHO = Path(__file__).resolve().parent.parent / "data" / "ho_so_tu_dong" / "ten_cho.json"


def ghi_ten_cho(pid: int, ho_so: HoSo) -> None:
    """Nick da doi @/bio nhung ten dang khoa 7 ngay → ho_so_tu_dong.py doi ten lai sau 7 ngay."""
    import datetime as _dt
    try:
        d = json.loads(TEP_TEN_CHO.read_text(encoding="utf-8")) if TEP_TEN_CHO.exists() else {}
        d[str(pid)] = {"ten": ho_so.ten, "username": ho_so.username, "bio": ho_so.bio, "tu": _dt.date.today().isoformat()}
        TEP_TEN_CHO.parent.mkdir(parents=True, exist_ok=True)
        TEP_TEN_CHO.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    except Exception:
        pass


def _truong_can_doi(cu: dict, ho_so: HoSo) -> list[str]:
    return [ten for ten in ("username", "ten", "bio") if not _giong(cu.get(ten), getattr(ho_so, ten))]


def _giong(a: Any, b: Any) -> bool:
    """So sánh bỏ U+FE0F (biến thể emoji) và khoảng trắng thừa, vì TikTok có thể lưu emoji khác chút."""
    chuan = lambda x: re.sub(r"\s+", " ", str(x or "").replace("\ufe0f", "")).strip()
    return chuan(a) == chuan(b)


def _mo_profile(may: MayChu, pid: int, nhat: _NhatKy) -> None:
    nhat.ghi("Mở profile")
    mo = may.json_tool("browser_open", {"profiles": [pid], "startUrl": TRANG_CHU}, timeout=120)
    if isinstance(mo, dict):
        for dong in mo.get("results") or []:
            if dong.get("id") == pid and dong.get("ok") is False:
                loi = str(dong.get("error") or "")
                if "already running" in loi.lower():
                    nhat.ghi("Profile đang mở, dùng tiếp")
                    continue
                raise RuntimeError(loi or "Không mở được profile")
    time.sleep(3)


def _username_dang_nhap(may: MayChu, pid: int) -> str:
    for _ in range(3):
        try:
            kq = may.eval_js(pid, _JS_PHIEN)
        except LoiMayChu:
            kq = None
        if isinstance(kq, dict) and kq.get("ok"):
            return str(kq.get("ten") or "")
        time.sleep(2)
    return ""


def _doc_trang_ho_so(may: MayChu, pid: int, username: str, cho: float = CHO_FORM_GIAY) -> dict:
    _goto(may, pid, f"https://www.tiktok.com/@{username}?lang=en")
    han = time.monotonic() + cho
    while True:
        kq = may.eval_js(pid, _JS_HO_SO)
        if isinstance(kq, dict) and kq.get("ok"):
            return {"username": str(kq.get("username") or ""), "ten": str(kq.get("ten") or ""), "bio": str(kq.get("bio") or "")}
        if time.monotonic() > han:
            raise TimeoutError(f"Không đọc được trang hồ sơ @{username}")
        time.sleep(2)


def _mo_form(may: MayChu, pid: int) -> None:
    """Bấm Edit profile rồi chờ form. Không bấm lại khi đang có hộp thoại (form đang tải qua proxy chậm):
    bấm đè lúc đó trúng lớp nền và đóng form (profile 111, 113 ngày 10/10)."""
    _cho_nut_sua(may, pid)
    for _ in range(2):
        try:
            may.goi("browser_click", {"profile": pid, "selector": _SEL_MO_FORM})
        except LoiMayChu:
            pass
        han = time.monotonic() + CHO_FORM_GIAY
        while True:
            f = _doc_form(may, pid)
            if f.get("mo"):
                return
            if time.monotonic() > han and not f.get("hop_khac"):
                break
            if time.monotonic() > han + CHO_FORM_GIAY:
                break
            time.sleep(1)
    raise TimeoutError("Không mở được form Edit profile (không thấy nút Edit profile — có phải trang của chính acc không?)")


def _cho_form_on_dinh(may: MayChu, pid: int, cu: dict) -> dict:
    """Form mở xong TikTok mới nạp giá trị hiện tại vào ô; gõ trước lúc đó thì bị ghi đè (108, 10/10).
    Chờ tới khi tên/bio trong form bằng giá trị hiện tại, 2 lần đọc liền nhau (ô @ bị khóa thì không có input)."""
    han = time.monotonic() + 10
    truoc = None
    form = _doc_form(may, pid)
    while time.monotonic() < han:
        form = _doc_form(may, pid)
        khop = (form.get("username") in (cu["username"], None) and _giong(form.get("ten"), cu["ten"])
                and _giong(form.get("bio"), cu["bio"]))
        hien = (form.get("username"), form.get("ten"), form.get("bio")) if khop else None
        if hien and hien == truoc:
            return form
        truoc = hien
        time.sleep(1)
    return form


def _cho_nut_sua(may: MayChu, pid: int) -> None:
    """Proxy chậm thì nút Edit profile còn là khung xám hơn 30 giây (profile 122 ngày 10/10). Chờ, rồi tải lại.
    Giờ cao điểm Nord (23/10 tối, ~40% acc) tải lại 1 lần vẫn còn khung xám → tải lại tới 2 lần."""
    for lan in range(3):
        han = time.monotonic() + CHO_NUT_GIAY
        while time.monotonic() < han:
            if may.eval_js(pid, _JS_CO_NUT_SUA):
                return
            time.sleep(2)
        if lan < 2:
            url = may.eval_js(pid, "location.href")
            if isinstance(url, str) and url.startswith("http"):
                _goto(may, pid, url)


def _doc_form(may: MayChu, pid: int) -> dict:
    kq = may.eval_js(pid, _JS_FORM)
    return kq if isinstance(kq, dict) else {"mo": False}


def _bien_the_username(goc: str, pid: int) -> list[str]:
    """05/12: 4 bien the khi @ goc da co nguoi dung. Luat TikTok: chu/so/_/. , toi da 24 ky tu, khong ket thuc bang '.'."""
    import random
    r = random.Random(pid)   # on dinh theo profile: chay lai ra cung bien the
    goc = goc.strip(".")[:18]
    duoi = [".hq", ".daily", ".tv", f"_{r.randint(10, 99)}", f".{r.randint(100, 999)}", ".official"]
    ra = []
    for d in duoi:
        u = (goc + d)[:24].rstrip(".")
        if u != goc and u not in ra:
            ra.append(u)
    return ra[:4]


def _cho_kiem_username(may: MayChu, pid: int, username: str) -> tuple[str, str]:
    """('trong' | 'khong_dung_duoc' | 'chua_ro' | 'het_gio', chữ lỗi). Cần 2 lần đọc giống nhau liền nhau.

    "Include at least 2 characters" với @ đủ dài là lỗi của lúc ô vừa bị xóa để gõ, chưa được thay bằng
    kết quả kiểm thật (proxy chậm): coi là chưa rõ, không phải @ đã có người (103, 120 ngày 10/10).
    """
    han = time.monotonic() + CHO_KIEM_USERNAME_GIAY
    truoc = None
    time.sleep(1.5)
    while time.monotonic() < han:
        f = _doc_form(may, pid)
        if f.get("username") == username:
            if f.get("u_loi") == "true":
                loi = _dong_loi(str(f.get("u_chu") or ""))
                hien = ("chua_ro" if "at least 2 characters" in loi and len(username) >= 2 else "khong_dung_duoc", loi)
            elif f.get("u_loi") == "false" and f.get("u_tich") and f.get("luu_tat") is False:
                hien = ("trong", "")
            else:
                hien = None
            if hien and hien == truoc:
                return hien
            truoc = hien
        time.sleep(1)
    return "het_gio", "TikTok chưa trả kết quả kiểm @"


def _dong_loi(chu: str) -> str:
    for dong in chu.splitlines():
        dong = dong.strip()
        if dong and not dong.startswith("www.tiktok.com") and not dong.startswith("Usernames can only"):
            return dong
    return "TikTok báo @ không hợp lệ"


def _luu(may: MayChu, pid: int, nhat: _NhatKy) -> None:
    """Bấm Save, bấm Confirm trên hộp "Set username and nickname?", chờ form và hộp đóng.

    Hộp xác nhận có câu "once every 30 days" nhưng không phải lỗi. Sau khi bấm Confirm, nút xám đi trong lúc
    TikTok lưu; hộp còn hiện thêm vài giây. Báo lỗi lúc đó rồi Cancel + đóng trình duyệt làm hỏng lần lưu (93, 10/10).
    """
    _an_thong_bao(may, pid, nhat)   # popup "started following you" góc phải che nút Save (18,26,54 ngày 01/12)
    may.goi("browser_click", {"profile": pid, "selector": _SEL_LUU})
    han = time.monotonic() + CHO_LUU_GIAY
    da_bam: set[str] = set()
    st: dict = {}
    thu_lai = 0
    lan_bat_lai = 0
    lan_im = 0
    bam_lai_luu = 0
    while time.monotonic() < han:
        time.sleep(1.5)
        _an_thong_bao(may, pid, nhat)   # thông báo có thể hiện thêm trong lúc chờ, che nút Confirm
        st = may.eval_js(pid, _JS_SAU_LUU)
        if not isinstance(st, dict):
            st = {}
            continue
        hop = st.get("hop") or []
        if not st.get("popup") and not hop:
            nhat.ghi("Form đã đóng")
            return
        # Bấm Save mà form vẫn mở, Save còn bấm được, không hộp thoại, không thông báo = lần bấm không ăn (104, 10/10).
        lan_im = lan_im + 1 if (st.get("popup") and st.get("luu_bat") and not hop and not (st.get("toast") or [])) else 0
        if lan_im >= 3 and bam_lai_luu < 2:
            bam_lai_luu += 1
            nhat.ghi(f"Save chưa có phản ứng → bấm lại (lần {bam_lai_luu})")
            may.goi("browser_click", {"profile": pid, "selector": _SEL_LUU})
            lan_im = 0
            continue
        nut = next(((n, h) for h in hop for n in _NUT_XAC_NHAN if n in (h.get("nut") or []) and n not in da_bam), None)
        if nut:
            ten_nut, h = nut
            chu = h.get("chu") or ""
            if ten_nut == "OK" and any(m in chu.lower() for m in _CHU_LOI_LUU):
                _bam_nut_hop(may, pid, ten_nut)
                raise RuntimeError(f"TikTok từ chối lưu: {_rut_gon(chu)}")
            nhat.ghi(f"Hộp xác nhận: {_rut_gon(chu)} → bấm {ten_nut}")
            _bam_nut_hop(may, pid, ten_nut)
            da_bam.add(ten_nut)
            continue
        # Đã bấm Confirm mà hộp còn và nút bấm được trở lại (lúc đang lưu nút xám) = lần lưu lỗi,
        # thường kèm "Something went wrong. Please try again." → bấm Confirm lại (97, 10/10).
        toast = st.get("toast") or []
        bat_lai = any(n in (h.get("bat") or []) for h in hop for n in da_bam)
        lan_bat_lai = lan_bat_lai + 1 if bat_lai else 0
        loi_tam = any(m in t.lower() for t in toast for m in _CHU_THU_LAI)
        if bat_lai and (loi_tam or lan_bat_lai >= 2):
            ly_do = _rut_gon(toast[0]) if toast else "hộp xác nhận vẫn còn"
            if thu_lai < 2:
                thu_lai += 1
                nhat.ghi(f"TikTok chưa lưu ({ly_do}) → bấm lại sau 3 giây (lần {thu_lai})")
                time.sleep(3)
                da_bam.clear()
                lan_bat_lai = 0
                han = max(han, time.monotonic() + 20)
                continue
            raise RuntimeError(f"TikTok từ chối lưu sau 3 lần: {ly_do}")
        # Hộp có nút xác nhận (đã bấm, đang lưu) thì chờ; chỉ dò lỗi trong thông báo và hộp không có nút xác nhận.
        # Còn hộp xác nhận thì thông báo "try again" (có thể của lần trước) để nhánh nút bấm-được-lại ở trên xử lý.
        co_hop_xac_nhan = any(n in (h.get("nut") or []) for h in hop for n in _NUT_XAC_NHAN)
        hop_loi = [h.get("chu") or "" for h in hop if not any(n in (h.get("nut") or []) for n in _NUT_XAC_NHAN)]
        for chu in [*toast, *hop_loi]:
            if co_hop_xac_nhan and any(m in chu.lower() for m in _CHU_THU_LAI):
                continue
            if any(m in chu.lower() for m in _CHU_LOI_LUU):
                raise RuntimeError(f"TikTok từ chối lưu: {_rut_gon(chu)}")
    con = " | ".join(_rut_gon(h.get("chu") or "") for h in st.get("hop") or [])
    raise TimeoutError(f"Bấm Save nhưng form chưa đóng sau {CHO_LUU_GIAY} giây: " + (con or _rut_gon(_bo_chu_co_dinh(st.get("popup_chu") or ""))))


def _bo_chu_co_dinh(chu: str) -> str:
    """Bỏ các dòng hướng dẫn luôn có trên form để lộ ra dòng lỗi (nếu có)."""
    co_dinh = ("Edit profile", "Profile photo", "Username", "Name", "Bio", "Cancel", "Save", "www.tiktok.com/@",
               "Usernames can only contain", "Your nickname can only be changed")
    return " | ".join(d.strip() for d in chu.splitlines() if d.strip() and not any(d.strip().startswith(c) for c in co_dinh))


def _an_thong_bao(may: MayChu, pid: int, nhat: _NhatKy | None = None) -> None:
    """Ẩn popup thông báo "… started following you" (góc phải) che nút Save/Confirm.

    Nick có follower, khi mở form sửa hồ sơ TikTok hay bật thẻ thông báo follow ở góc phải, đè lên
    nút Save/Confirm làm browser_click trượt → "form chưa đóng" (18, 26, 54 ngày 01/12). Ẩn thẻ đó đi
    (display:none) để click rơi đúng nút. Chỉ ẩn thẻ nổi, chữ ngắn, khớp "started following you" và
    KHÔNG thuộc form sửa hồ sơ / hộp xác nhận đổi @ (để không đụng nhầm).

    08/12: nick proxy châu Âu (FR 54-59 M2) còn bị bảng cookie "Allow cookies from TikTok" đè đáy màn hình,
    che nút Save → bấm "Decline optional cookies" (chỉ giữ cookie bắt buộc)."""
    try:
        if may.eval_js(pid, _JS_TU_CHOI_COOKIE):
            if nhat:
                nhat.ghi("Bảng cookie che nút → bấm Decline optional cookies")
            time.sleep(1.5)
        n = may.eval_js(pid, _JS_AN_THONG_BAO)
    except LoiMayChu:
        return
    if n and nhat:
        nhat.ghi(f"Ẩn {n} popup thông báo che nút")


def _bam_nut_hop(may: MayChu, pid: int, nut: str) -> None:
    script = _JS_DANH_DAU_NUT.replace("__NUT__", json.dumps(nut))
    if may.eval_js(pid, script):
        may.goi("browser_click", {"profile": pid, "selector": '[data-tm-bam="1"]'})


def _cho_ket_qua(may: MayChu, pid: int, ho_so: HoSo, can: list[str]) -> dict:
    """Mở lại trang hồ sơ (dữ liệu trang chỉ mới sau khi tải lại), thử vài lần vì TikTok cập nhật chậm."""
    ten_trang = ho_so.username if "username" in can else _username_dang_nhap(may, pid) or ho_so.username
    moi: dict = {}
    for lan in range(4):
        if lan:
            time.sleep(4)
        try:
            moi = _doc_trang_ho_so(may, pid, ten_trang, cho=10)
        except TimeoutError:
            continue
        if all(_giong(moi.get(ten), getattr(ho_so, ten)) for ten in can):
            return moi
    # 12/12: trang /@username (SSR) giu ban CU cua ten/bio hang gio sau khi doi → bao "TikTok chua nhan" OAN
    # (10–12/12 M1 bao 0/40 ca 3 lan, check_user cho thay da doi dung). Hoi thang API tai khoan qua app (chi doc).
    # 13/12: API cung cham — ngay sau Save tra bio cu, vai phut sau moi dung (254/255: bao 0/40 oan) → hoi lai toi ~90s
    api: dict = {}
    for lan in range(4):
        if lan:
            time.sleep(30)
        api = _doc_api_ho_so(may, pid) or api
        if api.get("username") and all(_giong(api.get(ten), getattr(ho_so, ten)) for ten in can):
            return api
    if api.get("username"):
        return api
    if not moi:
        moi = {"username": _username_dang_nhap(may, pid), "ten": "?", "bio": "?"}
    return moi


def _doc_api_ho_so(may: MayChu, pid: int) -> dict:
    """check_user cua app (API TikTok, chi doc) → {username, ten, bio}; loi → {}."""
    try:
        d = may.json_tool("check_user", {"profile": pid}, timeout=60)
        i = (d.get("info") or {}) if isinstance(d, dict) else {}
        if not i.get("success"): return {}
        return {"username": i.get("username") or "", "ten": i.get("nickname") or "", "bio": i.get("bio") or "", "nguon": "api"}
    except Exception:
        return {}


def _huy(may: MayChu, pid: int) -> None:
    try:
        if _doc_form(may, pid).get("mo"):
            may.goi("browser_click", {"profile": pid, "selector": _SEL_HUY})
    except LoiMayChu:
        pass


def _goto(may: MayChu, pid: int, url: str) -> None:
    may.goi("browser_goto", {"profile": pid, "url": url, "waitUntil": "domcontentloaded"}, timeout=60)


def _rut_gon(chu: str) -> str:
    return re.sub(r"\s+", " ", chu).strip()[:160]


def _chup_loi(may: MayChu, profile_id: int, thu_muc: Path) -> Path | None:
    try:
        return may.chup(profile_id, thu_muc / f"loi-doi-ho-so-{profile_id}.jpg")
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

# Dữ liệu SSR của trang /@username; không có thì đọc chữ trên trang.
_JS_HO_SO = """(() => {
  try {
    const s = document.getElementById('__UNIVERSAL_DATA_FOR_REHYDRATION__');
    const u = s && JSON.parse(s.textContent).__DEFAULT_SCOPE__['webapp.user-detail'];
    const user = u && u.userInfo && u.userInfo.user;
    if (user && user.uniqueId) return {ok: true, username: user.uniqueId, ten: user.nickname || '', bio: user.signature || ''};
  } catch (e) {}
  const t = sel => ((document.querySelector(sel) || {}).innerText || '').trim();
  const bio = t('[data-e2e="user-bio"]');
  return {ok: !!t('[data-e2e="user-title"]'), username: t('[data-e2e="user-title"]'),
          ten: t('[data-e2e="user-subtitle"]'), bio: bio === 'No bio yet.' ? '' : bio};
})()"""

_JS_CO_NUT_SUA = "!!document.querySelector('button[data-e2e=\"edit-profile-entrance\"]')"

_JS_FORM = """(() => {
  const p = document.querySelector('[data-e2e="edit-profile-popup"]');
  if (!p) {
    const hien = el => { const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden'; };
    return {mo: false, hop_khac: [...document.querySelectorAll('[role="dialog"], [aria-modal="true"]')].some(hien)};
  }
  const q = s => p.querySelector(s);
  const khung = q('[data-e2e="edit-profile-username-input"]');
  const u = khung && khung.querySelector('input');
  const n = q('[data-e2e="edit-profile-name-input"] input');
  const b = q('textarea[data-e2e="edit-profile-bio-input"]');
  const luu = q('[data-e2e="edit-profile-save"]');
  // Ô bị khoá thì TikTok không có input, chỉ hiện chữ "... You can change it again after Oct 25, 2026." (630, 23/10).
  // Dòng "can only be changed every 7 days" lúc nào cũng có → chỉ dò cụm "change it again after".
  const khoa = re => !![...p.querySelectorAll('div, p, span')].find(x => x.children.length === 0 && re.test(x.innerText || ''));
  return {mo: true,
    username: u ? u.value : null, u_tat: u ? u.disabled : khoa(/username[^]*change it again after/i),
    u_loi: u ? u.getAttribute('aria-invalid') : null,
    u_tich: !!(khung && khung.querySelector('svg')), u_chu: khung ? khung.innerText : '',
    ten: n ? n.value : null, ten_tat: n ? n.disabled : khoa(/nickname[^]*change it again after/i),
    bio: b ? b.value : null, bio_tat: !!(b && b.disabled),
    luu_tat: luu ? luu.disabled : null};
})()"""

_JS_SAU_LUU = """(() => {
  const hien = el => { if (!el) return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden'; };
  const p = document.querySelector('[data-e2e="edit-profile-popup"]');
  const hop = [...document.querySelectorAll('[role="dialog"], [aria-modal="true"]')]
    .filter(d => hien(d) && !(p && (d.contains(p) || p.contains(d))))
    .map(d => ({chu: (d.innerText || '').slice(0, 400),
                nut: [...d.querySelectorAll('button')].filter(hien).map(b => b.innerText.trim()).filter(Boolean),
                bat: [...d.querySelectorAll('button')].filter(b => hien(b) && !b.disabled && b.getAttribute('aria-disabled') !== 'true')
                       .map(b => b.innerText.trim()).filter(Boolean)}));
  const toast = [...document.querySelectorAll('[role="alert"], [class*="toast" i]')]
    .filter(hien).map(x => (x.innerText || '').trim()).filter(Boolean);
  const luu = p && p.querySelector('[data-e2e="edit-profile-save"]');
  return {popup: hien(p), popup_chu: p ? (p.innerText || '').slice(0, 800) : '', hop, toast, luu_bat: !!(luu && !luu.disabled)};
})()"""

_JS_DANH_DAU_NUT = """(() => {
  document.querySelectorAll('[data-tm-bam]').forEach(x => x.removeAttribute('data-tm-bam'));
  const hien = el => { if (!el) return false; const r = el.getBoundingClientRect(); return r.width > 0 && r.height > 0 && getComputedStyle(el).visibility !== 'hidden'; };
  const p = document.querySelector('[data-e2e="edit-profile-popup"]');
  for (const d of document.querySelectorAll('[role="dialog"], [aria-modal="true"]')) {
    if (!hien(d) || (p && (d.contains(p) || p.contains(d)))) continue;
    const b = [...d.querySelectorAll('button')].find(x => hien(x) && x.innerText.trim() === __NUT__);
    if (b) { b.setAttribute('data-tm-bam', '1'); return true; }
  }
  return false;
})()"""

# Bảng cookie EU có thể nằm trong shadow DOM (thẻ tiktok-cookie-banner) nên dò cả shadowRoot. True = vừa bấm.
_JS_TU_CHOI_COOKIE = """(() => {
  const tim = goc => {
    for (const el of goc.querySelectorAll('*')) {
      if (el.tagName === 'BUTTON' && (el.innerText || '').trim() === 'Decline optional cookies'
          && el.getBoundingClientRect().height > 0) return el;
      const trong = el.shadowRoot && tim(el.shadowRoot);
      if (trong) return trong;
    }
    return null;
  };
  const nut = tim(document);
  if (!nut) return false;
  nut.click();
  return true;
})()"""

# Ẩn thẻ thông báo "… started following you" ở góc phải che nút Save/Confirm. Chỉ ẩn thẻ NỔI
# (position fixed/absolute), chữ ngắn, khớp cụm follow, không thuộc form sửa hồ sơ. Trả số thẻ đã ẩn.
_JS_AN_THONG_BAO = """(() => {
  const p = document.querySelector('[data-e2e="edit-profile-popup"]');
  const lienQuan = el => p && (el.contains(p) || p.contains(el));
  const hien = el => { const r = el.getBoundingClientRect(); const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none'; };
  const re = /started following you|followed you|follow back/i;
  const ung = new Set();
  for (const el of document.querySelectorAll('div,section,aside,li')) {
    if (lienQuan(el) || !hien(el)) continue;
    const t = (el.innerText || '').trim();
    if (!t || t.length > 160 || !re.test(t)) continue;
    const pos = getComputedStyle(el).position;
    if (pos !== 'fixed' && pos !== 'absolute') continue;
    // Leo lên thẻ cha ngoài cùng vẫn còn nhỏ (cả cụm thẻ thông báo), để ẩn trọn thẻ.
    let box = el;
    while (box.parentElement && !lienQuan(box.parentElement)) {
      const pp = box.parentElement;
      if (pp.tagName === 'BODY' || pp.tagName === 'MAIN') break;
      if ((pp.innerText || '').trim().length > 220) break;
      box = pp;
    }
    if (!lienQuan(box)) ung.add(box);
  }
  let n = 0;
  for (const b of ung) { b.style.setProperty('display', 'none', 'important'); n++; }
  return n;
})()"""
