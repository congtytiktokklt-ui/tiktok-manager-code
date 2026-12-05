"""Phase 1: thêm email khôi phục smvmail cho tài khoản Microsoft đã đăng nhập.

Profile mở bằng Tiktok Manager. Xong việc thì trình duyệt vẫn mở.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

from tool_profile.du_lieu import mail_nhan_ma
from tool_profile.laya_nhan import NhanLaya, nhan_buoc
from tool_profile.mcp_client import LoiMayChu, MayChu, la_loi_proxy
from tool_profile.nhan_trang import Trang, ly_do_loi, tach_cac_ma

TRANG_THEM = "https://account.live.com/proofs/Add?mkt=en-US"
TRANG_HOP_THU = "https://outlook.live.com/mail/0/?culture=en-us"
CHO_MAIL_GIAY = 150
CHO_TRANG_GIAY = 360

_JS_TRANG = """(() => ({
  url: location.href,
  title: document.title,
  text: (document.body && document.body.innerText || '').slice(0, 2500),
  ids: [...document.querySelectorAll('input,button')].map(e => e.id).filter(Boolean)
}))()"""

_JS_O_EMAIL = """(() => {
  const thay = (e) => {
    const r = e.getBoundingClientRect();
    return r.width > 20 && r.height > 10;
  };
  const ds = [...document.querySelectorAll('input')].filter(e => {
    if (e.disabled || e.readOnly || !thay(e)) return false;
    const t = (e.type || 'text').toLowerCase();
    return t === 'email' || t === 'text' || t === '';
  });
  const diem = (e) => {
    const lab = e.labels && e.labels[0] ? e.labels[0].innerText : '';
    const chu = [e.id, e.name, e.type, e.placeholder, e.getAttribute('aria-label'), e.getAttribute('autocomplete'), lab]
      .join(' ').toLowerCase();
    if (e.type === 'email' || chu.includes('email')) return 3;
    return 1;
  };
  ds.sort((a, b) => diem(b) - diem(a));
  const o = ds[0];
  if (!o || diem(o) < 2) return {ok: false};
  o.id = 'oEmailPhase1';
  o.focus();
  return {ok: true, sel: '#oEmailPhase1'};
})()"""

_UU_TIEN_TAB = (
    "Enter your code",
    "Add an email address",
    "Let's protect your account",
    "Help protect your account",
    "Almost there",
    "Is your security info still accurate?",
    "Verify your email",
    "Microsoft account notice",
    "Sign in",
)


GIOI_HAN_GUI_LAI = 2   # số lần bấm "gửi lại mã" bên Microsoft khi smvmail 2 lần tải vẫn chưa có mã


class BoQuaPhase1(Exception):
    """Tài khoản cần BỎ QUA ở Phase 1 (vd shop đã thêm sẵn mail khôi phục khác) — không phải lỗi để chạy lại."""


def _ghi_bo_qua(profile_id: int, email: str, ly_do: str) -> None:
    da = Path(__file__).resolve().parents[1] / "data"
    da.mkdir(exist_ok=True)
    tep = da / "phase1_bo_qua.json"
    d = {}
    if tep.exists():
        try:
            d = json.loads(tep.read_text(encoding="utf-8"))
        except ValueError:
            d = {}
    d[str(profile_id)] = {"email": email, "ly_do": ly_do, "ngay": dt.datetime.now().isoformat(timespec="seconds")}
    tep.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


@dataclass
class KetQua:
    profile_id: int
    email: str
    ok: bool
    chu: str
    anh: str = ""
    proxy_chet: bool = False
    bo_qua: bool = False


@dataclass
class _TienDo:
    da_xac_nhan: bool = False
    thu_cu: set[str] = field(default_factory=set)
    ma_cu: set[str] = field(default_factory=set)
    ma: str = ""
    loi_tam: int = 0
    loi_mang: int = 0
    gioi_thieu: int = 0


def them_email(
    may: MayChu,
    profile_id: int,
    email: str,
    thu_muc_log: Path,
    laya: NhanLaya | None = None,
    mat_khau_outlook: str = "",
) -> KetQua:
    thu_muc_log.mkdir(parents=True, exist_ok=True)
    nhat = _NhatKy(thu_muc_log / f"profile-{profile_id}.log")
    try:
        mail_ma = mail_nhan_ma(email)
    except ValueError as exc:
        nhat.ghi(f"Lỗi: {exc}")
        return KetQua(profile_id, email, False, str(exc))
    nhat.ghi(f"Profile {profile_id} · {email} · email khôi phục {mail_ma}")
    try:
        _mo_trang(may, profile_id, nhat)
        chu = _vong_trang(may, profile_id, email, mail_ma, mat_khau_outlook, nhat, laya)
    except BoQuaPhase1 as exc:
        _ghi_bo_qua(profile_id, email, str(exc))
        nhat.ghi(f"BỎ QUA: {exc}")
        return KetQua(profile_id, email, False, f"BỎ QUA: {exc}", bo_qua=True)
    except (LoiMayChu, TimeoutError, RuntimeError) as exc:
        chu_loi = str(exc).replace(mat_khau_outlook, "***") if mat_khau_outlook else str(exc)
        anh = _chup_loi(may, profile_id, thu_muc_log)
        nhat.ghi(f"Lỗi: {chu_loi}")
        if anh:
            nhat.ghi(f"Ảnh: {anh}")
        return KetQua(profile_id, email, False, chu_loi, str(anh or ""), la_loi_proxy(chu_loi))
    nhat.ghi(chu)
    return KetQua(profile_id, email, True, chu)


def _mo_trang(may: MayChu, profile_id: int, nhat: _NhatKy) -> None:
    nhat.ghi("Mở profile")
    mo = may.json_tool(
        "browser_open",
        {"profiles": [profile_id], "startUrl": TRANG_THEM},
        timeout=120,
    )
    if isinstance(mo, dict):
        for dong in mo.get("results") or []:
            if dong.get("id") == profile_id and dong.get("ok") is False:
                loi = str(dong.get("error") or "")
                if "already running" in loi.lower():
                    nhat.ghi("Profile đang mở, dùng tiếp")
                    continue
                raise RuntimeError(loi or "Không mở được profile")
    time.sleep(2)
    may.goi(
        "browser_goto",
        {"profile": profile_id, "url": TRANG_THEM, "waitUntil": "domcontentloaded"},
        timeout=60,
    )


def _vong_trang(
    may: MayChu,
    profile_id: int,
    email: str,
    mail_ma: str,
    mat_khau_outlook: str,
    nhat: _NhatKy,
    laya: NhanLaya | None,
) -> str:
    han = time.time() + CHO_TRANG_GIAY
    tien = _TienDo()
    lap = {"loai": "", "so": 0}
    while time.time() < han:
        _roi_smvmail_neu_can(may, profile_id)
        trang = _doc_trang(may, profile_id)
        loai, ghi_laya = nhan_buoc(trang, laya)
        if loai != lap["loai"]:
            dong = f"Trang: {loai} · {trang.title}"
            if ghi_laya:
                dong += f" · {ghi_laya}"
            nhat.ghi(dong)
            lap = {"loai": loai, "so": 0}
        else:
            lap["so"] += 1
        if loai == "xong":
            return "Đã thêm email khôi phục. Outlook có thư security info. Giữ profile mở."
        if loai == "hop_thu" and tien.da_xac_nhan:
            return "Email khôi phục đã xong. Outlook đang mở. Giữ profile mở."
        if loai == "loi":
            ly = ly_do_loi(trang)
            if "không khớp" in ly.lower():   # shop đã đặt mail khôi phục khác → mail của mình không khớp
                raise BoQuaPhase1(f"shop đã thêm sẵn mail khôi phục khác, mail của mình không khớp ({ly})")
            raise RuntimeError(ly)
        if loai == "can_dang_nhap" and not email:
            raise RuntimeError("Profile chưa đăng nhập Microsoft. Đăng nhập profile này trước, rồi chạy lại Phase 1.")
        if loai == "nhap_mk" and not mat_khau_outlook:
            raise RuntimeError("Trang hỏi mật khẩu Outlook nhưng file không có mat_khau_outlook.")
        if loai == "hop_thu":
            if lap["so"] >= 2:
                raise TimeoutError("Vào Outlook nhưng không thấy bước thêm email bảo mật.")
            nhat.ghi("Đang ở Outlook, mở trang thêm email")
            _goto(may, profile_id, TRANG_THEM)
            continue
        if loai == "tai_khoan":
            # Đăng nhập xong Microsoft đưa sang trang thông tin tài khoản (323, 15/10).
            if lap["so"] >= 2:
                raise TimeoutError("Microsoft cứ quay về trang thông tin tài khoản, không mở được trang thêm email.")
            nhat.ghi("Đang ở trang thông tin tài khoản, mở trang thêm email")
            _goto(may, profile_id, TRANG_THEM)
            continue
        if loai == "gioi_thieu":
            # Nhập mật khẩu xong Microsoft đưa về trang giới thiệu account.microsoft.com (198, 16/10).
            # Đếm cả lượt, không theo `lap`: giữa hai lần có thể xen trang đăng nhập, tránh nhập mật khẩu lặp mãi.
            tien.gioi_thieu += 1
            if tien.gioi_thieu > 2:
                raise TimeoutError("Microsoft cứ đưa về trang giới thiệu tài khoản (chưa đăng nhập được), không mở được trang thêm email.")
            nhat.ghi("Đang ở trang giới thiệu tài khoản Microsoft, chờ 5 giây rồi mở trang thêm email")
            time.sleep(5)
            _goto(may, profile_id, TRANG_THEM)
            continue
        if loai == "loi_tam":
            tien.loi_tam += 1
            if tien.loi_tam <= 3:
                nhat.ghi("Microsoft báo lỗi tạm, tải lại")
                time.sleep(2)
                _goto(may, profile_id, TRANG_THEM)
                continue
            nhat.ghi("Trang tài khoản lỗi tạm, mở Outlook")
            tien.da_xac_nhan = True
            _goto(may, profile_id, TRANG_HOP_THU)
            continue
        if loai == "loi_mang":
            # Không coi là đã xác nhận như loi_tam: chưa biết Microsoft đã nhận mã hay chưa.
            tien.loi_mang += 1
            if tien.loi_mang > 3:
                raise RuntimeError("Trang Microsoft không phản hồi sau 3 lần tải lại (HTTP 5xx). Proxy quá chậm, chạy lại sau hoặc đổi proxy.")
            nhat.ghi("Trang lỗi mạng (máy chủ không phản hồi), tải lại")
            time.sleep(3)
            _goto(may, profile_id, TRANG_THEM)
            continue
        if loai == "dang_chuyen":
            if lap["so"] > 25:
                raise TimeoutError("Trang đứng ở bước chuyển.")
            time.sleep(1)
            continue
        if loai == "chua_ro":
            if tien.da_xac_nhan:
                nhat.ghi("Đã xác nhận security info, mở Outlook")
                _goto(may, profile_id, TRANG_HOP_THU)
                continue
            if lap["so"] >= 3:
                raise TimeoutError(f"Không nhận ra trang: {trang.title}")
            time.sleep(1)
            continue
        if lap["so"] >= 3:
            raise TimeoutError(f"Kẹt ở bước {loai}.")
        try:
            _lam(may, profile_id, loai, email, mail_ma, mat_khau_outlook, nhat, trang, tien)
        except RuntimeError as exc:
            nhat.ghi(str(exc))
        _cho_doi(may, profile_id, loai, laya)
    raise TimeoutError("Hết giờ mà chưa thêm email khôi phục.")


_JS_O_DANG_NHAP = """(() => {
  const o = document.querySelector('#usernameEntry') || document.querySelector('#i0116')
    || document.querySelector('input[type="email"]') || document.querySelector('input[name="loginfmt"]');
  if (!o) return {ok:false};
  if (!o.id) o.id = 'oMailMs';
  return {ok:true, sel:'#' + o.id};
})()"""

_JS_O_MAT_KHAU = """(() => {
  const o = document.querySelector('#passwordEntry') || document.querySelector('#i0118')
    || document.querySelector('input[type="password"]');
  if (!o) return {ok:false};
  if (!o.id) o.id = 'oMkMs';
  return {ok:true, sel:'#' + o.id};
})()"""


def _lam(
    may: MayChu,
    profile_id: int,
    loai: str,
    email: str,
    mail_ma: str,
    mat_khau_outlook: str,
    nhat: _NhatKy,
    trang: Trang,
    tien: _TienDo,
) -> None:
    if loai == "can_dang_nhap":
        nhat.ghi("Nhập mail Outlook")
        _dien_theo_js(may, profile_id, _JS_O_DANG_NHAP, email, "Không thấy ô mail Outlook")
        _bam_mot(may, profile_id, "Next", "Sign in")
    elif loai == "nhap_mk":
        nhat.ghi("Nhập mật khẩu Outlook")
        _dien_theo_js(may, profile_id, _JS_O_MAT_KHAU, mat_khau_outlook, "Không thấy ô mật khẩu Outlook")
        _bam_mot(may, profile_id, "Next", "Sign in")
    elif loai == "bao_ve":
        _xu_ly_bao_ve(may, profile_id, mail_ma, nhat, tien)
    elif loai == "gui_ma":
        _cho_ma_moi(may, profile_id, mail_ma, nhat, tien)
        nhat.ghi("Gửi mã mới tới email khôi phục")
        _bam_gui_ma(may, profile_id)
    elif loai == "da_co":
        nhat.ghi("Email khôi phục đã có, mở Outlook")
        tien.da_xac_nhan = True
        _goto(may, profile_id, TRANG_HOP_THU)
    elif loai == "them_mail":
        _cho_ma_moi(may, profile_id, mail_ma, nhat, tien)
        nhat.ghi("Nhập email khôi phục")
        _dien_email(may, profile_id, mail_ma)
        _bam_chu(may, profile_id, "Next")
    elif loai == "xac_nhan_mail":
        an = _mail_an_khac(trang, mail_ma)
        co_o = "proof-confirmation-email-input" in trang.ids
        if an and not co_o:   # trang hiện mail khác bị che + KHÔNG có ô nhập mail của mình → shop đã đặt sẵn mail khôi phục khác
            raise BoQuaPhase1(f'tài khoản đã có mail khôi phục khác do shop đặt ("{an}"), không có ô nhập mail của mình')
        _cho_ma_moi(may, profile_id, mail_ma, nhat, tien)
        nhat.ghi("Xác nhận mail và gửi mã")
        _dien(may, profile_id, "#proof-confirmation-email-input", mail_ma)
        _bam_chu(may, profile_id, "Send code")
    elif loai == "nhap_ma":
        if not tien.ma:
            tien.ma = _lay_ma(may, profile_id, mail_ma, nhat, tien.thu_cu, tien.ma_cu)
        _dien_ma(may, profile_id, tien.ma, nhat, trang)
    elif loai == "xac_nhan":
        if mail_ma.lower() in trang.text.lower():
            nhat.ghi("Email khôi phục đã có, bấm Looks good")
            _bam_mot(may, profile_id, "Looks good!", "Looks good")
            tien.da_xac_nhan = True
        else:
            nhat.ghi("Chưa thấy email khôi phục, bấm Update now")
            _bam_chu(may, profile_id, "Update now")
    elif loai == "dieu_khoan":
        nhat.ghi("Bấm Next ở điều khoản")
        _bam_chu(may, profile_id, "Next")
    elif loai == "thong_bao":
        nhat.ghi("Bấm OK ở thông báo tài khoản")
        tien.da_xac_nhan = True
        _bam_chu_cho(may, profile_id, "OK", "Got it")
    elif loai == "o_lai":
        nhat.ghi("Bấm Yes để giữ đăng nhập")
        _bam_chu(may, profile_id, "Yes")
    elif loai == "passkey":
        nhat.ghi("Bỏ qua security key / passkey, vào thẳng Outlook")
        _bam_chu_cho(may, profile_id, "Cancel", "Skip for now", "Maybe later", "No thanks", "Not now")


def _bam_gui_ma(may: MayChu, profile_id: int) -> None:
    ket = may.eval_js(
        profile_id,
        """(() => {
  const ung = [...document.querySelectorAll('button,[role="button"],a,div')]
    .map(e => ({e, t: (e.innerText || '').replace(/\\s+/g, ' ').trim()}))
    .filter(x => x.t.startsWith('Send a code to') && x.t.includes('@') && x.t.length < 160);
  if (!ung.length) return {ok:false};
  ung.sort((a, b) => a.t.length - b.t.length);
  ung[0].e.click();
  return {ok:true};
})()""",
    )
    if not isinstance(ket, dict) or not ket.get("ok"):
        raise RuntimeError("Không thấy nút gửi mã")


def _co_o_email(may: MayChu, profile_id: int) -> bool:
    """Trang bảo vệ đã hiện ô email (chọn alternate email nếu có danh sách)."""
    ket = may.eval_js(
        profile_id,
        """(() => {
  const s = document.querySelector('#iProofOptions');
  if (s && [...s.options].some(o => o.value === 'Email') && s.value !== 'Email') {
    s.value = 'Email';
    s.dispatchEvent(new Event('change', {bubbles: true}));
  }
  const o = document.querySelector('#EmailAddress') || document.querySelector('input[type="email"]');
  if (!o) return {ok:false};
  const r = o.getBoundingClientRect();
  return {ok: r.width > 20 && r.height > 10};
})()""",
    )
    return isinstance(ket, dict) and bool(ket.get("ok"))


def _dien_theo_js(may: MayChu, profile_id: int, script: str, chu: str, loi: str) -> None:
    ket = may.eval_js(profile_id, script)
    if not isinstance(ket, dict) or not ket.get("ok") or not ket.get("sel"):
        raise RuntimeError(loi)
    _dien(may, profile_id, str(ket["sel"]), chu)


def _dien_email(may: MayChu, profile_id: int, mail_ma: str) -> None:
    ket = may.eval_js(profile_id, _JS_O_EMAIL)
    if not isinstance(ket, dict) or not ket.get("ok") or not ket.get("sel"):
        raise RuntimeError("Không thấy ô email")
    _dien(may, profile_id, str(ket["sel"]), mail_ma)


def _dien_ma(may: MayChu, profile_id: int, ma: str, nhat: _NhatKy, trang: Trang) -> None:
    nhat.ghi("Nhập mã")
    if "codeEntry-0" in trang.ids:
        may.goi("browser_click", {"profile": profile_id, "selector": "#codeEntry-0"})
        for so in ma:
            try:
                may.goi(
                    "browser_call",
                    {"profile": profile_id, "method": "keypress", "args": [so]},
                    timeout=20,
                )
            except LoiMayChu:
                if nhan_buoc(_doc_trang(may, profile_id), None)[0] != "nhap_ma":
                    return
                raise
            time.sleep(0.2)
        return
    o_ma = next((f"#{mot}" for mot in ("iOttText", "idTxtBx_SAOTCC_OTC") if mot in trang.ids), "")
    if not o_ma:
        raise RuntimeError("Không thấy ô nhập mã")
    _dien(may, profile_id, o_ma, ma)
    _bam_mot(may, profile_id, "Next", "Verify")


def _cho_ma_moi(may: MayChu, profile_id: int, mail_ma: str, nhat: _NhatKy, tien: _TienDo) -> None:
    """Microsoft sắp gửi mã mới: ghi thư cũ trong smvmail và bỏ mã đã dùng, để bước nhap_ma chờ mã mới.

    Mã cũ không được giữ: có lúc vừa nhập mã xong Microsoft lại hỏi "Verify your email" và gửi mã thứ hai.
    """
    nhat.ghi(f"Mở sẵn hộp thư {mail_ma}")
    tien.thu_cu, tien.ma_cu = _mo_hop_thu(may, profile_id, mail_ma)
    tien.ma = ""


def _mo_hop_thu(may: MayChu, profile_id: int, mail_ma: str) -> tuple[set[str], set[str]]:
    """Mở inbox, ghi thư cũ + mã cũ đang hiện, rồi quay lại tab Microsoft đang làm.

    Mã cũ: chạy lại acc (14/11 #109) thì trang inbox còn hiện mã của lượt trước → tool lấy ngay mã đó, Microsoft báo sai.
    """
    tab_ms = _tab_microsoft(_ds_tab(may, profile_id))
    _sang_hop_thu(may, profile_id, mail_ma, tai_lai=True)
    han = time.time() + 25
    trang = None
    while time.time() < han:
        trang = _doc_trang(may, profile_id)
        if "LIVE" in trang.text or "Waiting for emails" in trang.text or "Email inbox" in trang.text:
            break
        time.sleep(1)
    thu_cu = _href_thu(may, profile_id)
    ma_cu = set(tach_cac_ma(trang.text)) if trang else set()
    if tab_ms is not None:
        may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab_ms]})
    return thu_cu, ma_cu


def _lay_ma(
    may: MayChu, profile_id: int, mail_ma: str, nhat: _NhatKy, thu_cu: set[str], ma_cu: set[str] = frozenset()
) -> str:
    nhat.ghi("Chờ mã mới trong smvmail")
    thu_cu, ma_cu = set(thu_cu), set(ma_cu)
    tab_ma = _tab_nhap_ma(_ds_tab(may, profile_id))
    _sang_hop_thu(may, profile_id, mail_ma, tai_lai=False)
    han = time.time() + CHO_MAIL_GIAY
    lan_tai = time.time()
    so_tai = 0
    so_gui_lai = 0
    while time.time() < han:
        trang = _doc_trang(may, profile_id)
        if not _la_thu_cu(trang.url, thu_cu):
            ma = next((m for m in tach_cac_ma(trang.text) if m not in ma_cu), None)
            if ma:
                nhat.ghi("Đã lấy mã")
                if tab_ma is not None:
                    may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab_ma]})
                return ma
        href_moi = [href for href in _href_thu(may, profile_id) if href not in thu_cu]
        if href_moi:
            may.goi(
                "browser_goto",
                {"profile": profile_id, "url": href_moi[0], "waitUntil": "domcontentloaded"},
                timeout=40,
            )
            continue
        if time.time() - lan_tai > 12:
            _sang_hop_thu(may, profile_id, mail_ma, tai_lai=True)
            lan_tai = time.time()
            so_tai += 1
            # Cứ 2 lần tải lại mà smvmail vẫn chưa có mã → Microsoft có thể chưa gửi: bấm "gửi lại mã" bên Hotmail rồi chờ mã MỚI.
            if so_tai % 2 == 0 and so_gui_lai < GIOI_HAN_GUI_LAI:
                bam = _bam_gui_lai_ma(may, profile_id, nhat)
                _sang_hop_thu(may, profile_id, mail_ma, tai_lai=True)   # luôn quay lại tab smvmail
                time.sleep(2)
                if bam:
                    so_gui_lai += 1
                    thu_cu = _href_thu(may, profile_id)                 # coi thư đang có là CŨ, chờ mã mới
                    ma_cu = set(tach_cac_ma(_doc_trang(may, profile_id).text))
                    han = max(han, time.time() + CHO_MAIL_GIAY)         # gia hạn chờ sau khi gửi lại
                lan_tai = time.time()
        time.sleep(2)
    raise TimeoutError(f"Hộp thư {mail_ma} chưa có thư mã mới (đã bấm gửi lại mã {so_gui_lai} lần).")


def _bam_gui_lai_ma(may: MayChu, profile_id: int, nhat: _NhatKy) -> bool:
    """Sang tab Microsoft 'Enter your code' và bấm nút/liên kết gửi lại mã. Trả True nếu bấm được."""
    tab_ma = _tab_nhap_ma(_ds_tab(may, profile_id))
    if tab_ma is None:
        nhat.ghi("Chưa có mã sau 2 lần tải — không tìm thấy tab Microsoft để bấm gửi lại")
        return False
    may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab_ma]})
    time.sleep(1.5)
    ket = may.eval_js(
        profile_id,
        r"""(() => {
  const tot = /(resend|send (a |another )?code|send again|get (a )?(new )?code|request (a )?(new )?code|didn'?t (get|receive)|new code|another code)/i;
  const xau = /(sign in|^next$|^verify$|^cancel$|^back$|password|help|privacy|terms|other ways|use (your )?password)/i;
  const els = [...document.querySelectorAll('a,button,[role="button"],input[type=button],input[type=submit],span,div')]
    .map(e => ({e, t:(e.innerText||e.value||'').replace(/\s+/g,' ').trim()}))
    .filter(x => x.t && x.t.length < 70 && tot.test(x.t) && !xau.test(x.t));
  if (!els.length) return {ok:false};
  els.sort((a,b) => a.t.length - b.t.length);
  els[0].e.click();
  return {ok:true, t: els[0].t};
})()""",
    )
    if isinstance(ket, dict) and ket.get("ok"):
        nhat.ghi(f"Chưa có mã sau 2 lần tải — bấm gửi lại mã bên Hotmail: \"{ket.get('t')}\"")
        return True
    nhat.ghi("Chưa có mã sau 2 lần tải — không thấy nút gửi lại mã bên Hotmail")
    return False


def _mail_an_khac(trang: Trang, mail_ma: str) -> str:
    """Email bị che (có * hoặc •) hiện trên trang, không phải smvmail → để ghi vào ghi chú bỏ qua. "" nếu không có."""
    text = trang.text or ""
    for m in re.finditer(r"[A-Za-z0-9._%+\-*•●]{1,40}@[A-Za-z0-9._%+\-*•●]{1,40}\.[A-Za-z]{2,}", text):
        tok = m.group(0)
        if any(ch in tok for ch in "*•●") and "smvmail" not in tok.lower():
            return tok
    return ""


def _href_thu(may: MayChu, profile_id: int) -> set[str]:
    raw = may.eval_js(
        profile_id,
        "(() => [...document.querySelectorAll('a')].map(a => a.href).filter(h => h.includes('/email/inbox/')))()",
    )
    if not isinstance(raw, list):
        return set()
    return {str(href) for href in raw}


def _la_thu_cu(url: str, thu_cu: set[str]) -> bool:
    return any(href in url or url in href for href in thu_cu)


def _sang_hop_thu(may: MayChu, profile_id: int, mail_ma: str, tai_lai: bool) -> None:
    url = "https://smvmail.com/email/inbox?email=" + quote(mail_ma)
    tab_smv = _tim_tab(_ds_tab(may, profile_id), ("smvmail.com",))
    if tab_smv is None:
        may.goi("browser_call", {"profile": profile_id, "method": "newTab", "args": [url]}, timeout=40)
        return
    may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab_smv]})
    if tai_lai:
        may.goi(
            "browser_goto",
            {"profile": profile_id, "url": url, "waitUntil": "domcontentloaded"},
            timeout=40,
        )


def _roi_smvmail_neu_can(may: MayChu, profile_id: int) -> None:
    tabs = _ds_tab(may, profile_id)
    dang_xem = next((tab for tab in tabs if tab.get("active")), None)
    if not dang_xem or "smvmail.com" not in str(dang_xem.get("url") or ""):
        return
    tab_ms = _tab_nhap_ma(tabs)
    if tab_ms is not None:
        may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab_ms]})


def _tab_nhap_ma(tabs: list[dict]) -> int | None:
    for tab in tabs:
        if str(tab.get("title") or "") == "Enter your code" and _la_tab_microsoft(tab):
            return int(tab["index"])
    return _tab_microsoft(tabs)


def _tab_microsoft(tabs: list[dict]) -> int | None:
    """Tab Microsoft đang xem. Khi đang đứng ở smvmail thì lấy tab theo tiêu đề."""
    for tab in tabs:
        if tab.get("active") and _la_tab_microsoft(tab):
            return int(tab["index"])
    for tieu_de in _UU_TIEN_TAB:
        for tab in tabs:
            if str(tab.get("title") or "") == tieu_de and _la_tab_microsoft(tab):
                return int(tab["index"])
    return _tim_tab(
        tabs,
        ("login.live.com", "login.microsoftonline.com", "login.microsoft.com", "account.live.com", "account.microsoft.com"),
    )


def _la_tab_microsoft(tab: dict) -> bool:
    url = str(tab.get("url") or "")
    return any(
        mau in url
        for mau in (
            "login.live.com",
            "login.microsoftonline.com",
            "login.microsoft.com",
            "account.live.com",
            "account.microsoft.com",
        )
    )


def _dien(may: MayChu, profile_id: int, selector: str, chu: str) -> None:
    may.goi(
        "browser_call",
        {"profile": profile_id, "method": "fill", "args": [selector, chu]},
        timeout=30,
    )


def _bam_mot(may: MayChu, profile_id: int, *nhan: str) -> None:
    thay = None
    for mot in nhan:
        try:
            _bam_chu(may, profile_id, mot)
            return
        except RuntimeError as exc:
            thay = exc
    if thay:
        raise thay
    raise RuntimeError("Không thấy nút")


def _bam_chu(may: MayChu, profile_id: int, nhan: str) -> None:
    script = (
        "(() => {"
        f" const nhan = {json.dumps(nhan)};"
        " const nut = [...document.querySelectorAll('button,input[type=submit],input[type=button],[role=button]')]"
        "   .find(e => ((e.innerText || e.value || '').replace(/\\s+/g, ' ').trim() === nhan));"
        " if (!nut) return {ok:false};"
        " nut.click();"
        " return {ok:true};"
        "})()"
    )
    ket = may.eval_js(profile_id, script)
    if not isinstance(ket, dict) or not ket.get("ok"):
        raise RuntimeError(f"Không thấy nút {nhan}")


def _bam_chu_cho(may: MayChu, profile_id: int, *nhan: str, giay: float = 8) -> None:
    """Bấm nút ngay khi nó hiện. Thử lại vài giây thay vì để trượt rồi chờ trọn 20s.

    Dùng cho các bước tùy chọn như passkey/security key: nút render chậm một nhịp,
    bấm được là qua luôn, không cần đợi vòng lặp sau.
    """
    han = time.time() + giay
    loi: RuntimeError | None = None
    while True:
        try:
            _bam_mot(may, profile_id, *nhan)
            return
        except RuntimeError as exc:
            loi = exc
            if time.time() >= han:
                raise loi
            time.sleep(1)


def _xu_ly_bao_ve(may: MayChu, profile_id: int, mail_ma: str, nhat: _NhatKy, tien: _TienDo, giay: float = 8) -> None:
    """Trang Help/Let's protect: ô email hoặc nút hiện chậm một nhịp.

    Chờ tới khi làm được (điền email, hoặc bấm Add email/Next) thay vì để trượt
    rồi đợi trọn 20s ở vòng ngoài.
    """
    han = time.time() + giay
    while True:
        if _co_o_email(may, profile_id):
            _cho_ma_moi(may, profile_id, mail_ma, nhat, tien)
            nhat.ghi("Nhập email khôi phục ở trang bảo vệ")
            _dien_email(may, profile_id, mail_ma)
            _bam_chu_cho(may, profile_id, "Next")
            return
        try:
            _bam_mot(may, profile_id, "Add email", "Next")
            return
        except RuntimeError:
            if time.time() >= han:
                raise
            time.sleep(1)


def _cho_doi(may: MayChu, profile_id: int, loai_cu: str, laya: NhanLaya | None) -> None:
    han = time.time() + 20
    while time.time() < han:
        time.sleep(1)
        loai = nhan_buoc(_doc_trang(may, profile_id), laya)[0]
        if loai != loai_cu:
            return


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
