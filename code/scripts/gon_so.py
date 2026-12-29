"""GON SO VIEC (12/12/2026) — giu tasks/todo.md nho de phien AI doc it (tiet kiem luot).

Giu: phan dau (Ho so may, toi dong "> So cu") + phan cuoi, toi da GIU_CUOI dong VA GIU_KB. Phan giua → noi vao tasks/cu/todo_<yyyymm>.md.
29/12: chi dem dong thi so van 26 KB (moi dong dai ca doan) → dem ca KB. Viec bi chuyen ma con hen "KIỂM dd/mm" chua toi → de lai 1 dong ngan.
kho_chung.py tu goi moi lan chay khi so > NGUONG_KB (ca 2 may, khong ton luot AI).

  py -X utf8 scripts/gon_so.py          # THU: in se chuyen bao nhieu dong
  py -X utf8 scripts/gon_so.py --that   # lam that
"""
from __future__ import annotations

import datetime
import os
import re
import sys
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SO = os.path.join(DA, "tasks", "todo.md")
NGUONG_KB = 16
GIU_CUOI = 80
GIU_KB = 10
DAU_MUC = re.compile(r"## |- (\*\*)?\d{1,2}/\d{1,2}\b")

HEN = re.compile(r"KIỂM[^.\n]{0,40}?\b(\d{1,2})/(\d{1,2})(?:/(\d{4}))?\b[^\n]*")


def hen_con_lai(giua: list[str], hom_nay: datetime.date) -> list[str]:
    """Viec sap chuyen di ma con 'KIỂM dd/mm' tu hom nay tro di → 1 dong ngan de lai trong so."""
    ra, dau = [], ""
    for d in giua:
        if DAU_MUC.match(d): dau = d
        m = HEN.search(d)
        if not m or not dau.startswith("- "): continue
        ngay, thang, nam = int(m[1]), int(m[2]), int(m[3] or hom_nay.year)
        if not m[3] and thang < hom_nay.month - 6: nam += 1   # thang 12 hen sang thang 1
        try: han = datetime.date(nam, thang, ngay)
        except ValueError: continue
        if han < hom_nay: continue
        ten = "" if d is dau and m.start() < 90 else dau[:90].rstrip() + "… "
        ra.append(dau if d is dau and len(dau) <= 330 else (ten or "- ") + m[0][:230].rstrip())
    return ra


def gon(that: bool = False, bat_buoc: bool = False) -> int:
    """Tra so dong da (se) chuyen sang so cu. 0 = khong can gon."""
    if not os.path.exists(SO): return 0
    if not bat_buoc and os.path.getsize(SO) < NGUONG_KB * 1024: return 0
    dong = open(SO, encoding="utf-8").read().splitlines()
    dau = next((i + 1 for i, d in enumerate(dong) if d.startswith("> Sổ cũ")), None)
    if dau is None:   # chua co moc → dau = toi muc "## " thu 2 (sau Ho so may)
        muc = [i for i, d in enumerate(dong) if d.startswith("## ")]
        dau = muc[1] if len(muc) > 1 else min(12, len(dong))
    cuoi, nang = len(dong), 0
    while cuoi > dau and len(dong) - cuoi < GIU_CUOI and nang < GIU_KB * 1024:
        cuoi -= 1; nang += len(dong[cuoi].encode("utf-8")) + 1
    # cat dung dau 1 muc, khong cat giua viec. 26/12: so ghi bang gach dau dong "- 26/12 ..." nen chi tim "## " la khong bao gio cat duoc (so phinh 120 KB)
    while cuoi > dau and not DAU_MUC.match(dong[cuoi]): cuoi -= 1
    giua = dong[dau:cuoi]
    if not any(d.strip() for d in giua): return 0
    con_hen = hen_con_lai(giua, datetime.date.today())
    if [d for d in giua if d.strip()] == con_hen: return 0   # chi con dong hen da rut gon → khong co gi de chuyen
    if that:
        cu = os.path.join(DA, "tasks", "cu", f"todo_{time.strftime('%Y%m')}.md")
        os.makedirs(os.path.dirname(cu), exist_ok=True)
        with open(cu, "a", encoding="utf-8") as f: f.write("\n".join(giua) + "\n")
        moc = f"> Sổ cũ: `tasks/cu/todo_<yyyymm>.md` (gon_so.py tự chuyển khi sổ > {NGUONG_KB} KB) — chỉ mở khi cần tra."
        moi = [d for d in dong[:dau] if not d.startswith("> Sổ cũ")] + [moc, ""] + con_hen + dong[cuoi:]
        tam = SO + ".tam"; open(tam, "w", encoding="utf-8").write("\n".join(moi) + "\n"); os.replace(tam, SO)
    return len(giua)


if __name__ == "__main__":
    that = "--that" in sys.argv
    n = gon(that, bat_buoc=True)
    print(f"{'Da chuyen' if that else 'Se chuyen'} {n} dong sang tasks/cu/ (giu phan dau + ~{GIU_KB} KB cuoi)")
