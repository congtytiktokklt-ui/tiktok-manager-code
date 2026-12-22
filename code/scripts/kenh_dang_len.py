"""CHAM KENH DANG LEN / DUNG / DANG XUONG (22/12/2026, nguoi dung giao toan quyen sau bai "tim trend khi no moi bat dau").
Bo loc cu chi hoi "kenh co nhieu view khong", khong hoi "dang len hay xuong". O day doc tab Shorts (moi nhat truoc):
  ti_le = trung vi view 10 Shorts MOI NHAT / trung vi 20 Shorts lien truoc
  toc_do = view tang them moi gio cua 10 Shorts moi nhat giua 2 lan chup cach nhau >= 12 gio (co tu lan chup thu 2)
CHI DOC YouTube, khong dung app. Luu data/kenh_dang_len/diem.json (diem moi nhat) + anh.jsonl (moi lan chup).

    py -X utf8 scripts/kenh_dang_len.py cham          # chup + cham moi kenh gan duoc trong kho (kho_kenh.tim goi moi toi)
    py -X utf8 scripts/kenh_dang_len.py xem           # in bang diem kho
    py -X utf8 scripts/kenh_dang_len.py do-nick 300   # doi chieu: kenh cua nick dang chay len/xuong vs view TikTok
    py -X utf8 scripts/kenh_dang_len.py do-video 800  # doi chieu trong CUNG nick: video nguon moi (15 bai moi nhat, co ngay dang) vs video cu

KET QUA 22/12: do-nick 739 nick (M1 588 + M2 151) → kenh dang len KHONG hon (M1 33,0% vs 34,0% video >=1k; M2 6,8% vs 8,5%).
→ KHONG gan diem nay vao chon kenh. Lich dang "popular" (bai nhieu view nhat truoc) nen kenh dang len hay xuong it anh huong.
"""
import collections, datetime as dt, json, os, random, statistics as st, sys, time
from concurrent.futures import ThreadPoolExecutor
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

TM = os.path.join(DA, "data", "kenh_dang_len")
DIEM, ANH = os.path.join(TM, "diem.json"), os.path.join(TM, "anh.jsonl")
SO_MOI, SO_TRUOC = 10, 20
LEN, XUONG = 1.3, 0.5     # ti_le >= LEN = dang len; < XUONG = dang xuong (video moi co it thoi gian gom view hon nen nguong xuong de thap)
HAN_NGAY = 7              # diem cu hon → coi nhu chua cham


