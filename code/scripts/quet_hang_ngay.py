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


MA_PHAN_SAU_LOI = 3   # 25/12: quet follower DU nhung buoc 5/6 loi → buoi_sang khong can cho 15 phut quet lai


def chay(*args, phut=30):
    """→ ma thoat. Qua `phut` thi tat tien trinh con va tra 124 (truoc 25/12 treo la treo mai)."""
    print("\n>>>", " ".join(os.path.basename(a) if a.endswith(".py") else a for a in args), flush=True)
    try:
        return subprocess.run([sys.executable, "-X", "utf8", "-u", *args], cwd=DA, timeout=phut * 60).returncode
    except subprocess.TimeoutExpired:
        print(f"QUÁ {phut} PHÚT chưa xong → đã dừng bước này.", flush=True)
        return 124


def main():
    ddmm = dt.date.today().strftime("%d%m")
    ds, kq = os.path.join(TM, f"ds_quet_{ddmm}.json"), os.path.join(TM, f"quet_{ddmm}.jsonl")
    if not os.path.exists(os.path.join(TM, "profile_doc.txt")):
        raise SystemExit("CHƯA có data/sheet_tt_us/profile_doc.txt → chưa chọn profile đọc → làm màn hỏi đáp (skill: references/00_hoi_dap.md, nhóm C) trước.")
    ma_doc = 0
    if "--bo-quet" not in sys.argv:
        if chay(os.path.join(S, "lap_ds_quet_follower.py"), ds): raise SystemExit("Lỗi lập danh sách — DỪNG.")
        if chay(os.path.join(S, "doc_bio.py"), "--mo"): raise SystemExit("Không mở được profile đọc — DỪNG (app có đang mở?).")
        try:
            ma_doc = chay(os.path.join(S, "doc_bio.py"), ds, kq, phut=300)   # ~45 phut / 1.000 nick; bi dung thi lan sau doc tiep
        finally:
            chay(os.path.join(S, "doc_bio.py"), "--dong")
    from chat_luong_quet import so
    q = so()["fl"]
    if not q["can"] or not q["co_tep"]:
        raise SystemExit("Thiếu danh sách hoặc kết quả quét.")
    print(f"Đọc đúng {q['doc']}/{q['can']} nick, lỗi {q['loi']}, chưa quét {q['thieu']}, dòng hỏng {q['hong']}")
    if q["hong"] or ma_doc or q["thieu"]:
        raise SystemExit("Lượt quét chưa hoàn tất. Kiểm tra trước khi dùng kết quả.")
    if q["doc"] < 0.9 * q["can"]:
        raise SystemExit("Dưới 90% nick có số hợp lệ, không kết luận từ dữ liệu này.")
    truoc = sorted((f for f in glob.glob(os.path.join(TM, "quet_*.jsonl")) if os.path.abspath(f) != os.path.abspath(kq)),
                   key=os.path.getmtime)
    loi = []
    if truoc:
        ma = chay(os.path.join(S, "soi_video_an.py"), kq, truoc[-1])
    else:
        print("\n(Lần quét ĐẦU TIÊN: chưa có file lần trước → chỉ đếm hụt, chưa có cột 'tăng')")
        ma = chay(os.path.join(S, "soi_video_an.py"), kq)
    if ma: loi.append(f"đếm video hụt (mã {ma})")
    ma = chay(os.path.join(S, "tinh_hinh_dang_bai.py"))
    if ma: loi.append(f"tình hình đăng bài (mã {ma})")
    if loi:
        print(f"\nQuét follower ĐỦ, nhưng LỖI: {', '.join(loi)}. Sửa rồi chạy lại với --bo-quet.")
        raise SystemExit(MA_PHAN_SAU_LOI)
    print(f"\nXONG Bước 1–6. Bước 7 (soi Studio nick hụt) Claude làm riêng: data/vi_pham_studio/ds_hut_quet_{ddmm}.txt")


if __name__ == "__main__":
    main()
