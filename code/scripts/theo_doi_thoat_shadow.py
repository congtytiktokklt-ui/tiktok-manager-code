"""THEO DOI NICK THOAT SHADOWBAN (17/12, nguoi dung: "cho vao shadowban, de y vao, co 1 so nick sau thoat duoc shadowban").

Chay moi sang trong buoi_sang.py (0 luot AI, CHI DOC TikTok qua check_post, khong mo trinh duyet):
  1. suc_khoe_nick.py do-lai --toi 40  → do lai nick ngam/chet toi moc 7 ngay
  2. suc_khoe_nick.py                  → cham lai the tung nick
  3. nick nao "Đo lại hết cờ" → day len web "Cần quyết" (ma thoat_shadow) de nguoi dung duyet thu lai 1 bai/ngay.
    py -X utf8 -u scripts/theo_doi_thoat_shadow.py
"""
import sys, os, re, json, subprocess, datetime as dt
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
DDMM = dt.datetime.now().strftime("%d%m")


def chay(*a):
    return subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, "suc_khoe_nick.py"), *a], cwd=DA).returncode


chay("do-lai", "--toi", "40")
chay()
tep = os.path.join(DA, "data", "suc_khoe_nick", f"{DDMM}.json")
the = json.load(open(tep, encoding="utf-8"))["the"] if os.path.exists(tep) else []
thoat = sorted(x["pid"] for x in the if x.get("tinh_trang") in ("ngam", "chet") and str(x.get("buoc", "")).startswith("Đo lại hết cờ"))
# 22/12: nick dang trong dot thu lai 1 bai/ngay (dieu_tiet) thi khong hoi lai
try: tt = json.load(open(os.path.join(DA, "data", "dieu_tiet", "trang_thai.json"), encoding="utf-8"))
except (OSError, ValueError): tt = {}
thoat = [p for p in thoat if not str(tt.get(str(p), {}).get("ly_do", "")).startswith("thử lại sau shadowban")]
# 30/12: nick da duoc duyet thu lai trong dot ngam nay thi khong hoi lai (du da duoc tra ve 2 bai)
da_duyet = {}
try:
    for d in open(os.path.join(DA, "data", "cho_duyet_xong.jsonl"), encoding="utf-8"):
        v = json.loads(d)
        if v.get("ma") == "thoat_shadow":
            for p in re.findall(r"\d+", str(v.get("viec", "")).partition("[")[2]):
                da_duyet[int(p)] = dt.date.fromisoformat(v["luc"][:10])
except OSError: pass
so_ngay = {x["pid"]: x.get("so_ngay") or 0 for x in the}
thoat = [p for p in thoat if not (p in da_duyet and (dt.date.today() - da_duyet[p]).days <= so_ngay[p])]
ngam = [x["pid"] for x in the if x.get("tinh_trang") in ("ngam", "chet")]
print(f"Nick đang ngâm/shadowban: {len(ngam)}; đo lại thấy hết cờ: {thoat}")
if thoat:
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", "thoat_shadow",
                    f"{len(thoat)} nick có vẻ THOÁT shadowban (đo lại hết cờ): {thoat}",
                    "Thử lại 1 bài/ngày kênh mới? (cờ cũ chỉ chắc khi có video mới)"], cwd=DA)
