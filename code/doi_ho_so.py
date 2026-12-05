"""Đổi tên / @username / bio TikTok cho nhiều profile Tiktok Manager.

    python doi_ho_so.py data/doi_ho_so.tsv --chi-kiem     # chỉ kiểm @ còn trống, không lưu
    python doi_ho_so.py data/doi_ho_so.tsv --chi 93       # đổi thật 1 profile
    python doi_ho_so.py data/doi_ho_so.tsv --cung-luc 2   # đổi cả bảng

File: bảng dán có dòng tiêu đề Profile · Tên · @username · Bio (cột khác như Kênh nguồn, Giờ đăng
bỏ qua), cách nhau bằng Tab hoặc `|`; hoặc JSON. Profile đã đúng sẵn thì bỏ qua, chạy lại không sao.
Xong mỗi profile thì đóng êm rồi gọi check_info để Tiktok Manager cập nhật @handle (--giu-mo để giữ mở).
Tiktok Manager phải đang mở.

Proxy: cả 97 profile dùng chung 1 tài khoản NordVPN. Mở dồn nhiều profile làm Nord chặn tạm cả tài khoản
(proxy báo 407, app báo "Proxy die"), kể cả mở lần lượt 9 profile trong 4 phút; mỗi lần chặn ~8 phút.
Vì vậy mặc định nghỉ --nghi 60 giây giữa các profile. Gặp proxy chết thì các profile còn lại trong lượt
không mở nữa, chờ --cho-proxy giây (ít nhất và mặc định 900 = 15 phút) rồi chạy lại, tối đa --thu-lai-proxy
vòng (mặc định 2). Luật: --cung-luc tối đa 10.
"""

from __future__ import annotations

import argparse
import os
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime
from pathlib import Path

from tool_profile.doi_ho_so import KetQua, doc_bang, doi_mot, kiem_tra
from tool_profile.mcp_client import CHO_SAU_LOI_PROXY, TOI_DA_CUNG_LUC, LoiMayChu, MayChu


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    tham_so = _tham_so(argv)
    try:
        ds = doc_bang(tham_so.tep)
    except ValueError as exc:
        print(f"Đọc file lỗi: {exc}")
        return 1
    if tham_so.chi:
        ds = [h for h in ds if h.profile_id in tham_so.chi]
        thieu = sorted(set(tham_so.chi) - {h.profile_id for h in ds})
        if thieu:
            print("Không có trong file: " + ", ".join(map(str, thieu)))
    if not ds:
        print("Không có profile nào để chạy.")
        return 1
    loi = kiem_tra(ds)
    if loi:
        print("Sửa file rồi chạy lại:")
        for dong in loi:
            print(f"  - {dong}")
        return 1

    may = MayChu(tham_so.endpoint)
    try:
        loi = _kiem_profile(may, [h.profile_id for h in ds])
    except LoiMayChu as exc:
        print(exc)
        return 1
    if loi:
        for dong in loi:
            print(f"  - {dong}")
        return 1

    thu_muc = Path("nhat_ky") / datetime.now().strftime("%Y%m%d-%H%M%S")
    che_do = "CHỈ KIỂM (điền rồi Cancel, không lưu)" if tham_so.chi_kiem else "ĐỔI THẬT"
    print(f"{che_do} · {len(ds)} profile · cùng lúc {tham_so.cung_luc} · nghỉ {tham_so.nghi:g}s · nhật ký {thu_muc}")

    cuoi: dict[int, KetQua] = {}
    con_lai = ds
    vong = 0
    while con_lai:
        cuoi.update(_chay_lo(may, con_lai, thu_muc, tham_so))
        proxy_chet = [h for h in con_lai if cuoi[h.profile_id].proxy_chet]
        if not proxy_chet or vong >= tham_so.thu_lai_proxy:
            break
        vong += 1
        print(f"\n{len(proxy_chet)} profile lỗi proxy. Chờ {tham_so.cho_proxy}s rồi thử lại (vòng {vong}/{tham_so.thu_lai_proxy})...", flush=True)
        time.sleep(tham_so.cho_proxy)
        con_lai = proxy_chet

    ket_qua = list(cuoi.values())
    hu = sorted((kq for kq in ket_qua if not kq.ok), key=lambda kq: kq.profile_id)
    print(f"\nXong {len(ket_qua) - len(hu)}/{len(ket_qua)}.")
    for kq in hu:
        print(f"Profile {kq.profile_id} lỗi: {kq.chu}" + (f" (ảnh {kq.anh})" if kq.anh else ""))
    con_proxy = [kq.profile_id for kq in hu if kq.proxy_chet]
    if con_proxy:
        print(f"Còn {len(con_proxy)} profile lỗi proxy, đợi ít nhất 15 phút rồi chạy lại: --chi {','.join(map(str, con_proxy))}")
    return 1 if hu else 0


