"""Trao doi server Nord da dung giua cac may trong cum (10/12/2026).

Vi sao: moi may 1 Tiktok Manager + acc Nord rieng, nhung neu 2 may chon TRUNG 1 server Nord thi
TikTok thay cung IP → de lien ket acc. File nay giup may khac biet server nao da co nguoi dung.

Cach lam:
- Web 8686 cua moi may tra `/api/nord-server` = danh sach proxy_host nordvpn.com da tung dung
  (ke ca profile da xoa — IP da tung ra ngoai thi khong dung lai).
- May nay hoi cac may trong `data/cum.json`, ghi `data/server_may_khac.json` = {ma: [host,...]}.
  `tao_lo_3acc.py` va cac script doi server doc file nay truoc khi chon server.
- May khong tra loi → giu ban nho lan cuoi (an toan hon la coi nhu chua dung).

Dung:
  py -X utf8 scripts/trao_doi_may.py             # cap nhat + in server trung (neu co)
  py -X utf8 scripts/trao_doi_may.py --cho 8     # doi timeout hoi moi may (giay)
"""
from __future__ import annotations

import json
import os
import sys
import time

S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
import cum  # noqa: E402

TEP = os.path.join(cum.DA, "data", "server_may_khac.json")
TEP_LUC = os.path.join(cum.DA, "data", "server_may_khac_luc.json")


def _doc(f, mac):
    try:
        with open(f, encoding="utf-8") as t: return json.load(t)
    except (OSError, ValueError): return mac


def _ghi(f, d) -> None:
    os.makedirs(os.path.dirname(f), exist_ok=True)
    tam = f + ".tmp"
    with open(tam, "w", encoding="utf-8") as t: json.dump(d, t, ensure_ascii=False, indent=1)
    os.replace(tam, f)


def cap_nhat(cho: int = 4, im_lang: bool = False, toi_thieu_giay: int = 0) -> dict:
    """Hoi cac may khac, ghi data/server_may_khac.json. → {ma: [host,...]}.

    toi_thieu_giay > 0: file vua cap nhat trong khoang do thi bo qua (tao_lo_3acc goi truoc moi lo,
    khong can hoi lai tung profile).
    """
    if toi_thieu_giay and os.path.exists(TEP) and time.time() - os.path.getmtime(TEP) < toi_thieu_giay:
        return _doc(TEP, {})
    cu = _doc(TEP, {})
    ds_may = cum.ds_may()
    ten = {m.get("ma") for m in ds_may}
    moi = {ma: ds for ma, ds in cu.items() if ma in ten}   # may da bi xoa khoi cum.json → bo
    luc, trang_thai = {ma: v for ma, v in _doc(TEP_LUC, {}).items() if ma in ten}, {}
    for m in ds_may:
        ma = m.get("ma") or "?"
        try:
            d = json.loads(cum._lay(m["dia_chi"], "/api/nord-server", cho))
            hosts = sorted({str(h).strip().lower() for h in d.get("hosts", []) if h})
            moi[ma] = hosts
            trang_thai[ma] = f"ok {len(hosts)} host"
            luc[ma] = {"luc": time.strftime("%Y-%m-%d %H:%M"), "so_host": len(hosts), "loi": ""}
        except Exception as loi:
            if ma in cu: moi[ma] = cu[ma]
            trang_thai[ma] = f"loi {type(loi).__name__}" + (" (giu ban cu)" if ma in cu else "")
            luc[ma] = {"luc": time.strftime("%Y-%m-%d %H:%M"), "so_host": len(cu.get(ma, [])), "loi": type(loi).__name__}
    _ghi(TEP, moi)
    _ghi(TEP_LUC, luc)
    if not im_lang:
        for ma in sorted(trang_thai): print(f"  {ma}: {trang_thai[ma]}")
        print(f"  Tong server may khac: {len({h for ds in moi.values() for h in ds})} host → {TEP}")
    return moi


def trung_voi_may_khac(may_khac: dict | None = None) -> dict:
    """Host may nay dang dung ma may khac cung dung. Phai la {} (khong trung)."""
    may_khac = _doc(TEP, {}) if may_khac is None else may_khac
    cua_toi = set(cum.host_nord_cua_may_nay())
    trung = {ma: sorted(cua_toi & set(ds)) for ma, ds in may_khac.items()}
    return {ma: ds for ma, ds in trung.items() if ds}


def main() -> int:
    cho = 4
    for i, a in enumerate(sys.argv):
        if a == "--cho" and i + 1 < len(sys.argv): cho = int(sys.argv[i + 1])
    d = cap_nhat(cho=cho)
    trung = trung_voi_may_khac(d)
    if trung:
        print("  TRUNG SERVER voi may khac (can doi server):")
        for ma, ds in trung.items():
            print(f"    {ma}: {len(ds)} host — {', '.join(ds[:5])}{'...' if len(ds) > 5 else ''}")
    else:
        print("  Khong trung server voi may khac.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
