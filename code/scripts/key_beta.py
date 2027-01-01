# -*- coding: utf-8 -*-
"""KEY CHO VIDEO TREN 1 PHUT (25/12/2026, nguoi dung: "tap trung ki nghien cuu key va test key, tham khao doi thu va du lieu Au My").
Nguoi dung TU LAM video; may lo: tim key, soi doi thu that tren TikTok, theo doi hang ngay, cham bai test. Chi doc. AI: chi buoc viet cach lam (Gemini, toi da 3 key/ngay).

    py -X utf8 scripts/key_beta.py quet [--chi ma1,ma2]     # soi TikTok moi key + kenh doi thu + tinh lai (task moi sang)
    py -X utf8 scripts/key_beta.py tinh                     # chi tinh lai tu so da co
    py -X utf8 scripts/key_beta.py cach [ma1,ma2]           # Gemini xem video dang no roi viet cach lam (quet tu goi 3 key/ngay)
    py -X utf8 scripts/key_beta.py nha                      # so bai 60-180 giay cua may nay theo key (in JSON)
    py -X utf8 scripts/key_beta.py them "ten tieng Viet" "tu tim tieng Anh" [hashtag]
    py -X utf8 scripts/key_beta.py test <ma key> <pid> [--ngay 2026-12-26]   # nick nay bat dau test key (chi ghi so, khong dung vao app)
    py -X utf8 scripts/key_beta.py bo-test <ma key> <pid>

Nguon: o tim NGUOI DUNG TikTok → 30 bai gan nhat cua tung kenh (yt-dlp, khong dang nhap, khong dung proxy nick) + YouTube Data API vung My.
Cham theo bai dai THUONG NGAY cua doi thu (trung vi), khong theo video no: video no luon dep hon thuc te.
Nuoc: TikTok khong cho biet, chi biet ngon ngu tai khoan → bo kenh khong dung tieng Au My; van co the lot kenh tieng Anh o nuoc khac.
"""
from __future__ import annotations

from contextlib import contextmanager
import threading
import collections, datetime as dt, json, os, re, statistics as stt, sys, time, urllib.parse

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
KHO = os.path.join(DA, "data", "key_beta")
KEY, KQ, TEST, KENH, SOI, GIONG = (os.path.join(KHO, x) for x in ("key.json", "ket_qua.json", "test.json", "kenh.json", "soi.json", "giong.json"))
CACH = os.path.join(KHO, "cong_thuc.json")
# 25/12 nguoi dung che kho hieu: tach key dung duoc tren may tinh (tu lieu, clip + giong doc) voi key phai co canh quay that
TAI_MAY = {"chuyen_ww2", "vu_khi_la", "doi_linh", "bi_an", "tham_hoa", "bien_sau", "meo_xep_hang", "cuu_ho"}
NGON = {"en", "de", "fr", "es", "it", "nl", "sv", "da", "no", "nb", "fi", "pl"}     # ngon ngu tai khoan = dau vet Au My (TikTok khong cho biet nuoc)
NHO_FL, NO_VIEW, DAT_VIEW = 100_000, 100_000, 10_000     # kenh nho, bai no, bai dai thuong ngay cua doi thu coi la khoe
SO_KENH = 10                                             # kenh doi thu mo ra xem moi key
MAC_DINH = [   # ma, nhom, ten, tu tim, hashtag, mau tieu de bai nha minh
 ("do_go_cu", "Chế, sửa đồ", "Tân trang bàn ghế cũ", "furniture flip", "furnitureflip", r"furniture|dresser|thrift flip"),
 ("han_phe_lieu", "Chế, sửa đồ", "Hàn đồ từ sắt phế liệu", "scrap metal welding project", "weldingproject", r"weld|scrap"),
 ("go_gi", "Chế, sửa đồ", "Phục chế dụng cụ rỉ sét", "rusty tool restoration", "toolrestoration", r"rust|restor"),
 ("giay_cu", "Chế, sửa đồ", "Phục chế giày cũ", "shoe restoration", "shoerestoration", r"shoe|sneaker|boot"),
 ("do_bo_di", "Chế, sửa đồ", "Biến đồ bỏ đi thành đồ dùng", "trash to treasure diy", "trashtotreasure", r"turn(ed|s|ing)? .*into|recycl|instead of buying"),
 ("giat_tham", "Dọn, làm sạch", "Giặt thảm siêu bẩn", "dirty rug cleaning", "rugcleaning", r"carpet|\brugs?\b"),
 ("xit_rua", "Dọn, làm sạch", "Xịt rửa sân, tường", "pressure washing satisfying", "pressurewashing", r"pressure wash|power ?wash"),
 ("don_nha", "Dọn, làm sạch", "Dọn nhà bừa bộn miễn phí", "cleaning hoarder house for free", "extremecleaning", r"clean.*(house|room|home)|hoard"),
 ("cat_co", "Dọn, làm sạch", "Cắt cỏ sân bỏ hoang", "overgrown yard mowing free", "overgrownyard", r"lawn|mow|overgrown|yard"),
 ("rua_xe", "Dọn, làm sạch", "Dọn nội thất xe bẩn", "disaster car detailing", "cardetailing", r"detail(ing)?\b"),
 ("chuyen_ww2", "Lịch sử, lính", "Chuyện lạ Thế chiến 2", "ww2 story", "ww2stories", r"ww2|wwii|world war|1944|patton"),
 ("vu_khi_la", "Lịch sử, lính", "Vũ khí kỳ lạ", "weird ww2 weapons", "ww2weapons", r"weapon|\btanks?\b|rifle|\bguns?\b"),
 ("doi_linh", "Lịch sử, lính", "Đời lính Mỹ", "military life stories", "militarystories", r"marine|army|soldier|veteran|navy seal"),
 ("bi_an", "Kể chuyện", "Vụ bí ẩn chưa lời giải", "unsolved mystery story", "unsolvedmysteries", r"myster|unsolved"),
 ("tham_hoa", "Kể chuyện", "Tai nạn, sai lầm kỹ thuật", "engineering disaster explained", "engineeringdisaster", r"disaster|collaps"),
 ("bien_sau", "Kể chuyện", "Chuyện biển sâu", "deep sea facts story", "deepsea", r"deep sea|ocean"),
 ("tho_dien_cao", "Thợ, công trường", "Thợ điện đường dây", "lineman work", "lineman", r"lineman|power ?line|high voltage"),
 ("tho_dien", "Thợ, công trường", "Mẹo thợ điện", "electrician tips", "electriciantips", r"electric"),
 ("xay_gach", "Thợ, công trường", "Xây gạch, đổ bê tông", "concrete work satisfying", "concretework", r"concrete|brick|plaster|drywall"),
 ("xay_nha", "Thợ, công trường", "Dựng nhà từ đầu đến cuối", "house build start to finish", "homebuild", r"house|construction|roof|cabin"),
 ("meo_xep_hang", "Động vật", "Xếp hạng mèo hài", "ranking funny cats", "funnycats", r"\bcats?\b|kitten"),
 ("mong_ngua", "Động vật", "Làm sạch móng ngựa, bò", "hoof trimming", "hooftrimming", r"hoof|farrier"),
 ("cuu_ho", "Động vật", "Cứu động vật", "animal rescue story", "animalrescue", r"rescu|stray"),
 ("xe_cam_trai", "Cắm trại, sinh tồn", "Biến xe van thành nhà", "van conversion build", "vanconversion", r"camper|van ?life|tiny van"),
 ("xe_mua", "Cắm trại, sinh tồn", "Ngủ trong xe lúc mưa tuyết", "car camping heavy rain", "carcamping", r"camping"),
 ("dung_lan", "Cắm trại, sinh tồn", "Dựng lán trong rừng", "bushcraft shelter build", "bushcraft", r"bushcraft|shelter|surviv"),
]

