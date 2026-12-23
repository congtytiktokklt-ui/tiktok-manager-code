"""SOI STUDIO TOAN BO nick dang bat lich — dem thu Bay sang Chu nhat 00:30 (Windows task). Quet thuong chi bat ~80% video bi go.
Nguoi dung 29/11 cho TU XOA video bi go (status 141) → --xoa-moi 60.

    py -X utf8 -u scripts/soi_toan_bo.py           # THU: lap danh sach, in so nick
    py -X utf8 -u scripts/soi_toan_bo.py --that    # lam that (~65 nick/gio)

Lam: lap_ds_soi_vi_pham.py (tu loai acc da ban, tat lich, chua dang nhap, @ nguoi noi tieng) → quet_vi_pham_nhanh.py
(quet follower lai, nick hut len dau) → soi_studio_ca_lo.py --xoa-moi 60. Bao cao: data/vi_pham_studio/soi_toan_bo_<ddmm>.md
"""
import glob, json, os, re, subprocess, sys
import datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
from cau_hinh import doc as doc_cau_hinh

VP = os.path.join(DA, "data", "vi_pham_studio")
DDMM = dt.datetime.now().strftime("%d%m")


def main():
    ds = os.path.join(VP, f"ds_soi_{DDMM}.txt")
    quet = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)
    lenh_ds = [sys.executable, "-X", "utf8", os.path.join(S, "lap_ds_soi_vi_pham.py"), ds] + (["--quet", quet[-1]] if quet else [])
    subprocess.run(lenh_ds, cwd=DA)
    n = len(re.findall(r"\d+", open(ds, encoding="utf-8").read())) if os.path.exists(ds) else 0
    print(f"Danh sách soi toàn bộ: {n} nick")
    if "--that" not in sys.argv or not n: return
    moc = dt.datetime.now().strftime("%Y-%m-%dT%H:%M")
    lenh = [sys.executable, "-X", "utf8", "-u", os.path.join(S, "quet_vi_pham_nhanh.py"), ds, "--moc", moc]
    if quet: lenh += ["--truoc", quet[-1]]
    if doc_cau_hinh().get("tu_xoa_video_bi_go"): lenh += ["--xoa-moi", "60"]
    # 06/12: task Windows bi giet o moc 6 tieng (06:30) khi dang cho proxy → khong co bao cao, web bao "LOI 267014".
    # Tu dung truoc 03:55 (23/12: lam moi app 04:00 + quet sang 04:30; truoc la 05:50), van ghi bao cao phan da soi.
    het = dt.datetime.now().replace(hour=3, minute=55, second=0, microsecond=0)
    if het <= dt.datetime.now(): het += dt.timedelta(days=1)
    tien = subprocess.Popen(lenh, cwd=DA)
    try:
        ma = tien.wait(timeout=(het - dt.datetime.now()).total_seconds())
    except subprocess.TimeoutExpired:
        # giet ca cay tien trinh con (soi_studio_ca_lo) de khong de profile mo treo
        subprocess.run(["taskkill", "/PID", str(tien.pid), "/T", "/F"], capture_output=True)
        ma = "dừng đúng giờ an toàn 03:55 (soi chưa hết danh sách)"; print(ma, flush=True)
    kq = {}
    for f in sorted(glob.glob(os.path.join(VP, "studio_*.jsonl")))[-2:]:
        for d in open(f, encoding="utf-8"):
            x = json.loads(d)
            if x.get("luc", "") >= moc: kq[x["pid"]] = x
    go = {p: len([b for b in x.get("an", []) if b.get("status") == 141]) for p, x in kq.items()}
    khoa = [p for p, x in kq.items() if "suspended" in str(x.get("status_msg", ""))]
    with open(os.path.join(VP, f"soi_toan_bo_{DDMM}.md"), "w", encoding="utf-8") as f:
        f.write(f"# Soi toàn bộ {DDMM} — mốc {moc}, xong {dt.datetime.now():%H:%M}, mã thoát {ma}\n"
                f"- Danh sách {n} nick, đọc được {len(kq)} (còn lại = CHƯA KIỂM)\n"
                f"- Nick có video bị gõ: {sum(1 for v in go.values() if v)} / tổng {sum(go.values())} video"
                f"{' (đã tự xoá, xem data/xoa_tay.json)' if '--xoa-moi' in lenh else ''}\n"
                + (f"- ⚠ Nick BỊ TẠM KHOÁ: {khoa}\n" if khoa else ""))


if __name__ == "__main__":
    main()
