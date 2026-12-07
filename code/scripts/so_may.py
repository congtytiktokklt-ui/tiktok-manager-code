"""SO MAY NAY VOI CAC MAY KHAC TRONG CUM (06/12/2026) — danh gia lien tuc, CHI DOC.
Hoi /api/tom-tat cua moi may (Tailscale), dat 10 chi so canh nhau, tinh chenh lech may nay vs TB cac may khac,
danh dau chi so nao may nay KEM ro (>= 30% te hon). Ghi:
  - data/so_may/<ddmm>.md   (bang de nguoi + task AI doc)
  - data/so_may/lich_su.jsonl (1 dong/lan chay → xem xu huong khoang cach co hep lai khong)
Dung:  py -X utf8 scripts/so_may.py          (in bang + ghi file)
Task bao-cao-buoi-sang / danh-gia-cuoi-ngay / bao-cao-tuan doc file nay (tai_lieu/cong_ty/05_quy_trinh_chuan.md)."""
from __future__ import annotations

import datetime as dt
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import web_cum  # noqa: E402

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THU_MUC = os.path.join(DA, "data", "so_may")

# (khoa, ten, cao_la_tot, cach_tinh) — chi so "chuan hoa" de so may to/nho voi nhau
CHI_SO = [
    ("tang_fl_tb_nick", "+fl/nick/ngày", True),
    ("view_tv", "View trung vị", True),
    ("ty_bop", "% video bị bóp", False),
    ("ty_loi", "% lỗi đăng 24h", False),
    ("viral_7n_100", "Viral 7 ngày /100 nick", True),
    ("dung_yen_pct", "% nick đứng yên", False),
    ("sap_1k_30n", "Sắp 1k trong 30 ngày", True),
    ("du_gio_hang", "Đủ giỏ hàng", True),
    ("bai_nick", "Bài/nick bật lịch/ngày", True),
    ("nick_doc", "Nick đang đọc", True),
]


def chuan_hoa(cs: dict) -> dict:
    n = cs.get("nick_doc") or 0
    ok, loi = cs.get("ok24") or 0, cs.get("loi24") or 0
    r = dict(cs)
    r["ty_loi"] = round(100 * loi / (ok + loi), 1) if ok + loi else None
    r["viral_7n_100"] = round(100 * (cs.get("viral_7n") or 0) / n, 1) if n else None
    r["dung_yen_pct"] = round(100 * (cs.get("dung_yen") or 0) / n, 1) if n else None
    r["bai_nick"] = round(ok / cs["bat_lich"], 2) if cs.get("bat_lich") else None
    return r


def danh_gia(toi, khac, cao_tot):
    """'KÉM' neu may nay te hon TB may khac >= 30% (hoac 3 diem % voi chi so %)."""
    if toi is None or khac is None: return ""
    if khac == 0 and toi == 0: return "ngang"
    te_hon = (toi < khac) if cao_tot else (toi > khac)
    if not te_hon: return "✅ tốt hơn/ngang"
    lech = abs(toi - khac) / (abs(khac) or 1)
    return "🔴 KÉM" if lech >= 0.3 else "🟡 hơi kém"


def main():
    ds = web_cum.ds_song()
    toi = next((x for x in ds if x["tt"] and x["ma"] == web_cum.cum.may_nay()["ma_may"]), None)
    if not toi: print("Khong doc duoc may nay"); return 1
    khac = [x for x in ds if x is not toi and x["tt"]]
    cs_toi = chuan_hoa(toi["tt"]["may"]["chi_so"])
    cs_khac = [chuan_hoa(x["tt"]["may"]["chi_so"]) for x in khac]
    hom = dt.datetime.now()
    dong = [f"# So {toi['ma']} với máy khác — {hom:%d/%m %H:%M}", "",
            "Chỉ số chuẩn hoá theo nick (so được máy to/nhỏ). KÉM = tệ hơn TB máy khác ≥ 30%. "
            "Lưu ý: tuổi nick, nước, chủ đề khác nhau → chênh lệch là TƯƠNG QUAN, tìm nguyên nhân trước khi sửa.", "",
            "| Chỉ số | " + toi["ma"] + " | " + " | ".join(x["ma"] for x in khac) + " | Đánh giá |",
            "|---|---:|" + "---:|" * len(khac) + "---|"]
    ghi = {"luc": f"{hom:%Y-%m-%d %H:%M}", "may": toi["ma"], "kem": []}
    for k, ten, cao in CHI_SO:
        vk = [c.get(k) for c in cs_khac]
        so = [v for v in vk if isinstance(v, (int, float))]
        tb = sum(so) / len(so) if so else None
        dg = danh_gia(cs_toi.get(k), tb, cao) if k != "nick_doc" else "(quy mô, không chấm)"
        if "KÉM" in dg: ghi["kem"].append(ten)
        ghi[k] = cs_toi.get(k)
        dong.append(f"| {ten} | {cs_toi.get(k)} | " + " | ".join(str(v) for v in vk) + f" | {dg} |")
    if not khac: dong += ["", "⚠ Không đọc được máy nào khác (tắt / Tailscale rớt) → chưa so được."]
    dong += ["", f"**Chỉ số KÉM rõ:** {', '.join(ghi['kem']) or 'không'}",
             "Việc tiếp: mỗi chỉ số KÉM phải có 1 dòng trong data/cho_duyet.json hoặc 1 thí nghiệm đang chạy "
             "(tai_lieu/cong_ty/03_so_thi_nghiem.md) — không có thì báo 'chưa ai lo'."]
    os.makedirs(THU_MUC, exist_ok=True)
    open(os.path.join(THU_MUC, f"{hom:%d%m}.md"), "w", encoding="utf-8").write("\n".join(dong) + "\n")
    with open(os.path.join(THU_MUC, "lich_su.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(ghi, ensure_ascii=False) + "\n")
    print("\n".join(dong))
    return 0


if __name__ == "__main__":
    sys.exit(main())
