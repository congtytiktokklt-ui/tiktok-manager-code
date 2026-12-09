# -*- coding: utf-8 -*-
"""THI NGHIEM CAPTION AI 50/50 (09/12/2026, Phong Toi uu tieu de & lich).
Tu ~11h VN 09/12 (nguoi dung dan token DeepSeek), 566/566 lich bat co useAiContent=1 → app VIET LAI caption (dai, kieu
"📝 What you need … Save this …") VA THAY LUON o hashtag (6 tag AI, mat cau moi "Follow for daily…", mat #shorts #fyp).
Chua ai thu: AI tot hay xau cho view 48h / fl-1k view. Ke hoach 08/12 da ghi "co token → thu caption AI 50/50".
- Nhom: thi_nghiem.nhom("ai0912", pid): T = GIU AI (khong ghi gi), C = TAT AI (tro ve cach cu: caption = tieu de YouTube,
  o hashtag cua lich — gom ca cau moi CTA neu nick o nhom T cua cta1208). Cheo doc lap voi cta1208 / gio / 3 bai.
- Nick thi nghiem HASHTAG (hashtag_cu_0612, tran75): TAT AI het (tra lai dung thiet ke — AI dang de o hashtag ca 2 nhanh).
- Khong dung: acc ban, kenh nho, A/B nuoi, nick dang giam bai (bop), nick dang bi khoa_viec giu.
- Chi so: view 48h (nhanh), fl/1k view + %0view/Trung (an toan). Sao luu data/sao_luu_0912_ai/, hoan tac --hoan-tac.
    py -X utf8 scripts/thi_nghiem_ai_0912.py            # THU: in danh sach
    py -X utf8 scripts/thi_nghiem_ai_0912.py --that     # tat AI cho nhom C + nick hashtag, dang ky so 50/50
"""
import json, os, re, sys, time
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, thi_nghiem, khoa_viec
from ap_dung_2110 import KHOA
from doi_kenh_2nick_0512 import gan_gio
from cau_hinh import doc as doc_cau_hinh

TEN = "ai0912"
SAO = os.path.join(DA, "data", "sao_luu_0912_ai")
KQ = os.path.join(DA, "data", "thi_nghiem_ai_0912.json")
HT_TN = ["thi_nghiem_hashtag_cu_0612.json", "thi_nghiem_hashtag_tran75.json"]
LOAI = ["thi_nghiem_kenh_nho.json", "ab_nuoi.json", "dieu_tiet/trang_thai.json"]


def jl(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac


def so_trong(o, ra):
    if isinstance(o, dict):
        for k, v in o.items():
            if str(k).isdigit(): ra.add(int(k))
            if k in ("pid", "id", "profile_id") and isinstance(v, int): ra.add(v)
            so_trong(v, ra)
    elif isinstance(o, list):
        for v in o:
            if isinstance(v, int) and 2 < v < 2000: ra.add(v)
            else: so_trong(v, ra)
    return ra


def danh_sach():
    c = db_app.ket_noi(); fid = c.execute("select id from folders where name=?", (doc_cau_hinh()["folder_chinh"],)).fetchone()[0]
    ds = [p for (p,) in c.execute("select s.profile_id from profile_schedules s join profiles p on p.id=s.profile_id "
                                  "where s.enabled=1 and p.folder_id=? and p.deleted_at is null order by 1", (fid,))]
    ban = {int(k) for k in (jl(os.path.join(DA, "data", "da_ban.json"), {}) or {})}
    giu = {n for x in khoa_viec.ai_giu(nick=ds) if x.get("phien") != "toi-uu-ai-0912" for n in x.get("nick", [])}
    ht = set(); [so_trong(jl(os.path.join(DA, "data", f), {}), ht) for f in HT_TN]
    loai = set(); [so_trong(jl(os.path.join(DA, "data", f), {}), loai) for f in LOAI]
    ds = [p for p in ds if p not in ban]
    nick_ht = [p for p in ds if p in ht]
    ab = [p for p in ds if p not in ht and p not in loai]
    return ab, nick_ht, giu


def ap(pids, hoan_tac=False):
    from mcp import may
    os.makedirs(SAO, exist_ok=True); kq = jl(KQ, {}) or {}
    hang = list(pids); vong = 0
    while hang:
        p = hang.pop(0); f = os.path.join(SAO, f"lich_{p}_truoc.json")
        cfg0 = may.json_tool("schedule_get", {"profile": p}); cf = cfg0["config"]
        if cf.get("enabled") and gan_gio(cf.get("timeSlots") or []):
            print(f"  #{p}: gần giờ đăng → để lại sau"); hang.append(p); vong += 1
            if vong > 3 * len(pids) + 20: print("  dừng: còn nick sát giờ:", hang); break
            if len(hang) <= 3: time.sleep(60)
            continue
        if hoan_tac:
            if not os.path.exists(f): continue
            moi = bool(jl(f)["config"].get("useAiContent"))
        else:
            if not cf.get("useAiContent"): print(f"#{p}: đã tắt AI"); continue
            if not os.path.exists(f): json.dump(cfg0, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            moi = False
        cau = {k: cf[k] for k in KHOA if k in cf}; cau.update(useAiContent=moi, profile=p, enabled=cf.get("enabled"))
        may.json_tool("schedule_save", cau); g = may.json_tool("schedule_get", {"profile": p})["config"]
        sai = [k for k in ("useAiContent", "hashtags", "enabled", "youtubeUrl", "contentType", "timeSlots") if g.get(k) != cau.get(k)]
        kq[str(p)] = {"ok": not sai, "sai": sai, "useAiContent": g.get("useAiContent"), "luc": time.strftime("%Y-%m-%d %H:%M"), "hoan_tac": hoan_tac}
        json.dump(kq, open(KQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"#{p}: {'OK' if not sai else 'LỆCH ' + str(sai)} AI={g.get('useAiContent')}")


def main(a):
    if "--hoan-tac" in a:
        ap([int(re.findall(r"\d+", f)[0]) for f in os.listdir(SAO)], hoan_tac=True); return
    ab, nick_ht, giu = danh_sach()
    t = [p for p in ab if thi_nghiem.nhom(TEN, p) == "T"]; c = [p for p in ab if thi_nghiem.nhom(TEN, p) == "C"]
    c_ghi = [p for p in c if p not in giu]; ht_ghi = [p for p in nick_ht if p not in giu]
    print(f"A/B: {len(ab)} nick → GIỮ AI (T) {len(t)} / TẮT AI (C) {len(c)}; nick thí nghiệm hashtag tắt AI: {len(nick_ht)}")
    print(f"Sẽ ghi: {len(c_ghi)} + {len(ht_ghi)} lịch (bỏ {len(c) - len(c_ghi) + len(nick_ht) - len(ht_ghi)} nick đang bị phiên khác giữ)")
    if "--that" not in a: print("THỬ — thêm --that"); return
    if TEN in thi_nghiem.doc_so()["thi_nghiem"]: print("Sổ đã có ai0912 → không ghi lại"); ap(c_ghi + ht_ghi); return
    r = thi_nghiem.dang_ky(TEN, "Caption + hashtag AI (DeepSeek) vs tiêu đề YouTube + hashtag lịch (view 48h, fl/1k view)", "nhanh", ab)
    print(f"Đã ghi sổ 50/50: so ngày {r['ngay_so']} ({r['so_ngay']} ngày)")
    ap(c_ghi + ht_ghi)


if __name__ == "__main__":
    main(sys.argv[1:])
