"""BAT LO NGAY (10/12): mot so LO nick nguoi dung cho bat lich LUON (khong cho 2 ngay), 2 bai/ngay.
Nguoi dung 10/12: "lo 131 tai khoan ngay hom qua deu co the bat lich luon va dang 2 bai/ngay".

    py -X utf8 -u scripts/bat_lo_ngay.py              # THU: in se bat nick nao, KHONG ghi
    py -X utf8 -u scripts/bat_lo_ngay.py --that       # bat that (task 'dang bu bai loi' goi moi gio); sat gio dang → de luot sau
    them --cho : cho qua gio dang roi bat het trong luot nay

Lo nao ap dung: data/cau_hinh.json "lo_bat_ngay": [{"mau": "<chu co trong ten file lo>", "bai_ngay": 2}]. Khong co → khong lam gi.
Chi lay nick DANG CHO BAT trong data/hen_bat_lich.json (gan kenh xong, lich luu TAT). Bat roi ghi da_bat → nick bi tat sau nay
(chet, shadowban) KHONG bao gio bi bat lai. Kiem truoc khi bat giong hen_bat_lich: folder, dang nhap, canh bao, trung kenh.
"""
import json, os, re, sys, time, datetime as dt
from urllib.parse import unquote
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, hen_bat_lich as hb
from cau_hinh import doc as doc_cau_hinh

TEP_MIEN = os.path.join(DA, "data", "dieu_tiet", "mien_soft_start.json")
ph = lambda s: int(s[:2]) * 60 + int(s[3:5])
cach = lambda a, b: min(abs(ph(a) - ph(b)), 1440 - abs(ph(a) - ph(b)))


def jl(f, mac):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return mac


def luu(f, d):
    json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def ung_vien(lo):
    """{pid: (thu muc ke hoach, so bai/ngay)} nick thuoc lo bat ngay, dang cho bat."""
    tt = jl(os.path.join(DA, "data", "nick_moi", "trang_thai.json"), {})
    ra = {}
    for h in hb.doc():
        if h["xong"]: continue
        for p in h["pids"]:
            if p in h["da_bat"] or str(p) in h["can_xem"]: continue
            ten = (tt.get(str(p)) or {}).get("lo", "")
            for x in lo:
                if x["mau"] in ten: ra[p] = (h["thu_muc"], int(x.get("bai_ngay", 2)))
    return ra


def kiem(dich):
    """→ (nick bat duoc {pid: {...}}, {pid: ly do loai})."""
    import xep_gio
    c = db_app.ket_noi()
    lich = {p: (e, json.loads(t or "[]"), u or "") for p, e, t, u in
            c.execute("select profile_id, enabled, time_slots, youtube_url from profile_schedules")}
    kenh = lambda u: (re.search(r"youtube\.com/(@[^/?]+|channel/[^/?]+)", u) or [None, ""])[1]
    dung = {}
    for p, (e, s, u) in lich.items():
        if kenh(u): dung.setdefault(unquote(kenh(u)).lower(), set()).add(p)
    loai = hb.con_hop_le(sorted(dich))
    host = {r[0]: (r[1] or "").split(".")[0] for r in c.execute("select id, proxy_host from profiles")}
    dang = {p: s for p, (e, s, u) in lich.items() if (e or p in dich) and s}
    ra = {}
    for p, (tm, bai) in sorted(dich.items()):
        if p in loai: continue
        thu_muc = os.path.join(DA, tm)
        muc = next((x for x in jl(os.path.join(thu_muc, "ke_hoach.json"), {}).get("gan", []) if x["pid"] == p), None)
        r = jl(os.path.join(thu_muc, "trang_thai.json"), {}).get(str(p), {})
        if not muc or p not in lich: loai[p] = "không thấy kế hoạch gán kênh"; continue
        h = unquote(muc["handle"]).lower()
        if r.get("luu") != "ok" or r.get("canh") or r.get("loi"): loai[p] = f"luu={r.get('luu')} canh={r.get('canh')} loi={r.get('loi')}"; continue
        if dung.get(h, set()) - {p}: loai[p] = f"trùng kênh {h} với {dung[h] - {p}}"; continue
        if h not in unquote(lich[p][2]).lower(): loai[p] = f"kênh trong app khác kế hoạch {lich[p][2]}"; continue
        s = lich[p][1]
        if bai >= 2 and len(s) == 1:   # khung thu 2 cach xa khung 1 nhat
            khac = [(q, [ph(x) for x in v], False) for q, v in dang.items() if q != p]
            s2 = max(xep_gio.xep([p], {p: False}, host, khac)[p], key=lambda x: cach(x, s[0]))
            s = sorted([s[0], s2]); dang[p] = s
        ra[p] = {"gio": s, "thu_muc": thu_muc}
    return ra, loai


