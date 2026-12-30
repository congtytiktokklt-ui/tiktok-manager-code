"""KHO VIDEO — gom MOI chi so lay duoc cua tung video TikTok vao 1 bang (05/12, nguoi dung: "quet them chi so, do dai video,
dang video, gio dang... lay duoc cai gi thi lay het de danh gia va test toi uu tung ngay"). CHI DOC.

    py -X utf8 scripts/kho_video.py        # ghi data/kho_video/kho_video.jsonl (1 dong / video) + in tom tat do phu

Nguon (ghep theo profile + gio dang gan nhat <= 2 gio):
  - data/luot_xem/<ddmm>.jsonl (MOI file, de co duong tang view theo ngay): play, like, comment, share, save, duration,
    desc (caption that), shadow/shadowReason (Trung/han de xuat), penaltyFlag, riskWarn, isPrivate, isDelete, createTime
  - post_history: video YouTube nguon (video_id, title, hashtags app gan), source (scheduler/autopost)
  - channel_videos: dang nguon (shorts / video dai), view YouTube cua video nguon, ngay video nguon ra, render_mode
  - profile_schedules: post_order, content_type, chia phan, AI caption, khung gio
  - kenh_youtube.json: chu de, kenh, sub kenh nguon; phan_lo: TEST/ngach manh; ab_nuoi: A/B; profiles: Chrome
  - quet follower moi nhat: fl nick
  - data/kho_video/studio_<ddmm>.jsonl (soi_chi_so_studio.py, ban moi nhat / video): cot st_* — xem TB (giay, ti le do dai),
    % xem het, % con xem o 3s / giua video, nguon view (For You / ho so / tim kiem / theo doi), follow moi, ngay soi
Chi so suy ra: gio dang VN + gio My (ET = VN - 12), thu, nhom do dai, so hashtag, hashtag kieu YouTube, emoji, cau hoi,
  ti le like/share/save/comment tren view, tuoi nick luc dang, bai thu may cua nick, tuoi video nguon,
  view_24h / view_48h / view_72h (lan do dau tien sau moc tuoi do — so cong bang giua video dang khac ngay).
"""
import bisect, collections, glob, json, os, re, sqlite3, sys, time, datetime as dt
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
sys.stdout.reconfigure(encoding="utf-8")
import db_app

OUT = os.path.join(DA, "data", "kho_video"); os.makedirs(OUT, exist_ok=True)
TZ = dt.datetime.now().astimezone().tzinfo
YT_TAG = re.compile(r"#(shorts?|youtubeshorts|shortsfeed|viralshorts|shortvideo|ytshorts|shortsvideo|youtube)\b", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF☀-➿]")
THU = ["T2", "T3", "T4", "T5", "T6", "T7", "CN"]


def ts(iso):
    try: return dt.datetime.fromisoformat(str(iso).replace("Z", "+00:00")).timestamp()
    except (TypeError, ValueError): return None


def jl(f):
    for l in open(f, encoding="utf-8"):
        try: yield json.loads(l)
        except ValueError: pass


def nhom_do_dai(s):
    if s is None: return "?"
    for m, ten in ((15, "≤15s"), (30, "16–30s"), (60, "31–60s"), (90, "61–90s"), (120, "91–120s"), (180, "2–3p")):
        if s <= m: return ten
    return ">3p"


def lich_su_kenh(d: dict, chu_de_kho=None) -> dict:
    """28/12: {pid: [(het_ngay, muc)]} xep theo thoi gian; muc cuoi het_ngay '9999' = kenh dang gan.
    Truoc do bai CU cua nick da doi kenh bi ghi ten kenh MOI (M2 2.170/12.780 bai, M1 7.740/34.690) → moi phep so kenh/ngach/sub sai."""
    ra = collections.defaultdict(list); chu_de_kho = chu_de_kho or {}
    for x in d.get("kenh_da_dung") or []:
        if x.get("profile_id") is None or not x.get("ngay_doi"): continue
        ra[x["profile_id"]].append((str(x["ngay_doi"])[:10], {"kenh": x.get("kenh"), "sub": x.get("sub"), "chu_de": x.get("chu_de") or chu_de_kho.get(x.get("channel_id"))}))
    for p in ra: ra[p].sort(key=lambda m: m[0])
    for e in d.get("phan_cong") or []:
        if e.get("profile_id") is not None: ra[e["profile_id"]].append(("9999", e))
    return ra


