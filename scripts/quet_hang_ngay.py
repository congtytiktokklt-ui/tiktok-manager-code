"""QUÉT HẰNG NGÀY bằng 1 lệnh: quét follower + đếm video hụt + báo cáo tình hình đăng bài.
KHÔNG mở nick thật nào (chỉ mở Chrome của "profile đọc" ghi trong data/sheet_tt_us/profile_doc.txt), KHÔNG ghi DB, KHÔNG xoá gì.
Bước 7 (soi Studio nick hụt) và xoá video KHÔNG nằm trong lệnh này — Claude làm riêng, theo lệnh người dùng.

    python -X utf8 scripts/quet_hang_ngay.py            # chạy cả lượt (~45 phút / 1.000 nick)
    python -X utf8 scripts/quet_hang_ngay.py --bo-quet  # đã quét xong hôm nay rồi: chỉ chạy lại đếm hụt + tình hình đăng bài

Làm lần lượt:
  1. lap_ds_quet_follower.py → data/sheet_tt_us/ds_quet_DDMM.json (tự loại acc đã bán)
  2. doc_bio.py --mo        → mở Chrome profile đọc
  3. doc_bio.py <ds> <kq>   → data/sheet_tt_us/quet_DDMM.jsonl (bị ngắt thì chạy lại lệnh này: tự đọc tiếp nick còn thiếu)
  4. doc_bio.py --dong      → LUÔN đóng profile đọc, kể cả khi bước 3 lỗi
  5. soi_video_an.py <quet hôm nay> <quet lần trước> → video_an_quet_DDMM.tsv + data/vi_pham_studio/ds_hut_quet_DDMM.txt
  6. tinh_hinh_dang_bai.py  → data/tinh_hinh_dang_bai_<ddmm_HHMM>.md
Bước 3 tự dừng sau 3 lỗi liền (TikTok chặn) → lệnh này báo "CHƯA ĐỦ": đợi 15 phút rồi chạy lại đúng lệnh này.
"""
import glob, json, os, subprocess, sys
import datetime as dt

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
TM = os.path.join(DA, "data", "sheet_tt_us")


def chay(*args):
    print("\n>>>", " ".join(os.path.basename(a) if a.endswith(".py") else a for a in args), flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", "-u", *args], cwd=DA).returncode


def main():
    ddmm = dt.date.today().strftime("%d%m")
    ds, kq = os.path.join(TM, f"ds_quet_{ddmm}.json"), os.path.join(TM, f"quet_{ddmm}.jsonl")
    if not os.path.exists(os.path.join(TM, "profile_doc.txt")):
        raise SystemExit("CHƯA có data/sheet_tt_us/profile_doc.txt → chưa chọn profile đọc → làm màn hỏi đáp (skill: references/00_hoi_dap.md, nhóm C) trước.")
    if "--bo-quet" not in sys.argv:
        if chay(os.path.join(S, "lap_ds_quet_follower.py"), ds): raise SystemExit("Lỗi lập danh sách — DỪNG.")
        if chay(os.path.join(S, "doc_bio.py"), "--mo"): raise SystemExit("Không mở được profile đọc — DỪNG (app có đang mở?).")
        try:
            chay(os.path.join(S, "doc_bio.py"), ds, kq)
        finally:
            chay(os.path.join(S, "doc_bio.py"), "--dong")
    can = len(json.load(open(ds, encoding="utf-8"))) if os.path.exists(ds) else 0
    co = sum(1 for d in open(kq, encoding="utf-8") if d.strip()) if os.path.exists(kq) else 0
    print(f"\nĐã đọc {co}/{can} nick → {kq}")
    if co < can:
        print("CHƯA ĐỦ — có thể TikTok chặn tạm. Đợi 15 phút rồi chạy lại đúng lệnh này (nó tự đọc tiếp nick còn thiếu).")
        if co < 0.9 * can: raise SystemExit(1)
    truoc = sorted((f for f in glob.glob(os.path.join(TM, "quet_*.jsonl")) if os.path.abspath(f) != os.path.abspath(kq)),
                   key=os.path.getmtime)
    if truoc:
        chay(os.path.join(S, "soi_video_an.py"), kq, truoc[-1])
    else:
        print("\n(Lần quét ĐẦU TIÊN: chưa có file lần trước → chỉ đếm hụt, chưa có cột 'tăng')")
        chay(os.path.join(S, "soi_video_an.py"), kq)
    chay(os.path.join(S, "tinh_hinh_dang_bai.py"))
    print(f"\nXONG Bước 1–6. Bước 7 (soi Studio nick hụt) Claude làm riêng: data/vi_pham_studio/ds_hut_quet_{ddmm}.txt")


if __name__ == "__main__":
    main()
