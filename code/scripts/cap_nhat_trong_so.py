"""CAP NHAT TRONG SO CHU DE TU SO LIEU THAT (16/12/2026).

Doc ket qua web_do.chu_de() -> tinh lai trong so trong data/danh_gia_chu_de.json theo +fl/nick/ngay so voi trung vi may.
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
GIOI_HAN_DOI = 0.30
NICK_TOI_THIEU = 5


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

    cd_data = web_do.chu_de().get("ds") or []
    fl_hop_le = [x["fl_on_dinh"] for x in cd_data if (x.get("n_fl") or 0) >= NICK_TOI_THIEU and x.get("fl_on_dinh") is not None]
    if not fl_hop_le:
        print("Chua du so lieu chu de de cap nhat trong so.")
        return 0
    tv_may = max(0.5, st.median(fl_hop_le))
    hom = dt.date.today().isoformat()
    doi = []
    for x in cd_data:
        if (x.get("n_fl") or 0) < NICK_TOI_THIEU or x.get("fl_on_dinh") is None:
            continue
        lon_vn = x["chu_de"]
        lon_key = next((k for k, v in cdl.TEN_VN.items() if v == lon_vn), None)
        nhan_kho = cdl.LON_SANG_NHAN.get(lon_key) if lon_key else None
        if not nhan_kho:
            nhan_kho = next((k for k, v in cdl.NHAN_CU_SANG_LON.items() if v == lon_vn and k in ts), None)
        if not nhan_kho:
            continue
        cu = float(ts.get(nhan_kho, 1.0))
        ty_so = max(0.3, min(2.5, x["fl_on_dinh"] / tv_may))
        muc = max(SAN, min(TRAN, round(cu * (0.6 + 0.4 * ty_so), 2)))
        tran_tren = round(cu * (1 + GIOI_HAN_DOI), 2)
        tran_duoi = round(cu * (1 - GIOI_HAN_DOI), 2)
        moi = round(max(SAN, min(TRAN, max(tran_duoi, min(tran_tren, muc)))), 2)
        if abs(moi - cu) >= 0.05:
            doi.append((nhan_kho, lon_vn, cu, moi, x["fl_on_dinh"], x["n_fl"]))
            ts[nhan_kho] = moi
            ly_do[nhan_kho] = f"{hom}: +fl da han che dot bien {x['fl_on_dinh']}/ngay (TV {tv_may:.2f}, {x['n_fl']} nick) -> {cu}->{moi}"

    print(f"Diem tang da han che dot bien, trung vi may: {tv_may:.2f} fl/nick/ngay | Thay doi de xuat: {len(doi)} chu de")
    for nk, vn, cu, moi, fln, n in doi:
        print(f"  {nk:26} ({vn}): {cu} -> {moi}  [+fl {fln}, {n} nick]")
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
