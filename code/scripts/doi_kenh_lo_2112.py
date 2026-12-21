"""LO 1 LAN 21/12/2026 (nguoi dung "duyet het lam di"): doi kenh nguon 42 nick cu dung (>= 14 ngay, +<= 2 fl/7 ngay, chua clip 1k
hoac kenh nguon >= 100k sub) — data/de_xuat_doi_kenh_nick_cu_2112.json, bo nick_bao_ve. Cho luot tim kenh ban ngay xong roi moi doi
(kho kenh dang can). Dung lai doi() cua doi_kenh_tu_dong (cung chu de truoc, het thi khac chu de). Ket qua: data/doi_kenh_tu_dong/lo_2112.json
    py -X utf8 scripts/doi_kenh_lo_2112.py --that"""
import json, os, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import doi_kenh_tu_dong as dk

def dang_tim():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | % { $_.CommandLine }"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    return "tim_99_link" in r

if __name__ == "__main__":
    ds = json.load(open(os.path.join(DA, "data", "de_xuat_doi_kenh_nick_cu_2112.json"), encoding="utf-8"))["nick"]
    bv = {int(k) for k in (dk.jl(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", {})}
    ds = [p for p in ds if p not in bv]
    print(len(ds), "nick")
    if "--that" not in sys.argv: print("THỬ"); sys.exit(0)
    while dang_tim(): time.sleep(120)
    f = os.path.join(DA, "data", "doi_kenh_tu_dong", "lo_2112.json"); kq = dk.jl(f, {}) or {}
    for p in ds:
        if kq.get(str(p), {}).get("xong"): continue
        kq[str(p)] = {**dk.doi(p), "luc": time.strftime("%H:%M")}
        print(p, kq[str(p)])
        with open(f, "w", encoding="utf-8") as g: json.dump(kq, g, ensure_ascii=False, indent=1)
    print("XONG", sum(1 for v in kq.values() if v.get("xong")), "/", len(ds))
