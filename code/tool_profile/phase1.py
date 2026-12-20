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
TRANG_QUAN_LY = "https://account.live.com/proofs/manage/additional?mkt=en-US"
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
    hop_hien_tai: str = ""   # hộp thư chứa mã đang chờ (fviainboxes khi xác minh mail cũ, smvmail khi thêm mail mới)


def them_email(
    may: MayChu,
    profile_id: int,
    email: str,
    thu_muc_log: Path,
    laya: NhanLaya | None = None,
    mat_khau_outlook: str = "",
    email_khoi_phuc: str = "",
) -> KetQua:
    thu_muc_log.mkdir(parents=True, exist_ok=True)
    nhat = _NhatKy(thu_muc_log / f"profile-{profile_id}.log")
    try:
        # smvmail sẽ THÊM làm mail khôi phục mới (đuôi máy, vd <tên>nnteam@smvmail.com).
        mail_moi = mail_nhan_ma(email)
    except ValueError as exc:
        nhat.ghi(f"Lỗi: {exc}")
        return KetQua(profile_id, email, False, str(exc))
    # Mail khôi phục ĐANG CÓ của acc (vd fviainboxes shop cài sẵn) để XÁC MINH khi đăng nhập.
    # Không có (lô smvmail cũ) → xác minh và thêm cùng là smvmail.
    mail_cu = (email_khoi_phuc or "").strip() or mail_moi
    nhat.ghi(f"Profile {profile_id} · {email} · xác minh bằng {mail_cu} · thêm mail khôi phục {mail_moi}")
    try:
        _mo_trang(may, profile_id, nhat)
        chu = _vong_trang(may, profile_id, email, mail_cu, mail_moi, mat_khau_outlook, nhat, laya)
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
    # Đăng nhập + thêm smvmail xong. Nếu đang đổi từ mail cũ (fviainboxes) sang smvmail:
    # xác minh smvmail rồi gỡ mail cũ, ngay trong phiên đăng nhập này.
    if mail_cu != mail_moi and _la_fvia(mail_cu):
        try:
            _hoan_tat_doi_mail(may, profile_id, mail_cu, mail_moi, nhat)
            chu += " Đã đổi mail khôi phục sang smvmail (đã gỡ fviainboxes)."
        except (LoiMayChu, TimeoutError, RuntimeError) as exc:
            loi_chu = str(exc).replace(mat_khau_outlook, "***") if mat_khau_outlook else str(exc)
            nhat.ghi(f"Đổi mail khôi phục lỗi: {loi_chu}")
            chu += f" (Đã thêm smvmail nhưng đổi/gỡ fviainboxes chưa xong, làm lại sau: {loi_chu})"
    nhat.ghi(chu)
    return KetQua(profile_id, email, True, chu)


def _hoan_tat_doi_mail(may: MayChu, profile_id: int, mail_cu: str, mail_moi: str, nhat: _NhatKy) -> None:
    """Đổi mail khôi phục sang smvmail trên trang account.live.com/proofs/manage/additional:
    (1) xác minh smvmail nếu còn "Needs attention" (bấm Verify → lấy mã smvmail → nhập),
    (2) gỡ mail cũ fviainboxes (bấm Remove → xác nhận).
    """
    nhat.ghi("Đổi mail khôi phục sang smvmail: mở trang quản lý bảo mật")
    _goto(may, profile_id, TRANG_QUAN_LY)
    _cho_quan_ly_san_sang(may, profile_id)
    # 1) Xác minh smvmail nếu cần
    _mo_hang_mail(may, profile_id, "smvmail")
    if _co_nut(may, profile_id, "Verify"):
        nhat.ghi("Xác minh smvmail (gửi mã về smvmail)")
        thu_cu, ma_cu = _mo_hop_thu(may, profile_id, mail_moi)
        _bam_trong_hang(may, profile_id, "smvmail", "Verify")
        ma = _lay_ma(may, profile_id, mail_moi, nhat, thu_cu, ma_cu)
        _dien_ma_modal(may, profile_id, ma)
        _bam_modal_nut(may, profile_id, ("Next", "Verify", "Submit"))
        time.sleep(3)
        _bam_modal_nut(may, profile_id, ("OK", "Got it", "Done"), bat_buoc=False)
        _goto(may, profile_id, TRANG_QUAN_LY)
        _cho_quan_ly_san_sang(may, profile_id)
    # 2) Gỡ mail cũ (08/12: theo đuôi THẬT của mail cũ: fviainboxes / fviadropinbox / fviamail / dropinboxes)
    nha = mail_cu.strip().lower().rsplit("@", 1)[-1].split(".")[0] or "fviainboxes"
    if nha in _doc_trang(may, profile_id).text.lower():
        nhat.ghi(f"Gỡ mail khôi phục cũ ({nha})")
        _mo_hang_mail(may, profile_id, nha)
        _bam_trong_hang(may, profile_id, nha, "Remove")
        _bam_dialog_remove(may, profile_id)
        time.sleep(3)
        _goto(may, profile_id, TRANG_QUAN_LY)
        _cho_quan_ly_san_sang(may, profile_id)
    # 3) Kiểm tra: còn smvmail, hết mail cũ
    chu = _doc_trang(may, profile_id).text.lower()
    if nha in chu:
        raise RuntimeError(f"Gỡ {nha} chưa xong (vẫn còn trên trang bảo mật).")
    if "smvmail" not in chu:
        raise RuntimeError("Sau khi gỡ không còn thấy smvmail trên trang bảo mật — dừng để kiểm tra.")
    nhat.ghi("Đổi mail khôi phục xong: chỉ còn smvmail (đã verify)")


