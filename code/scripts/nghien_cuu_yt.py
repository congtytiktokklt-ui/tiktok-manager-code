"""NGHIEN CUU CHU DE TREN YOUTUBE (14/12, nguoi dung: "nhieu chu de noi that, me va be ... tu vao ytb thu thap thong tin,
video nao noi dung nao nhieu view, luot theo doi cung luu lai de nghien cuu, co ai lam tiktok chua de lam luon").
Chi doc (YouTube + TikTok cong khai). Moi chu de -> danh sach tu khoa:
  1. Tim VIDEO ngan (<4 phut) xep theo luot xem (YouTube "sort by views") -> video top: tieu de, view, kenh.
  2. Gom kenh xuat hien nhieu + tim KENH theo tu khoa -> doc 60 Shorts moi nhat: sub, trung vi view, % >= 10k, tieu de top.
  3. Kiem TikTok: kenh do da co tai khoan TikTok chinh chu / dang lai chua (bien_the @ + tiktok_trung cua tim_link_yt)
     -> "TikTok trong" = chua ai lam (reup it bi Trung), "da co" = co nguoi lam (ghi @, follower).
  4. Kenh da nam trong lich app / may khac -> danh dau "dang dung".
Ra: data/nghien_cuu_chu_de/yt_<ma>_<ddmm>.json (+ .md bang so cho web tu hien, tab Nghien cuu > Phat hien).
    py -X utf8 scripts/nghien_cuu_yt.py noi_that me_va_be      # chay nen ~20-40 phut/chu de
    py -X utf8 scripts/nghien_cuu_yt.py --ds                   # in danh sach chu de + tu khoa
Them chu de: sua CHU_DE ben duoi (tu khoa tieng Anh, khan gia My).
"""
import collections, datetime as dt, json, os, re, statistics as stt, sys, time, urllib.parse
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import tim_link_yt as t
import chu_de_lon as C
import yt_dlp

CHU_DE = {
    "noi_that": ("Nội thất / nhà nhỏ ấm cúng", [
        "tiny camper van", "cozy van life", "van build", "camping in rain van", "tiny house tour", "tiny cabin build",
        "room makeover", "bedroom makeover", "small apartment makeover", "interior design ideas", "home decor ideas",
        "cozy room", "space saving furniture", "house renovation before after", "kitchen makeover", "cozy cabin rain",
        "tiny van camping", "car camping rain", "micro camper", "a-frame cabin", "off grid cabin", "house tour shorts",
        "rv tour", "skoolie", "tiny home build", "truck camper", "cozy home tour", "dream house tour"]),
    "me_va_be": ("Mẹ và bé", [
        "baby", "newborn baby", "funny babies", "cute baby", "mom life", "mom hacks", "parenting tips", "toddler",
        "pregnancy", "baby products", "baby care tips", "mom and baby", "dad and baby", "twins baby", "baby laughing",
        "gender reveal"]),
}
SP_VIDEO_NGAN_THEO_VIEW = "CAMSAhgB"   # YouTube loc: xep theo view + duoi 4 phut
SO_VIDEO_TIM = 40
SO_KENH_DOC = 60
OUT = os.path.join(DA, "data", "nghien_cuu_chu_de")
LON_CUA = {"noi_that": "noi that / nha nho", "me_va_be": "me va be"}   # kenh phai DUNG chu de nay (theo tieu de) moi tinh "lam duoc"
# hoat hinh / nhac thieu nhi / kenh day tre (TikTok + luat chuoi_89 cam) — me va be chi lay kenh NGUOI LON nuoi con
RE_TRE = re.compile(r"nursery rhyme|kids? songs?|rhymes|#kids\b|for kids|cartoon|preschool|cocomelon|pinkfong|learn (colou?rs|fruit|abc|numbers|shapes)|alphabet|toddler learn|baby shark|kids learn|#nurseryrhymes|youtubekids", re.I)
RE_TEN_TRE = re.compile(r"kids|nursery|rhymes|cocomelon|pinkfong|chuchu|preschool|cartoon|toy(?!ota)|bibilo|lalafun|nunutv|looloo", re.I)
RE_BAO_DAI = re.compile(r"edition|cbs|abc ?news|nbc|cnn|fox|hgtv|\bnews\b|today show|mornings|tv network|official", re.I)


