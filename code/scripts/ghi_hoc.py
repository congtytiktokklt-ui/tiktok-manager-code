# -*- coding: utf-8 -*-
"""GHI BAI HOC (ca thanh cong lan sai lam) — 06/12/2026.
Chay: py -X utf8 scripts/ghi_hoc.py thanh_cong|sai_lam "dieu gi xay ra" "vi sao" "ap dung lan sau"
Ghi vao tasks/lessons.md (M1) hoac tasks/lessons_<ma>.md (may khac); kho_chung.py dua sang cac may con lai, web tab Bai hoc hien.
"""
import os, sys, time
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cum

if __name__ == "__main__":
    if len(sys.argv) != 5 or sys.argv[1] not in ("thanh_cong", "sai_lam"): sys.exit(__doc__)
    loai, gi, vi, ap = sys.argv[1:]
    ma = cum.may_nay()["ma_may"]
    f = os.path.join(DA, "tasks", "lessons.md" if ma == "M1" else f"lessons_{ma}.md")
    dau = "✅ THÀNH CÔNG" if loai == "thanh_cong" else "❌ SAI LẦM"
    with open(f, "a", encoding="utf-8") as t:
        t.write(f"\n## {time.strftime('%d/%m')} — {dau}: {gi[:80]}\n- Chuyện gì: {gi}\n- Vì sao: {vi}\n- Lần sau: {ap}\n")
    print("Đã ghi vào", f)
