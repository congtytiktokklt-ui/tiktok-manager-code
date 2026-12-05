# -*- coding: utf-8 -*-
"""XU LY HANG NGAY nick co video bi bop ("khong len FYP") / bi han che — nguoi dung giao tu xu ly 04/12.

Doc data/luot_xem/diem_<ddmm>.json (do_luot_xem.py do moi sang) cua 3 ngay gan nhat, theo luat tai_lieu/thuat_toan_tiktok.md muc 4:
  - THEO DOI : nick co >= 1 video bi co bop hom nay → chi ghi bao cao.
  - TAM DUNG : co bop o >= 2 ngay khac nhau VA tong >= 3 video bi co → TAT lich 72 gio (dung: "dung dang 2-3 ngay, dung nick nhu nguoi that").
               Toi da 8 nick/ngay. Het han → tu BAT lai.
  - DOI KENH : sau khi nghi + bat lai ma van >= 2 video MOI bi co → ghi data/xu_ly_ngay/can_doi_kenh.json (doi bang doi_kenh_1nick.py).
Video bi go (141) KHONG xu ly o day: buoi_sang buoc 1b da soi Studio + xoa.
Chi dung schedule_save theo TUNG profile (KHONG dung schedule_enable — no tac dong ca may). Ne +-15 phut gio dang.

    py -X utf8 scripts/xu_ly_hang_ngay.py            # THU: chi in + ghi bao cao
    py -X utf8 scripts/xu_ly_hang_ngay.py --that     # lam that (tat/bat lich)
Ket qua: data/xu_ly_ngay/<ddmm>.md, trang_thai.json (nick dang nghi), can_doi_kenh.json
"""
import sys, os, json, glob, datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app
from mcp import call
from ap_dung_2110 import KHOA

OUT = os.path.join(DA, "data", "xu_ly_ngay"); os.makedirs(OUT, exist_ok=True)
TT = os.path.join(OUT, "trang_thai.json"); DOI_KENH = os.path.join(OUT, "can_doi_kenh.json")
NGHI_GIO, TOI_DA_TAM_DUNG, NGAY_XEM = 72, 8, 3
BAY = dt.datetime.now(); DDMM = BAY.strftime("%d%m")


def doc(f, mac):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return mac


def cac_ngay():
    """{ddmm: {pid: {co_bop, so_video}}} cua NGAY_XEM ngay gan nhat co file."""
    fs = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "diem_*.json")),
                key=lambda f: os.path.getmtime(f))[-NGAY_XEM:]
    out = {}
    for f in fs:
        d = doc(f, {}).get("nick", {})
        out[os.path.basename(f)[5:9]] = {int(k): v for k, v in d.items() if v.get("doc_duoc")}
    return out


def gan_gio(slots, phut=15):
    for s in slots:
        try: h, m = map(int, s.split(":")[:2])
        except ValueError: continue
        t = BAY.replace(hour=h, minute=m, second=0, microsecond=0)
        if abs((BAY - t).total_seconds()) <= phut * 60: return True
    return False


def cfg_cua(pid):
    return json.loads(call("schedule_get", {"profile": pid})["result"]["content"][0]["text"])["config"]


def dat_lich(pid, bat):
    cf = cfg_cua(pid)
    call("schedule_save", {"profile": pid, "enabled": bat, **{k: cf[k] for k in KHOA if k in cf}})
    return bool(cfg_cua(pid).get("enabled")) == bat