def _chay_lo(may: MayChu, ds: list, thu_muc: Path, tham_so: argparse.Namespace) -> dict[int, KetQua]:
    """Một lượt qua pool. Profile đầu tiên gặp proxy chết thì các profile chưa mở được bỏ qua (không mở dồn vào Nord)."""
    nord_chan = threading.Event()
    ket_qua: dict[int, KetQua] = {}
    with ThreadPoolExecutor(max_workers=tham_so.cung_luc) as pool:
        viec = [pool.submit(chay_mot, may, h, thu_muc, tham_so.chi_kiem, tham_so.giu_mo, nord_chan, tham_so.nghi) for h in ds]
        for xong in as_completed(viec):
            kq = xong.result()
            ket_qua[kq.profile_id] = kq
            print(f"Profile {kq.profile_id}: {'OK' if kq.ok else 'LỖI'} · {kq.chu}", flush=True)
    return ket_qua


def chay_mot(
    may: MayChu, ho_so, thu_muc: Path, chi_kiem: bool, giu_mo: bool, nord_chan: threading.Event | None = None, nghi: float = 0
) -> KetQua:
    """Một profile: đổi (hoặc chỉ kiểm) → đóng êm → check_info để app lưu @handle mới."""
    if nord_chan is not None and nord_chan.is_set():
        return KetQua(ho_so.profile_id, False, "Proxy die: bỏ qua vì profile khác vừa báo proxy chết (Nord đang chặn).", proxy_chet=True)
    try:
        kq = doi_mot(may, ho_so, thu_muc, chi_kiem)
        if kq.proxy_chet and nord_chan is not None:
            nord_chan.set()
    finally:
        if not giu_mo:
            may.dong_profile(ho_so.profile_id)
        if nghi:
            time.sleep(nghi)  # giãn số lần mở qua Nord
    # Lưu được một phần (ô bị khoá) hoặc TikTok từ chối sau khi đã lưu @ (444, 23/10) thì @ trên TikTok có thể đã đổi
    # → vẫn check_info để app không còn hiện @ cũ.
    da_luu = kq.ok or kq.chu.startswith("Đã đổi") or "từ chối lưu" in kq.chu
    if da_luu and not chi_kiem and not giu_mo:
        song, handle = may.luu_tiktok(ho_so.profile_id)
        if song is None:
            kq.chu += " Tiktok Manager chưa cập nhật @ (lỗi check_info), bấm Check trong app."
        elif song:
            kq.chu += f" Tiktok Manager: {handle or 'đã cập nhật'}."
        else:
            kq.ok = False
            kq.chu += " Nhưng Tiktok Manager đọc cookie không sống, kiểm tra lại đăng nhập."
    return kq


def _kiem_profile(may: MayChu, ids: list[int]) -> list[str]:
    """ID phải có trong Tiktok Manager và đã đăng nhập TikTok.

    profiles_list mặc định chỉ trả 100 profile mới nhất (13/10: 137–237) nên phải đọc theo trang.
    """
    co: dict[int, dict] = {}
    while True:
        trang = may.json_tool("profiles_list", {"limit": 200, "offset": len(co)}, timeout=60)
        moi = (trang.get("profiles") or []) if isinstance(trang, dict) else []
        co.update({int(p["id"]): p for p in moi})
        if not moi or len(co) >= int(trang.get("total") or 0):
            break
    loi = []
    for pid in ids:
        p = co.get(pid)
        if p is None:
            loi.append(f"Profile {pid} không có trong Tiktok Manager (hoặc đang ở thùng rác).")
        elif not p.get("hasCookie"):
            loi.append(f"Profile {pid} ({p.get('name')}) chưa đăng nhập TikTok.")
    return loi


def _tham_so(argv: list[str] | None) -> argparse.Namespace:
    phan = argparse.ArgumentParser(description="Đổi tên / @username / bio TikTok trên profile Tiktok Manager.")
    phan.add_argument("tep", type=Path, help="Bảng TSV/`|` (Profile, Tên, @username, Bio) hoặc JSON")
    phan.add_argument("--chi-kiem", action="store_true", help="Điền form để TikTok kiểm @ còn trống rồi Cancel, không lưu.")
    phan.add_argument("--chi", default="", help="Chỉ chạy các profile này, vd 93,95")
    phan.add_argument("--cung-luc", type=int, default=1, help=f"Số profile chạy cùng lúc, 1–{TOI_DA_CUNG_LUC} (mặc định 1)")
    phan.add_argument("--giu-mo", action="store_true", help="Không đóng profile sau khi xong (app chưa cập nhật @ tới khi bấm Check).")
    phan.add_argument("--nghi", type=float, default=60, help="Giây nghỉ sau mỗi profile để Nord không chặn (mặc định 60).")
    phan.add_argument("--thu-lai-proxy", type=int, default=2, help="Số vòng chạy lại các profile lỗi proxy (mặc định 2).")
    phan.add_argument(
        "--cho-proxy",
        type=int,
        default=CHO_SAU_LOI_PROXY,
        help=f"Giây chờ trước mỗi vòng thử lại proxy, ít nhất {CHO_SAU_LOI_PROXY} (mặc định {CHO_SAU_LOI_PROXY}).",
    )
    phan.add_argument(
        "--endpoint",
        type=Path,
        default=Path(os.environ.get("APPDATA", "")) / "tiktokmanager" / "mcp-endpoint.json",
        help="File mcp-endpoint.json của Tiktok Manager",
    )
    ns = phan.parse_args(argv)
    try:
        ns.chi = [int(x) for x in ns.chi.replace(" ", "").split(",") if x]
    except ValueError:
        phan.error("--chi phải là các số cách nhau bằng dấu phẩy, vd 93,95")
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
