"""CAP NHAT TRONG SO CHU DE TU SO LIEU THAT (16/12/2026).

So ty le tang va tang nhanh cua nick cung tuoi tren tung may trong hai ky ba ngay.
Luat 14/12: chu de lon KHONG BAO GIO BO (san = 0.3, tran = 2.5, moi lan doi toi da +-30%).
Chi may phu trach 'nghien_cuu_chu_de' duoc phep ghi khi --that.

    py -X utf8 scripts/cap_nhat_trong_so.py           # THU: in thay doi de xuat
    py -X utf8 scripts/cap_nhat_trong_so.py --that    # ghi vao data/danh_gia_chu_de.json (co sao luu)
"""
from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import statistics as st
import sys

S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")

import chu_de_lon as cdl
import cum
import web_do

TEP = os.path.join(DA, "data", "danh_gia_chu_de.json")
SAN, TRAN = 0.3, 2.5
GIOI_HAN_DOI = 0.10


def main(that: bool = False) -> int:
    if that and not cum.phu_trach("nghien_cuu_chu_de"):
        print("May nay khong phu trach 'nghien_cuu_chu_de' -> bo qua ghi.")
        return 0
    try:
        with open(TEP, encoding="utf-8") as f: dg = json.load(f) or {}
    except (OSError, ValueError):
        dg = {}
    if that and dg.get("ngay_tu_cham") == dt.date.today().isoformat():
        print("Da cham hom nay, khong nhan lap trong so.")
        return 0
    ts = dict(dg.get("trong_so") or {})
    ly_do = dict(dg.get("ly_do") or {})

    import toc_do
    kq = toc_do.ca_cum()
    print("May du so:", kq["may"], "chua du:", kq["thieu"])
    if kq["thieu"] or not kq["may"]:
        print("Thieu so hom nay. Giu nguyen trong so.")
        return 1 if that else 0
    cd_data = kq["chu_de"]
    hom = dt.date.today().isoformat()
    doi = []
    for x in cd_data:
        if x["diem"] is None or abs(x["diem"]) < 2:
            continue
        lon_vn = x["cd"]
        lon_key = next((k for k, v in cdl.TEN_VN.items() if v == lon_vn), None)
        nhan_kho = cdl.LON_SANG_NHAN.get(lon_key) if lon_key else None
        if not nhan_kho:
            nhan_kho = next((k for k, v in cdl.NHAN_CU_SANG_LON.items() if v == lon_vn and k in ts), None)
        if not nhan_kho or nhan_kho in (dg.get("cam") or []) or any(h[0] == nhan_kho for h in doi):
            continue
        cu = float(ts.get(nhan_kho, 1.0))
        # Khong nhan lap lai cung tin hieu moi ngay. Dich ve muc dich, toi da 10%/lan (it nhat 0.05).
        muc = round(1 + max(-0.6, min(1.0, x["diem"]/10)), 2)
        if (muc - cu)*x["diem"] <= 0:
            continue
        buoc = max(cu * GIOI_HAN_DOI, 0.05)   # 25/12: diem duoi 0.46 thi 10% < 0.05 → bi bo qua, ket mai o muc thap
        tran_tren = round(cu + buoc, 2)
        tran_duoi = round(cu - buoc, 2)
        moi = round(max(SAN, min(TRAN, max(tran_duoi, min(tran_tren, muc)))), 2)
        if round(abs(moi - cu), 2) >= 0.05:
            doi.append((nhan_kho, lon_vn, cu, moi, x["diem"], x["mau"]))
            ts[nhan_kho] = moi
            ly_do[nhan_kho] = f"{hom} · {x['tang']}/{x['mau']} tăng, {x['nhanh']} tăng nhanh, cùng chiều qua hai kỳ so với nick cùng tuổi. Điểm {x['diem']:+} · {cu} → {moi}"

    print(f"De xuat dieu chinh {len(doi)} chu de")
    for nk, vn, cu, moi, fln, n in doi:
        print(f"  {nk:26} ({vn}): {cu} -> {moi}  [diem {fln}, {n} nick]")
    if not that:
        print("(THU) Them --that de ghi data/danh_gia_chu_de.json")
        return 0
    if doi:
        os.makedirs(os.path.join(DA, "data", "sao_luu"), exist_ok=True)
        shutil.copy2(TEP, os.path.join(DA, "data", "sao_luu", f"danh_gia_chu_de_{dt.datetime.now():%d%m_%H%M}.json"))
        dg["trong_so"] = ts
        dg["ly_do"] = ly_do
        dg["cap_nhat"] = hom
        dg["ngay_tu_cham"] = hom
        tam = TEP + ".tmp"
        with open(tam, "w", encoding="utf-8") as f:
            json.dump(dg, f, ensure_ascii=False, indent=1)
        os.replace(tam, TEP)
        print("Da ghi", TEP)
    return 0


if __name__ == "__main__":
    sys.exit(main("--that" in sys.argv[1:]))
