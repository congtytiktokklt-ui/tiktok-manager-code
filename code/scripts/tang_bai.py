# -*- coding: utf-8 -*-
"""TANG SO BAI/NGAY (08/12/2026, nguoi dung "duyet het" ke hoach data/nghien_cuu/ke_hoach_10k_0812.md, viec 1 + 2).
Chay kem dieu_tiet_bai.py (10:45, 13:10) — luat THUONG TRUC. Chi them khung gio (timeSlots), giu moi field khac.

LUAT 1 — nick qua 7 ngay sach → 2 bai/ngay:
  lich BAT, dang 1 khung, KHONG nam trong dieu_tiet (dang bi giam vi bop/141), bai dau thanh cong >= 7 ngay,
  >= 3 video (>= 24h tuoi) sau ngay gan kenh, <= 1/6 video gan nhat bi co bop, khong 141 trong 7 ngay.
LUAT 2 — nhom NGOI SAO (thi nghiem 3 bai/ngay, data/thi_nghiem_3bai_0812.json, chon 1 lan 08/12):
  co video >= 10k view (lan do moi nhat) HOAC +>= 10 fl/ngay (7 ngay); xep theo fl, xen ke T/C:
  T = 3 bai/ngay, C = 2 bai/ngay. So 15/12: +fl/ngay, view TV 48h, % bop (T vs C).
  11/12 GIAI DOAN 2: doc som T x1,56 vs C x0,59 → T 4 bai, C 3 bai, ngoi sao moi (video >=10k / +>=10 fl/ngay 3 hoac 7 ngay) 3 bai.
  Muc tung nick: data/ngoi_sao_muc.json. So 4 vs 3 ngay 18/12 → 19/12 CHOT BO 4 bai, moi ngoi sao 3 bai.
Loai: acc ban/BETA, folder khac "Acc đang nuôi", nick 5 thi nghiem dang chay (khong doi so bai giua chung), nick dang trong dieu_tiet.
    py -X utf8 scripts/tang_bai.py            # THU
    py -X utf8 scripts/tang_bai.py --that
    py -X utf8 scripts/tang_bai.py --chi-noi [--that]   # chi nhom thu noi khung (data/dieu_tiet/noi_khung.json, rieng tung may)
30/12: nhom thu noi khung (nguoi dung duyet) duoc xep TRUOC va noi luat gio (them_gio.them noi=); nick khac giu luat cu.
31/12: nhom thu dat (02/01, mo_khung.py) → nick ket khung cung duoc noi, dan 40 nick/luot.
"""
import datetime as dt, glob, json, os, re, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, mo_khung, soi_studio as ss, them_gio, xep_gio
import dieu_tiet_bai as dtb
from do_luot_xem import co_bop, chua_ro_bop

from nhom_thu import tn_dang_chay as doc_nhom_thu
SAO = os.path.join(DA, "data", "thi_nghiem_3bai_0812.json")
NOI = os.path.join(DA, "data", "dieu_tiet", "noi_khung.json")
LOG = os.path.join(DA, "data", "dieu_tiet", "tang_bai_log.txt")