TU_THEM = {'do_go_cu': ['furniture makeover', 'upcycled furniture'],
 'han_phe_lieu': ['welder fabrication', 'metal art welding'],
 'go_gi': ['restoration asmr', 'tool restoration'],
 'giay_cu': ['cobbler shoe repair', 'sneaker restoration'],
 'do_bo_di': ['upcycling diy', 'recycle craft'],
 'giat_tham': ['carpet cleaning asmr', 'rug wash'],
 'xit_rua': ['power washing', 'soft wash exterior cleaning'],
 'don_nha': ['cleaning motivation deep clean', 'extreme house cleaning'],
 'cat_co': ['lawn care mowing', 'free lawn mowing'],
 'rua_xe': ['auto detailing', 'car interior cleaning asmr'],
 'chuyen_ww2': ['war history stories', 'world war 2 facts'],
 'vu_khi_la': ['military history facts', 'tank history'],
 'doi_linh': ['veteran stories', 'army stories'],
 'bi_an': ['mystery stories', 'dark history stories'],
 'tham_hoa': ['engineering explained', 'disaster stories'],
 'bien_sau': ['ocean facts', 'ocean mysteries'],
 'tho_dien_cao': ['powerline worker', 'linelife'],
 'tho_dien': ['electrician life', 'electrical work'],
 'xay_gach': ['bricklayer', 'concrete contractor'],
 'xay_nha': ['home builder construction', 'custom home build'],
 'meo_xep_hang': ['funny cat videos', 'cat memes'],
 'mong_ngua': ['farrier', 'hoof gp'],
 'cuu_ho': ['dog rescue stories', 'wildlife rescue'],
 'xe_cam_trai': ['camper van build', 'van life build'],
 'xe_mua': ['solo car camping', 'camping in the rain asmr'],
 'dung_lan': ['bushcraft camp', 'survival skills outdoors']}


def doc(p, mac):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return mac