def kenh_luc(moc: list, ngay: str) -> dict:
    """Kenh cua nick vao ngay dang. Dung ngay doi thi khong biet bai thuoc kenh nao (so chi ghi ngay) → {} (chua ro), khong doan."""
    for den, e in moc:
        if ngay < den: return e
        if ngay == den: return {}
    return {}


def ghi_kenh_da_dang(hang: list[dict]) -> int:
    """29/12: so chung ca cum {"@kenh": "M1"} = kenh nick minh DA TUNG dang bai → kho_kenh.da_duyet khong gan lai.
    Truoc do kho chi tranh kenh may kia DANG dung: M2 lay lai kenh M1 bo ra → 640 bai trung video, bai >=1k view chi 2,8% so 7,7% (cung nick)."""
    from urllib.parse import unquote
    import cum
    f = os.path.join(DA, "data", "cham_kenh", "da_dang.json"); cu = {}
    if os.path.exists(f):
        with open(f, encoding="utf-8") as fi: cu = json.load(fi)
    moi = {unquote(h["kenh"]).lower().rstrip("/"): cum.may_nay()["ma_may"] for h in hang if str(h.get("kenh") or "").startswith("@")}
    ra = {**moi, **cu}
    if ra != cu:
        os.makedirs(os.path.dirname(f), exist_ok=True)
        with open(f + ".tmp", "w", encoding="utf-8") as fo: json.dump(ra, fo, ensure_ascii=False, sort_keys=True)
        os.replace(f + ".tmp", f)
    return len(ra) - len(cu)