def _cho_quan_ly_san_sang(may: MayChu, profile_id: int, giay: float = 25) -> None:
    han = time.time() + giay
    while time.time() < han:
        t = _doc_trang(may, profile_id)
        if "proofs/manage" in t.url.lower() and "prove who you are" in t.text.lower():
            return
        time.sleep(1)


def _mo_hang_mail(may: MayChu, profile_id: int, nha: str) -> bool:
    """Mở (expand) hàng mail khôi phục có chứa chữ `nha` (vd 'smvmail', 'fviainboxes')."""
    js = (
        "(() => { const k = " + json.dumps(nha.lower()) + ";"
        " const b = [...document.querySelectorAll('[aria-expanded]')]"
        "   .find(x => ((x.innerText || x.getAttribute('aria-label') || '').toLowerCase().includes(k)));"
        " if (!b) return false;"
        " if (b.getAttribute('aria-expanded') === 'false') b.click();"
        " return true; })()"
    )
    return bool(may.eval_js(profile_id, js))


def _co_nut(may: MayChu, profile_id: int, nhan: str) -> bool:
    js = (
        "(() => { const n = " + json.dumps(nhan) + ";"
        " return [...document.querySelectorAll('button,a,[role=button]')]"
        "   .some(b => (b.innerText || '').replace(/\\s+/g, ' ').trim() === n); })()"
    )
    return bool(may.eval_js(profile_id, js))


def _bam_trong_hang(may: MayChu, profile_id: int, nha: str, nhan: str) -> None:
    """Bấm nút `nhan` nằm trong khối có chứa chữ `nha` (không phải khối 'Enter password')."""
    js = (
        "(() => { const k = " + json.dumps(nha.lower()) + ", n = " + json.dumps(nhan) + ";"
        " const bs = [...document.querySelectorAll('button,[role=button]')]"
        "   .filter(b => (b.innerText || '').replace(/\\s+/g, ' ').trim() === n);"
        " for (const r of bs) { let box = r;"
        "   for (let i = 0; i < 8 && box; i++) { box = box.parentElement;"
        "     if (box && (box.innerText || '').toLowerCase().includes(k) && !(box.innerText || '').includes('Enter password')) { r.click(); return true; } } }"
        " return false; })()"
    )
    if not bool(may.eval_js(profile_id, js)):
        raise RuntimeError(f"Không thấy nút {nhan} ở hàng {nha}")


def _dien_ma_modal(may: MayChu, profile_id: int, ma: str) -> None:
    js = (
        "(() => { const m = " + json.dumps(ma) + ";"
        " const inp = [...document.querySelectorAll('input')]"
        "   .find(i => { const p = (i.placeholder || '').toLowerCase(); return p.includes('code') || i.name === 'code' || i.id === 'code'; })"
        "   || [...document.querySelectorAll('[role=dialog] input, [role=alertdialog] input, input')][0];"
        " if (!inp) return false;"
        " inp.focus(); inp.value = ''; inp.value = m;"
        " inp.dispatchEvent(new Event('input', {bubbles: true}));"
        " inp.dispatchEvent(new Event('change', {bubbles: true}));"
        " return true; })()"
    )
    if not bool(may.eval_js(profile_id, js)):
        raise RuntimeError("Không thấy ô nhập mã xác minh smvmail")