def ghi(p, d):
    os.makedirs(KHO, exist_ok=True); tam = f"{p}.{os.getpid()}.tmp"
    with open(tam, "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, p)


def ds_key() -> list[dict]:
    them = doc(KEY, [])
    giong = doc(GIONG, {})   # {ma: [@kenh]} kenh doi thu tim bang tay / tim web, luon doc
    return [dict(x, them=TU_THEM.get(x["ma"], []), giong=giong.get(x["ma"], [])) for x in [dict(zip(("ma", "nhom", "ten", "q", "tag", "mau"), x)) for x in MAC_DINH] + them]


# ---------- doc TikTok + YouTube ----------
def _so_dai(c: dict | None) -> int:
    """So bai 60-180 giay trong 120 ngay cua kenh."""
    return sum(60 <= x[1] <= 180 and time.time() - x[3] <= 120 * 86400 for x in (c or {}).get("bai") or [])


def tim_doi_thu(keys: list[dict], kenh: dict) -> dict[str, list[dict]]:
    """Moi key: o tim nguoi dung TikTok (2 tu tim) → kenh 2.000 follow tro len, khong tich xanh, kem ngon ngu tai khoan (nho lai).
    25/12: o tim VIDEO va trang hashtag bi TikTok tra rong cho may → khong dung, khong lach."""
    import kiem_tich_xanh as kx
    from playwright.sync_api import sync_playwright
    kq, hong, soi = {}, 0, doc(SOI, {})
    with sync_playwright() as p:
        tt = kx.TikTok(p)
        try:
            for i, k in enumerate(keys):
                gom = {u: {"u": u, "fl": (kenh.get(u) or {}).get("fl")} for u in k["giong"]}
                for q in dict.fromkeys([k["q"], k["tag"], *k.get("them", [])]):
                    try:
                        for x in tt.tim(q):
                            if x["u"] and (x["follower"] or 0) >= 2000 and not x["xanh"]: gom[x["u"]] = {"u": x["u"], "fl": x["follower"]}
                        hong = 0
                    except Exception as e:
                        hong += 1; print(f"  tim '{q}': {type(e).__name__}")
                        if hong >= 4: raise SystemExit("TikTok khong tra ket qua 4 lan lien → dung, giu so cu, lan sau chay lai")
                    time.sleep(1.5)
                # Giu doi thu con dang dang bai dai (toi da 15), bo kenh da doc ma khong dang bai dai, them SO_KENH kenh moi → moi ngay day them
                cu = [u for u in (soi.get(k["ma"]) or {}).get("us", []) if _so_dai(kenh.get(u)) >= 3][:15]
                gom = {**{u: {"u": u, "fl": kenh[u].get("fl")} for u in cu}, **gom}
                chet = {u for u in gom if (kenh.get(u) or {}).get("bai") and time.time() - kenh[u]["luc"] < 14 * 86400 and _so_dai(kenh[u]) < 3}
                moi = sorted((x for u, x in gom.items() if u not in cu and u not in chet), key=lambda x: (x["u"] not in k["giong"], (x["fl"] or 0) >= 1_000_000, (x["fl"] or 0) < 5000, x["fl"] or 0))
                chon = [gom[u] for u in cu] + moi[:SO_KENH + len(k["giong"])]
                for x in chon:
                    nho = kenh.setdefault(x["u"], {})
                    if "ngon" not in nho or x["fl"] is None:
                        try:
                            tt.pg.goto(f"https://www.tiktok.com/@{x['u']}?lang=en", wait_until="domcontentloaded", timeout=30000)
                            tt.pg.wait_for_selector("#__UNIVERSAL_DATA_FOR_REHYDRATION__", state="attached", timeout=15000)
                            d = json.loads(tt.pg.inner_html("#__UNIVERSAL_DATA_FOR_REHYDRATION__"))["__DEFAULT_SCOPE__"].get("webapp.user-detail", {})
                            nho["ngon"] = ((d.get("userInfo") or {}).get("user") or {}).get("language") or ""
                            x["fl"] = ((d.get("userInfo") or {}).get("stats") or {}).get("followerCount") or x["fl"]
                        except Exception: pass
                        time.sleep(.7)
                    nho["fl"] = x["fl"] or nho.get("fl")
                kq[k["ma"]] = [x["u"] for x in chon]; print(f"[{i + 1}/{len(keys)}] {k['ma']}: thay {len(gom)}, chon {len(chon)}")
        finally:
            if tt.b: tt.b.close()
    return kq


def soi_youtube(keys: list[dict]) -> dict[str, dict]:
    """YouTube Data API: video 60-180 giay, 45 ngay qua, vung My, tieu de tieng Anh, xep theo view. 102 luot/key."""
    import chu_de_lon as cdl, gemini_youtube as g, luot_youtube as ly
    ra = {}; tu = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=45)).strftime("%Y-%m-%dT00:00:00Z")
    for k in keys:
        if g.yt_quota_con()["con"] < ly.CHUA_LUOT_API: print("YouTube: giu luot cho viec dem, key con lai de hom sau"); break
        d = g._yt_get("search", {"part": "id", "q": k["q"], "type": "video", "videoDuration": "short", "order": "viewCount", "publishedAfter": tu,
                                 "regionCode": "US", "relevanceLanguage": "en", "maxResults": 50}, cost=100)
        if d is None: continue
        ma = [x["id"]["videoId"] for x in d.get("items") or [] if (x.get("id") or {}).get("videoId")]
        vs = [v for v in (ly.chi_tiet(ma) if ma else []) if 60 <= v["giay"] <= 180 and cdl.tieng_anh([v["title"]])[0]]
        ch = g._yt_get("channels", {"part": "statistics", "id": ",".join(dict.fromkeys(v["cid"] for v in vs))}, cost=1) if vs else {}
        sub = {c["id"]: int((c.get("statistics") or {}).get("subscriberCount") or 0) for c in (ch or {}).get("items", [])}
        ra[k["ma"]] = dict(ngay=dt.date.today().isoformat(), video=[dict(id=v["id"], ten=v["title"][:90], kenh=v["kenh"], cid=v["cid"], view=v["view"], giay=v["giay"], sub=sub.get(v["cid"])) for v in vs])
    return ra