def ly_do_bo(k, ma):
    """None = lam duoc ngay; khong thi ly do."""
    import loc_noi_dung
    if k.get("dang_dung"): return "dang dung"
    if k.get("tiktok") != "trong": return "TikTok da co / chua kiem"
    if not k.get("tieng_anh"): return "khong tieng Anh"
    if (k.get("view_tv") or 0) < 5000: return "view thap"
    if (k.get("so_shorts") or 0) < 30: return "it Shorts"
    if k.get("chu_de") != LON_CUA.get(ma): return f"lac chu de ({k.get('chu_de')})"
    ten = f"{k.get('handle') or ''} {k.get('ten') or ''}"
    if RE_TEN_TRE.search(ten): return "kenh thieu nhi"
    mau = k.get("mau") or [x["tieu_de"] for x in k.get("top") or []]
    if sum(bool(RE_TRE.search(x)) for x in mau) >= max(1, len(mau) // 5): return "noi dung thieu nhi"
    if RE_BAO_DAI.search(ten) or (k.get("sub") or 0) >= 5_000_000: return "bao dai / thuong hieu lon"
    l = loc_noi_dung.ly_do({"handle": k.get("handle"), "ten": k.get("ten"), "mau": mau})
    return l
DD = dt.datetime.now().strftime("%d%m")


def tim_video(key):
    t.cho_yt()
    q = urllib.parse.quote_plus(key)
    opt = {"extract_flat": True, "playlistend": SO_VIDEO_TIM, "quiet": True, "no_warnings": True, "ignoreconfig": True, "logger": t._Im()}
    es = []
    with yt_dlp.YoutubeDL(opt) as y:   # xep theo view (YouTube chi tra ~8-20) + lien quan nhat "#shorts" (40)
        es += y.extract_info(f"https://www.youtube.com/results?search_query={q}&sp={SP_VIDEO_NGAN_THEO_VIEW}&hl=en&gl=US", download=False).get("entries") or []
        es += y.extract_info(f"ytsearch{SO_VIDEO_TIM}:{key} #shorts", download=False).get("entries") or []
    return [dict(id=e.get("id"), tieu_de=e.get("title") or "", view=e.get("view_count"), giay=e.get("duration"),
                 cid=e.get("channel_id"), kenh=e.get("channel") or e.get("uploader"), handle=e.get("uploader_id"), key=key)
            for e in es if e.get("channel_id") and (e.get("duration") or 0) <= 240]


def doc_kenh(cid):
    """60 Shorts moi nhat + sub."""
    t.cho_yt()
    opt = {"extract_flat": True, "playlistend": 60, "quiet": True, "no_warnings": True, "skip_download": True, "ignoreconfig": True, "logger": t._Im()}
    try:
        with yt_dlp.YoutubeDL(opt) as y:
            d = y.extract_info(f"https://www.youtube.com/channel/{cid}/shorts", download=False)
    except yt_dlp.utils.DownloadError as e:
        s = str(e)
        if "not a bot" in s or "429" in s: t.bi_chan(s[:80]); raise
        return None
    ds = [(e.get("view_count"), e.get("title") or "") for e in (d.get("entries") or [])]
    sub = d.get("channel_follower_count")
    if sub is None:
        try:
            r = t.ss().get(f"https://www.youtube.com/channel/{cid}?hl=en&gl=US", timeout=30)
            m = re.search(r"([\d.,]+[KMB]?) subscribers", r.text); sub = t.so(m.group(1)) if m else None
        except Exception: pass
    return dict(sub=sub, handle=d.get("uploader_id"), ten=d.get("channel") or d.get("uploader"), shorts=ds)


def kiem_tiktok(handle, ten):
    """-> (trang_thai, mo_ta). 'trong' = khong thay tai khoan TikTok giong; 'da_co' = co nguoi lam."""
    for u in t.bien_the(handle, ten):
        try: co, tt = t.tiktok(u)
        except Exception as loi: return "chua_kiem", str(loi)[:60]
        if co and tt:
            ly = t.tiktok_trung(tt, handle, ten)
            if ly: return "da_co", ly
    return "trong", ""


def chay_chu_de(ma):
    ten_cd, keys = CHU_DE[ma]
    try:
        import kho_kenh; dang_dung = kho_kenh.kenh_trong_app()
    except Exception: dang_dung = set()
    print(f"== {ten_cd}: {len(keys)} tu khoa")
    video, dem_kenh = {}, collections.Counter()
    for k in keys:
        try: vs = tim_video(k)
        except Exception as loi: print("  loi tim video", k, str(loi)[:80]); time.sleep(20); continue
        for v in vs:
            video.setdefault(v["id"], v); dem_kenh[v["cid"]] += (v["view"] or 0)
        try:
            for c in t.tim_kenh(k + " shorts")[:8]: dem_kenh[c["cid"]] += 1
        except Exception as loi: print("  loi tim kenh", k, str(loi)[:80])
        print(f"  {k}: {len(vs)} video, tong kenh {len(dem_kenh)}")
    kenh = []
    for cid, _ in dem_kenh.most_common(SO_KENH_DOC):
        try: d = doc_kenh(cid)
        except Exception as loi: print("  loi doc kenh", cid, str(loi)[:60]); time.sleep(10); continue
        if not d or not d["shorts"]: continue
        vw = [v for v, _ in d["shorts"] if v is not None]
        tt = [x for _, x in d["shorts"]]
        lon, nho, tl = C.phan_loai(tt)
        anh, _ = C.tieng_anh(tt) if hasattr(C, "tieng_anh") else (True, 1)
        h = (d.get("handle") or "").lower()
        dung = h in dang_dung or f"channel/{cid}".lower() in dang_dung
        tk, tk_mo_ta = kiem_tiktok(d.get("handle"), d.get("ten"))
        top = sorted(d["shorts"], key=lambda x: -(x[0] or 0))[:3]
        kenh.append(dict(cid=cid, handle=d.get("handle"), ten=d.get("ten"), sub=d.get("sub"), so_shorts=len(d["shorts"]),
                         view_tv=int(stt.median(vw)) if vw else None, pt_10k=round(100 * sum(v >= 10000 for v in vw) / len(vw)) if vw else None,
                         chu_de=lon, ngach=nho, tieng_anh=anh, dang_dung=dung, tiktok=tk, tiktok_mo_ta=tk_mo_ta,
                         top=[{"view": v, "tieu_de": x[:90]} for v, x in top], mau=[x[:90] for x in tt[:20]],
                         link=f"https://www.youtube.com/{d['handle']}/shorts" if d.get("handle") else f"https://www.youtube.com/channel/{cid}/shorts"))
        print(f"  kenh {d.get('handle')} sub {d.get('sub')} tv {kenh[-1]['view_tv']} {lon}/{nho} TikTok:{tk} {'DANG DUNG' if dung else ''}")
    kenh.sort(key=lambda x: -(x["view_tv"] or 0))
    vids = sorted(video.values(), key=lambda v: -(v["view"] or 0))[:60]
    # ngach nao nhieu view: gom video top theo ngach (phan loai tung tieu de)
    ngach = collections.defaultdict(list)
    for v in video.values():
        l, n, _ = C.phan_loai([v["tieu_de"]], nguong=0.5)
        ngach[f"{l} › {n}" if l != "?" else "?"].append(v["view"] or 0)
    bang_ngach = sorted(({"ngach": k, "so_video": len(x), "view_tv": int(stt.median(x))} for k, x in ngach.items() if len(x) >= 3),
                        key=lambda x: -x["view_tv"])
    for k in kenh: k["ly_do_bo"] = ly_do_bo(k, ma)
    tot = [k for k in kenh if not k["ly_do_bo"]]
    ra = dict(ma=ma, chu_de=ten_cd, luc=time.strftime("%Y-%m-%d %H:%M"), tu_khoa=keys, so_video=len(video), so_kenh=len(kenh),
              ngach=bang_ngach, video_top=vids, kenh=kenh, kenh_lam_duoc=[k["cid"] for k in tot])
    os.makedirs(OUT, exist_ok=True)
    json.dump(ra, open(os.path.join(OUT, f"yt_{ma}_{DD}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    ghi_md(ra, tot)
    print(f"XONG {ten_cd}: {len(video)} video, {len(kenh)} kenh, {len(tot)} kenh lam duoc ngay (TikTok trong, >=5k view TV, >=30 Shorts)")
    return ra


def so(x):
    if x is None: return "?"
    return f"{x / 1e6:.1f}M" if x >= 1e6 else f"{x / 1e3:.0f}k" if x >= 1e3 else str(x)


def ghi_md(ra, tot):
    """Bang so may tu sinh (khong phai bao cao AI) — web tab Nghien cuu tu hien."""
    L = [f"# YouTube: {ra['chu_de']} — {len(tot)} kênh làm được ngay ({ra['luc']})", "",
         f"{ra['so_video']} video ngắn top view · {ra['so_kenh']} kênh đã đọc · từ khoá: {', '.join(ra['tu_khoa'])}", "",
         "## Kênh làm được ngay (TikTok chưa ai làm, ≥5k view trung vị, ≥30 Shorts, tiếng Anh, chưa dùng)", "",
         "| Kênh | Sub | View TV | ≥10k | Ngách | Video top |", "|---|---|---|---|---|---|"]
    for k in tot:
        L.append(f"| [{k['handle'] or k['ten']}]({k['link']}) | {so(k['sub'])} | {so(k['view_tv'])} | {k['pt_10k']}% | {k['ngach']} | {so(k['top'][0]['view'])} {k['top'][0]['tieu_de'][:50]} |")
    L += ["", "## Ngách nào nhiều view (video top tìm được)", "", "| Ngách | Số video | View trung vị |", "|---|---|---|"]
    L += [f"| {n['ngach']} | {n['so_video']} | {so(n['view_tv'])} |" for n in ra["ngach"][:15]]
    L += ["", "## Tất cả kênh đã đọc", "", "| Kênh | Sub | View TV | Chủ đề | TikTok | Lý do bỏ |", "|---|---|---|---|---|---|"]
    L += [f"| [{k['handle'] or k['ten']}]({k['link']}) | {so(k['sub'])} | {so(k['view_tv'])} | {k['chu_de']} › {k['ngach']} | {k['tiktok']} {k['tiktok_mo_ta'][:40]} | {k.get('ly_do_bo') or ''} |" for k in ra["kenh"]]
    L += ["", "## 20 video ngắn nhiều view nhất", ""]
    L += [f"- {so(v['view'])} · {v['tieu_de'][:80]} · {v['kenh']}" for v in ra["video_top"][:20]]
    open(os.path.join(OUT, f"yt_{ra['ma']}_{DD}.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or "--ds" in a:
        for m, (ten, ks) in CHU_DE.items(): print(m, "-", ten, ":", ", ".join(ks))
        sys.exit()
    for m in a:
        if m not in CHU_DE: print("khong co chu de", m); continue
        chay_chu_de(m)
