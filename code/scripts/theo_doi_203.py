# -*- coding: utf-8 -*-
"""THEO DOI NICK #203 (12/12, nguoi dung: "tu de y nick 203"). Kenh @BeyondTheOakWoodworking sap het bai, kho chua co kenh moc/DIY du 30 Shorts.
Moi 6 tieng: dem video 'pending' cua #203. Con <= 3 (≈1.5 ngay) → thu doi kenh CUNG CHU DE (doi_kenh_1nick); co kenh thi doi + bat ct=short;
khong co → ghi canh bao vao data/theo_doi_203/log.txt (viec doi_kenh_203_1112 van mo tren web). Nick khoe nen CHI doi khi sap het bai.
    py -X utf8 scripts/theo_doi_203.py          # THU
    py -X utf8 scripts/theo_doi_203.py --that
"""
import datetime as dt, json, os, re, subprocess, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
from mcp import call
PID, NGUONG = 203, 3
OUT = os.path.join(DA, "data", "theo_doi_203"); os.makedirs(OUT, exist_ok=True)

def ghi(s):
    d = f"{dt.datetime.now():%d/%m %H:%M} {s}"; print(d)
    open(os.path.join(OUT, "log.txt"), "a", encoding="utf-8").write(d + "\n")

def doi_kenh(*them):
    r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "doi_kenh_1nick.py"), str(PID), "--ly-do", "theo doi 203: sap het bai", *them],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA)
    return r.stdout + r.stderr

def main(that):
    v = json.loads(call("schedule_videos", {"profile": PID})["result"]["content"][0]["text"])["videos"]
    cho = sum(1 for x in v if x.get("status") == "pending")
    if cho > NGUONG: ghi(f"OK còn {cho} video chờ"); return
    ghi(f"Còn {cho} video chờ ≤ {NGUONG} → tìm kênh cùng chủ đề")
    out = doi_kenh()
    if "→ chọn" not in out:
        ghi("Chưa có kênh cùng chủ đề đủ 30 Shorts: " + (out.strip().splitlines() or [''])[-1][:120])
        # việc doi_kenh_203_1112 vẫn đang mở trên web (Cần bạn quyết) nên không thêm dòng mới
        return
    if not that: ghi("THỬ: sẽ đổi → " + re.findall(r"→ chọn (\S+)", out)[-1]); return
    out = doi_kenh("--that")
    ghi("Đổi kênh: " + (re.findall(r"→ chọn (\S+)", out) or ["?"])[-1])
    if "CHƯA BẬT" in out:
        from doi_kenh_shorts_0812 import bat_short
        ghi(f"bật ct=short: {bat_short(PID)}")

main("--that" in sys.argv)
