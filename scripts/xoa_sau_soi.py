"""Tự XOÁ video bị gõ sau khi soi Studio (người dùng ra lệnh 11/11: "sau khi quét xong thì tự động xóa hết video bị gõ").
Chỉ xoá video visibility=2 (Only me) VÀ status=141 (Content under review). Nick có video ẩn KHÁC loại -> xoa_video_an.py tự dừng nick đó.
Đọc kết quả soi_studio.py (dòng mới nhất mỗi pid, từ mốc --tu), gọi xoa_video_an.py từng nick một.
Nick bị bỏ vì sát giờ đăng / acc Nord bận -> thử lại 1 lần ở cuối. Lỗi proxy -> chờ 15 phút rồi thử tiếp; lỗi proxy lần 2 -> DỪNG.
Dùng: python -X utf8 scripts/xoa_sau_soi.py data/vi_pham_studio/studio_<ngày>.jsonl [tệp khác...] --tu 2026-11-10T23:40"""
import sys, os, json, time, subprocess
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    tu = sys.argv[sys.argv.index("--tu") + 1] if "--tu" in sys.argv else ""
    teps = [a for a in sys.argv[1:sys.argv.index("--tu") if "--tu" in sys.argv else None]]
    moi = {}
    for tep in teps:   # có thể nhiều tệp (lượt soi qua nửa đêm ghi sang tệp ngày mới)
        if not os.path.exists(tep): continue
        for l in open(tep, encoding="utf-8"):
            x = json.loads(l)
            if x["luc"] >= tu and (x["pid"] not in moi or x["luc"] >= moi[x["pid"]]["luc"]): moi[x["pid"]] = x
    muc = {p: [b["id"] for b in x.get("an", []) if b["vis"] == 2 and b["status"] == 141] for p, x in moi.items()}
    muc = {p: v for p, v in muc.items() if v}
    # video chưa xoá được ở lượt trước (sát giờ đăng, trình duyệt lỗi, trang tải chậm…) -> thử lại lượt này
    f_cho = os.path.join(DA, "data", "vi_pham_studio", "chua_xoa.json")
    cho = {int(k): v for k, v in json.load(open(f_cho, encoding="utf-8")).items()} if os.path.exists(f_cho) else {}
    for p, ids in cho.items():
        if p not in muc: muc[p] = ids
    if cho: print(f"Thử lại video chưa xoá được lượt trước: {cho}", flush=True)
    khac = {p: [b for b in x.get("an", []) if not (b["vis"] == 2 and b["status"] == 141)] for p, x in moi.items()}
    khac = {p: v for p, v in khac.items() if v}
    print(f"Cần xoá: {sum(map(len, muc.values()))} video ở {len(muc)} nick: {muc}", flush=True)
    if khac: print(f"CÓ video ẩn KHÁC loại (không xoá, nick đó sẽ bị bỏ): {khac}", flush=True)
    hang, thu_lai, loi_proxy, kq, da_cho = list(muc), set(), 0, {}, False
    while hang:
        pid = hang.pop(0)
        if pid in thu_lai and not da_cho:   # tới lượt thử lại nick bị hoãn (sát giờ đăng/Nord bận) -> chờ 25 phút cho qua giờ đăng
            print("Chờ 25 phút rồi thử lại các nick bị hoãn…", flush=True); time.sleep(25 * 60); da_cho = True
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(DA, "scripts", "xoa_video_an.py"), str(pid), ",".join(muc[pid])],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA)
        out = (r.stdout + r.stderr).strip()
        print(f"--- #{pid}\n{out}", flush=True)
        if "XONG" in out: kq[pid] = "xong"; continue
        if ("Sát giờ đăng" in out or "Nord bận" in out or "10 profile" in out) and pid not in thu_lai:
            thu_lai.add(pid); hang.append(pid); kq[pid] = "hoãn"; continue
        if "LỖI PROXY" in out or "Proxy die" in out or "407" in out:
            loi_proxy += 1
            if loi_proxy >= 2: kq[pid] = "lỗi proxy"; print("DỪNG: lỗi proxy lần 2.", flush=True); break
            print("Lỗi proxy -> chờ 15 phút theo luật.", flush=True); time.sleep(15 * 60); hang.insert(0, pid); continue
        kq[pid] = "không xoá: " + out.splitlines()[-1][:150] if out else "không rõ"
    print("=== TỔNG KẾT ===", flush=True)
    for p in muc: print(f"#{p}: {kq.get(p, 'chưa chạy')} ({len(muc[p])} video)", flush=True)
    # ghi lại video chưa xoá được để lượt sau thử lại (bỏ nick đã xoá xong; nick thử quá 3 lượt thì thôi, báo người dùng)
    so_lan = {int(k): v for k, v in json.load(open(f_cho + ".dem", encoding="utf-8")).items()} if os.path.exists(f_cho + ".dem") else {}
    con = {}
    for p in muc:
        if kq.get(p) == "xong": so_lan.pop(p, None); continue
        so_lan[p] = so_lan.get(p, 0) + 1
        if so_lan[p] <= 3: con[p] = muc[p]
        else: print(f"#{p}: đã thử 3 lượt vẫn không xoá được -> BÁO NGƯỜI DÙNG xoá tay: {muc[p]}", flush=True)
    json.dump({str(k): v for k, v in con.items()}, open(f_cho, "w", encoding="utf-8"), ensure_ascii=False)
    json.dump({str(k): v for k, v in so_lan.items()}, open(f_cho + ".dem", "w", encoding="utf-8"))
    if con: print(f"Chưa xoá được, để lượt sau: {con}", flush=True)


if __name__ == "__main__":
    main()