def _bam_modal_nut(may: MayChu, profile_id: int, nhan: tuple[str, ...], bat_buoc: bool = True) -> bool:
    js = (
        "(() => { const ns = " + json.dumps(list(nhan)) + ";"
        " const pool = [...document.querySelectorAll('[role=dialog] button, [role=alertdialog] button, button')];"
        " const b = pool.find(x => ns.includes((x.innerText || '').replace(/\\s+/g, ' ').trim()));"
        " if (!b) return false; b.click(); return true; })()"
    )
    ok = bool(may.eval_js(profile_id, js))
    if not ok and bat_buoc:
        raise RuntimeError(f"Không thấy nút {'/'.join(nhan)} trong hộp thoại")
    return ok


def _bam_dialog_remove(may: MayChu, profile_id: int) -> None:
    """Bấm Remove trong hộp xác nhận 'Remove email?' (hiện chậm một nhịp)."""
    js = (
        "(() => {"
        " const dlg = [...document.querySelectorAll('[role=dialog],[role=alertdialog]')]"
        "   .find(d => (d.innerText || '').toLowerCase().includes('remove email'));"
        " const scope = dlg || document;"
        " const b = [...scope.querySelectorAll('button')].find(x => (x.innerText || '').replace(/\\s+/g, ' ').trim() === 'Remove');"
        " if (!b) return false; b.click(); return true; })()"
    )
    han = time.time() + 10
    while time.time() < han:
        if bool(may.eval_js(profile_id, js)):
            return
        time.sleep(1)
    raise RuntimeError("Không bấm được Remove trong hộp xác nhận gỡ mail")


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
    mail_cu: str,
    mail_moi: str,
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
            if tien.da_xac_nhan or "Additional security options" in (trang.title or ""):
                nhat.ghi("Đã xong bước bảo mật (Additional security options), mở Outlook")
                _goto(may, profile_id, TRANG_HOP_THU)
                continue
            if lap["so"] >= 3:
                raise TimeoutError(f"Không nhận ra trang: {trang.title}")
            time.sleep(1)
            continue
        if lap["so"] >= 3:
            raise TimeoutError(f"Kẹt ở bước {loai}.")
        try:
            _lam(may, profile_id, loai, email, mail_cu, mail_moi, mat_khau_outlook, nhat, trang, tien)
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
    mail_cu: str,
    mail_moi: str,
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
        # "Let's protect your account" → THÊM mail khôi phục mới (smvmail)
        _xu_ly_bao_ve(may, profile_id, mail_moi, nhat, tien)
        tien.hop_hien_tai = mail_moi
    elif loai == "gui_ma":
        # "Almost there / Send a code to <mail đang có>" → gửi tới mail khôi phục ĐANG CÓ (fviainboxes)
        hop = _chon_hop_xac_minh(trang, mail_cu, mail_moi, nhat)
        _cho_ma_moi(may, profile_id, hop, nhat, tien)
        tien.hop_hien_tai = hop
        nhat.ghi(f"Gửi mã mới tới mail khôi phục đang có ({hop.split('@')[-1]})")
        _bam_gui_ma(may, profile_id)
    elif loai == "da_co":
        nhat.ghi("Email khôi phục đã có, mở Outlook")
        tien.da_xac_nhan = True
        _goto(may, profile_id, TRANG_HOP_THU)
    elif loai == "them_mail":
        # "Add an email address" → THÊM mail khôi phục mới (smvmail)
        _cho_ma_moi(may, profile_id, mail_moi, nhat, tien)
        tien.hop_hien_tai = mail_moi
        nhat.ghi("Nhập mail khôi phục mới (smvmail)")
        _dien_email(may, profile_id, mail_moi)
        _bam_chu(may, profile_id, "Next")
    elif loai == "xac_nhan_mail":
        # "Verify your email" khi đăng nhập → XÁC MINH mail khôi phục ĐANG CÓ (fviainboxes)
        hop = _chon_hop_xac_minh(trang, mail_cu, mail_moi, nhat)
        an = _mail_an_khac(trang, hop)
        co_o = "proof-confirmation-email-input" in trang.ids
        if an and not co_o:   # trang hiện mail khác bị che + KHÔNG có ô nhập mail của mình → shop đã đặt sẵn mail khôi phục khác
            raise BoQuaPhase1(f'tài khoản đã có mail khôi phục khác do shop đặt ("{an}"), không có ô nhập mail của mình')
        _cho_ma_moi(may, profile_id, hop, nhat, tien)
        tien.hop_hien_tai = hop
        nhat.ghi(f"Xác nhận mail khôi phục đang có ({hop.split('@')[-1]}) và gửi mã")
        _dien_chinh_xac(may, profile_id, "#proof-confirmation-email-input", hop)
        _bam_chu(may, profile_id, "Send code")
    elif loai == "nhap_ma":
        if not tien.ma:
            tien.ma = _lay_ma(may, profile_id, tien.hop_hien_tai or mail_cu, nhat, tien.thu_cu, tien.ma_cu)
        _dien_ma(may, profile_id, tien.ma, nhat, trang)
        if tien.hop_hien_tai and tien.hop_hien_tai == mail_moi:
            # vừa nhập mã THÊM smvmail → coi như đã thêm xong, cho phép qua trang "Additional security options"
            tien.da_xac_nhan = True
    elif loai == "xac_nhan":
        if mail_moi.lower() in trang.text.lower():
            nhat.ghi("Mail khôi phục mới đã có, bấm Looks good")
            _bam_mot(may, profile_id, "Looks good!", "Looks good")
            tien.da_xac_nhan = True
        else:
            nhat.ghi("Chưa thấy mail khôi phục mới, bấm Update now")
            _bam_chu(may, profile_id, "Update now")
    elif loai == "dieu_khoan":
        nhat.ghi("Bấm Next ở điều khoản")
        _bam_chu(may, profile_id, "Next")
    elif loai == "thong_bao":
        nhat.ghi("Bấm nút ở thông báo tài khoản")
        tien.da_xac_nhan = True
        try:
            _bam_chu_cho(may, profile_id, "OK", "Got it", "Got it!", "Continue", "Next", "Close")
        except RuntimeError:
            # Thông báo không có nút quen (profile 352, 03/12): bấm nút chính bất kỳ cho qua.
            nhat.ghi("Không thấy nút quen ở thông báo, bấm nút chính")
            _bam_nut_chinh(may, profile_id)
    elif loai == "cach_khac":
        # "Sign in another way" → chọn đăng nhập bằng mật khẩu (profile 355, 03/12).
        nhat.ghi("Trang chọn cách đăng nhập, chọn dùng mật khẩu")
        _bam_chua(may, profile_id, "Use your password", "password")
    elif loai == "o_lai":
        nhat.ghi("Bấm Yes để giữ đăng nhập")
        _bam_chu(may, profile_id, "Yes")
    elif loai == "passkey":
        nhat.ghi("Bỏ qua security key / passkey, vào thẳng Outlook")
        _bam_chu_cho(may, profile_id, "Cancel", "Skip for now", "Maybe later", "No thanks", "Not now")


