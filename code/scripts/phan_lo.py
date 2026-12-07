"""PHAN LO nick moi (04/12/2026): chia nick moi lam 2 phan.
Nguoi dung 04/12 chot 30/70:
  - 30% nick moi = TEST: giu MOI thi nghiem (nuoi A/B, Chrome 150/158, thu ngach moi).
  - 70% nick moi = NGACH MANH (an chac): KHONG thi nghiem, chi gan ngach trong so >= 1.0.

Chia theo id cho ON DINH (chay lai van ra cung ket qua, khong phu thuoc thu tu):
  id >= BAT_DAU_ID va (id % 10) < round(TY_LE_TEST*10)  -> TEST.
  id <  BAT_DAU_ID  -> khong test (lo cu 348-397 da nuoi/gan xong, coi nhu production).

Muon chia khac: doi TY_LE_TEST o day (0..1). Vd 0.50 = 50/50.
06/12: may co "ty_le_test" trong data/may.json dung ty le do cho moi nick cua may (M2 phong thi nghiem = 1.0 → 100% TEST).
04/12 toi nguoi dung: "test key moi khoang 60% test con 40% lam key da toi uu" -> tu id 407 (lo 6t0) chia 60/40.
  TY_LE_THEO_ID: (tu_id, ty_le) — moc lon nhat <= id quyet dinh. Lo cu 398-406 giu 30% (khong dao nhom nick dang chay).
Ngach "manh" = chu de trong so >= 1.0 va khong bi cam (data/danh_gia_chu_de.json).
"""
import json
import os

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BAT_DAU_ID = 398      # trung voi ab_nuoi.BAT_DAU_ID / tao_lo_3acc.AB_CHROME_TU_ID
TY_LE_TEST = 0.30     # 30% nick moi lam TEST, 70% do ngach manh (lo 398-406)
TY_LE_THEO_ID = [(BAT_DAU_ID, TY_LE_TEST), (407, 0.60)]   # 04/12: tu id 407 = 60% TEST / 40% ngach manh


def ty_le_may() -> float | None:
    """06/12: may co "ty_le_test" trong data/may.json (vd M2 phong thi nghiem = 1.0) → ty le do cho MOI nick cua may (khong xet id)."""
    try: r = json.load(open(os.path.join(DA, "data", "may.json"), encoding="utf-8")).get("ty_le_test")
    except (OSError, ValueError): r = None
    return float(r) if r is not None else None


def ty_le(pid) -> float:
    """Ty le TEST ap cho id nay (moc lon nhat <= id)."""
    if ty_le_may() is not None: return ty_le_may()
    tl = TY_LE_TEST
    for tu, r in sorted(TY_LE_THEO_ID):
        if int(pid) >= tu: tl = r
    return tl


def la_test(pid) -> bool:
    """True = nick thuoc nhom TEST (giu thi nghiem). False = production (ngach manh, khong thi nghiem)."""
    pid = int(pid)
    if ty_le_may() is not None: return (pid % 10) < round(ty_le_may() * 10)   # 06/12: ty le rieng cua may
    if pid < BAT_DAU_ID:
        return False
    return (pid % 10) < round(ty_le(pid) * 10)


def ngach_manh() -> set:
    """Tap chu de MANH = trong so >= 1.0 va khong bi cam (data/danh_gia_chu_de.json)."""
    try:
        d = json.load(open(os.path.join(DA, "data", "danh_gia_chu_de.json"), encoding="utf-8"))
    except (OSError, ValueError):
        d = {}
    ts = d.get("trong_so") or {}
    cam = set(d.get("cam") or [])
    return {cd for cd, w in ts.items() if float(w) >= 1.0 and cd not in cam}


if __name__ == "__main__":
    import sys
    manh = ngach_manh()
    print(f"TY_LE_THEO_ID={TY_LE_THEO_ID} (BAT_DAU_ID={BAT_DAU_ID})")
    print("Ngach manh:", sorted(manh))
    if len(sys.argv) > 1:
        ids = [int(x) for x in sys.argv[1].replace(" ", "").split(",") if x]
        test = [p for p in ids if la_test(p)]
        prod = [p for p in ids if not la_test(p)]
        print(f"TEST ({len(test)}):", test)
        print(f"NGACH MANH ({len(prod)}):", prod)
