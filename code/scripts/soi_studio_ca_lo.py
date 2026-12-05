"""Chạy soi_studio.py cho MỘT LÔ LỚN (vài trăm – cả nghìn nick) tự động tới khi xong, không cần người canh.
- Gặp lỗi proxy (soi_studio tự DỪNG) -> chờ đủ 15 phút -> chạy tiếp với --tiep <mốc bắt đầu>.
- Nick bị bỏ vì sát giờ đăng / acc Nord bận -> sau khi hết vòng, chờ 25 phút rồi soi bù (tối đa 4 vòng bù).
- 'api_tra_ve_la' (danh sách rỗng trang đầu) thử lại tối đa 2 lần. Nick lỗi khác (hết phiên, bị khoá…) ghi lại để báo người dùng.
- --xoa-moi <phút> (CHỈ khi người dùng đã ra lệnh xoá): đầu tiên xoá video bị gõ đã tìm được, rồi cứ mỗi <phút> dừng quét,
  chạy xoa_sau_soi.py cho video status 141 tìm được trong chu kỳ vừa rồi, rồi quét tiếp; hết lô xoá nốt lần cuối.
  (người dùng 11/11 17:4x: "cứ 1 chu kỳ 1h 1 lần thì dừng quét, tổng hợp acc bị gõ, xoá xong tiếp tục quét")
Dùng: python -X utf8 -u scripts/soi_studio_ca_lo.py <tệp ds .txt> [--moc 2026-11-11T15:00] [--toi-da-proxy 40] [--xoa-moi 60]
  (lỗi proxy 'stream has been aborted' gặp mỗi 10–20 phút -> mỗi lần chờ 15 phút; 11/11 ~65 nick/giờ)
Log: in ra màn hình (nên chuyển hướng ra file). Kết quả soi: data/vi_pham_studio/studio_<ngày>.jsonl"""
import sys, os, json, time, subprocess, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(DA, "data", "vi_pham_studio")


def tep_kq():
    return [os.path.join(OUT, f"studio_{dt.datetime.now() - dt.timedelta(days=d):%Y-%m-%d}.jsonl") for d in (2, 1, 0)]


def da_doc(moc):
    xong, loi, so_rong = set(), {}, {}
    for f in tep_kq():
        if os.path.exists(f):
            for l in open(f, encoding="utf-8"):
                x = json.loads(l)
                if x["luc"] < moc: continue
                if "bai" in x: xong.add(x["pid"])
                elif x.get("loi", "").startswith("api_tra_ve_la"):   # danh sách rỗng ở trang đầu: thử lại tối đa 2 lần (#221 lần sau đọc được)
                    so_rong[x["pid"]] = so_rong.get(x["pid"], 0) + 1
                    if so_rong[x["pid"]] >= 3: loi[x["pid"]] = x["loi"]
                elif not any(k in x.get("loi", "") for k in ("Proxy die", "407", "aborted", "ETIMEDOUT")):   # lỗi mạng -> thử lại, không tính là lỗi
                    loi[x["pid"]] = x.get("loi", "")
    loi = {p: v for p, v in loi.items() if p not in xong}
    return xong, loi