def doc_diem():
    try:
        with open(DIEM, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return {}


def ghi_diem(d):
    os.makedirs(TM, exist_ok=True)
    with open(DIEM + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=0)
    os.replace(DIEM + ".tmp", DIEM)


def xep_loai(ti_le):
    return "len" if ti_le >= LEN else "xuong" if ti_le < XUONG else "dung"


def tinh(vs):
    """vs = [[id, view]] moi nhat truoc → (ti_le, loai) hoac None neu thieu so."""
    moi = [v for _, v in vs[:SO_MOI] if v is not None]; truoc = [v for _, v in vs[SO_MOI:SO_MOI + SO_TRUOC] if v is not None]
    if len(moi) < 7 or len(truoc) < 10: return None
    tl = round(st.median(moi) / max(st.median(truoc), 1), 2)
    return tl, xep_loai(tl)


def toc_do(cu, moi, gio):
    """view/gio trung vi cua cac Shorts moi nhat co mat o ca 2 lan chup."""
    a = dict(cu); ds = [(v - a[i]) / gio for i, v in moi[:SO_MOI] if v is not None and a.get(i) is not None]
    return round(st.median(ds), 1) if len(ds) >= 4 else None


def chup(url):
    """url tab shorts → [[id, view]] moi nhat truoc. Dung ban va doc view + luat nghi khi bi chan cua tim_link_yt."""
    import re, tim_link_yt as t
    t.cho_yt()
    opt = {"extract_flat": True, "playlistend": SO_MOI + SO_TRUOC, "quiet": True, "no_warnings": True, "skip_download": True,
           "ignoreconfig": True, "logger": t._Im()}
    try:
        with t.yt_dlp.YoutubeDL(opt) as y: d = y.extract_info(url, download=False)
    except t.yt_dlp.utils.DownloadError as e:
        s = str(e)
        if "not a bot" in s or re.search(r"HTTP Error 429|Too Many Requests", s): t.bi_chan(s[:80])
        raise
    return [[e.get("id"), e.get("view_count")] for e in (d.get("entries") or [])]


def chup_nhieu(ds, luong=3):
    """ds = [(khoa, url)] → {khoa: vs}; kenh loi bo qua, dem rieng."""
    ra, loi = {}, collections.Counter()
    def mot(x):
        try: return x[0], chup(x[1]), None
        except Exception as e: return x[0], None, f"{type(e).__name__}: {str(e)[:60]}"
    with ThreadPoolExecutor(luong) as ex:
        for k, vs, l in ex.map(mot, ds):
            if l: loi[l] += 1
            else: ra[k] = vs
    if loi: print(f"  {sum(loi.values())}/{len(ds)} kenh khong doc duoc:", loi.most_common(3))
    return ra


def anh_cu():
    """{cid: (luc, vs)} lan chup gan nhat nhung da cach >= 12 gio."""
    ra, gio = {}, time.time()
    try:
        with open(ANH, encoding="utf-8") as f:
            for l in f:
                try: x = json.loads(l)
                except ValueError: continue
                if gio - x["luc"] >= 12 * 3600: ra[x["cid"]] = (x["luc"], x["vs"])
    except OSError: pass
    return ra


def cham():
    import kho_kenh
    kho = kho_kenh.da_duyet()
    ds = [(k["cid"], f"https://www.youtube.com/channel/{k['cid']}/shorts") for k in kho]
    cu, moi, luc = anh_cu(), chup_nhieu(ds), int(time.time())
    d = doc_diem(); os.makedirs(TM, exist_ok=True)
    with open(ANH, "a", encoding="utf-8") as f:
        for cid, vs in moi.items():
            f.write(json.dumps({"cid": cid, "luc": luc, "vs": vs}) + "\n")
            t = tinh(vs)
            if not t: continue
            d[cid] = {"luc": luc, "ti_le": t[0], "loai": t[1]}
            if cid in cu: d[cid]["toc_do"] = toc_do(cu[cid][1], vs, (luc - cu[cid][0]) / 3600)
    ghi_diem(d)
    print(f"Da cham {len(moi)}/{len(ds)} kenh trong kho:", dict(collections.Counter(d[c]["loai"] for c in moi if c in d)))


def loai_cua(cid, d=None):
    x = (doc_diem() if d is None else d).get(cid)
    return x["loai"] if x and time.time() - x["luc"] < HAN_NGAY * 86400 else None


def xem():
    import kho_kenh
    d = doc_diem()
    for k in sorted(kho_kenh.da_duyet(), key=lambda k: -(d.get(k["cid"], {}).get("ti_le") or 0)):
        x = d.get(k["cid"], {})
        print(f"{x.get('loai', 'chua cham'):9} x{x.get('ti_le', '-')} | {x.get('toc_do', '-')} view/gio | {k.get('handle')} | {k['chu_de']} | sub {k.get('sub')}")


def do_nick(so):
    """Doi chieu tren nick DANG chay: kenh len/xuong (do hom nay) vs view TikTok 14 ngay. Chi la tuong quan."""
    import db_app, web_do
    kv = web_do.kho_video(); c = db_app.ket_noi()
    cd = {}
    with open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8") as f:
        for e in json.load(f)["phan_cong"]: cd[e.get("profile_id")] = (e.get("chu_de"), str(e.get("ngay_gan") or "")[:10])
    ds = []
    for p, u in c.execute("select s.profile_id, s.youtube_url from profile_schedules s join profiles p on p.id=s.profile_id "
                          "where s.enabled=1 and p.deleted_at is null and s.youtube_url like '%youtube.com/%'"):
        # chi video dang tu sau ngay gan kenh hien tai, da >= 12 gio
        v = [r["play"] or 0 for r in kv.get(p, []) if (r.get("tuoi_video_h") or 0) >= 12 and r["ngay"] > cd.get(p, ("", ""))[1]
             and not r.get("da_xoa") and not r.get("rieng_tu")]
        if len(v) >= 4: ds.append((p, u if u.rstrip("/").endswith("/shorts") else u.rstrip("/") + "/shorts", v))
    print(f"{len(ds)} nick du >= 4 video tu ngay gan kenh"); random.seed(2212); random.shuffle(ds); ds = ds[:so]
    anh = chup_nhieu([(p, u) for p, u, _ in ds]); hang = []
    for p, u, v in ds:
        t = tinh(anh.get(p) or [])
        if t: hang.append(dict(pid=p, chu_de=cd.get(p, (None,))[0], ti_le=t[0], loai=t[1], tv=st.median(v), so=len(v), k1=sum(x >= 1000 for x in v), view_kenh=st.median([x for _, x in anh[p] if x is not None])))
    os.makedirs(TM, exist_ok=True)
    with open(os.path.join(TM, f"do_nick_{dt.datetime.now():%d%m}.json"), "w", encoding="utf-8") as f: json.dump(hang, f, ensure_ascii=False)
    for l in ("len", "dung", "xuong"):
        x = [h for h in hang if h["loai"] == l]
        if x: print(f"{l:6} {len(x):3} nick | trung vi view/video {st.median(h['tv'] for h in x):.0f} | video >=1k: {sum(h['k1'] for h in x)}/{sum(h['so'] for h in x)} = {100*sum(h['k1'] for h in x)/sum(h['so'] for h in x):.1f}% | nick co >=1 video 1k: {100*sum(h['k1']>0 for h in x)/len(x):.0f}%")
    return hang


def do_video(so):
    """Trong CUNG nick: bai co video nguon dang YouTube <= 7 ngay truoc luc minh dang vs bai con lai. Ngay dang lay tu RSS kenh (15 bai moi nhat)."""
    import re, web_do, tim_link_yt as t
    kv = web_do.kho_video(); cid = {}
    with open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8") as f:
        for e in json.load(f)["phan_cong"]:
            if e.get("channel_id"): cid[e["profile_id"]] = e["channel_id"]
    def rss(p):
        try:
            r = t.ss().get(f"https://www.youtube.com/feeds/videos.xml?channel_id={cid[p]}", timeout=20)
            if r.status_code != 200: return p, None
            return p, {i: dt.datetime.fromisoformat(n).timestamp() for i, n in re.findall(r"<yt:videoId>([^<]+)</yt:videoId>.*?<published>([^<]+)</published>", r.text, re.S)}
        except Exception: return p, None
    ung = [p for p in kv if p in cid]; random.seed(2212); random.shuffle(ung)
    with ThreadPoolExecutor(4) as ex: ngay = {p: d for p, d in ex.map(rss, ung[:so]) if d}
    print(f"doc duoc RSS {len(ngay)}/{min(so, len(ung))} kenh")
    nhom, nick = collections.defaultdict(list), []
    for p, d in ngay.items():
        v = [(r["yt_id"], r["play"] or 0, dt.datetime.fromisoformat(r["tao"]).timestamp()) for r in kv[p]
             if r.get("yt_id") and (r.get("tuoi_video_h") or 0) >= 12 and not r.get("da_xoa") and not r.get("rieng_tu")]
        if len(v) < 4: continue
        m = [(x, (l - d[i]) / 86400) for i, x, l in v if i in d and l >= d[i]]
        c = [x for i, x, _ in v if i not in d]
        for x, tuoi in m: nhom["<=2 ngay" if tuoi <= 2 else "2-7 ngay" if tuoi <= 7 else "7-30 ngay" if tuoi <= 30 else ">30 ngay (van trong 15 bai moi)"].append((p, x))
        nhom["cu hon 15 bai moi nhat"] += [(p, x) for x in c]
        m7 = [x for x, tuoi in m if tuoi <= 7]
        if m7 and len(c) >= 3: nick.append((p, sum(sum(a > b for b in c) + 0.5 * sum(a == b for b in c) for a in m7) / len(m7) / len(c), len(m7),
                                            sum(x >= 1000 for x in m7), len(c), sum(x >= 1000 for x in c)))
    for k, x in nhom.items(): print(f"{k:34} {len(x):5} video / {len({p for p, _ in x}):3} nick | trung vi {st.median(v for _, v in x):.0f} | >=1k {100 * sum(v >= 1000 for _, v in x) / len(x):.1f}%")
    if nick:
        h = [x[1] for x in nick]; tb = st.mean(h); sai = st.stdev(h) / len(h) ** .5 if len(h) > 1 else 0
        print(f"CUNG NICK ({len(nick)} nick, video <=7 ngay vs cu): xac suat video moi hon video cu = {tb:.3f} +- {1.96 * sai:.3f} (0.5 = nhu nhau)"
              f" | >=1k: moi {sum(x[3] for x in nick)}/{sum(x[2] for x in nick)}, cu {sum(x[5] for x in nick)}/{sum(x[4] for x in nick)}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a[:1] == ["cham"]: cham()
    elif a[:1] == ["xem"]: xem()
    elif a[:1] == ["do-nick"]: do_nick(int(a[1]) if len(a) > 1 else 300)
    elif a[:1] == ["do-video"]: do_video(int(a[1]) if len(a) > 1 else 800)
    else: sys.exit(__doc__)