def bat(p, x):
    """Bat 1 nick, doc lai de kiem. → True neu khop."""
    import ap_dung_2411 as ad
    from mcp import may
    cf = may.json_tool("schedule_get", {"profile": p})["config"]
    cau = {k: cf[k] for k in ad.KHOA}; cau.update(profile=p, enabled=True, timeSlots=x["gio"], contentType="short")
    may.json_tool("schedule_save", cau)
    g2 = may.json_tool("schedule_get", {"profile": p})["config"]
    sai = [k for k in ad.KHOA if g2.get(k) != cau.get(k)] + ([] if g2["enabled"] else ["enabled"])
    print(f"  #{p} BẬT {g2['timeSlots']} {'OK' if not sai else 'LỆCH ' + str(sai)}")
    if sai: return False
    f_kh, f_tt = os.path.join(x["thu_muc"], "ke_hoach.json"), os.path.join(x["thu_muc"], "trang_thai.json")
    kh, tt = jl(f_kh, {}), jl(f_tt, {})
    next(m for m in kh["gan"] if m["pid"] == p)["gio"] = x["gio"]; luu(f_kh, kh)
    tt.setdefault(str(p), {}).update(bat="ok", xong=True, bat_luc=dt.datetime.now().isoformat(timespec="seconds"), ghi_chu="bat_lo_ngay"); luu(f_tt, tt)
    ds = hb.doc()   # ghi so hen ngay tung nick → dut giua chung cung khong bat lai
    for h in ds:
        if h["xong"] or p not in h["pids"]: continue
        h["da_bat"] = sorted(set(h["da_bat"]) | {p})
        if set(h["da_bat"]) | {int(q) for q in h["can_xem"]} >= set(h["pids"]): h["xong"] = True
    hb.luu(ds); hb.danh_dau_so([p])
    return True


def main():
    that, cho = "--that" in sys.argv, "--cho" in sys.argv
    lo = doc_cau_hinh().get("lo_bat_ngay") or []
    dich = ung_vien(lo) if lo else {}
    if not dich: print("Không có nick nào của lô bật ngay đang chờ."); return
    nick, loai = kiem(dich)
    print(f"Lô bật ngay: cần bật {len(nick)} {sorted(nick)} | loại {loai}")
    for p, x in nick.items(): print(f"  #{p}: {x['gio']}")
    if not that or not nick: return
    import soi_studio as ss
    mien = jl(TEP_MIEN, {})   # ghi TRUOC khi bat de dieu_tiet_bai khong cat ve 1 bai
    for p, x in nick.items():
        if len(x["gio"]) >= 2: mien[str(p)] = "nguoi dung 10/12: lo bat ngay, 2 bai/ngay tu dau"
    luu(TEP_MIEN, mien)
    con, ok, lech = sorted(nick), [], []
    for _ in range(60):
        hoan = []
        for p in con:
            if ss.sat_gio_dang(nick[p]["gio"], 15): hoan.append(p); continue
            (ok if bat(p, nick[p]) else lech).append(p); time.sleep(2)
        con = hoan
        if not con or not cho: break
        print(f"Sát giờ đăng, chờ 60s: {con}"); time.sleep(60)
    hb.ghi(f"Lô bật ngay: BẬT {len(ok)} {ok}; lệch {lech}; sát giờ đăng để lượt sau {con}")


if __name__ == "__main__":
    main()