def doc_kenh(u: str) -> list | None:
    """30 bai gan nhat cua kenh: [ma, giay, view, luc dang]."""
    import yt_dlp
    try:
        with yt_dlp.YoutubeDL({"extract_flat": True, "playlistend": 30, "quiet": True, "no_warnings": True, "ignoreconfig": True, "logger": _Im()}) as y:
            d = y.extract_info(f"https://www.tiktok.com/@{u}", download=False)
        return [[e.get("id"), int(e.get("duration") or 0), e.get("view_count") or 0, e.get("timestamp") or 0, re.sub(r"\s*#\S+", "", e.get("title") or "")[:90], re.findall(r"#(\w{3,30})", e.get("description") or e.get("title") or "")[:8]] for e in d.get("entries") or []]
    except Exception: return None


class _Im:
    def debug(self, m): pass
    warning = error = info = debug


# ---------- so nha minh ----------
def nha(keys=None) -> dict:
    """{ma: [[pid, so bai, view trung vi, view cao nhat]...]} bai 60-180 giay, da >=48 gio, nick co tu 3 bai. '*' = moi bai dai."""
    keys = keys or ds_key(); mau = {k["ma"]: re.compile(k["mau"], re.I) for k in keys if k.get("mau")}
    gom = collections.defaultdict(lambda: collections.defaultdict(dict))
    with open(os.path.join(DA, "data", "kho_video", "kho_video.jsonl"), encoding="utf-8") as f:
        for l in f:
            try: r = json.loads(l)
            except ValueError: continue
            if not 60 <= (r.get("giay") or 0) <= 180 or (r.get("tuoi_video_h") or 0) < 48 or (r.get("tuoi_nick_luc_dang") or 0) < 0: continue
            chu = r.get("yt_title") or ""
            for m in ["*", *(m for m, x in mau.items() if x.search(chu))]: gom[m][r["pid"]][r["aweme"]] = r.get("play") or 0
    return {m: [[p, len(v), int(stt.median(v.values())), max(v.values())] for p, v in d.items() if len(v) >= 3] for m, d in gom.items()}


# ---------- tinh ----------
def _tom_key(k: dict, us: list[str], kenh: dict, yt: dict, nha_ds: list) -> dict:
    gio = time.time(); dt_, no, bo_ngon = [], [], 0
    for u in us:
        c = kenh.get(u) or {}
        if not c.get("bai"): continue
        if c.get("ngon") and c["ngon"].split("-")[0] not in NGON: bo_ngon += 1; continue
        cu = [x for x in c["bai"] if 2 * 86400 < gio - x[3] <= 120 * 86400]
        d, n = [x[2] for x in cu if 60 <= x[1] <= 180], [x[2] for x in cu if 0 < x[1] < 60]
        no += [(u, c.get("fl") or 0, x) for x in cu if 60 <= x[1] <= 180 and x[2] >= NO_VIEW]
        dt_.append(dict(u=u, fl=c.get("fl"), ngon=c.get("ngon") or "", bai=len(d), tv_dai=int(stt.median(d)) if len(d) >= 3 else None, tv_ngan=int(stt.median(n)) if len(n) >= 3 else None,
                        tuan=round(sum(gio - x[3] <= 28 * 86400 for x in c["bai"]) / 4, 1), them=_them_ngay(c)))
    du = [x for x in dt_ if x["tv_dai"] is not None]; khoe = [x for x in du if x["tv_dai"] >= DAT_VIEW]
    hai = [x for x in du if x["tv_ngan"] is not None]
    nho = {u for u, fl, _ in no if fl < NHO_FL}
    vyt = (yt or {}).get("video"); yno = [v for v in vyt or [] if v["view"] >= NO_VIEW and v["sub"] is not None and v["sub"] < NHO_FL]; ynho = len({v["cid"] for v in yno})
    nha_dat = [x for x in nha_ds if x[2] >= 1000]
    # Diem 100: bai dai THUONG NGAY cua doi thu khoe (40) + kenh TikTok nho co bai dai no (20) + kenh YouTube nho co bai dai no (15) + nha minh dang da dat (25).
    # Thieu muc nao thi chia lai theo muc con lai va ghi ro thieu.
    phan = [("đối thủ TikTok", 40, len(khoe) / len(du) if len(du) >= 4 else None), ("đối thủ TikTok", 20, min(1, len(nho) / 4) if len(du) >= 4 else None),
            ("YouTube Mỹ", 15, min(1, ynho / 6) if vyt is not None else None), ("số nhà mình", 25, min(1, len(nha_dat) / len(nha_ds) / .4) if len(nha_ds) >= 5 else None)]
    co = [(a, b) for _, a, b in phan if b is not None]; diem = round(100 * sum(a * b for a, b in co) / sum(a for a, _ in co)) if co else 0
    muc = "chua" if len(du) < 4 else "test" if diem >= 50 and len(khoe) >= 2 else "doi" if diem >= 30 else "bo"
    tag = collections.Counter(t.lower() for u, _, x in no for t in set(x[5] if len(x) > 5 else []) if not re.match(r"(fy|foryou|viral|trend|tiktok|capcut)", t, re.I))
    return dict(ma=k["ma"], nhom=k["nhom"], ten=k["ten"], q=k["q"], tag0=k["tag"], diem=diem, muc=muc, doc=len(dt_), bo_ngon=bo_ngon, du=len(du), khoe=len(khoe), kenh_nho=len(nho), yt_nho=ynho, yt_co=vyt is not None,
                dai_hon=sum(x["tv_dai"] > x["tv_ngan"] for x in hai), so_hai=len(hai), giay_no=int(stt.median([x[1] for *_, x in no])) if no else None,
                nha=len(nha_ds), nha_dat=len(nha_dat), thieu=list(dict.fromkeys(t for t, _, b in phan if b is None)),
                doi_thu=sorted(du, key=lambda x: (-(x["tv_dai"] >= DAT_VIEW), (x["fl"] or 0) >= NHO_FL, -x["tv_dai"]))[:5], tag=[t for t, _ in tag.most_common(5)],
                mau=[dict(u=u, id=x[0], view=x[2], giay=x[1], fl=fl, ngay=max(1, int((gio - x[3]) / 86400)), chu=x[4]) for u, fl, x in sorted(no, key=lambda y: (y[1] >= NHO_FL, -y[2][2]))[:4]],
                mau_yt=[{a: v[a] for a in ("id", "ten", "kenh", "view", "giay", "sub")} for v in sorted(yno, key=lambda v: -v["view"])[:3]])


