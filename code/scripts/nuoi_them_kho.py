"""NUOI THEM KHO: dang ky profile vua tao tay vao kho buoi_sang + chia A/B nuoi + nuoi nhom A (giong buoi_sang buoc 5).
Dung khi tao them profile ngoai buoi_sang (07/12: tao US616-626 cho lo 61 nick, nguoi dung "lo 61 nick kia login di").
CHO buoi_sang xong (khoa data/buoi_sang/dang_chay.lock) vi buoi_sang ghi de da_nuoi.json luc ket thuc.

    py -X utf8 -u scripts/nuoi_them_kho.py 617,618,...           # THU
    py -X utf8 -u scripts/nuoi_them_kho.py 617,618,... --that    # lam that
Sau do lan chay nick_moi moi gio tu gan nick + dang nhap.
"""
import json, os, sys, time, subprocess
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import buoi_sang as bs, ab_nuoi

ids = sorted(int(x) for x in sys.argv[1].split(",")); that = "--that" in sys.argv
while os.path.exists(bs.KHOA):
    print("cho buoi_sang xong..."); time.sleep(60)
da_nuoi = set(bs.doc_json(bs.DA_NUOI, []))
chua = [p for p in ids if p not in da_nuoi]
print("chua nuoi:", chua)
if not that: print("THU — them --that"); sys.exit()
json.dump(sorted(set(bs.doc_json(bs.SO_KHO, [])) | set(ids)), open(bs.SO_KHO, "w", encoding="utf-8"))
can_nuoi, nhomB = ab_nuoi.chia(chua)
print("nhom A (nuoi):", can_nuoi, "| nhom B (khong nuoi):", nhomB)
if nhomB:
    da_nuoi |= set(nhomB); json.dump(sorted(da_nuoi), open(bs.DA_NUOI, "w", encoding="utf-8"))
if can_nuoi:
    tep = os.path.join(bs.BS, "nuoi_them_0712.json")
    subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, "nuoi_profile.py"), ",".join(map(str, can_nuoi)), "--that", "--ghi", tep])
    kq = bs.doc_json(tep, {}); ok = [int(k) for k, v in kq.items() if v == "OK"]
    da_nuoi = set(bs.doc_json(bs.DA_NUOI, [])) | set(ok)
    json.dump(sorted(da_nuoi), open(bs.DA_NUOI, "w", encoding="utf-8"))
    print(f"nuoi OK {len(ok)}/{len(can_nuoi)}; loi: { {k: v for k, v in kq.items() if v != 'OK'} }")
print("XONG")