def nick_bat_lich():
    c = db_app.ket_noi()
    ban = {int(x) for x in doc(os.path.join(DA, "data", "da_ban.json"), [])}
    return {p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1") if p not in ban}


def main():
    that = "--that" in sys.argv
    ngay = cac_ngay(); tt = doc(TT, {}); cho_doi = doc(DOI_KENH, {})
    bat = nick_bat_lich(); dong = []
    hom_nay = ngay.get(DDMM, {})
    if not hom_nay:
        print("Chua co diem_%s.json (do_luot_xem chua chay) → khong xu ly" % DDMM); return
    # 1. nick dang nghi: het han → bat lai
    for pid, t in list(tt.items()):
        pid = int(pid)
        if not t.get("dang_nghi"): continue
        if BAY >= dt.datetime.fromisoformat(t["den"]):
            ok = dat_lich(pid, True) if that else None
            dong.append(f"- BAT LAI #{pid} (nghi tu {t['tu']}, lan {t['lan']})" + ("" if that else " [THU]"))
            if that and ok: t.update(dang_nghi=False, bat_lai=BAY.isoformat(timespec="minutes"))
            elif that: dong.append(f"  !! #{pid} bat lai LECH — kiem tay")
    # 2. xet tung nick
    so_dung = sum(1 for t in tt.values() if t.get("dang_nghi") and t.get("tu", "")[:10] == BAY.strftime("%Y-%m-%d"))
    theo_doi, tam_dung = [], []
    for pid, v in sorted(hom_nay.items()):
        if v.get("co_bop", 0) < 1: continue
        ngay_co = [d for d, m in ngay.items() if m.get(pid, {}).get("co_bop", 0) >= 1]
        tong = sum(m.get(pid, {}).get("co_bop", 0) for m in ngay.values())
        t = tt.get(str(pid), {})
        if t.get("dang_nghi"): continue
        if t.get("bat_lai") and v["co_bop"] >= 2 and pid in bat:   # da nghi roi ma van bi → doi kenh
            cho_doi[str(pid)] = {"ngay": DDMM, "ly_do": f"sau khi nghi {t.get('lan', 1)} lan van {v['co_bop']} video bi co bop"}
            dong.append(f"- DOI KENH can cho #{pid}: {cho_doi[str(pid)]['ly_do']}"); continue
        if len(ngay_co) >= 2 and tong >= 3 and pid in bat:
            tam_dung.append((pid, v["co_bop"], tong))
        else:
            theo_doi.append((pid, v["co_bop"], v.get("so_video")))
    for pid, hom, tong in tam_dung[: max(0, TOI_DA_TAM_DUNG - so_dung)]:
        sl = cfg_cua(pid).get("timeSlots", [])
        if gan_gio(sl):
            dong.append(f"- #{pid}: sat gio dang → hoan tam dung sang lan sau"); continue
        ok = dat_lich(pid, False) if that else None
        den = (BAY + dt.timedelta(hours=NGHI_GIO)).isoformat(timespec="minutes")
        dong.append(f"- TAM DUNG #{pid}: co bop {hom} video hom nay, {tong} trong {NGAY_XEM} ngay → TAT lich {NGHI_GIO}h (den {den})" + ("" if that else " [THU]"))
        if that and ok:
            t = tt.setdefault(str(pid), {}); t.update(dang_nghi=True, tu=BAY.isoformat(timespec="minutes"), den=den, lan=t.get("lan", 0) + 1)
        elif that: dong.append(f"  !! #{pid} tat lich LECH — kiem tay")
    if that:
        json.dump(tt, open(TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        json.dump(cho_doi, open(DOI_KENH, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    kq = [f"# Xu ly nick co video bi bop — {BAY:%d/%m/%Y %H:%M}" + ("" if that else " (CHAY THU)"), "",
          f"- Nick doc duoc hom nay: {len(hom_nay)} | co bop: {sum(1 for v in hom_nay.values() if v.get('co_bop'))} | dang nghi: {sum(1 for t in tt.values() if t.get('dang_nghi'))}",
          f"- THEO DOI (1 ngay, chua du dieu kien nghi): {', '.join(f'#{p}({n}/{s})' for p, n, s in theo_doi) or 'khong'}", "",
          "## Hanh dong", *(dong or ["- Khong co"]), ""]
    open(os.path.join(OUT, f"{DDMM}.md"), "w", encoding="utf-8").write("\n".join(kq))
    print("\n".join(kq))


if __name__ == "__main__":
    main()