def jl(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac


def tn_dang_chay():
    # Doc ca so T/C. Truyen danh sach tep cu se bo qua cac nhom trong so chung.
    return doc_nhom_thu()


def ghi(m):
    d = f"{dt.datetime.now():%d/%m %H:%M} {m}"; print(d)
    with open(LOG, "a", encoding="utf-8") as f: f.write(d + "\n")


def quet(ngay_truoc=0):
    fs = sorted((f for f in glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")) if re.search(r"quet_\d{4}\.jsonl$", f)),
                key=os.path.getmtime)
    if not fs: return {}
    f = fs[-1 - ngay_truoc] if len(fs) > ngay_truoc else fs[0]
    r = {}
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("fl") is not None: r[d["pid"]] = d["fl"]
    return r


def nhom_sao(c, ung, vids, luu=False):
    g = jl(SAO)
    if g: return g
    f0, f7 = quet(0), quet(7)
    sao = []
    for p in ung:
        hit = max([a.get("play") or 0 for a in vids.get(p, [])] or [0])
        tang = (f0.get(p, 0) - f7.get(p, f0.get(p, 0))) / 7
        if hit >= 10000 or tang >= 10: sao.append((f0.get(p, 0), p, hit, round(tang, 1)))
    sao.sort(reverse=True)
    nick = [{"pid": p, "fl": fl, "view_max": h, "fl_ngay_7n": t, "nhom": "T" if i % 2 == 0 else "C"} for i, (fl, p, h, t) in enumerate(sao)]
    g = {"ten": "Nhóm ngôi sao: 3 bài/ngày (T) vs 2 bài/ngày (C)", "bat_dau": f"{dt.datetime.now():%Y-%m-%dT%H:%M}",
         "nguoi_dung": "08/12 'duyệt hết' (kế hoạch 10k)", "so_ket_qua": "2026-12-15",
         "cach_so": "+fl/ngày trước/sau, view TV 48h, % bóp, T vs C", "hoan_tac": "trả khung giờ cũ trong 'slot_cu' từng nick", "nick": nick}
    if luu: json.dump(g, open(SAO, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return g


def main(that=None):
    that = ("--that" in sys.argv) if that is None else that
    c = db_app.ket_noi()
    ban, beta = ss.acc_da_ban(c), ss.acc_beta(c)
    nuoi = c.execute("select id from folders where name='Acc đang nuôi'").fetchone()[0]
    lich = {p: json.loads(t or "[]") for p, t, f in c.execute(
        "select s.profile_id, s.time_slots, p.folder_id from profile_schedules s join profiles p on p.id=s.profile_id "
        "where s.enabled=1 and p.deleted_at is null") if f == nuoi}
    tn = tn_dang_chay()
    tt = jl(dtb.TT, {}) or {}
    ng = dtb.ngay_gan(); vids, tep = dtb.video_gan(ng); go = dtb.bi_go_7_ngay()
    dau = {p: t for p, t in c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id")}
    moc7 = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=7)).strftime("%Y-%m-%dT%H:%M")
    ung = [p for p in lich if p not in ban | beta | tn and str(p) not in tt]

    def sach(p):
        v = [a for a in vids.get(p, []) if time.time() - (a.get("createTime") or 0) >= 86400]
        return (dau.get(p) or "9") <= moc7 and len(v) >= 3 and sum(1 for a in v[:6] if co_bop(a) or chua_ro_bop(a)) <= 1 and p not in go

    g = nhom_sao(c, [p for p in ung if sach(p)], vids, luu=that)
    # 11/12 GIAI DOAN 2 (nguoi dung duyet "ngoi sao 3-4 bai"): doc som 11/12 T 3 bai sau/truoc x1,56 vs C 2 bai x0,59, bop 5 vs 5
    # → T cu len 4 bai, C cu len 3 bai (thi nghiem moi: 4 vs 3, so 18/12); ngoi sao MOI (tinh lai moi luot) → 3 bai.
    # 19/12 nguoi dung CHOT BO 4 bai (giai doan 2 chua ro: T +3,4 vs C +1,0 fl/ngay truoc/sau) → ca T va C deu 3 bai.
    muc = {x["pid"]: 3 for x in g["nick"]}
    f0, f3, f7 = quet(0), quet(3), quet(7)
    for p in ung:
        if p in muc or not sach(p): continue
        hit = max([a.get("play") or 0 for a in vids.get(p, [])] or [0])
        t7 = (f0.get(p, 0) - f7.get(p, f0.get(p, 0))) / 7; t3 = (f0.get(p, 0) - f3.get(p, f0.get(p, 0))) / 3
        if hit >= 10000 or t7 >= 10 or t3 >= 10: muc[p] = 3
    if that:
        json.dump({"cap_nhat": f"{dt.datetime.now():%Y-%m-%dT%H:%M}", "muc": {str(k): v for k, v in sorted(muc.items())}},
                  open(os.path.join(DA, "data", "ngoi_sao_muc.json"), "w", encoding="utf-8"), indent=0)
    import cho_song; cho = cho_song.dang_cho()   # 29/12: nick im lau giu 1 bai/ngay toi khi co bai >= 1.000 view
    viec = []
    for p in ung:
        n = len(lich[p])
        if p in muc:
            if n < muc[p] and sach(p): viec.append((p, muc[p], f"ngôi sao {muc[p]} bài"))
        elif n == 1 and p not in cho and sach(p): viec.append((p, 2, "qua 7 ngày sạch"))
    noi = {int(p) for p in (jl(NOI, {}) or {}).get("thu", [])}; mo = 0 if "--chi-noi" in sys.argv else mo_khung.con_mo(that)
    san = them_gio.nguon_san() if noi or mo else set()
    viec.sort(key=lambda v: v[0] not in noi)   # nhom thu xep truoc; con lai giu thu tu cu
    if "--chi-noi" in sys.argv: viec = [v for v in viec if v[0] in noi]
    print(f"Nguồn {tep}. Ngôi sao: {len(g['nick'])} (T {sum(1 for x in g['nick'] if x['nhom'] == 'T')}). Sẽ thêm khung: {len(viec)} nick")
    host, cu = them_gio.du_lieu(); hs = xep_gio.he_so_gio()[0]
    for p, tong, ly in viec:
        co = lich[p]; moi = them_gio.them(p, co, tong, host, cu, hs, san if p in noi else None); rong = False
        if not moi and mo and p not in noi: moi = them_gio.them(p, co, tong, host, cu, hs, san); rong = bool(moi); mo -= rong
        if not moi: ghi(f"#{p}: không tìm được khung giờ hợp lệ ({ly})"); continue
        slots = sorted(co + moi)
        if not that: print(f"  #{p}: {co} → {slots} ({ly}{', nới khung' if rong else ''})"); continue
        if ss.sat_gio_dang(co, 15): ghi(f"#{p}: hoãn (sát giờ đăng)"); continue
        ok, r = dtb.luu_slot(p, slots)
        if ok and rong: mo_khung.da_mo(p); ly += ", nới khung"
        ghi(f"#{p}: {'THÊM' if ok else 'LỖI'} {co} → {slots} ({ly})" + ("" if ok else f" DB={r}"))
    if not that: print("THỬ — thêm --that để làm thật")


if __name__ == "__main__":
    main()
