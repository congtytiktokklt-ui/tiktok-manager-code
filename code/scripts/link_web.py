"""LINK WEB CHO NGUOI DUNG (08/12/2026) — nhan vien AI / phien Claude dung de dua link DUNG cho nguoi dung.

Nguoi dung xem moi thu qua WEB CLOUDFLARE CHUNG (mo duoc o bat cu dau, ca dien thoai):
  https://<du_an>.pages.dev            trang "Ca cum" (so tung may + cong ca cum)
  https://<du_an>.pages.dev/may/<ma>/  bang day du cua tung may (M1, M2 ...)
localhost:8686 chi la may chu NOI BO cua tung may → KHONG dua cho nguoi dung.
Link nam o WEB_CHUNG duoi day (code chung moi may; doi ten mien → chi sua 1 dong do).

Chay:
  py -X utf8 scripts/link_web.py                         in link chung + link may nay + lan day cuoi/ke tiep
  py -X utf8 scripts/link_web.py <tep.md> [<tep2.md>]    in link THANG toi tung bao cao (vd data/buoi_sang/bao_cao_chat_0812.md)
  py -X utf8 scripts/link_web.py --day <tep.md>          (bao cao quan trong vua viet) may nay la may day web → day ngay
                                                         de nguoi dung thay luon; may khac → chi bao lan day ke tiep.
Day ngay khong ton them luot Cloudflare: lan day tu dong ke tiep tinh gian cach tu lan nay.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))

TEP_CH = os.path.join(DA, "data", "cloudflare.json")
TEP_LOG = os.path.join(DA, "data", "web_tinh", "lan_day.json")


# Link web chung CA CUM — nam trong CODE CHUNG (kho_chung chep sang moi may) vi may khong day web
# (vd M2) khong co data/cloudflare.json dung. Sau nay gan ten mien rieng → CHI sua dong nay.
# 12/12: WEB SONG qua Cloudflare Tunnel (scripts/duong_ham.py) — M1+M2 cung phuc vu, dang nhap email (Access).
# Ban tinh Pages cu (du phong, se tat): https://cong-ty-tiktok-a8fa17.pages.dev
WEB_CHUNG = "https://congty.kienhieu.id.vn"
WEB_SONG = True


def goc_web() -> str:
    return WEB_CHUNG.rstrip("/")


def ma_may() -> str:
    try:
        with open(os.path.join(DA, "data", "may.json"), encoding="utf-8") as f: return json.load(f).get("ma_may", "M1")
    except (OSError, ValueError): return "M1"


def link_tep(rel: str) -> str:
    """Link thang toi 1 tep bao cao cua MAY NAY tren web Cloudflare (giong cach web_bang.link_xem_tinh dat ten)."""
    rel = os.path.relpath(os.path.abspath(rel), DA) if os.path.isabs(rel) or os.path.exists(rel) else rel
    rel = rel.replace("\\", "/")
    if WEB_SONG:   # web song: thay ngay, khong can day
        from urllib.parse import quote
        return f"{goc_web()}/may/{ma_may()}/xem?f=" + quote(rel)
    return f"{goc_web()}/may/{ma_may()}/xem/" + re.sub(r"[^A-Za-z0-9_.-]", "_", rel)   # Cloudflare tu bo duoi .html


def lan_day_cuoi() -> float:
    try:
        with open(TEP_LOG, encoding="utf-8") as f: x = json.load(f)
        return x.get("luc", 0) if x.get("ok") else 0
    except (OSError, ValueError): return 0


def ai_day() -> str:
    try:
        import cum
        return cum.ai_phu_trach("day_web", "co_the_day_web")
    except Exception: return ""


def main() -> int:
    a = [x for x in sys.argv[1:]]
    day = "--day" in a
    tep = [x for x in a if not x.startswith("--")]
    goc = goc_web(); toi = ma_may()
    print(f"Web chung (Cả cụm): {goc}")
    print(f"Bảng máy này ({toi}): {goc}/may/{toi}/")
    ai = ai_day()
    cuoi = lan_day_cuoi()
    if cuoi: print(f"Lần đẩy cuối (máy này đẩy): {time.strftime('%H:%M %d/%m', time.localtime(cuoi))}")
    if not WEB_SONG: print(f"Máy đang đẩy web: {ai or '(không hỏi được cụm)'} — tự đẩy ~2 tiếng/lần")
    for t in tep:
        co = os.path.exists(os.path.join(DA, t)) or os.path.exists(t)
        print(f"Link báo cáo: {link_tep(t)}" + ("" if co else "   [!] tệp chưa có trên máy"))
    if day and WEB_SONG:
        print("Web sống (đường hầm): báo cáo hiện NGAY, không cần đẩy. (Tệp chưa có trong danh sách báo cáo của web → link báo 'Không xem được'.)")
        return 0
    if day:
        if ai and ai != toi:
            # 08/12: nho may day web day ho qua SSH (may_kia.py) — truoc chi bao "cho ≤ 2 tieng"
            try:
                r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(DA, "scripts", "may_kia.py"), ai,
                                    "py -X utf8 scripts/link_web.py --day"], cwd=DA, capture_output=True, text=True,
                                   encoding="utf-8", errors="replace", timeout=1200)
                dong = [x for x in (r.stdout or "").splitlines() if "đẩy" in x.lower()]
                print(f"Nhờ {ai} đẩy web: " + (dong[-1] if dong else "không rõ kết quả → lên web ở lần đẩy kế (≤ ~2 tiếng)"))
            except Exception as loi:
                print(f"Không nhờ được {ai} ({type(loi).__name__}) → báo cáo lên web ở lần đẩy kế của {ai} (≤ ~2 tiếng).")
            return 0
        if cuoi and time.time() - cuoi < 5 * 60:   # 08/12: 20 → 5 phut (nguoi dung can thay cap nhat ngay)
            print("Vừa đẩy < 5 phút trước → không đẩy lại (báo cáo lên ở lần kế)."); return 0
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(DA, "scripts", "xuat_web_tinh.py"), "--that"],
                           cwd=DA, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900)
        dong = [x for x in (r.stdout or "").splitlines() if x.strip()]
        print(("Đã đẩy web: " if r.returncode == 0 else "Đẩy web LỖI: ") + (dong[-1] if dong else (r.stderr or "")[-300:]))
        return r.returncode
    elif tep and cuoi and not WEB_SONG:
        moi = [t for t in tep if os.path.exists(os.path.join(DA, t)) and os.path.getmtime(os.path.join(DA, t)) > cuoi]
        if moi: print(f"Lưu ý: {len(moi)} tệp viết sau lần đẩy cuối → lên web ở lần đẩy kế (≤ ~2 tiếng).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