def _them_ngay(k: dict) -> int | None:
    """View tang them moi ngay cua cac bai dai, tinh giua 2 lan doc gan nhat (bai co mat ca 2 lan)."""
    c = k.get("cu")
    if not c or k["luc"] - c["luc"] < 12 * 3600: return None
    truoc = {x[0]: x[2] for x in c["bai"]}; them = [x[2] - truoc[x[0]] for x in k["bai"] if x[0] in truoc and 60 <= x[1] <= 180]
    return int(sum(them) / ((k["luc"] - c["luc"]) / 86400)) if them else None


def viet_cach(ma_ds: list[str] | None = None, toi_da: int = 3) -> None:
    """Gemini XEM THAT 2 video dai dang no cua key roi viet cach lam tung buoc. Lam lai sau 14 ngay, toi da `toi_da` key/luot (~3 luot Gemini/key)."""
    import chu_de_lon as cdl, gemini_youtube as g, luot_youtube as ly
    kq, soi, cu = doc(KQ, {}), doc(SOI, {}), doc(CACH, {}); hom = dt.date.today()
    ds = [x for x in kq.get("key", []) if (x["ma"] in ma_ds if ma_ds else x["muc"] in ("test", "doi"))]
    ds.sort(key=lambda x: (x["ma"] not in TAI_MAY, -x["diem"]))
    ds = [x for x in ds if ma_ds or not cu.get(x["ma"]) or (hom - dt.date.fromisoformat(cu[x["ma"]]["ngay"])).days >= 14][:toi_da]
    for x in ds:
        yt = sorted(((soi.get(x["ma"]) or {}).get("yt") or {}).get("video") or [], key=lambda v: ((v["sub"] or 9e9) >= NHO_FL, -v["view"])); thay = []
        for v in [v for v in yt if v["view"] >= 50000][:5]:   # duoi 50.000 xem thi khong dang hoc theo
            r = ly.xem({"id": v["id"], "title": v["ten"], "view": v["view"], "giay": v["giay"]},
                       "Có đúng chủ đề này không (bắt đầu câu trả lời bằng ĐÚNG hoặc SAI)? Kể từng đoạn theo giây: hình gì, lời đọc hay chữ gì, vì sao không lướt qua. Cảnh lấy từ đâu: tự quay, tư liệu cũ, clip người khác, hoạt hình hay AI?", x["ten"])
            if r.get("loi") or re.match(r"\W*sai", str(r.get("tra_loi") or ""), re.I): continue
            thay.append((v, r))
            if len(thay) == 2: break
        if not thay: print(x["ma"], "khong co video dung de xem"); continue
        cau = ("A Vietnamese beginner edits videos on a computer for US TikTok (61-180 seconds, needs own voiceover, ranking or story to count as original). Topic: " + json.dumps(x["ten"], ensure_ascii=False)
               + "\nWINNING VIDEOS REALLY WATCHED: " + json.dumps([{"ten": v["ten"], "xem": v["view"], "giay": v["giay"], **{k: r.get(k) for k in ("thay_gi", "mo_dau", "vi_sao_giu_nguoi", "kieu", "tra_loi")}} for v, r in thay], ensure_ascii=False)[:9000]
               + "\nWrite how to make ONE such video, only from what those videos show. Plain everyday Vietnamese a non-expert understands, no English jargon (no hook, POV, ASMR, retention). Short sentences. Concrete, not generic. "
                 "Never claim what TikTok rules or pays. Never tell him to take other people's clips from the web as is: say film it yourself, public archives, licensed stock, or ask the owner. "
                 'Return ONLY JSON: {"mot_cau":"what the video is, max 18 words","mo_dau":"what to show and say in the first 3 seconds, with one example line","cac_buoc":["3 to 5 steps in order, each max 25 words, with seconds"],'
                 '"lay_canh":"where the footage comes from legally and what to add so it is his own work, max 35 words","tieu_de":["2 short English titles"],"can_tranh":"one main mistake or risk, max 25 words"}')
        try: r, tl, _ = g.gemini_goi([{"text": cau}], viec="luot_ket")
        except SystemExit as e:   # 01/01: chot de danh han muc tuan (antigravity.hoi) → hoan buoc nay, so soi da luu roi; loi khac van bao do
            import antigravity as ag
            con = ag.han()
            if con is None or con >= ag.HAN_TOI_THIEU: raise
            print("HOAN viet cach lam, lan sau lam tiep:", e); return
        if not isinstance(r, dict) or not r.get("mot_cau") or not isinstance(r.get("cac_buoc"), list): print(x["ma"], "Gemini khong viet duoc:", str(tl)[:120]); continue
        chu = lambda t, n=260: re.sub(r"\s+", " ", str(t or "")).strip()[:n]
        cu = doc(CACH, {}); cu[x["ma"]] = {"ngay": hom.isoformat(), "mot_cau": chu(r["mot_cau"]), "mo_dau": chu(r.get("mo_dau"), 320), "cac_buoc": [chu(t) for t in r["cac_buoc"] if str(t).strip()][:5], "lay_canh": chu(r.get("lay_canh"), 320),
            "tieu_de": [chu(t, 90) for t in (r.get("tieu_de") or []) if isinstance(t, str)][:2], "can_tranh": chu(r.get("can_tranh")), "xem": [{"id": v["id"], "ten": v["ten"], "view": v["view"], "giay": v["giay"]} for v, _ in thay]}
        ghi(CACH, cu); print("da viet cach lam:", x["ma"], len(thay), "video")