def chay(lenh):
    """Chạy lệnh con, in từng dòng ngay (log cập nhật liên tục), trả về toàn bộ chữ in ra."""
    pr = subprocess.Popen(lenh, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", cwd=DA)
    out = ""
    for dong in pr.stdout:
        out += dong
        print(dong.rstrip(), flush=True)
    pr.wait()
    return out


def xoa(tu):
    """Xoá video status 141 tìm được từ mốc `tu`. Trả về True nếu gặp lỗi proxy (để chờ 15 phút)."""
    print(f"[{dt.datetime.now():%H:%M}] ===== XOÁ video bị gõ tìm được từ {tu} =====", flush=True)
    out = chay([sys.executable, "-X", "utf8", "-u", os.path.join(DA, "scripts", "xoa_sau_soi.py"), *tep_kq(), "--tu", tu])
    print(f"[{dt.datetime.now():%H:%M}] ===== HẾT LƯỢT XOÁ =====", flush=True)
    return "DỪNG: lỗi proxy" in out


def main():
    a = sys.argv[1:]
    ds = [int(x) for x in open(a[0], encoding="utf-8").read().split(",") if x.strip()]
    moc = a[a.index("--moc") + 1] if "--moc" in a else dt.datetime.now().strftime("%Y-%m-%dT%H:%M")
    toi_da_proxy = int(a[a.index("--toi-da-proxy") + 1]) if "--toi-da-proxy" in a else 40
    xoa_moi = int(a[a.index("--xoa-moi") + 1]) if "--xoa-moi" in a else 0
    print(f"[{dt.datetime.now():%H:%M}] Lô {len(ds)} nick, mốc {moc}" + (f", xoá video bị gõ mỗi {xoa_moi} phút" if xoa_moi else ", KHÔNG xoá"), flush=True)
    tu_xoa = moc
    if "--tu-xoa" in a:   # đã xoá trước (vd quet_vi_pham_nhanh.py xoá rồi) -> chỉ xoá video tìm được từ mốc này, bỏ lượt xoá đầu
        tu_xoa = a[a.index("--tu-xoa") + 1]
    elif xoa_moi:   # xoá ngay video đã tìm được trước khi quét tiếp
        bat_dau = dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        if xoa(tu_xoa): time.sleep(15 * 60)
        tu_xoa = bat_dau
    het_chu_ky = dt.datetime.now() + dt.timedelta(minutes=xoa_moi) if xoa_moi else None
    vong_bu = so_lan_proxy = 0
    while True:
        xong, loi = da_doc(moc)
        con = [p for p in ds if p not in xong and p not in loi]
        if not con: break
        lenh = [sys.executable, "-X", "utf8", "-u", os.path.join(DA, "scripts", "soi_studio.py"), ",".join(map(str, con)), "--tiep", moc]
        if het_chu_ky: lenh += ["--het-luc", het_chu_ky.isoformat(timespec="seconds")]
        print(f"[{dt.datetime.now():%H:%M}] chạy soi_studio cho {len(con)} nick", flush=True)
        out = chay(lenh)
        if "DỪNG: lỗi proxy" in out:
            so_lan_proxy += 1
            if so_lan_proxy > toi_da_proxy: print(f"DỪNG HẲN: lỗi proxy quá {toi_da_proxy} lần — báo người dùng kiểm proxy/Nord.", flush=True); break
            print(f"[{dt.datetime.now():%H:%M}] lỗi proxy -> chờ 15 phút", flush=True); time.sleep(15 * 60)
        elif "DỪNG: đã có 10 profile" in out:
            print(f"[{dt.datetime.now():%H:%M}] đủ 10 profile đang mở -> chờ 10 phút", flush=True); time.sleep(10 * 60)
        if het_chu_ky and dt.datetime.now() >= het_chu_ky:   # hết 1 chu kỳ -> xoá video bị gõ tìm được trong chu kỳ, rồi quét tiếp
            bat_dau = dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
            if xoa(tu_xoa): print("lỗi proxy khi xoá -> chờ 15 phút", flush=True); time.sleep(15 * 60)
            tu_xoa = bat_dau
            het_chu_ky = dt.datetime.now() + dt.timedelta(minutes=xoa_moi)
            continue
        if "DỪNG:" in out: continue
        xong2, loi2 = da_doc(moc)
        con2 = [p for p in ds if p not in xong2 and p not in loi2]
        if not con2: break
        vong_bu += 1
        if vong_bu > 4: print(f"Hết 4 vòng bù, còn {len(con2)} nick chưa soi: {con2}", flush=True); break
        print(f"[{dt.datetime.now():%H:%M}] còn {len(con2)} nick bị bỏ (sát giờ đăng/Nord bận) -> chờ 25 phút, soi bù vòng {vong_bu}", flush=True)
        time.sleep(25 * 60)
    if xoa_moi: xoa(tu_xoa)   # xoá nốt video tìm được ở chu kỳ cuối
    xong, loi = da_doc(moc)
    print(f"=== HẾT LÔ [{dt.datetime.now():%H:%M}]: đọc OK {len([p for p in ds if p in xong])}/{len(ds)}, lỗi {len([p for p in ds if p in loi])}: "
          f"{ {p: loi[p][:60] for p in ds if p in loi} }", flush=True)


if __name__ == "__main__":
    main()
