# -*- coding: utf-8 -*-
"""DOI LAI KENH NICK BI GAN KENH LECH CHU DE (08/12/2026, nguoi dung "Có, soát luôn").
Goc: nhan chu de kho kenh = tu khoa tim kenh (tim_99_link.chu_de_cua) → hay sai (kenh o to gan 'khoa hoc', kenh hoat hinh
Miraculous gan 'quan su'...). Da sua nhan kho: data/kho_kenh_nhan_sua.json (+30 kenh 'bo' trong kho_kenh_duyet.json).
Danh sach LECH = Claude doc tieu de mau kenh cua 370 nick gan kenh tu 01/12, chon nick noi dung kenh khac han chu de nick
(hoac kenh tre em / meme / game). Kenh moi: doi_kenh_1nick (cung chu de nick, kho da sua nhan).
LOAI: acc ban, nick_bao_ve, fl >= 100, nick tung co video >= 10k (dang ra hit thi khong dong).
    py -X utf8 scripts/doi_kenh_lech_0812.py          # THU
    py -X utf8 scripts/doi_kenh_lech_0812.py --that   # ket qua data/doi_kenh_lech_0812.json
"""
import json, os, re, subprocess, sys, time
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app
from doi_kenh_shorts_0812 import jl, bat_short

KQ = os.path.join(DA, "data", "doi_kenh_lech_0812.json")
LECH = {23: "kenh meo cute", 68: "kenh may bay rieng", 120: "kenh sua o to", 158: "kenh tre em loolookids",
        180: "kenh tau keo", 210: "kenh lan lon", 219: "kenh hai guitar", 238: "kenh game Gundam", 265: "kenh may bay giay",
        267: "kenh skit gia dinh", 293: "kenh dung nha go", 297: "kenh banh cat", 300: "kenh an phan ASMR",
        436: "hoat hinh 3D sieu anh hung", 448: "kenh xep hang", 467: "kenh chuyen tu te", 486: "kenh podcast lan lon",
        508: "tron mau Sonic/Sprunki", 528: "hoat hinh Miraculous", 547: "kenh nhay/lan lon", 557: "kenh linh do choi",
        559: "kenh meo cam dong", 588: "kenh be ca", 596: "kenh game Helldivers", 633: "meme trollface do an",
        635: "Talking Tom tap the duc", 651: "kenh banh cat", 655: "kenh xep hang", 661: "do choi Disney Cars",
        569: "kenh lan lon", 597: "kenh meo dam cuoi"}


def danh_sach():
    bv = {int(k) for k in (jl(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", {})}
    ban = {int(k) for k in (jl(os.path.join(DA, "data", "da_ban.json"), {}) or {})}
    fl = {}
    q = sorted(f for f in os.listdir(os.path.join(DA, "data", "sheet_tt_us")) if re.match(r"quet_\d{4}\.jsonl$", f))
    q = max(q, key=lambda f: os.path.getmtime(os.path.join(DA, "data", "sheet_tt_us", f)))
    for l in open(os.path.join(DA, "data", "sheet_tt_us", q), encoding="utf-8"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("fl") is not None: fl[d["pid"]] = d["fl"]
    hit = set()
    try:
        import dieu_tiet_bai as dtb
        vids, _ = dtb.video_gan(dtb.ngay_gan())
        hit = {p for p, v in vids.items() if max([a.get("play") or 0 for a in v] or [0]) >= 10000}
    except Exception: pass
    bat = {p for (p,) in db_app.ket_noi().execute("select profile_id from profile_schedules where enabled=1")}
    ra, bo = [], {}
    for p in LECH:
        ly = ("acc bán" if p in ban else "nick bảo vệ" if p in bv else f"fl {fl[p]}" if fl.get(p, 0) >= 100
              else "từng có video ≥10k" if p in hit else "lịch đang tắt" if p not in bat else "")
        (bo.__setitem__(p, ly) if ly else ra.append(p))
    return ra, bo


def main():
    ds, bo = danh_sach()
    print(f"{len(ds)} nick sẽ đổi lại kênh: {ds}\nBỏ qua: {bo}")
    if "--that" not in sys.argv: print("THỬ — thêm --that"); return
    kq = jl(KQ, {}) or {}
    for p in ds:
        if kq.get(str(p), {}).get("xong"): continue
        r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(SC, "doi_kenh_1nick.py"), str(p), "--that",
                            "--ly-do", f"08/12 soát nhãn: kênh cũ lệch chủ đề ({LECH[p]})"],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA)
        out = r.stdout + r.stderr
        chon = (re.findall(r"→ chọn (\S+)", out) or [""])[-1]
        bat = bool(re.search(rf"{p} BẬT ok", out)); ghi = "Đã ghi sổ" in out; ly = ""
        if not bat and ghi and "CHƯA BẬT" in out:
            canh = (re.findall(r"⚠ (.*)", out) or [""])[-1]
            if re.fullmatch(r"\d+ video dài lọt", canh.strip()): bat = bat_short(p); ly = "bật tay ct=short (video dài lọt)"
            else: ly = "để TẮT: " + canh
        elif not ghi: ly = "không đổi: " + (out.strip().splitlines() or [""])[-1][:150]
        kq[str(p)] = {"kenh": chon, "bat": bat, "xong": ghi, "ghi_chu": ly, "ly_do": LECH[p], "luc": time.strftime("%Y-%m-%d %H:%M")}
        json.dump(kq, open(KQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"#{p}: {chon or '-'} | {'BẬT' if bat else 'TẮT'} {ly}")
    print(f"XONG: đổi {sum(1 for v in kq.values() if v['xong'])}, bật {sum(1 for v in kq.values() if v['bat'])} / {len(ds)}")


if __name__ == "__main__":
    main()