def cham_test(keys: list[dict]) -> list[dict]:
    """Bai 60-180 giay cua nick test, dang tu ngay bat dau. Du 8 bai qua 48 gio moi ket luan."""
    import glob
    ds = doc(TEST, []); ten = {k["ma"]: k["ten"] for k in keys}
    if not ds: return []
    pids = {x["pid"] for x in ds}; moi = {}
    for p in sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9][0-9][0-9][0-9].jsonl")), key=os.path.getmtime):
        with open(p, encoding="utf-8") as f:
            for l in f:
                try: r = json.loads(l)
                except ValueError: continue
                if r.get("pid") in pids and r.get("ok"):
                    for v in r.get("video") or []: moi[(r["pid"], str(v.get("awemeId")))] = v
    ra = []
    for x in ds:
        tu = dt.datetime.fromisoformat(x["ngay"]).timestamp()
        b = [v for (p, _), v in moi.items() if p == x["pid"] and (v.get("createTime") or 0) >= tu and not v.get("isDelete")]
        dai = [v for v in b if 60 <= (v.get("duration") or 0) / 1000 <= 180]; du = [v.get("play") or 0 for v in dai if time.time() - v["createTime"] >= 48 * 3600]
        tv = int(stt.median(du)) if du else None; to = sum(v >= 10000 for v in du)
        kl = "dang" if len(du) < 8 else "dat" if tv >= 1000 or to >= 2 else "truot" if tv < 300 else "them"
        ra.append(dict(ma=x["ma"], ten=ten.get(x["ma"]) or x.get("ten") or x["ma"], pid=x["pid"], ngay=x["ngay"], bai=len(b), dai=len(dai), du=len(du), tv=tv, cao=max(du) if du else None, to=to, kl=kl))
    return ra


def _nha_ca_cum(keys) -> tuple[dict, list[str]]:
    """Gop so nha minh hai may. May kia khong tra loi thi ghi thieu, khong coi la 0."""
    import cum, may_kia
    ra, thieu = nha(keys), []
    for m in cum.ds_may():
        try:
            _, chu = may_kia.chay(m["ma"], "py -X utf8 scripts/key_beta.py nha", 120)
            d = json.loads(next(l for l in chu.splitlines() if l.startswith("{")))
            for k, v in d.items(): ra.setdefault(k, []).extend([f"{m['ma']}-{x[0]}", *x[1:]] for x in v)
        except (Exception, SystemExit) as e: thieu.append(m["ma"]); print(f"chua lay duoc so {m.get('ma')}: {type(e).__name__}")
    return ra, thieu


