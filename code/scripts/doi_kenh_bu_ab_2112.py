# -*- coding: utf-8 -*-
"""DOI KENH BU cho nick nhom T (id le) cua A/B doi kenh 1912 ma chua doi duoc vi kho kenh can (21/12/2026).
21/12 nguoi dung: them 57 nick M1 >=30 video <10 fl vao A/B (so som 24/12); 22 nick le "Khong co kenh du 30 Shorts" →
"Doi tiep sang mai" → task 1 lan 22/12 10:20 (sau tim kenh dem 18:30 + soat tich xanh 01:30, truoc luat 10:40).
Nick doi duoc → ghi nhom T vao data/thi_nghiem_doi_kenh_1912.json. Van chua doi duoc → bao tren web (cho_duyet theo_doi).
    py -X utf8 scripts/doi_kenh_bu_ab_2112.py           # THU
    py -X utf8 scripts/doi_kenh_bu_ab_2112.py --that
"""
import datetime as dt, json, os, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S); os.chdir(DA)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import doi_kenh_tu_dong as dk
from tang_bai import jl

CHO = [25, 67, 77, 79, 107, 137, 219, 237, 241, 247, 249, 281, 283, 295, 301, 311, 327, 339, 373, 375, 379, 385]


def main():
    that = "--that" in sys.argv
    ab = {x["pid"]: x for x in (jl(dk.AB_TEP, {}) or {}).get("nick", [])}
    bv = {int(k) for k in (jl(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", {})}
    ds = [p for p in CHO if p not in ab and p not in bv]
    print(f"{dt.datetime.now():%d/%m %H:%M} Nick cho doi kenh bu: {len(ds)} {ds}")
    if not that: print("THỬ — thêm --that"); return
    if dt.date.today() > dk.AB_DEN: print("A/B đã hết hạn, không đổi bù"); return
    f = os.path.join(dk.OUT, f"{dt.datetime.now():%d%m}.json"); kq = jl(f, {}) or {}
    ok, loi = [], []
    for p in ds:
        if str(p) in kq and kq[str(p)].get("xong"): continue
        r = dk.doi(p)
        kq[str(p)] = {"pid": p, **r, "luc": f"{dt.datetime.now():%H:%M}", "ly_do": "21/12 đổi bù A/B: ≥30 video <10 fl"}
        with open(f + ".tmp", "w", encoding="utf-8") as g: json.dump(kq, g, ensure_ascii=False, indent=1)
        os.replace(f + ".tmp", f)
        if r.get("xong"): dk.ab_ghi("T", [{"pid": p, "view_tv": None, "fl": None}]); ok.append(p)
        else: loi.append(p)
        print(f"#{p}: {r}")
    print(f"XONG: đổi {len(ok)}, chưa đổi được {len(loi)} {loi}")
    try:
        import cho_duyet as cd
        d = cd.doc()
        d["doi_kenh_bu_ab_2112"] = {"viec": f"Đổi kênh bù A/B {dt.datetime.now():%d/%m}: đổi được {len(ok)}/{len(ds)} nick ≥30 video <10 FL"
                                            + (f", còn {len(loi)} nick chưa có kênh (kho kênh cạn)" if loi else ""),
                                    "de_xuat": "Không cần làm gì — so A/B 24/12.", "tu_ngay": f"{dt.date.today()}", "loai": "theo_doi"}
        cd.ghi(d)
    except Exception as e: print("không ghi được cho_duyet:", e)
    if ok:   # doi sang kenh khac chu de → doi ten/bio theo chu de moi (nhu luat doi kenh)
        import subprocess
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "ten_theo_clip.py"), "--sau-doi-kenh", "--that"], cwd=DA)


if __name__ == "__main__":
    main()