def main():
    c = db_app.ket_noi()
    # ---- thong tin nick
    ban = set()
    try: ban = {int(k) for k in json.load(open(os.path.join(DA, "data", "da_ban.json"), encoding="utf-8"))}
    except (OSError, ValueError): pass
    chrome = dict(c.execute("select id, chrome_version from profiles"))
    folder = dict(c.execute("select id, folder_id from profiles"))
    lich = {r[0]: r[1:] for r in c.execute("select profile_id, post_order, content_type, split_enabled, use_ai_content, time_slots, enabled from profile_schedules")}
    with open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8") as f: so_kenh = json.load(f)
    chu_de_kho = {}
    try:   # so kenh cu khong ghi chu de → xep lai bang dung ham cua kho kenh
        import chuoi_89 as ck, kho_du_lieu
        cu = {x.get("channel_id") for x in so_kenh.get("kenh_da_dung") or []}
        for k in kho_du_lieu.doc_kenh_dat():
            if k.get("cid") in cu: chu_de_kho[k["cid"]] = ck.dung_chu_de(k) or ck.m.chu_de_cua(k)
    except Exception as loi: print("  không xếp được chủ đề kênh cũ:", repr(loi)[:120])
    phan = lich_su_kenh(so_kenh, chu_de_kho)
    try:
        import phan_lo
        lo_cua = lambda p: ("TEST" if phan_lo.la_test(p) else "MANH") if p >= phan_lo.BAT_DAU_ID else "CU"
    except Exception:
        lo_cua = lambda p: "TEST" if p >= 407 and p % 10 < 6 else ("MANH" if p >= 398 else "CU")
    try:
        ab = json.load(open(os.path.join(DA, "data", "ab_nuoi.json"), encoding="utf-8"))["nhom"]
        nuoi = {int(p): "A_nuoi" for p in ab["A"]} | {int(p): "B_khong" for p in ab["B"]}
    except (OSError, ValueError, KeyError): nuoi = {}
    f_q = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)
    fl = {d["pid"]: d.get("fl") for d in jl(f_q[-1])} if f_q else {}
    newest = set()
    try: newest = {int(x) for x in json.load(open(os.path.join(DA, "data", "thi_nghiem_newest.json"), encoding="utf-8")).get("nick", [])}
    except Exception: pass

    # ---- bai dang (post_history) + video nguon (channel_videos)
    ph = collections.defaultdict(list)
    # 23/12: bai dang tu tep tai san co video_id rong → tim lai ma video goc theo ten tep (tai_truoc / clip_dai / video_hot / tai_san)
    tep_vid = {}
    for f in glob.glob(os.path.join(DA, "data", "*", "so_video.json")):
        try: d = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError): continue
        for p, q in d.items():
            if p.isdigit() and isinstance(q, dict): tep_vid.update({(int(p), os.path.basename(x["tep"])[:-4]): v for v, x in q.items() if isinstance(x, dict) and x.get("tep")})
    for p, vid, url, title, tags, src, t in c.execute("select profile_id, video_id, video_url, title, hashtags, source, posted_at from post_history where result='success'"):
        x = ts(t)
        vid = vid or tep_vid.get((p, title), "")
        if x: ph[p].append((x, vid, title, tags, src))
    for p in ph: ph[p].sort()
    dau = {p: v[0][0] for p, v in ph.items()}
    cv = {}
    for p, vid, typ, dur, vc, pub, rm in c.execute("select profile_id, video_id, video_type, duration_sec, view_count, published_at, render_mode from channel_videos"):
        cv[(p, vid)] = (typ, dur, vc, pub, rm)

    # ---- moi file do luot xem → snapshot play theo thoi diem do
    teps = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)
    vids = {}
    for f in teps:
        luc = os.path.getmtime(f)
        for d in jl(f):
            p = d.get("pid")
            if not d.get("video") or p in ban: continue
            for v in d["video"]:
                a = v.get("awemeId")
                if not a: continue
                r = vids.setdefault(a, {"pid": p, "aweme": a, "snap": []})
                r["moi"] = v; r["luc_do"] = luc
                if v.get("shadow") not in (None, ""): r["co"] = v["shadow"], v.get("shadowReason") or ""   # lan doc cong khai khong co co → giu lan co co gan nhat
                r["snap"].append((luc, v.get("play") or 0))

    # ---- chi so Studio (giu chan, nguon view) — ban soi moi nhat cua tung video
    import hieu_qua_kenh as hq
    studio = hq.studio()

    hang = []
    for a, r in vids.items():
        v, p = r["moi"], r["pid"]
        ct = v.get("createTime") or 0
        tao = dt.datetime.fromtimestamp(ct, TZ)
        tuoi_h = (r["luc_do"] - ct) / 3600
        desc = v.get("desc") or ""
        dur = round((v.get("duration") or 0) / 1000) or None
        play = v.get("play") or 0
        # ghep post_history (gan nhat <= 2 gio)
        ds = ph.get(p, []); i = bisect.bisect_left(ds, (ct,))
        gan = min((ds[j] for j in (i - 1, i) if 0 <= j < len(ds)), key=lambda x: abs(x[0] - ct), default=None)
        if gan and abs(gan[0] - ct) > 7200: gan = None
        yt = gan[1] if gan else None
        typ, ydur, yview, ypub, rm = cv.get((p, yt), (None,) * 5)
        stt = (sum(1 for x in ds if x[0] <= ct + 7200)) if ds else None
        # view o moc tuoi (lan do dau tien sau moc)
        moc = {}
        for h in (24, 48, 72):
            sau = [pl for lu, pl in sorted(r["snap"]) if (lu - ct) / 3600 >= h]
            moc[f"view_{h}h"] = sau[0] if sau else None
        e = kenh_luc(phan.get(p, []), tao.date().isoformat()); lc = lich.get(p, (None,) * 6)
        sd = studio.get((p, str(a))) or {}; ng = sd.get("nguon") or {}
        hang.append({
            "pid": p, "aweme": a, "tao": tao.isoformat(timespec="minutes"), "ngay": tao.date().isoformat(),
            "gio_vn": tao.hour, "gio_my_et": (tao.hour - 12) % 24, "thu": THU[tao.weekday()], "tuoi_video_h": round(tuoi_h, 1),
            "play": play, "like": v.get("like") or 0, "comment": v.get("comment") or 0, "share": v.get("share") or 0, "save": v.get("save") or 0,
            "tl_like": round((v.get("like") or 0) / play, 4) if play else None, "tl_share": round((v.get("share") or 0) / play, 4) if play else None,
            "tl_save": round((v.get("save") or 0) / play, 4) if play else None, "tl_comment": round((v.get("comment") or 0) / play, 4) if play else None,
            **moc,
            "trung": r["co"][0] == "yes" if "co" in r else None, "ly_do_trung": r["co"][1] if "co" in r else "",   # 30/12: None = CHUA RO, khong phai "khong trung"
            "penalty": bool(v.get("penaltyFlag")),
            "risk": bool(v.get("riskWarn")), "rieng_tu": bool(v.get("isPrivate")), "da_xoa": bool(v.get("isDelete")),
            "giay": dur, "nhom_do_dai": nhom_do_dai(dur),
            "so_chu": len(desc), "so_hashtag": desc.count("#"), "hashtag_yt": bool(YT_TAG.search(desc)), "emoji": bool(EMOJI.search(desc)),
            "cau_hoi": "?" in desc, "co_part": bool(re.search(r"\bpart\s*\d+|phần\s*\d+|\(\d+/\d+\)", desc, re.I)),
            "yt_id": yt, "yt_title": (gan[2] if gan else None), "nguon_dang": typ, "yt_giay": ydur or None, "yt_view": yview,
            "tuoi_nguon_ngay": round((ct - ts(ypub)) / 86400) if ypub and ts(ypub) else None, "render": rm, "source": gan[4] if gan else None,
            "chu_de": e.get("chu_de"), "kenh": e.get("kenh"), "kenh_sub": e.get("sub"), "lo": lo_cua(p), "chrome": str(chrome.get(p)),
            "nuoi": nuoi.get(p, "ngoai"), "post_order": lc[0], "content_type": lc[1], "chia_phan": bool(lc[2]), "ai_caption": bool(lc[3]),
            "newest_tn": p in newest, "folder": folder.get(p),
            "tuoi_nick_luc_dang": round((ct - dau[p]) / 86400) if p in dau else None, "bai_thu": stt, "fl_nick": fl.get(p),
            "st_xem_tb": sd.get("xem_tb_giay"), "st_tl_xem_tb": sd.get("ti_le_xem_tb"), "st_xem_het": sd.get("xem_het"),
            "st_giu_3s": sd.get("giu_3s"), "st_giu_giua": sd.get("giu_50pt"), "st_fy": ng.get("fy"), "st_ho_so": ng.get("ho_so"),
            "st_tim_kiem": ng.get("tim_kiem"), "st_theo_doi": ng.get("theo_doi"), "st_follow_moi": sd.get("follow_moi"),
            "st_luc": sd.get("luc"), "st_view": sd.get("view_studio"),
        })
    f_out = os.path.join(OUT, "kho_video.jsonl")
    tam = f_out + f".{os.getpid()}.tam"   # 23/12: ghi tep tam roi thay 1 lan → web khong bao gio doc phai tep dang ghi do
    with open(tam, "w", encoding="utf-8") as fo:
        for h in sorted(hang, key=lambda x: x["tao"]): fo.write(json.dumps(h, ensure_ascii=False) + "\n")
    for lan in range(60):   # Windows: tep dang bi doc thi thay loi → cho roi thu lai
        try: os.replace(tam, f_out); break
        except PermissionError:
            if lan == 59: raise
            time.sleep(0.5)
    try: ghi_kenh_da_dang(hang)
    except (OSError, ValueError) as loi: print("  so kenh da dang loi:", loi)
    n = len(hang)
    phu = {k: sum(1 for h in hang if h.get(k) not in (None, "", "?")) for k in ("yt_id", "nguon_dang", "yt_view", "giay", "chu_de", "view_24h", "view_48h", "st_xem_het")}
    print(f"KHO VIDEO: {n} video / {len({h['pid'] for h in hang})} nick, từ {len(teps)} lần đo → {f_out}")
    print("Độ phủ: " + ", ".join(f"{k} {v}/{n}" for k, v in phu.items()))
    return hang


if __name__ == "__main__":
    main()
