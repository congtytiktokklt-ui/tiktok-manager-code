"""Quét vi phạm NHANH cho lô lớn (ý người dùng 11/11: "quét nhanh bước 1 cho toàn bộ để xác định nick nào hụt video rồi mới sang bước 2").
  0. (--xoa-truoc) xoá video status 141 đã tìm được từ mốc --moc (xoa_sau_soi.py).
  1. BƯỚC 1 cho toàn bộ: lập ds (lap_ds_quet_follower.py) -> mở Chrome profile đọc (data/sheet_tt_us/profile_doc.txt)
     -> doc_bio.py (số video công khai, ~2,7 s/nick) -> đóng profile đọc.
     doc_bio dừng vì 3 lỗi liền -> chờ 15 phút chạy tiếp (tối đa 3 lần).
  2. Tính HỤT từng nick = lượt đăng thành công (post_history, trước lúc quét 30 phút) − video công khai − data/xoa_tay.json.
  3. Xếp lại danh sách soi Studio: nick HỤT >= 1 lên ĐẦU (hụt nhiều, follower nhiều trước), phần còn lại giữ thứ tự cũ.
     (Kiểm 11/11: Bước 1 bắt được 23/29 nick có video bị gõ ~80%; sót nick có video đăng ngoài app bù vào -> vẫn soi phần còn lại sau.)
  4. Chạy soi_studio_ca_lo.py với danh sách mới (--moc, --xoa-moi, --tu-xoa).
Dùng: python -X utf8 -u scripts/quet_vi_pham_nhanh.py <ds đầy đủ .txt> --moc <mốc soi Studio> --truoc <quet follower lần trước .jsonl> [--quet <quet follower mới đã có>] [--xoa-truoc] [--xoa-moi 60]
  vd 11/11: ... data/vi_pham_studio/ds_soi_1111_full.txt --moc 2026-11-11T15:00 --truoc data/sheet_tt_us/quet_1011.jsonl --xoa-truoc --xoa-moi 60"""
import sys, os, json, time, sqlite3, subprocess, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
from mcp import may
import soi_studio_ca_lo as CL
from doc_bio import profile_doc, mo_trinh_duyet
from db_app import ket_noi, luot_dang_thanh_cong   # tìm DB đúng ở mọi máy (có datadir.txt thì theo đó)

PY = [sys.executable, "-X", "utf8", "-u"]


def gio(): return f"[{dt.datetime.now():%H:%M}]"


def buoc1(ddmm):
    ds = os.path.join(DA, "data", "sheet_tt_us", f"ds_quet_{ddmm}.json")
    ra = os.path.join(DA, "data", "sheet_tt_us", f"quet_{ddmm}.jsonl")
    CL.chay(PY + [os.path.join(DA, "scripts", "lap_ds_quet_follower.py"), ds])
    can = len(json.load(open(ds, encoding="utf-8")))
    doc = profile_doc()   # profile KHÔNG gắn acc TikTok, mỗi máy tự ghi số
    for lan in range(4):
        print(f"{gio()} BƯỚC 1 lần {lan + 1}: mở Chrome {doc}", flush=True)
        try:
            mo_trinh_duyet(doc)
            CL.chay(PY + [os.path.join(DA, "scripts", "doc_bio.py"), ds, ra])
        except Exception as e:
            print(f"{gio()} lỗi Bước 1: {str(e)[:200]}", flush=True)
        finally:
            try: print(may.json_tool("browser_close", {"profiles": [doc]}, timeout=60), flush=True)
            except Exception: pass
        co = sum(1 for _ in open(ra, encoding="utf-8")) if os.path.exists(ra) else 0
        print(f"{gio()} BƯỚC 1: {co}/{can} nick", flush=True)
        if co >= can: break
        if lan < 3: print(f"{gio()} chưa đủ (TikTok chặn/lỗi) -> chờ 15 phút", flush=True); time.sleep(15 * 60)
    return ra


def tinh_hut(tep):
    c = ket_noi()
    ph = luot_dang_thanh_cong(c)   # profile tái dùng (data/tai_dung.json) chỉ tính từ ngày tái dùng
    f = os.path.join(DA, "data", "xoa_tay.json")
    xoa = {int(k): v["so"] for k, v in json.load(open(f, encoding="utf-8")).items()} if os.path.exists(f) else {}
    hut, fl = {}, {}
    for l in open(tep, encoding="utf-8"):
        x = json.loads(l)
        if x.get("vid") is None or not x.get("luc"): continue
        moc = (dt.datetime.fromisoformat(x["luc"].replace("Z", "+00:00")) - dt.timedelta(minutes=30)).isoformat()
        hut[x["pid"]] = sum(1 for t in ph[x["pid"]] if t < moc) - x["vid"] - xoa.get(x["pid"], 0)
        fl[x["pid"]] = x.get("fl") or 0
    return hut, fl


def main():
    a = sys.argv[1:]
    ds_day_du, moc = a[0], a[a.index("--moc") + 1]
    truoc = a[a.index("--truoc") + 1] if "--truoc" in a else None
    xoa_moi = a[a.index("--xoa-moi") + 1] if "--xoa-moi" in a else None
    ddmm = dt.datetime.now().strftime("%d%m")
    tu_xoa = moc
    if "--xoa-truoc" in a:
        bat_dau = dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        if CL.xoa(moc): print(f"{gio()} lỗi proxy khi xoá -> chờ 15 phút", flush=True); time.sleep(15 * 60)
        tu_xoa = bat_dau
    quet = a[a.index("--quet") + 1] if "--quet" in a else buoc1(ddmm)   # --quet <file>: dùng kết quả Bước 1 đã có (quét còn mới), khỏi quét lại
    hut, fl = tinh_hut(quet)
    if truoc:   # in thêm nick hụt TĂNG so với lần trước (dấu hiệu mới)
        hut_cu, _ = tinh_hut(truoc)
        tang = sorted((p for p in hut if p in hut_cu and hut[p] > hut_cu[p] and hut[p] >= 1), key=lambda p: -fl.get(p, 0))
        print(f"{gio()} nick hụt TĂNG so với lần trước: {len(tang)}: {tang[:60]}", flush=True)
    ds = [int(x) for x in open(ds_day_du, encoding="utf-8").read().split(",") if x.strip()]
    xong, _ = CL.da_doc(moc)
    nghi = sorted((p for p in ds if hut.get(p, 0) >= 1 and p not in xong), key=lambda p: (-hut[p], -fl.get(p, 0)))
    con_lai = [p for p in ds if p not in nghi]
    print(f"{gio()} BƯỚC 1 xong: {len(nghi)} nick HỤT >= 1 chưa soi Studio -> soi TRƯỚC; sau đó soi tiếp {len([p for p in con_lai if p not in xong])} nick còn lại", flush=True)
    print(f"   nick hụt (pid:hụt): {[(p, hut[p]) for p in nghi][:80]}", flush=True)
    ra = os.path.join(DA, "data", "vi_pham_studio", f"ds_soi_{ddmm}_uu_tien.txt")
    open(ra, "w", encoding="utf-8").write(",".join(map(str, nghi + con_lai)))
    lenh = PY + [os.path.join(DA, "scripts", "soi_studio_ca_lo.py"), ra, "--moc", moc, "--tu-xoa", tu_xoa]
    if xoa_moi: lenh += ["--xoa-moi", xoa_moi]
    CL.chay(lenh)


if __name__ == "__main__":
    main()
