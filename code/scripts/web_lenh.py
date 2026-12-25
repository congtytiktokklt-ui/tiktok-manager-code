"""WEB NHIEU QUYEN (12/12/2026) — nguoi dung: "toi muon web nhieu quyen hon". CHI ADMIN (web_bang kiem cookie truoc khi goi).

1. quyet(ma, y): nut tren trang Can quyet.
   - "khong"  → cho_duyet.py xong <ma> "Nguoi dung KHONG dong y (web)" — 0 luot AI.
   - "dong_y" → theo doi den khi co ket qua + giao Claude (chat web, Sonnet) lam theo de xuat; Claude van theo luat CLAUDE.md (doc lai DB truoc khi lam).
2. LENH: danh sach lenh co san (whitelist), bam 1 nut tren trang /lenh. Lenh chi doc chay ngay va tra ket qua;
   lenh co ghi (chay Windows task) chay nen. KHONG co lenh xoa / doi kenh / tat-bat lich hang loat / acc da ban.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY = [sys.executable, "-X", "utf8"]
KHONG_CUA_SO = 0x08000000

# ma: (nhom, ten, mo ta, kieu, lenh)  kieu: "doc" = chay cho ket qua (<=120s) | "nen" = chay nen
# 23/12 nguoi dung "don di": 18 nut → 4 (14 nut chua bam lan nao). Ban cu: data/sao_luu/don_gon_2312/
LENH = {
    "dang_bu": ("Chạy ngay", "🔁 Đăng bù bài lỗi ngay", "Chạy đăng bù các lượt lỗi hôm nay", "nen",
                PY + ["scripts/dang_bu.py", "--that"]),
    "nick_moi": ("Chạy ngay", "🆕 Nhận nick mới ngay", "Đăng nhập, gắn kênh, ngâm (bình thường 8:00 và 20:00)", "nen",
                 ["powershell", "-NoProfile", "-Command", "Start-ScheduledTask -TaskName 'TiktokManager - nick moi moi gio'"]),
    "cong_ty": ("Chạy ngay", "🔄 Cập nhật số ngay", "Tính lại số trên web (bình thường mỗi giờ)", "nen", PY + ["scripts/cong_ty.py"]),
    "hoi_sinh_proxy_yt": ("Chạy ngay", "🔌 Hồi sinh proxy YouTube", "Bấm Kiểm tra trong app để gỡ proxy bị ghi chết oan", "nen",
                          PY + ["scripts/hoi_sinh_proxy_yt.py", "--that", "--ep"]),
}
LOG = os.path.join(DA, "data", "web_lenh", "nhat_ky.jsonl")


def _ghi_log(d: dict) -> None:
    os.makedirs(os.path.dirname(LOG), exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f: f.write(json.dumps({"luc": time.strftime("%Y-%m-%d %H:%M:%S"), **d}, ensure_ascii=False) + "\n")


def ds_lenh() -> list[dict]:
    return [{"ma": k, "nhom": v[0], "ten": v[1], "mo_ta": v[2], "kieu": v[3]} for k, v in LENH.items()]


def chay(ma: str, ai: str = "") -> dict:
    x = LENH.get(ma)
    if not x: return {"ok": False, "ra": "Không có lệnh này."}
    _ghi_log({"lenh": ma, "ai": ai})
    if x[3] == "nen":
        subprocess.Popen(x[4], cwd=DA, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=KHONG_CUA_SO)
        return {"ok": True, "ra": "Đã cho chạy nền. Số sẽ cập nhật sau vài phút."}
    try:
        r = subprocess.run(x[4], cwd=DA, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120, creationflags=KHONG_CUA_SO)
        ra = (r.stdout or "") + (("\n" + r.stderr[-800:]) if r.returncode and r.stderr else "")
        return {"ok": r.returncode == 0, "ra": ra[-6000:] or "(không in gì)"}
    except subprocess.TimeoutExpired: return {"ok": False, "ra": "Quá 2 phút — lệnh vẫn có thể đang chạy."}


def quyet(ma: str, y: str, ghi: str = "", ai: str = "") -> dict:
    """y: 'dong_y' | 'khong'. Tra {ok, tb, chat}."""
    try:
        with open(os.path.join(DA, "data", "cho_duyet.json"), encoding="utf-8-sig") as f: ds = json.load(f)
    except (OSError, ValueError): ds = {}
    import cho_duyet as cd
    if y not in ("dong_y","khong"): return {"ok": False, "tb": "Lựa chọn không hợp lệ."}
    v = ds.get(ma)
    if not isinstance(v, dict): return {"ok": False, "tb": "Việc này đã được xử lý hoặc không còn."}
    phu = [k for k, c in cd.gom(ds).items() if c == ma]   # the phu cung chuyen → dong theo the nay
    if v.get("nc"):   # 25/12: ban nang cap dem → ap / bo bang may, 0 luot AI
        import nang_cap
        _ghi_log({"quyet": ma, "y": y, "ghi": ghi, "ai": ai})
        return nang_cap.bam(v["nc"], y == "dong_y", ghi)
    luc = time.strftime("%d/%m %H:%M")
    kq = (f"Người dùng ĐỒNG Ý qua web {luc}" if y == "dong_y" else f"Người dùng KHÔNG đồng ý qua web {luc}") + (f": {ghi}" if ghi else "")
    if y != "dong_y":
        r = subprocess.run(PY + ["scripts/cho_duyet.py", "xong", ma, kq, "--khong-day", "--chi-cho-quyet"], cwd=DA, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60, creationflags=KHONG_CUA_SO)
        _ghi_log({"quyet": ma, "y": y, "ghi": ghi, "ai": ai})
        if r.returncode: return {"ok": False, "tb": "Không ghi được: " + (r.stderr or r.stdout)[-300:]}
        for k in phu: cd.dong(k, f"Gộp vào việc '{ma}': {kq}")
        return {"ok": True, "tb": "Đã ghi: không làm việc này."}
    import web_chat
    lenh = (f"Người dùng vừa bấm ĐỒNG Ý trên web cho việc chờ quyết '{ma}': {v.get('viec', '')}. Đề xuất đã duyệt: {v.get('de_xuat', '')}."
            + (f" Người dùng ghi thêm: {ghi}." if ghi else "")
            + " Hãy làm đúng đề xuất này (đọc lại DB trước khi ghi, giữ khoá khoa_viec.py, theo CLAUDE.md)."
              f" Việc đang được theo dõi. Chỉ sau khi kiểm tra kết quả mới chạy scripts/cho_duyet.py xong {ma} với kết quả cụ thể."
              + f" Nếu phải hỏi lại người dùng: chạy scripts/cho_duyet.py hoi {ma} \"<việc, đang kẹt gì>\" \"<đề xuất mới>\" để sửa CHÍNH thẻ này, KHÔNG thêm mã mới."
              " Trả lời tối đa 5 dòng.")
    r = cd.giao(ma, v, kq, lambda: web_chat.gui(None, lenh, "sonnet", "medium"))
    if r["ok"]:
        for k in phu: cd.dong(k, f"Gộp vào việc '{ma}' người dùng đã đồng ý {luc}")
    _ghi_log({"quyet": ma, "y": y, "ghi": ghi, "ai": ai, "chat": r.get("chat"), "ok": r["ok"]})
    return r