def tinh(tim: dict | None = None, yt: dict | None = None) -> dict:
    keys = ds_key(); cu = doc(KQ, {}); soi, kenh = doc(SOI, {}), doc(KENH, {}); ngay = dt.date.today().isoformat()
    for m, us in (tim or {}).items(): soi.setdefault(m, {}).update(ngay=ngay, us=us)
    for m, y in (yt or {}).items(): soi.setdefault(m, {})["yt"] = y
    if tim or yt: ghi(SOI, soi)
    nm, thieu = _nha_ca_cum(keys); tat = nm.get("*", []); nen = sum(x[2] >= 1000 for x in tat) / max(1, len(tat))
    ds = [dict(_tom_key(k, soi[k["ma"]]["us"], kenh, soi[k["ma"]].get("yt"), nm.get(k["ma"], [])), ngay=soi[k["ma"]]["ngay"]) for k in keys if (soi.get(k["ma"]) or {}).get("us")]
    su = cu.get("lich_su", {})
    for x in ds: su.setdefault(x["ma"], {})[x["ngay"]] = [x["diem"], x["khoe"], x["du"], x["kenh_nho"], x["yt_nho"]]; su[x["ma"]] = dict(sorted(su[x["ma"]].items())[-90:])
    for x in ds:
        truoc = [v[0] for n, v in sorted(su[x["ma"]].items()) if n < x["ngay"]]; x["truoc"] = truoc[-7] if len(truoc) >= 7 else truoc[0] if truoc else None
    kq = dict(luc=dt.datetime.now().strftime("%Y-%m-%d %H:%M"), key=sorted(ds, key=lambda x: (x["muc"] == "chua", -x["diem"])), chua_soi=[k["ten"] for k in keys if not (soi.get(k["ma"]) or {}).get("us")],
              nen=round(100 * nen), nick_dai=len(tat), thieu_may=thieu, lich_su=su)
    ghi(KQ, kq); return kq


def quet(chi: list[str] | None = None) -> None:
    """Chia dot 7 key, xong dot nao luu dot do (key lau chua soi di truoc) → dut giua chung khong mat het."""
    soi = doc(SOI, {}); keys = sorted((k for k in ds_key() if not chi or k["ma"] in chi), key=lambda k: (soi.get(k["ma"]) or {}).get("ngay", ""))
    han = {k["ma"] for i, k in enumerate(sorted(keys, key=lambda k: ((soi.get(k["ma"]) or {}).get("yt") or {}).get("ngay", ""))) if i < 9 or not (soi.get(k["ma"]) or {}).get("yt")}
    for i in range(0, len(keys), 7): _quet_dot(keys[i:i + 7], han)
    if not chi: viet_cach()


def _quet_dot(keys: list[dict], han: set) -> None:
    import concurrent.futures as cf
    kenh = doc(KENH, {}); gio = time.time()
    tim = tim_doi_thu(keys, kenh)
    # kenh con doc trong 12 gio thi thoi; kenh khong noi tieng Au My thi khong doc
    chon = [u for u in dict.fromkeys(u for us in tim.values() for u in us) if gio - kenh[u].get("luc", 0) > 12 * 3600 and (kenh[u].get("ngon") or "en").split("-")[0] in NGON]
    duoc = 0
    with cf.ThreadPoolExecutor(3) as nhom:
        for u, b in zip(chon, nhom.map(doc_kenh, chon)):
            if not b: continue
            duoc += 1; c = kenh[u]
            if c.get("bai"): c["cu"] = {"luc": c["luc"], "bai": c["bai"]}
            c.update(luc=time.time(), bai=b)
    ghi(KENH, {u: k for u, k in kenh.items() if gio - k.get("luc", gio) < 45 * 86400}); print(f"kenh doi thu: doc {duoc}/{len(chon)}")
    # YouTube ton 102 luot/key → moi ngay 9 key cu nhat, key chua co lan nao thi doc ngay
    in_ra(tinh(tim, soi_youtube([k for k in keys if k["ma"] in han])))


def in_ra(kq: dict) -> None:
    print(f"nen nha minh: {kq['nen']}% nick co bai dai thuong tu 1.000 xem ({kq['nick_dai']} nick), thieu may {kq['thieu_may']}")
    for x in kq["key"]:
        print(f"{x['diem']:3} {x['muc']:5} {x['ten']:32} doi thu khoe {x['khoe']}/{x['du']} (doc {x['doc']}, bo {x['bo_ngon']}) | nho no TT {x['kenh_nho']} YT {x['yt_nho'] if x['yt_co'] else '?'} | dai hon ngan {x['dai_hon']}/{x['so_hai']} | nha {x['nha_dat']}/{x['nha']} | thieu {x['thieu']}")


_ghi_trong_web = threading.Lock()


@contextmanager
def _khoa_so():
    """Cung mot khoa cho web chinh, web phu va dong lenh tren may nay."""
    import msvcrt
    os.makedirs(KHO, exist_ok=True)
    with _ghi_trong_web, open(os.path.join(KHO, "ghi_so.lock"), "a+b") as f:
        f.seek(0)
        msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        try: yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def _doc_ds(tep, cot):
    import so_an_toan
    ds = so_an_toan.doc(tep, [])
    if not isinstance(ds, list) or any(not isinstance(x, dict) or not cot <= x.keys() for x in ds):
        raise ValueError("So sai dang")
    return ds


