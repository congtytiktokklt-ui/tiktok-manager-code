"""LUOT XEM TANG THEM MOI NGAY cua ca may (25/12, nguoi dung: "view tren web quanh nam van vay").
View trung vi moi video dung yen 280-450 du tong view tang gap doi → web can so TANG THEM, khong chi trung vi.
Chi doc data/luot_xem/<ddmm>.jsonl (do_luot_xem.py, da do XONG) → ghi data/luot_xem/view_ngay.json {ngay: {tang, gio, video, nick}}.
  - video da biet: view lan nay - lan truoc (khong am); video moi: ca view neu dang SAU lan do truoc, con lai bo qua (chua biet tang bao nhieu)
  - quy ve 24 gio, vi gio do moi ngay lech nhau (07:30 .. 14:00). Moi nick chi co 30 bai gan nhat nen so nay hoi THAP hon that.
    py -X utf8 scripts/view_ngay.py
"""
import datetime as dt, glob, heapq, json, os, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
LX = os.path.join(DA, "data", "luot_xem"); RA = os.path.join(LX, "view_ngay.json")


def tinh(tep):
    """tep = [(giay do xong, duong dan)] tang dan theo gio → {ngay: {...}}. Lan do dau khong co gi de so."""
    ra, cu, truoc, top, cuoi, theo = {}, {}, None, [], None, {}
    for luc, p in tep:
        nick = {}
        with open(p, encoding="utf-8", errors="replace") as f:
            for l in f:
                try: d = json.loads(l)
                except ValueError: continue
                if isinstance(d, dict) and d.get("ok") and isinstance(d.get("video"), list): nick[d.get("pid")] = d["video"]
        tang = so = 0; hang = []; rieng = {}
        for pid, vs in nick.items():
            for v in vs:
                ma, xem = v.get("awemeId"), v.get("play")
                if not ma or xem is None: continue
                t = max(0, xem - cu[ma]) if ma in cu else xem if truoc and (v.get("createTime") or 0) >= truoc else 0
                tang += t; rieng[pid] = rieng.get(pid, 0) + t
                if t and not v.get("isDelete") and not v.get("isPrivate"): hang.append((t, ma, [pid, ma, t, xem, v.get("createTime"), (v.get("desc") or "")[:80]]))
                cu[ma] = max(xem, cu.get(ma, 0)); so += 1
        if truoc and luc - truoc >= 6 * 3600:
            gio = (luc - truoc) / 3600
            cuoi = dt.datetime.fromtimestamp(luc).date().isoformat(); top = [x[2] for x in heapq.nlargest(30, hang)]; theo = {str(p): v for p, v in rieng.items() if v}
            ra[cuoi] = {"tang": round(tang * 24 / gio), "gio": round(gio, 1), "video": so, "nick": len(nick)}
        truoc = luc
    if cuoi: ra[cuoi]["top"] = top; ra[cuoi]["theo_nick"] = theo   # video tang nhieu nhat lan do cuoi → trang Hom nay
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
    tep = cac_tep(); dau = [3] + [[os.path.basename(p), round(t)] for t, p in tep]   # so dau = ban cach tinh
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