def _bam_gui_ma(may: MayChu, profile_id: int) -> None:
    # "Send a code to ..." trên trang "Almost there" là tile Fluent (data-testid=tile):
    # phải nhắm phần tử tương tác thật + bắn đủ sự kiện chuột, giống _bam_chua.
    ket = may.eval_js(
        profile_id,
        """(() => {
  const cands = [...document.querySelectorAll('[role="button"],button,a[href],[data-testid=tile]')];
  const bam = cands.find(e => {
    const t = (e.innerText || '').replace(/\\s+/g, ' ').trim();
    return t.startsWith('Send a code to') && t.includes('@') && t.length < 160;
  });
  if (!bam) return {ok:false};
  const r = bam.getBoundingClientRect();
  const x = r.left + r.width/2, y = r.top + r.height/2;
  for (const lo of ['pointerdown','mousedown','pointerup','mouseup','click'])
    bam.dispatchEvent(new MouseEvent(lo, {bubbles:true, cancelable:true, view:window, clientX:x, clientY:y}));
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
    _dien_chinh_xac(may, profile_id, str(ket["sel"]), mail_ma)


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
    if _la_fvia(mail_ma):
        _cho_fvia_san_sang(may, profile_id)
        ds = _fvia_doc(may, profile_id, mail_ma)
        thu_cu = {m["key"] for m in ds}
        ma_cu: set[str] = set()
        for m in ds:
            ma_cu.update(_cac_ma_fvia(m["text"]))
    else:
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
    if _la_fvia(mail_ma):
        return _lay_ma_fvia(may, profile_id, mail_ma, nhat, thu_cu, ma_cu)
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


def _lay_ma_fvia(
    may: MayChu, profile_id: int, mail_ma: str, nhat: _NhatKy, thu_cu: set[str], ma_cu: set[str] = frozenset()
) -> str:
    """Chờ mã mới trong hộp fviainboxes (đọc qua API JSON, không cần tải lại trang)."""
    nhat.ghi("Chờ mã mới trong fviainboxes")
    thu_cu, ma_cu = set(thu_cu), set(ma_cu)
    tab_ma = _tab_nhap_ma(_ds_tab(may, profile_id))
    _sang_hop_thu(may, profile_id, mail_ma, tai_lai=True)
    _cho_fvia_san_sang(may, profile_id)
    han = time.time() + CHO_MAIL_GIAY
    so_vong = 0
    so_gui_lai = 0
    da_ghi_mau = False
    while time.time() < han:
        ds = _fvia_doc(may, profile_id, mail_ma)
        thu_moi = [m for m in ds if m["key"] not in thu_cu]
        for m in thu_moi:
            ma = next((x for x in _cac_ma_fvia(m["text"]) if x not in ma_cu), None)
            if ma:
                nhat.ghi("Đã lấy mã")
                if tab_ma is not None:
                    may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab_ma]})
                return ma
        if thu_moi and not da_ghi_mau:
            # Có thư mới mà chưa tách được mã → ghi một mẫu để dò lại mẫu regex nếu cần.
            nhat.ghi("Thư mới nhưng chưa khớp mẫu mã, mẫu: " + (thu_moi[0]["text"][:180]))
            da_ghi_mau = True
        so_vong += 1
        # ~24 giây (12 vòng × 2s) chưa có mã → bấm "gửi lại mã" bên Hotmail rồi chờ mã MỚI.
        if so_vong % 12 == 0 and so_gui_lai < GIOI_HAN_GUI_LAI:
            bam = _bam_gui_lai_ma(may, profile_id, nhat)
            _sang_hop_thu(may, profile_id, mail_ma, tai_lai=True)
            if bam:
                so_gui_lai += 1
                ds_moi = _fvia_doc(may, profile_id, mail_ma)   # coi thư đang có là CŨ
                thu_cu = {m["key"] for m in ds_moi}
                for m in ds_moi:
                    ma_cu.update(_cac_ma_fvia(m["text"]))
                han = max(han, time.time() + CHO_MAIL_GIAY)
        time.sleep(2)
    raise TimeoutError(f"Hộp thư {mail_ma} (fviainboxes) chưa có thư mã mới (đã bấm gửi lại mã {so_gui_lai} lần).")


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


def _mail_che(text: str) -> list[str]:
    """Các email bị che trên trang Microsoft, vd "fl*****@fviainboxes.com" (bỏ dấu chấm cuối câu)."""
    return [m.group(0).rstrip(".") for m in re.finditer(r"[A-Za-z0-9._%+\-]*[*•●]{2,}[A-Za-z0-9._%+\-*•●]*@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}", text or "")]


def _khop_che(che: str, that: str) -> bool:
    """Mail che "fl*****@fviainboxes.com" có thể là mail thật "flossie...@fviainboxes.com" không (cùng đuôi + cùng chữ đầu)."""
    if "@" not in che or "@" not in that:
        return False
    cl, cd = che.lower().split("@", 1)
    tl, td = that.lower().split("@", 1)
    return cd == td and tl.startswith(re.split(r"[*•●]", cl)[0])


def _chon_hop_xac_minh(trang: Trang, mail_cu: str, mail_moi: str, nhat: _NhatKy | None = None) -> str:
    """Mail Microsoft đang gửi mã (bị che, vd "yo*****@smvmail.com") là hộp nào của mình → trả hộp để chờ mã.
    19/12: chỉ so với mail file (KP) → báo "thiếu mail khôi phục" NHẦM 12/12 nick M2.
    20/12: so cả mail smvmail của mình (lần trước đã đổi mail khôi phục sang smvmail rồi → mã về smvmail).
    Không khớp hộp nào → mã không bao giờ về hộp mình → dừng NGAY (thiếu/sai mail khôi phục shop)."""
    che = _mail_che(trang.text)
    if not che or any(_khop_che(x, mail_cu) for x in che):
        return mail_cu
    if mail_moi and any(_khop_che(x, mail_moi) for x in che):
        if nhat:
            nhat.ghi(f"Microsoft gửi mã về {che[0]} = mail smvmail của mình (đã đổi mail khôi phục lần trước) → chờ mã ở {mail_moi}")
        return mail_moi
    raise BoQuaPhase1(
        f'thiếu mail khôi phục của shop: Microsoft gửi mã về "{che[0]}", không khớp mail file '
        f'(@{mail_cu.split("@")[-1]}) lẫn smvmail của mình → xin shop mail khôi phục (cột cuối file)'
    )


def _mail_an_khac(trang: Trang, mail_ma: str) -> str:
    """Email bị che (có * hoặc •) hiện trên trang, không phải mail khôi phục của mình → ghi vào ghi chú bỏ qua. "" nếu không có.

    Loại cả smvmail và fviainboxes: đó là nhà cung cấp hộp thư của mình (mình đọc được mã),
    nên mail bị che thuộc 2 nhà này KHÔNG coi là "shop đặt mail khác".
    """
    text = trang.text or ""
    for m in re.finditer(r"[A-Za-z0-9._%+\-*•●]{1,40}@[A-Za-z0-9._%+\-*•●]{1,40}\.[A-Za-z]{2,}", text):
        tok = m.group(0)
        thap = tok.lower()
        if any(ch in tok for ch in "*•●") and "smvmail" not in thap and not any(d.split(".")[0] in thap for d in DUOI_FVIA):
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


# 08/12: cac duoi mail cung 1 nha (MX chung mail.fviadropinbox.com), doc chung tren trang fviainboxes.com
# bang &domain=<duoi that>. Truoc chi nhan @fviainboxes.com -> acc @fviadropinbox.com/@fviamail.work bi doc nham hop smvmail.
DUOI_FVIA = ("fviainboxes.com", "fviadropinbox.com", "fviamail.work", "dropinboxes.com")


def _la_fvia(mail_ma: str) -> bool:
    """Mail khôi phục nằm trên nhà fviainboxes (lô shop gửi kèm, đọc mã qua API JSON của fviainboxes.com)."""
    return mail_ma.strip().lower().rsplit("@", 1)[-1] in DUOI_FVIA


def _fvia_js(username: str, domain: str = "fviainboxes.com") -> str:
    """Đọc hộp thư fviainboxes bằng XHR đồng bộ (cùng nguồn, không captcha).

    API danh sách /messages chỉ trả tiêu đề; nội dung (chứa mã) lấy riêng ở
    /message?id=...&username=...&domain=... (trả về chuỗi JSON). Gộp tiêu đề + nội dung vào `text`.
    Trả {ok, ds:[{key, text}]}.
    """
    return (
        "(() => {"
        f"  const u = {json.dumps(username)};"
        f"  const d = {json.dumps(domain)};"
        "  const q = 'username=' + encodeURIComponent(u) + '&domain=' + encodeURIComponent(d);"
        "  const strip = s => String(s == null ? '' : s).replace(/<[^>]+>/g, ' ').replace(/&nbsp;/g, ' ').replace(/\\s+/g, ' ').trim();"
        "  try {"
        "    const x = new XMLHttpRequest();"
        "    x.open('GET', '/messages?' + q + '&r=poll', false);"
        "    x.setRequestHeader('accept', 'application/json');"
        "    x.send(null);"
        "    const j = JSON.parse(x.responseText || '{}');"
        "    let ds = (j && (j.result || j.messages || j.emails || j.data)) || [];"
        "    if (!Array.isArray(ds)) ds = [];"
        "    const ra = ds.map(m => {"
        "      let body = '';"
        "      try {"
        "        const y = new XMLHttpRequest();"
        "        y.open('GET', '/message?id=' + encodeURIComponent(m.id) + '&' + q, false);"
        "        y.send(null);"
        "        if (y.status >= 200 && y.status < 300) { body = y.responseText || ''; try { const p = JSON.parse(body); if (typeof p === 'string') body = p; } catch (e) {} }"
        "      } catch (e) {}"
        "      return {"
        "        key: String(m.id || m.uid || m.message_id || ((m.subject||'') + '|' + (m.createdAt||m.date||''))),"
        "        text: strip((m.subject || '') + ' \\n ' + body)"
        "      };"
        "    });"
        "    return {ok: true, ds: ra};"
        "  } catch (e) { return {ok: false, err: String(e)}; }"
        "})()"
    )


# Câu chữ mã của Microsoft trong thư fviainboxes (nội dung đọc thẳng, không bị cắt tag như smvmail).
_MAU_MA_FVIA = (
    r"single[\s-]*use code is:?\s*(\d{4,8})",
    r"security code:?\s*(\d{4,8})",
    r"verification code\s*:?\s*(\d{4,8})",
    r"\bcode is:?\s*(\d{4,8})",
    r"\bcode:?\s*(\d{4,8})",
    # Thư Microsoft bản tiếng Trung (06/12: fviainboxes nhận "你的一次性代码 ...，你好! ..." mà mẫu tiếng Anh không bắt được)
    r"一次性代码[为是]\s*[:：]?\s*(\d{4,8})",
    r"安全代码[为是]?\s*[:：]?\s*(\d{4,8})",
    r"验证码[为是]?\s*[:：]?\s*(\d{4,8})",
    r"代码[为是]\s*[:：]?\s*(\d{4,8})",
)


def _cac_ma_fvia(text: str) -> list[str]:
    """Mọi mã trong thư fviainboxes, theo thứ tự, không trùng. Thử các câu của Microsoft rồi tới mẫu smvmail cũ."""
    ra: list[str] = []
    for mau in _MAU_MA_FVIA:
        ra += re.findall(mau, text or "", re.IGNORECASE)
    ra += tach_cac_ma(text)
    thay: set[str] = set()
    kq: list[str] = []
    for m in ra:
        if m not in thay:
            thay.add(m)
            kq.append(m)
    return kq


def _cho_fvia_san_sang(may: MayChu, profile_id: int, giay: float = 25) -> None:
    """Chờ tab fviainboxes tải xong (để XHR cùng nguồn chạy được)."""
    han = time.time() + giay
    while time.time() < han:
        if "fviainboxes.com" in _doc_trang(may, profile_id).url:
            return
        time.sleep(1)


def _fvia_doc(may: MayChu, profile_id: int, mail_ma: str) -> list[dict]:
    """Danh sách thư hiện có trong hộp fviainboxes: [{key, text}]. Đảm bảo đang ở tab fviainboxes trước khi đọc."""
    _sang_hop_thu(may, profile_id, mail_ma, tai_lai=False)
    ten, _, duoi = mail_ma.strip().lower().partition("@")
    ket = may.eval_js(profile_id, _fvia_js(ten, duoi or "fviainboxes.com"))
    if not isinstance(ket, dict) or not ket.get("ok"):
        return []
    ds = ket.get("ds") or []
    return [m for m in ds if isinstance(m, dict) and m.get("key")]


def _sang_hop_thu(may: MayChu, profile_id: int, mail_ma: str, tai_lai: bool) -> None:
    if _la_fvia(mail_ma):
        url = "https://fviainboxes.com/"
        tab = _tim_tab(_ds_tab(may, profile_id), ("fviainboxes.com",))
        if tab is None:
            may.goi("browser_call", {"profile": profile_id, "method": "newTab", "args": [url]}, timeout=40)
            return
        may.goi("browser_call", {"profile": profile_id, "method": "switchTab", "args": [tab]})
        if tai_lai:
            may.goi("browser_goto", {"profile": profile_id, "url": url, "waitUntil": "domcontentloaded"}, timeout=40)
        return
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
    url = str(dang_xem.get("url") or "") if dang_xem else ""
    if not dang_xem or ("smvmail.com" not in url and "fviainboxes.com" not in url):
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


def _dien_chinh_xac(may: MayChu, profile_id: int, selector: str, chu: str, lan: int = 4) -> None:
    """Điền ô rồi ĐỌC LẠI để chắc đúng y nguyên. Trang React hay nuốt vài ký tự đầu khi dùng fill/type;
    ở đây đặt value bằng native setter + phát sự kiện input/change, thử lại tới khi khớp."""
    js = (
        "(() => { const sel = " + json.dumps(selector) + ", val = " + json.dumps(chu) + ";"
        " const el = document.querySelector(sel);"
        " if (!el) return {ok: false, why: 'khong thay o'};"
        " const setter = Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype, 'value').set;"
        " el.focus();"
        " setter.call(el, ''); el.dispatchEvent(new Event('input', {bubbles: true}));"
        " setter.call(el, val);"
        " el.dispatchEvent(new Event('input', {bubbles: true}));"
        " el.dispatchEvent(new Event('change', {bubbles: true}));"
        " return {ok: el.value === val, got: el.value}; })()"
    )
    got = None
    for _ in range(lan):
        kq = may.eval_js(profile_id, js)
        if isinstance(kq, dict) and kq.get("ok"):
            return
        got = kq.get("got") if isinstance(kq, dict) else kq
        time.sleep(0.6)
    raise RuntimeError(f"Điền ô {selector} không khớp (ô nuốt ký tự): cần '{chu}', ra '{got}'")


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


def _bam_chua(may: MayChu, profile_id: int, *chua: str) -> None:
    """Bấm nút/ô có CHỨA một trong các chữ (không cần khớp hết).

    Trang "Sign in another way" là danh sách ô (div/button), chữ trong ô dài hơn nhãn
    (vd "Use your password") nên _bam_chu khớp tuyệt đối không bắt được.
    """
    script = (
        "(() => {"
        f" const chua = {json.dumps([c.lower() for c in chua])};"
        # chỉ nhắm phần tử TƯƠNG TÁC thật: tile 'Sign in another way' là div[data-testid=tile]
        # (Fluent Card), nút thật là span[role=button] bên trong. Bấm div chữ thường (listitem)
        # chỉ dội lên role=main, không chuyển trang.
        " const cands = [...document.querySelectorAll('[role=button],button,a[href],input[type=submit],[data-testid=tile]')];"
        " for (const c of chua) {"
        "   const bam = cands.find(e => {"
        "     const t = (e.innerText || e.value || '').replace(/\\s+/g, ' ').trim().toLowerCase();"
        "     return t.includes(c) && t.length < 80;"
        "   });"
        "   if (!bam) continue;"
        # bắn đủ chuỗi sự kiện chuột (một số tile không nhận .click() tổng hợp)
        "   const r = bam.getBoundingClientRect();"
        "   const x = r.left + r.width/2, y = r.top + r.height/2;"
        "   for (const lo of ['pointerdown','mousedown','pointerup','mouseup','click']) {"
        "     bam.dispatchEvent(new MouseEvent(lo, {bubbles:true, cancelable:true, view:window, clientX:x, clientY:y}));"
        "   }"
        "   return {ok:true};"
        " }"
        " return {ok:false};"
        "})()"
    )
    ket = may.eval_js(profile_id, script)
    if not isinstance(ket, dict) or not ket.get("ok"):
        raise RuntimeError(f"Không thấy mục chứa {chua}")


def _bam_nut_chinh(may: MayChu, profile_id: int) -> None:
    """Bấm nút chính (submit / primary) khi không khớp được nhãn quen."""
    script = (
        "(() => {"
        " const nut = document.querySelector('#idSIButton9') || document.querySelector('#iNext')"
        "   || document.querySelector('button[type=submit]') || document.querySelector('input[type=submit]')"
        "   || [...document.querySelectorAll('button,[role=button]')].find(e => (e.innerText||'').trim());"
        " if (!nut) return {ok:false};"
        " nut.click();"
        " return {ok:true};"
        "})()"
    )
    ket = may.eval_js(profile_id, script)
    if not isinstance(ket, dict) or not ket.get("ok"):
        raise RuntimeError("Không thấy nút chính")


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
