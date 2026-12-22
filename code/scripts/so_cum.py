# -*- coding: utf-8 -*-
"""BANG DIEM CA CUM (06/12/2026) — moi may chay moi ngay: lay chi so that cua MOI may (qua /api/may), cham den, so voi
hom qua + trung binh 7 ngay cua CHINH may do, bao diem tot/xau can dieu tra. CHI DOC (khong ghi vao app/DB).

Ra:  data/cong_ty/bang_diem_cum.md   (web: Bao cao > "Bang diem ca cum")
     data/cum/lich_su_cum.jsonl      (moi ngay moi may 1 dong, de so xu huong; may nao chay cung tich luy duoc)
Chay: py -X utf8 scripts/so_cum.py          (--khong-ghi: chi in)
Muc tieu rieng tung may: data/may.json "muc_tieu": "view" (M2: tang view nhanh, nuoc dong dan) | "fl" (mac dinh, M1).
Luat doc (tai_lieu/luat_bao_cao.md muc 5): so 'cu' (khac ngay) hoac may khong tra loi → ghi CHUA KIEM, khong ghi 'tot'.
Hoc lai: moi diem XAU/TOT lon → ghi 1 dong vao bai hoc bang scripts/ghi_hoc.py (ca thanh cong lan sai lam).
"""
import json, os, sys, time, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cum

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LS = os.path.join(DA, "data", "cum", "lich_su_cum.jsonl")
RA = os.path.join(DA, "data", "cong_ty", "bang_diem_cum.md")
# chi so: (khoa, nhan, 'cao' tot | 'thap' tot, xanh, vang)
CHI_SO = [("tang_fl_tb_nick", "+fl/nick/ngày", "cao", 3.0, 1.5), ("view_tv", "view TV video ≥24h", "cao", 300, 150),
          ("ty_bop", "% video bị bóp", "thap", 5, 10), ("ty_loi", "% lỗi đăng 24h", "thap", 3, 8)]
NGUONG_DOI = 0.25   # lech >=25% so voi TB 7 ngay cua chinh may → bao


def doc_ls():
    ra = []
    try:
        with open(LS, encoding="utf-8") as f:
            for dong in f:
                try:
                    x = json.loads(dong)
                    if isinstance(x, dict) and isinstance(x.get("ngay"), str):
                        ra.append(x)
                except ValueError:
                    continue
    except OSError: pass
    return ra


def rut(cs: dict) -> dict:
    ok, loi = cs.get("ok24"), cs.get("loi24")
    du = all(type(x) in (int, float) and x >= 0 for x in (ok, loi))
    return {"kiem": cs.get("kiem"), "tang": cs.get("tang"), "mau": cs.get("mau"), "ngay": cs.get("ngay"), "tang_fl_tb_nick": cs.get("tang_fl_tb_nick"), "view_tv": cs.get("view_tv"), "ty_bop": cs.get("ty_bop"),
            "ty_loi": round(100 * loi / (ok + loi), 1) if du and ok + loi else None, "nick_doc": cs.get("nick_doc"), "tong_fl": cs.get("tong_fl"),
            "bat_lich": cs.get("bat_lich"), "dung_yen": cs.get("dung_yen"), "nick_chet": cs.get("nick_chet"), "viral_7n": cs.get("viral_7n")}


def den(v, cao, xanh, vang):
    if v is None: return "⚪"
    if cao == "cao": return "🟢" if v >= xanh else ("🟡" if v >= vang else "🔴")
    return "🟢" if v <= xanh else ("🟡" if v <= vang else "🔴")


