"""Dien chu_de cho nick gan kenh kieu cu (chi co 'niche' tieng Anh, chu_de = None -> bao cao ghi 'chua ro').
Chay: py -X utf8 scripts/dien_chu_de.py [--that]   (mac dinh chay THU; --that se sao luu roi ghi)."""
import json, sys, shutil, pathlib
GOC = pathlib.Path(__file__).resolve().parent.parent
F = GOC / "data" / "kenh_youtube.json"
MAP = {"pets": "thu cung - dong vat", "animal rescue": "thu cung - dong vat",
       "wild animals": "thien nhien - sinh ton", "farm animals": "trang trai - nong trai",
       "recipes": "nau an - cong thuc", "slime": "satisfying - phuc hoi", "asmr": "satisfying - phuc hoi",
       "satisfying": "satisfying - phuc hoi", "oddly satisfying": "satisfying - phuc hoi"}


def chay(that):
    d = json.loads(F.read_text(encoding="utf8")); dem = 0; la = set()
    for e in d.get("phan_cong", []):
        if e.get("chu_de"): continue
        cd = MAP.get((e.get("niche") or "").lower())
        if cd: e["chu_de"] = cd; dem += 1
        else: la.add(e.get("niche"))
    print(f"se dien {dem} nick; niche chua co trong bang: {la or 'khong'}")
    if that and dem:
        shutil.copy(F, GOC / "data" / "sao_luu" / "kenh_youtube_0712_truoc_dien_chu_de.json")
        F.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf8"); print("DA GHI")


if __name__ == "__main__": chay("--that" in sys.argv)
