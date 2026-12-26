"""GON SO VIEC (12/12/2026) — giu tasks/todo.md nho de phien AI doc it (tiet kiem luot).

Giu: phan dau (Ho so may, toi dong "> So cu") + GIU_CUOI dong cuoi. Phan giua → noi vao tasks/cu/todo_<yyyymm>.md.
kho_chung.py tu goi moi lan chay khi so > NGUONG_KB (ca 2 may, khong ton luot AI).

  py -X utf8 scripts/gon_so.py          # THU: in se chuyen bao nhieu dong
  py -X utf8 scripts/gon_so.py --that   # lam that
"""
from __future__ import annotations

import os
import re
import sys
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SO = os.path.join(DA, "tasks", "todo.md")
NGUONG_KB = 25
GIU_CUOI = 80
DAU_MUC = re.compile(r"## |- (\*\*)?\d{1,2}/\d{1,2}\b")


def gon(that: bool = False, bat_buoc: bool = False) -> int:
    """Tra so dong da (se) chuyen sang so cu. 0 = khong can gon."""
    if not os.path.exists(SO): return 0
    if not bat_buoc and os.path.getsize(SO) < NGUONG_KB * 1024: return 0
    dong = open(SO, encoding="utf-8").read().splitlines()
    dau = next((i + 1 for i, d in enumerate(dong) if d.startswith("> Sổ cũ")), None)
    if dau is None:   # chua co moc → dau = toi muc "## " thu 2 (sau Ho so may)
        muc = [i for i, d in enumerate(dong) if d.startswith("## ")]
        dau = muc[1] if len(muc) > 1 else min(12, len(dong))
    cuoi = max(dau, len(dong) - GIU_CUOI)
    # cat dung dau 1 muc, khong cat giua viec. 26/12: so ghi bang gach dau dong "- 26/12 ..." nen chi tim "## " la khong bao gio cat duoc (so phinh 120 KB)
    while cuoi > dau and not DAU_MUC.match(dong[cuoi]): cuoi -= 1
    giua = dong[dau:cuoi]
    if not any(d.strip() for d in giua): return 0
    if that:
        cu = os.path.join(DA, "tasks", "cu", f"todo_{time.strftime('%Y%m')}.md")
        os.makedirs(os.path.dirname(cu), exist_ok=True)
        with open(cu, "a", encoding="utf-8") as f: f.write("\n".join(giua) + "\n")
        moc = f"> Sổ cũ: `tasks/cu/todo_<yyyymm>.md` (gon_so.py tự chuyển khi sổ > {NGUONG_KB} KB) — chỉ mở khi cần tra."
        moi = [d for d in dong[:dau] if not d.startswith("> Sổ cũ")] + [moc, ""] + dong[cuoi:]
        tam = SO + ".tam"; open(tam, "w", encoding="utf-8").write("\n".join(moi) + "\n"); os.replace(tam, SO)
    return len(giua)


if __name__ == "__main__":
    that = "--that" in sys.argv
    n = gon(that, bat_buoc=True)
    print(f"{'Da chuyen' if that else 'Se chuyen'} {n} dong sang tasks/cu/ (giu phan dau + ~{GIU_CUOI} dong cuoi)")