def chay(ghi=True) -> str:
    hom = dt.date.today().isoformat(); ls = doc_ls(); ds = cum.tong_quan_ca_cum(8)
    ma_ta = cum.may_nay()["ma_may"]; codes = {x.get("phien_ban_code") for x in ds if x.get("song")}
    dong, diem_hoc, loi_vao = [], [], []
    for x in ds:
        ma = x.get("ma_may")
        if not x.get("song"):
            loi_vao.append(f"- 🔴 **{ma}** không trả lời ({x.get('loi')}) → CHƯA KIỂM; kiểm máy đó có bật/Tailscale/web 8686 không.")
            continue
        r = rut(x.get("chi_so") or {})
        if r["ngay"] != hom:
            loi_vao.append(f"- 🟡 **{ma}**: số chỉ báo là của ngày {r['ngay']} (chưa cập nhật hôm nay) → chưa coi là mới.")
            continue
        ls = [h for h in ls if not (h.get("ma") == ma and h.get("ngay") == r["ngay"])] + [{"ma": ma, **r}]
        lich = sorted([h for h in ls if h.get("ma") == ma and (dt.date.today() - dt.timedelta(days=7)).isoformat() <= (h.get("ngay") or "") < hom], key=lambda h: h["ngay"])[-7:]
        muc_tieu = (x.get("muc_tieu") or "fl")
        o = [f"| **{ma}** ({'view nhanh' if muc_tieu == 'view' else 'follower'}) | {r['nick_doc']} nick / {r['bat_lich']} bật lịch |"]
        for k, ten, cao, xa, va in CHI_SO:
            v = r[k]; tb = [h[k] for h in lich if h.get(k) is not None and not (k == "view_tv" and h["ngay"] < "2026-12-23")]   # view truoc 23/12 lay luc do do, khong so duoc
            tbv = sum(tb) / len(tb) if tb else None
            o.append(f" {den(v, cao, xa, va)} {v if v is not None else '—'}" + (f" <small>(TB7 {tbv:.1f})</small>" if tbv is not None else "") + " |")
            if v is not None and tbv:
                d = (v - tbv) / abs(tbv) if tbv else 0
                tot = d > 0 if cao == "cao" else d < 0
                if abs(d) >= NGUONG_DOI and len(tb) >= 2:
                    diem_hoc.append((ma, ten, v, tbv, d, tot))
        dong.append("".join(o))
        kiem = r.get("kiem") or {}
        if not kiem.get("doc"):
            loi_vao.append(f"- {ma} chưa có số tác vụ Windows.")
        elif kiem["loi"] or kiem["thieu"]:
            loi_vao.append(f"- {ma} có {len(kiem['loi'])} tác vụ lỗi hoặc bị dừng, thiếu {len(kiem['thieu'])} tác vụ.")
        if r.get("nick_chet"): loi_vao.append(f"- 🟡 {ma}: {r['nick_chet']} nick chết đang theo dõi.")
        if r.get("dung_yen") and r.get("nick_doc") and r["dung_yen"] / r["nick_doc"] > 0.25:
            loi_vao.append(f"- 🟡 {ma}: {r['dung_yen']}/{r['nick_doc']} nick đã từ 7 ngày tuổi và không tăng trong lần so gần nhất.")
    ls = [h for h in ls if h.get("ngay")]
    lech = len(codes) > 1
    L = [f"# Bảng điểm cả cụm — {time.strftime('%d/%m %H:%M')} (do {ma_ta})", "",
         f"Code: {'🟡 LỆCH ' + ', '.join(sorted(map(str, codes))) + ' (kiểm tra lần đồng bộ kế tiếp)' if lech else ('🟢 giống nhau' if None not in codes and len(ds) > 1 and all(x.get('song') for x in ds) else 'chưa đủ dữ liệu')} · "
         f"Máy trả lời: {sum(1 for x in ds if x.get('song'))}/{len(ds)}", "",
         "| Máy | Quy mô | " + " | ".join(c[1] for c in CHI_SO) + " |", "|---|---|" + "---|" * len(CHI_SO)] + dong + [""]
    if loi_vao: L += ["## Cần để ý"] + loi_vao + [""]
    if diem_hoc:
        L += ["## So với trung bình 7 ngày của chính máy đó (lệch ≥25%)"]
        for ma, ten, v, tb, d, tot in diem_hoc:
            L.append(f"- {'🟢 TỐT' if tot else '🔴 XẤU'} · **{ma}** {ten}: {v} vs TB7 {tb:.1f} ({d:+.0%}) → "
                     + ("tìm lý do để NHÂN ra (đổi gì hôm qua? thí nghiệm nào?)" if tot else "ĐIỀU TRA nguyên nhân trước khi đổi gì"))
        L.append("")
    L += ["## Học lại", "Mỗi điểm TỐT/XẤU ở trên phải kết thúc bằng 1 dòng bài học: `py -X utf8 scripts/ghi_hoc.py thanh_cong|sai_lam \"điều gì\" \"vì sao\" \"áp dụng lần sau\"` "
          "(vào tasks/lessons*.md, kho chung đưa sang máy kia). Chưa có lý do rõ → ghi 'chưa rõ, theo dõi' chứ không đoán.", "",
          "_Tự kiểm: số lấy trực tiếp từ /api/may của từng máy (không tự tính lại); lịch sử mới tích luỹ từ 06/12 nên TB7 cần ≥2 ngày._"]
    md = "\n".join(L)
    if ghi:
        os.makedirs(os.path.dirname(LS), exist_ok=True)
        with open(LS, "w", encoding="utf-8") as f:
            for h in sorted(ls, key=lambda h: (h.get("ngay", ""), h.get("ma", ""))): f.write(json.dumps(h, ensure_ascii=False) + "\n")
        with open(RA, "w", encoding="utf-8") as f: f.write(md)
    return md


if __name__ == "__main__":
    print(chay("--khong-ghi" not in sys.argv))
