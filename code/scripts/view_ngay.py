"""LUOT XEM TANG THEM MOI NGAY cua ca may (25/12, nguoi dung: "view tren web quanh nam van vay").
View trung vi moi video dung yen 280-450 du tong view tang gap doi → web can so TANG THEM, khong chi trung vi.
Chi doc data/luot_xem/<ddmm>.jsonl (do_luot_xem.py, da do XONG) → ghi data/luot_xem/view_ngay.json {ngay: {tang, gio, video, nick}}.
  - video da biet: view lan nay - lan truoc (khong am); video moi: ca view neu dang SAU lan do truoc, con lai bo qua (chua biet tang bao nhieu)
  - quy ve 24 gio, vi gio do moi ngay lech nhau (07:30 .. 14:00). Moi nick chi co 30 bai gan nhat nen so nay hoi THAP hon that.
    py -X utf8 scripts/view_ngay.py
"""
import datetime as dt, glob, json, os, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
LX = os.path.join(DA, "data", "luot_xem"); RA = os.path.join(LX, "view_ngay.json")


def tinh(tep):
    """tep = [(giay do xong, duong dan)] tang dan theo gio → {ngay: {...}}. Lan do dau khong co gi de so."""
    ra, cu, truoc = {}, {}, None
    for luc, p in tep:
        nick = {}
        with open(p, encoding="utf-8", errors="replace") as f:
            for l in f:
                try: d = json.loads(l)
                except ValueError: continue
                if isinstance(d, dict) and d.get("ok") and isinstance(d.get("video"), list): nick[d.get("pid")] = d["video"]
        tang = so = 0
        for vs in nick.values():
            for v in vs:
                ma, xem = v.get("awemeId"), v.get("play")
                if not ma or xem is None: continue
                if ma in cu: tang += max(0, xem - cu[ma])
                elif truoc and (v.get("createTime") or 0) >= truoc: tang += xem
                cu[ma] = max(xem, cu.get(ma, 0)); so += 1
        if truoc and luc - truoc >= 6 * 3600:
            gio = (luc - truoc) / 3600
            ra[dt.datetime.fromtimestamp(luc).date().isoformat()] = {"tang": round(tang * 24 / gio), "gio": round(gio, 1), "video": so, "nick": len(nick)}
        truoc = luc
    return ra


def cac_tep():
    ds = []
    for f in glob.glob(os.path.join(LX, "[0-9][0-9][0-9][0-9].jsonl")):
        if os.path.exists(os.path.join(LX, f"diem_{os.path.basename(f)[:-6]}.json")): ds.append((os.path.getmtime(f), f))   # chi lan do XONG
    return sorted(ds)[-32:]


def doc():
    try:
        with open(RA, encoding="utf-8") as f: return json.load(f).get("ngay") or {}
    except (OSError, ValueError, AttributeError): return {}


def cap_nhat():
    """Chi tinh lai khi co lan do moi (cong_ty.py goi moi gio)."""
    tep = cac_tep(); dau = [[os.path.basename(p), round(t)] for t, p in tep]
    try:
        with open(RA, encoding="utf-8") as f:
            x = json.load(f)
        if x.get("dau") == dau: return x["ngay"]
    except (OSError, ValueError, KeyError, AttributeError): pass
    ng = tinh(tep)
    with open(RA + ".tam", "w", encoding="utf-8") as f: json.dump({"dau": dau, "ngay": ng}, f, ensure_ascii=False)
    os.replace(RA + ".tam", RA)
    return ng


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    for n, x in cap_nhat().items(): print(n, f"+{x['tang']:,} view/24h · {x['nick']} nick · {x['video']} video · cách lần trước {x['gio']} giờ")
