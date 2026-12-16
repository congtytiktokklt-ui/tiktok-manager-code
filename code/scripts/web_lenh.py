"""WEB NHIEU QUYEN (12/12/2026) — nguoi dung: "toi muon web nhieu quyen hon". CHI ADMIN (web_bang kiem cookie truoc khi goi).

1. quyet(ma, y): nut tren trang Can quyet.
   - "khong"  → cho_duyet.py xong <ma> "Nguoi dung KHONG dong y (web)" — 0 luot AI.
   - "dong_y" → ghi xong + giao Claude (chat web, Sonnet) lam theo de xuat; Claude van theo luat CLAUDE.md (doc lai DB truoc khi lam).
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
LENH = {
    "goi_so": ("Xem", "📦 Gói số hôm nay", "Đèn + cảnh báo + chỉ số 7 ngày (như AI đọc)", "doc", PY + ["scripts/goi_so_ai.py"]),
    "cum": ("Xem", "🏢 Số cả cụm", "So các máy cạnh nhau", "doc", PY + ["scripts/cum.py"]),
    "thi_nghiem": ("Xem", "🧪 Thí nghiệm (bảng)", "Danh sách thí nghiệm + kết luận máy tự so", "doc", PY + ["scripts/web_do.py", "thi-nghiem"]),
    "luot_ai": ("Xem", "🤖 Tính lại lượt AI", "Đếm token Claude 21 ngày của máy này", "doc", PY + ["scripts/luot_ai.py"]),
    "canh_app": ("Kiểm", "🩺 Kiểm app (chạy thử)", "App sống? lịch có đăng? proxy YouTube? — chỉ kiểm, không sửa", "doc", PY + ["scripts/canh_app.py"]),
    "tu_kiem": ("Kiểm", "✅ Tự kiểm số liệu", "Số liệu đã chuẩn chưa / nghi lỗi", "doc", PY + ["scripts/tu_kiem.py", "--gon"]),
    "cong_ty": ("Làm", "🔄 Cập nhật số ngay", "Tính lại số công ty (bình thường mỗi giờ)", "nen", PY + ["scripts/cong_ty.py"]),
    "nick_moi": ("Làm", "🆕 Nhận nick mới ngay", "Chạy task 'nick mới' (bình thường mỗi giờ): đăng nhập, gắn kênh, ngâm", "nen",
                 ["powershell", "-NoProfile", "-Command", "Start-ScheduledTask -TaskName 'TiktokManager - nick moi moi gio'"]),
    "tim_kenh": ("Làm", "🔎 Tìm kênh ngay", "Chạy task tìm kênh nguồn (bình thường ban đêm)", "nen",
                 ["powershell", "-NoProfile", "-Command", "Start-ScheduledTask -TaskName 'TiktokManager - tim kenh dem'"]),
    "dieu_tiet": ("Làm", "⚖️ Điều tiết bài ngay", "Chạy task điều tiết số bài (bình thường 8:10, 13:10)", "nen",
                  ["powershell", "-NoProfile", "-Command", "Start-ScheduledTask -TaskName 'TiktokManager - dieu tiet bai 8h10 13h10'"]),
    "gemini_kiem": ("Gemini + YouTube", "🤖 Kiểm khóa & quota Gemini/YT", "Kiểm tra kết nối Gemini API, YouTube API và Antigravity CLI", "doc",
                    PY + ["scripts/gemini_youtube.py", "trang-thai"]),
    "gemini_soat": ("Gemini + YouTube", "🎬 Gemini xem 10 kênh mới", "Cho Gemini xem video thật và lọc 10 kênh đang chờ duyệt", "nen",
                    PY + ["scripts/gemini_youtube.py", "soat-kho", "--so", "10", "--that"]),
    "gemini_bung_no": ("Gemini + YouTube", "🔥 Gemini phân tích video nổ", "Xem 5 video đang nổ nhất để rút hook 3s & gợi ý nhân rộng", "nen",
                       PY + ["scripts/gemini_youtube.py", "phan-tich-bung-no", "--so", "5", "--that"]),
    "hoi_sinh_proxy_yt": ("Vận hành", "🔌 Hồi sinh Proxy YouTube", "Bỏ dòng chết, dán lại và kiểm tra proxy YouTube trong app", "nen",
                          PY + ["scripts/hoi_sinh_proxy_yt.py", "--that", "--ep"]),
    "dang_bu": ("Vận hành", "🔁 Đăng bù bài lỗi ngay", "Chạy đăng bù các lượt lỗi hôm nay", "nen",
                PY + ["scripts/dang_bu.py", "--that"]),
    "soat_tich_xanh": ("Vận hành", "✅ Giải phóng kênh kẹt tích xanh", "Tự duyệt các ca tích xanh khác tên rõ ràng", "nen",
                       PY + ["scripts/kiem_tich_xanh.py", "--tu-giai-xem", "--that"]),
    "san_kenh_no": ("Nghiên cứu", "🎯 Săn kênh anh em từ nick nổ", "Sinh từ khoá từ video đang nổ, tìm kênh cùng công thức", "nen",
                    PY + ["scripts/san_kenh_no.py", "--that", "--so-key", "6", "--so-kenh", "15"]),
    "nghien_cuu_yt": ("Nghiên cứu", "🔬 Nghiên cứu ngách YouTube + TikTok trống", "Quét top Shorts 1 chủ đề đang thiếu kênh và nạp kênh trống vào kho", "nen",
                      PY + ["scripts/nghien_cuu_yt.py", "--tu-dong", "--nhap-kho"]),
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
    v = ds.get(ma)
    if not isinstance(v, dict): return {"ok": False, "tb": "Việc này đã được xử lý hoặc không còn."}
    luc = time.strftime("%d/%m %H:%M")
    kq = (f"Người dùng ĐỒNG Ý qua web {luc}" if y == "dong_y" else f"Người dùng KHÔNG đồng ý qua web {luc}") + (f": {ghi}" if ghi else "")
    if y != "dong_y":
        r = subprocess.run(PY + ["scripts/cho_duyet.py", "xong", ma, kq, "--khong-day"], cwd=DA, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60, creationflags=KHONG_CUA_SO)
        _ghi_log({"quyet": ma, "y": y, "ghi": ghi, "ai": ai})
        if r.returncode: return {"ok": False, "tb": "Không ghi được: " + (r.stderr or r.stdout)[-300:]}
        return {"ok": True, "tb": "Đã ghi: không làm việc này."}
    import web_chat
    lenh = (f"Người dùng vừa bấm ĐỒNG Ý trên web cho việc chờ quyết '{ma}': {v.get('viec', '')}. Đề xuất đã duyệt: {v.get('de_xuat', '')}."
            + (f" Người dùng ghi thêm: {ghi}." if ghi else "")
            + " Hãy làm đúng đề xuất này (đọc lại DB trước khi ghi, giữ khoá khoa_viec.py, theo CLAUDE.md). Việc đã được ghi xong trong cho_duyet."
              " Xong trả lời ≤5 dòng: đã làm gì, kết quả.")
    cid, tb = web_chat.gui(None, lenh, "sonnet", "medium")
    if tb != "ok":
        _ghi_log({"quyet": ma, "y": y, "ghi": ghi, "ai": ai, "loi": tb})
        return {"ok": False, "tb": f"Chưa giao được Claude ({tb}) — giữ nguyên mục chờ quyết để không mất việc."}
    r = subprocess.run(PY + ["scripts/cho_duyet.py", "xong", ma, kq, "--khong-day"], cwd=DA, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=60, creationflags=KHONG_CUA_SO)
    _ghi_log({"quyet": ma, "y": y, "ghi": ghi, "ai": ai, "chat": cid})
    if r.returncode: return {"ok": True, "tb": "Đã giao Claude nhưng ghi cho_duyet lỗi: " + (r.stderr or r.stdout)[-200:], "chat": cid}
    return {"ok": True, "tb": "Đã giao Claude làm (Sonnet).", "chat": cid}
