"""Chạy Phase 1 hoặc Phase 2 trên profile Tiktok Manager.

    python chay.py data/danh_sach.json --phase 1
    python chay.py data/danh_sach.json --phase 2
    python chay.py data/danh_sach.json --phase 12

Phase 1 thêm email khôi phục smvmail.
Phase 2 mở web trong data/web.json và đăng nhập.
Phase 12 làm Phase 1 rồi Phase 2 trên cùng profile. Cột mat_khau là bắt buộc.
Token API lấy từ %APPDATA%\\tiktokmanager\\mcp-endpoint.json.
Tiktok Manager phải đang mở. Mặc định xong việc thì profile vẫn mở (dùng --dong-sau để đóng).

Proxy: --kiem-proxy bỏ qua profile proxy chết trước khi mở;
--thu-lai-proxy N chạy lại N vòng các profile lỗi proxy, cách nhau --cho-proxy giây.
Luật: --cung-luc tối đa 10. Gặp proxy chết thì các profile còn lại trong lượt không mở nữa;
--cho-proxy ít nhất 900 giây (đợi đủ 15 phút mới chạy tiếp).
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from tool_profile.du_lieu import doc_danh_sach, doc_url_web, duoi_mail_khoi_phuc
from tool_profile.laya_nhan import NhanLaya
from tool_profile.mcp_client import CHO_SAU_LOI_PROXY, TOI_DA_CUNG_LUC, MayChu
from tool_profile.phase1 import KetQua, them_email
from tool_profile.phase2 import dang_nhap_cookie, dang_nhap_web


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    tham_so = _tham_so(argv)
    danh_sach = doc_danh_sach(tham_so.tep)
    if not danh_sach:
        print("File không có dòng nào.")
        return 1
    url_web = ""
    if tham_so.phase in (1, 12):
        co_san = sum(1 for dong in danh_sach if getattr(dong, "email_khoi_phuc", ""))
        if co_san:
            print(f"Mail khôi phục: {co_san}/{len(danh_sach)} acc dùng mail có sẵn trong file (vd @fviainboxes.com).")
        if co_san < len(danh_sach):
            # Còn acc không kèm mail khôi phục → cần đuôi smvmail của máy để tự chế.
            try:
                print(f"Acc còn lại: mail khôi phục = <tên hotmail>{duoi_mail_khoi_phuc()}@smvmail.com")
            except ValueError as loi:
                print(loi)
                return 1
    if tham_so.phase in (2, 12):
        thieu = [dong.profile_id for dong in danh_sach if not dong.mat_khau]
        if thieu:
            print("Thiếu mật khẩu ở profile: " + ", ".join(str(so) for so in thieu))
            print("Điền cột mat_khau trong file danh sách rồi chạy lại.")
            return 1
        url_web = tham_so.web or doc_url_web(Path("data/web.json"))
        if not url_web.startswith("http"):
            print("Chưa có địa chỉ web. Điền data/web.json hoặc truyền --web.")
            return 1
        if tham_so.phase == 12:
            print(f"Phase 1 rồi Phase 2 · web {url_web}")
        else:
            print(f"Phase 2 · web {url_web}")
    may = MayChu(tham_so.endpoint)
    laya = NhanLaya()
    if tham_so.laya:
        print("Đang tải Laya trên CPU...")
        if laya.tai():
            print(f"Đã tải Laya trong {laya.giay:.0f}s.")
        else:
            print(f"Laya không tải được ({laya.hong}). Nhận trang bằng chữ trên màn hình.")
    else:
        print("Không dùng Laya (mặc định). Nhận trang bằng chữ trên màn hình.")
    thu_muc = Path("nhat_ky") / datetime.now().strftime("%Y%m%d-%H%M%S")
    print(f"Chạy {len(danh_sach)} profile, cùng lúc {tham_so.cung_luc}. Nhật ký: {thu_muc}")
    if tham_so.kiem_proxy:
        print("Kiểm tra proxy trước khi mở; proxy chết thì bỏ qua.")
    if tham_so.dong_sau:
        print("Đóng trình duyệt sau khi xong mỗi profile.")

    cuoi: dict[int, object] = {}
    con_lai = danh_sach
    vong = 0
    while con_lai:
        for dong, kq in _chay_lo(may, con_lai, tham_so, url_web, thu_muc, laya):
            cuoi[dong.profile_id] = kq
        proxy_chet = [dong for dong in con_lai if getattr(cuoi[dong.profile_id], "proxy_chet", False)]
        if not proxy_chet or vong >= tham_so.thu_lai_proxy:
            break
        vong += 1
        print(
            f"\n{len(proxy_chet)} profile lỗi proxy. Chờ {tham_so.cho_proxy}s rồi thử lại "
            f"(vòng {vong}/{tham_so.thu_lai_proxy})...",
            flush=True,
        )
        time.sleep(tham_so.cho_proxy)
        # 19/12: profile CHET THAT (server Nord hong) xep CUOI, profile chi bi "bo qua" len truoc. Truoc: vong sau lai mo
        # dung profile server chet dau tien → ca luong bi bo qua lan nua (M1 13:00 + 20:00: 6 server go chan 191 nick).
        proxy_chet.sort(key=lambda d: "bỏ qua vì profile khác" not in str(getattr(cuoi[d.profile_id], "chu", "")))
        con_lai = proxy_chet

    ket_qua = sorted(cuoi.values(), key=lambda kq: kq.profile_id)
    bo = [kq for kq in ket_qua if getattr(kq, "bo_qua", False)]
    banned = [kq for kq in ket_qua if not kq.ok and not getattr(kq, "bo_qua", False) and _la_banned(kq)]
    hu = [kq for kq in ket_qua if not kq.ok and not getattr(kq, "bo_qua", False) and not _la_banned(kq)]
    for kq in hu:
        print(f"Profile {kq.profile_id} lỗi: {kq.chu}")
    for kq in banned:
        print(f"Profile {kq.profile_id}: acc bị TikTok khoá (banned) — đổi acc khác")
    for kq in bo:
        print(f"Profile {kq.profile_id} {kq.chu}")
    tong_ket = _tong_ket(ket_qua)
    thu_muc.mkdir(parents=True, exist_ok=True)
    (thu_muc / "tong_ket.txt").write_text(tong_ket + "\n", encoding="utf-8")
    if hu:
        tep_lai = thu_muc / "chua_xong.json"
        _ghi_danh_sach(
            [
                dong
                for dong in danh_sach
                if not cuoi[dong.profile_id].ok
                and not getattr(cuoi[dong.profile_id], "bo_qua", False)
                and not _la_banned(cuoi[dong.profile_id])
            ],
            tep_lai,
        )
        tong_ket += f"\nFile chạy lại các profile chưa xong: {tep_lai}"
    print("\n" + tong_ket)
    return 1 if hu else 0


# Nhóm lỗi để tổng kết cuối lượt: (tên nhóm, cách xử lý, các mẩu chữ nhận ra trong kq.chu).
_NHOM_LOI = (
    (
        "Microsoft chặn đăng nhập",
        "để vài giờ hoặc đổi server Nord rồi chạy lại",
        ("Microsoft chặn", "Microsoft tạm không", "Too Many Requests"),
    ),
    (
        "Trang tải quá lâu (proxy chậm)",
        "chạy lại sau",
        ("timeout", "quá chậm", "Không mở được trang", "can't be reached"),
    ),
)


def _la_banned(kq) -> bool:
    """Acc bi TikTok khoa san ("Your account was banned") — acc chet, KHONG retry, khong tinh la loi ky thuat."""
    return "your account was banned" in (getattr(kq, "chu", "") or "").lower()


def _nhom_loi(kq) -> tuple[str, str]:
    if getattr(kq, "proxy_chet", False):
        return "Proxy chết / Nord chặn", "đợi ít nhất 15 phút rồi chạy lại"
    chu = kq.chu.lower()
    for ten, cach, mau in _NHOM_LOI:
        if any(mot.lower() in chu for mot in mau):
            return ten, cach
    return "Lỗi khác", "xem nhat_ky/profile-<id>.log và ảnh lỗi"


def _tong_ket(ket_qua: list) -> str:
    """Tổng kết đủ MỌI profile chưa xong, chia theo nhóm lỗi (không chỉ nhóm proxy). Acc BỎ QUA tách riêng, không tính là lỗi."""
    bo = sorted((kq for kq in ket_qua if getattr(kq, "bo_qua", False)), key=lambda kq: kq.profile_id)
    banned = sorted(
        (kq for kq in ket_qua if not kq.ok and not getattr(kq, "bo_qua", False) and _la_banned(kq)),
        key=lambda kq: kq.profile_id,
    )
    hu = sorted(
        (kq for kq in ket_qua if not kq.ok and not getattr(kq, "bo_qua", False) and not _la_banned(kq)),
        key=lambda kq: kq.profile_id,
    )
    dong = [f"Xong {len(ket_qua) - len(hu) - len(bo) - len(banned)}/{len(ket_qua)}."]
    if bo:
        dong.append(
            f"Bỏ qua {len(bo)} profile (shop đã thêm mail khôi phục khác — xem data/phase1_bo_qua.json): "
            + ", ".join(str(kq.profile_id) for kq in bo)
        )
    if banned:
        dong.append(
            f"Acc bị TikTok khoá (banned) — đổi acc khác, KHÔNG chạy lại ({len(banned)}): "
            + ", ".join(str(kq.profile_id) for kq in banned)
        )
    if not hu:
        return "\n".join(dong)
    dong.append(f"Chưa đăng nhập được {len(hu)} profile: {', '.join(str(kq.profile_id) for kq in hu)}")
    nhom: dict[tuple[str, str], list[int]] = {}
    for kq in hu:
        nhom.setdefault(_nhom_loi(kq), []).append(kq.profile_id)
    for (ten, cach), ids in nhom.items():
        dong.append(f"  - {ten} ({len(ids)}), {cach}: {', '.join(str(i) for i in ids)}")
    return "\n".join(dong)


def _ghi_danh_sach(danh_sach: list, tep: Path) -> None:
    """Ghi lại các dòng (đủ cột như file vào) để chạy lại: python chay.py <tep> --phase 12 ..."""
    muc = [
        {
            "profile_id": dong.profile_id,
            "email": dong.email,
            "ten_dang_nhap": dong.ten_dang_nhap,
            "mat_khau": dong.mat_khau,
            "mat_khau_outlook": getattr(dong, "mat_khau_outlook", ""),
            "email_khoi_phuc": getattr(dong, "email_khoi_phuc", ""),
            "refresh_token": getattr(dong, "refresh_token", ""),
            "client_id": getattr(dong, "client_id", ""),
            "cookie_tiktok": getattr(dong, "cookie_tiktok", ""),
        }
        for dong in danh_sach
    ]
    tep.write_text(json.dumps(muc, ensure_ascii=False, indent=2), encoding="utf-8")


def _chay_lo(may, danh_sach, tham_so, url_web, thu_muc, laya):
    """Chạy một lượt danh sách qua pool. Trả [(dong, ket_qua)].
    Profile đầu tiên gặp proxy chết thì các profile chưa mở được bỏ qua (không mở dồn vào Nord)."""
    nord_chan = threading.Event()
    ket_qua = []
    with ThreadPoolExecutor(max_workers=tham_so.cung_luc) as pool:
        viec = {
            pool.submit(
                chay_mot,
                may,
                dong,
                tham_so.phase,
                url_web,
                thu_muc,
                laya,
                tham_so.kiem_proxy,
                tham_so.dong_sau,
                nord_chan,
            ): dong
            for dong in danh_sach
        }
        for xong in as_completed(viec):
            ket_qua.append((viec[xong], xong.result()))
    return ket_qua


def chay_mot(may, dong, phase, url_web, thu_muc, laya, kiem_proxy, dong_sau, nord_chan=None):
    """Một profile: kiểm proxy (nếu bật) → chạy phase → đóng êm (nếu bật) → lưu cookie TikTok."""
    if nord_chan is not None and nord_chan.is_set():
        return KetQua(
            dong.profile_id, dong.email, False, "Proxy die: bỏ qua vì profile khác vừa báo proxy chết (Nord đang chặn).", proxy_chet=True
        )
    if kiem_proxy:
        song, proxy = may.proxy_song(dong.profile_id)
        if not song:
            print(f"Profile {dong.profile_id}: proxy chết ({proxy or 'không rõ'}), bỏ qua.", flush=True)
            if nord_chan is not None:
                nord_chan.set()
            return KetQua(dong.profile_id, dong.email, False, f"Proxy die: proxy chết ({proxy}), bỏ qua.", proxy_chet=True)
    try:
        if phase == 12:
            kq = lam_ca_hai(may, dong, url_web, thu_muc, laya)
        elif phase == 2:
            kq = _thu_cookie(may, dong, thu_muc)
            if kq is None or (not kq.ok and not kq.proxy_chet):
                truoc = f"cookie: {kq.chu[:80]} | " if kq is not None else ""
                kq = dang_nhap_web(may, dong.profile_id, _ten_tiktok(dong), dong.mat_khau, url_web, thu_muc, laya,
                                   _doc_ma_token(dong))
                if truoc and not kq.ok:
                    kq.chu = truoc + kq.chu
        else:
            kq = them_email(
                may, dong.profile_id, dong.email, thu_muc, laya,
                getattr(dong, "mat_khau_outlook", ""), getattr(dong, "email_khoi_phuc", ""),
            )
        if getattr(kq, "proxy_chet", False) and nord_chan is not None:
            nord_chan.set()
    finally:
        if dong_sau:
            may.dong_profile(dong.profile_id)
    if kq.ok and phase in (2, 12):
        _luu_tiktok(may, dong.profile_id, kq)
    return kq


def _doc_ma_token(dong):
    """19/12: nick co token mail cua shop (refresh_token + client_id) → doc ma TikTok bang IMAP, khong mo Outlook web.
    Khong co token → None (Phase 2 doc Outlook web nhu cu)."""
    rt, cid = getattr(dong, "refresh_token", ""), getattr(dong, "client_id", "")
    if not (rt and cid):
        return None
    from tool_profile import thu_token
    return lambda sau: thu_token.cho_ma_tiktok(dong.email, rt, cid, sau)


def _ghi_chua_doi_mail(dong, ly_do: str) -> None:
    """Nick vao TikTok bang token nhung Phase 1 (doi mail khoi phuc sang smvmail) CHUA xong → ghi de lam lai sau."""
    tep = Path(__file__).resolve().parent / "data" / "phase1_chua_doi_mail.json"
    try:
        ds = json.loads(tep.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        ds = []
    ds = [x for x in ds if x.get("profile_id") != dong.profile_id]
    ds.append({"profile_id": dong.profile_id, "email": dong.email, "luc": time.strftime("%Y-%m-%d %H:%M"), "ly_do": ly_do[:200]})
    tep.write_text(json.dumps(ds, ensure_ascii=False, indent=1), encoding="utf-8")


def _ten_tiktok(dong) -> str:
    """O "Email or username" cua TikTok: dung USERNAME TikTok neu co (07/12: dang nhap bang email bi TikTok bao
    "Maximum number of attempts" ngay lan dau o lo 448 0/17 va lo uk 04/12; bang username vao ngay). Khong co thi dung email.
    Ma xac minh (neu TikTok hoi) van doc trong Outlook da dang nhap o Phase 1."""
    ten = (getattr(dong, "ten_dang_nhap", "") or "").strip().lstrip("@")
    return ten if ten and "@" not in ten else dong.email


def _luu_tiktok(may, profile_id, kq) -> None:
    """Lưu cookie TikTok vào Tiktok Manager (sau khi đóng êm thì cookie đã nằm trên đĩa). Cookie chết thì coi như chưa đăng nhập."""
    song, handle = may.luu_tiktok(profile_id)
    if song is None:
        kq.chu += " Tiktok Manager chưa lưu được cookie (lỗi check_info), bấm Check trong app."
    elif song:
        kq.chu += f" Đã lưu cookie vào Tiktok Manager{' (' + handle + ')' if handle else ''}."
    else:
        kq.ok = False
        kq.chu += " Nhưng Tiktok Manager đọc cookie TikTok không sống, cần chạy lại Phase 2."
    print(f"Profile {profile_id}: {kq.chu}", flush=True)


def _thu_cookie(may, dong, thu_muc):
    """Cach 1: cookie TikTok shop gui kem → None neu nick khong co cookie."""
    ck = getattr(dong, "cookie_tiktok", "")
    if not ck:
        return None
    print(f"Profile {dong.profile_id}: thử đăng nhập bằng COOKIE shop", flush=True)
    return dang_nhap_cookie(may, dong.profile_id, ck, _ten_tiktok(dong), thu_muc)


def _phase1_sau(may, dong, thu_muc, laya, kq_tt, cach: str):
    """TikTok da vao (cookie/token) → Phase 1 doi mail khoi phuc sang smvmail cho chac tai khoan. Loi thi nick VAN tinh la vao,
    ghi data/phase1_chua_doi_mail.json de lam lai sau."""
    print(f"Profile {dong.profile_id}: TikTok xong bằng {cach} → Phase 1 (đổi mail khôi phục)", flush=True)
    kq1 = them_email(
        may, dong.profile_id, dong.email, thu_muc, laya,
        getattr(dong, "mat_khau_outlook", ""), getattr(dong, "email_khoi_phuc", ""),
    )
    if kq1.ok:
        kq_tt.chu = f"[{cach}] {kq_tt.chu} Phase 1 xong (đã đổi mail khôi phục)."
    else:
        _ghi_chua_doi_mail(dong, kq1.chu)
        kq_tt.chu = f"[{cach}] {kq_tt.chu} (CHƯA đổi mail khôi phục, ghi ở data/phase1_chua_doi_mail.json: {kq1.chu[:100]})"
    return kq_tt


def lam_ca_hai(may: MayChu, dong, url: str, thu_muc: Path, laya: NhanLaya) -> object:
    """20/12 ĐĂNG NHẬP ĐA DẠNG — vào TikTok trước bằng cách nhanh nhất có, đổi mail khôi phục sau:
    (1) cookie TikTok shop gửi kèm (không cần mã, ~30 giây)
    (2) mật khẩu TikTok + mã đọc bằng token mail (IMAP, không mở Outlook web)
    (3) cách cũ: Phase 1 (đăng nhập Outlook, đổi mail khôi phục) rồi Phase 2 (mã đọc token → Outlook web).
    (1)/(2) xong thì làm Phase 1 ngay sau (đổi mail khôi phục); Phase 1 lỗi vẫn tính nick đã vào.
    Lỗi proxy ở bất kỳ bước nào → dừng nick này (các cách sau cũng chết theo proxy)."""
    truoc = []
    kq = _thu_cookie(may, dong, thu_muc)
    if kq is not None:
        if kq.ok:
            return _phase1_sau(may, dong, thu_muc, laya, kq, "cookie")
        if kq.proxy_chet:
            return kq
        truoc.append(f"cookie: {kq.chu[:80]}")
    doc_ma = _doc_ma_token(dong)
    if doc_ma:
        print(f"Profile {dong.profile_id}: đăng nhập TikTok, đọc mã bằng token", flush=True)
        kq = dang_nhap_web(may, dong.profile_id, _ten_tiktok(dong), dong.mat_khau, url, thu_muc, laya, doc_ma)
        if kq.ok:
            return _phase1_sau(may, dong, thu_muc, laya, kq, "token")
        if kq.proxy_chet:
            kq.chu = " | ".join(truoc + [kq.chu])
            return kq
        truoc.append(f"token: {kq.chu[:100]}")
        # Ma khong ve hop (TikTok cham gui...) → thu cach cu (Outlook web) MOT lan; loi khac (bi chan, sai mat khau) thi dung
        if not any(k in kq.chu for k in ("mã", "Outlook", "Kẹt")):
            kq.chu = " | ".join(truoc)
            return kq
    print(f"Profile {dong.profile_id}: bắt đầu Phase 1", flush=True)
    kq1 = them_email(
        may, dong.profile_id, dong.email, thu_muc, laya,
        getattr(dong, "mat_khau_outlook", ""), getattr(dong, "email_khoi_phuc", ""),
    )
    if not kq1.ok:
        kq1.chu = " | ".join(truoc + ["Phase 1 lỗi: " + kq1.chu])
        return kq1
    print(f"Profile {dong.profile_id}: bắt đầu Phase 2", flush=True)
    kq2 = dang_nhap_web(may, dong.profile_id, _ten_tiktok(dong), dong.mat_khau, url, thu_muc, laya, doc_ma)
    kq2.chu = ("Phase 1 xong. " if kq2.ok else " | ".join(truoc + ["Phase 1 xong. Phase 2 lỗi: "])) + kq2.chu
    return kq2


def _tham_so(argv: list[str] | None) -> argparse.Namespace:
    phan = argparse.ArgumentParser(description="Phase 1, Phase 2, hoặc cả hai trên profile Tiktok Manager.")
    phan.add_argument("tep", type=Path, help="JSON hoặc Excel: profile_id, email, và mat_khau nếu có Phase 2")
    phan.add_argument("--phase", type=int, choices=(1, 2, 12), default=1, help="1, 2, hoặc 12 để chạy 1 rồi 2")
    phan.add_argument("--web", default="", help="Địa chỉ web Phase 2. Mặc định lấy data/web.json")
    phan.add_argument("--cung-luc", type=int, default=1, help=f"Số profile chạy cùng lúc, 1–{TOI_DA_CUNG_LUC} (mặc định 1)")
    phan.add_argument("--kiem-proxy", action="store_true", help="Kiểm tra proxy trước khi mở; proxy chết thì bỏ qua ngay.")
    phan.add_argument("--dong-sau", action="store_true", help="Đóng trình duyệt sau khi xong mỗi profile (trả kết nối proxy).")
    phan.add_argument("--thu-lai-proxy", type=int, default=0, help="Số vòng chạy lại các profile lỗi proxy (mặc định 0).")
    phan.add_argument(
        "--cho-proxy",
        type=int,
        default=CHO_SAU_LOI_PROXY,
        help=f"Giây chờ trước mỗi vòng thử lại proxy, ít nhất {CHO_SAU_LOI_PROXY} (mặc định {CHO_SAU_LOI_PROXY}).",
    )
    phan.add_argument("--laya", action="store_true", help="Tải Laya (OCR trên CPU) làm fallback. Mặc định không dùng.")
    phan.add_argument("--khong-laya", action="store_true", help=argparse.SUPPRESS)  # tương thích ngược: đã là mặc định
    phan.add_argument(
        "--endpoint",
        type=Path,
        default=Path(os.environ.get("APPDATA", "")) / "tiktokmanager" / "mcp-endpoint.json",
        help="File mcp-endpoint.json của Tiktok Manager",
    )
    ns = phan.parse_args(argv)
    if ns.khong_laya:
        ns.laya = False  # cờ cũ --khong-laya vẫn ép tắt Laya
    if not 1 <= ns.cung_luc <= TOI_DA_CUNG_LUC:
        phan.error(f"--cung-luc phải từ 1 đến {TOI_DA_CUNG_LUC} (Tiktok Manager mở tối đa {TOI_DA_CUNG_LUC} profile cùng lúc)")
    if ns.cho_proxy < CHO_SAU_LOI_PROXY:
        phan.error(f"--cho-proxy phải từ {CHO_SAU_LOI_PROXY} giây (lỗi proxy thì đợi đủ 15 phút)")
    if not ns.tep.is_file():
        phan.error(f"Không thấy file {ns.tep}")
    if not ns.endpoint.is_file():
        phan.error(f"Không thấy endpoint {ns.endpoint}. Hãy mở Tiktok Manager.")
    return ns


if __name__ == "__main__":
    raise SystemExit(main())