def sua_test(ma, pid, them, ten="", ngay=None, thay_ngay=False):
    import so_an_toan
    with _khoa_so():
        cu = _doc_ds(TEST, {"ma", "pid", "ngay"})
        if any(type(x["pid"]) is not int or not isinstance(x["ma"], str) for x in cu):
            raise ValueError("So test sai dang")
        ds = [x for x in cu if (x["ma"], x["pid"]) != (ma, pid)]
        if them:
            if any(x["pid"] == pid for x in ds):
                return f"Nick #{pid} đang theo dõi loại khác. Hãy kiểm tra lại."
            if len(ds) != len(cu) and not thay_ngay:
                return f"Nick #{pid} đã theo dõi loại này."
            ds.append(dict(ma=ma, ten=ten, pid=pid, ngay=ngay or dt.date.today().isoformat()))
        elif len(ds) == len(cu):
            return f"Nick #{pid} đã ngừng theo dõi loại này."
        so_an_toan.ghi(TEST, ds)
    return ""


def them_key(ten: str, q: str, tag: str = "") -> str:
    import so_an_toan
    ten, q = ten.strip()[:60], re.sub(r"\s+", " ", q).strip().lower()[:60]
    ma = re.sub(r"\W+", "_", q).strip("_")[:30]
    if not ten or not re.search(r"[a-z]{3}", q): return "Cần tên và từ tìm bằng tiếng Anh."
    with _khoa_so():
        ds = _doc_ds(KEY, {"ma", "q", "ten"})
        if any(not isinstance(x["q"], str) or not isinstance(x["ma"], str) for x in ds):
            raise ValueError("So key sai dang")
        if any(ma == m or q == tu.strip().lower() for m, tu in
               [(x[0], x[3]) for x in MAC_DINH] + [(x["ma"], x["q"]) for x in ds]):
            return "Key này có rồi."
        if len(ds) >= 20: return "Đã có 20 key tự thêm, nhiều hơn thì lượt soi sáng quá lâu."
        ds.append(dict(ma=ma, nhom="Bạn thêm", ten=ten, q=q, tag=re.sub(r"\W", "", tag or q).lower(), mau=re.escape(q)))
        so_an_toan.ghi(KEY, ds)
    return ""


def _tu_lam():
    """01/01: video tu lam cho nick beta. {"loi"} = chua doc duoc, None = may khong co nick beta."""
    try: import video_tu_lam; return video_tu_lam.cho_web()
    except Exception as e: print("video tu lam:", type(e).__name__, e); return {"loi": True}


def cho_web() -> dict:
    import web_do
    # Bo ban nho cu khi so thay doi trong luc tinh hoac duoc ghi tu web phu.
    def phien():
        import video_tu_lam as vt   # 01/01: bam Dang / Bo / Huy video o web phu thi web chinh cung phai tinh lai
        def luc(p):
            try: return os.stat(p).st_mtime_ns
            except FileNotFoundError: return 0
        return "-".join(str(luc(p)) for p in (TEST, os.path.join(vt.LICH, "hang_cho.json"), os.path.join(vt.LICH, "bo.json")))

    def tinh(phien_cu):
        luc = int(time.time())
        return {**{k: v for k, v in doc(KQ, {}).items() if k != "lich_su"},
                "cach": doc(CACH, {}), "tai_may": sorted(TAI_MAY),
                "test": cham_test(ds_key()), "tu_lam": _tu_lam(), "tinh_luc": luc, "_so": phien_cu}

    for _ in range(2):
        phien_cu = phien()
        d = web_do._nho_tam("key_beta", 120, lambda ph=phien_cu: tinh(ph))
        if d["_so"] == phien():
            return {**{x: v for x, v in d.items() if x != "_so"}, "tuoi_giay": int(time.time()) - d["tinh_luc"]}
        with web_do._khoa:
            web_do._nho.pop("key_beta", None)
    raise RuntimeError("So test dang thay doi")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True); a = sys.argv[1:]
    if not a: sys.exit(__doc__)
    if a[0] == "quet": quet(a[a.index("--chi") + 1].split(",") if "--chi" in a else None)
    elif a[0] == "tinh": in_ra(tinh())
    elif a[0] == "cach": viet_cach(a[1].split(",") if len(a) > 1 else None, 9)
    elif a[0] == "nha": print(json.dumps(nha()))
    elif a[0] == "them" and len(a) >= 3: print(them_key(a[1], a[2], a[3] if len(a) > 3 else "") or "da them")
    elif a[0] in ("test", "bo-test") and len(a) >= 3:
        if a[1] not in {k["ma"] for k in ds_key()}: sys.exit("khong co key " + a[1])
        loi = sua_test(a[1], int(a[2]), a[0] == "test",
                       ngay=a[a.index("--ngay") + 1] if "--ngay" in a else None, thay_ngay=True)
        if loi: sys.exit(loi)
        print("dang test:", doc(TEST, []))
    else: sys.exit(__doc__)
