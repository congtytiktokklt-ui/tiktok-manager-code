"""CONG CU CHO CHAT GEMINI (26/12/2026, nguoi dung: "nang cap gemini cho ngon nhu claude"). Truoc do chat Gemini chi co tim web
→ hoi kenh thi doan ten, khong do duoc view, khong biet kenh da co TikTok hay da dung chua.
May chu MCP qua stdin/stdout, `agy` tu mo khi chat (web_chat_gemini.py ghi .agents/mcp_config.json).
CHI DOC: khong lenh nao ghi app / DB / tep du an, khong chay lenh tu do, khong mo tep theo duong dan Gemini dua.
Khong tra ve mat khau, cookie, proxy. Them cong cu moi thi giu dung 3 dieu do.

    py -X utf8 scripts/gem_cong_cu.py thu yt_kenh '{"kenh":["@mammothmountain"]}'     # thu 1 cong cu, in ket qua
"""
from __future__ import annotations

import concurrent.futures as cf
import datetime as dt
import glob
import json
import os
import re
import statistics as stt
import sys
import threading
import time
import urllib.parse

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
BYTE_RA = 7500          # agy day ket qua tren ~8.000 ky tu ra tep ma Gemini khong mo duoc (do 26/12) → moi lan tra ve phai duoi muc nay
KENH_1_LAN, TT_1_LAN = 6, 6
DAT_VIEW, DAT_SHORTS = 5000, 30      # muc loc kenh cua du an (tim_link_yt / tim_99_link)


# ---------- YouTube ----------
def _ma_video(s: str) -> str:
    m = re.search(r"(?:v=|shorts/|youtu\.be/|live/)([\w-]{11})", s or "") or re.fullmatch(r"([\w-]{11})", (s or "").strip())
    return m.group(1) if m else ""


COT_VIDEO = "link video | view | x (so voi trung vi kenh do) | view moi gio | giay | ngay | kenh (ma UC) | tieu de. Dau - = chua do (video cu hoac duoi 20.000 view)"


def _dong_video(v: dict) -> str:
    x = f"x{v['x']:g}" if v.get("x") is not None else "-"
    gio = str(v.get("vph_that", v["vph"])) if "vph" in v else "-"
    return f"youtu.be/{v['id']} | {v['view']} | {x} | {gio} | {v['giay']}s | {v['ngay']} | {v['kenh'][:28]} ({v['cid']}) | {v['title'][:70]}"


def yt_tim(tu_khoa: str, kieu: str = "shorts") -> dict:
    import diem_x, gemini_youtube as g, luot_youtube as ly
    if kieu == "dai":
        d = g._yt_get("search", {"part": "id", "q": tu_khoa, "type": "video", "videoDuration": "medium", "order": "relevance", "regionCode": "US",
                                 "relevanceLanguage": "en", "maxResults": 40}, cost=100) or {}
        vs = ly.chi_tiet([x["id"]["videoId"] for x in d.get("items") or [] if (x.get("id") or {}).get("videoId")])
    else: vs = {"moi": ly.tim_moi, "hashtag": ly.hashtag}.get(kieu, ly.tim)(tu_khoa)
    vs = diem_x.cham(vs)
    return {"so": len(vs), "cot": COT_VIDEO, "video": [_dong_video(v) for v in vs[:40]]} if vs else {"loi": "YouTube khong tra ket qua, thu tu khoa khac"}


def yt_goi_y(video: str, kieu: str = "bang_tin") -> dict:
    import diem_x, luot_youtube as ly
    ma = _ma_video(video)
    if not ma: return {"loi": "can link video YouTube"}
    vs = diem_x.cham((ly.lien_quan if kieu == "lien_quan" else ly.luot_bang_tin)(ma))
    return {"so": len(vs), "cot": COT_VIDEO, "video": [_dong_video(v) for v in vs[:40]]}


def yt_xem(video: str, hoi: str = "") -> dict:
    import luot_youtube as ly
    ma = _ma_video(video)
    if not ma: return {"loi": "can link video YouTube"}
    v = (ly.chi_tiet([ma]) or [None])[0]
    if not v: return {"loi": "khong doc duoc video nay"}
    if v["giay"] > 1200: return {"video": _dong_video(v), "loi": "video tren 20 phut, chon video ngan hon"}
    return {"video": _dong_video(v), "da_xem": ly.xem(v, hoi, hoi or v["title"])}


def yt_binh_luan(video: str) -> dict:
    import luot_youtube as ly
    ma = _ma_video(video)
    return {"binh_luan": ly.binh_luan(ma)} if ma else {"loi": "can link video YouTube"}


def _tim_kenh(chu: str) -> dict | None:
    """@handle / link / UC… / ten → 1 kenh (channels API)."""
    import gemini_youtube as g
    s = urllib.parse.unquote((chu or "").strip()); p = {"part": "snippet,statistics,contentDetails"}
    if m := re.search(r"(UC[\w-]{22})", s): p["id"] = m.group(1)
    elif ma := (_ma_video(s) if "youtu" in s else ""):
        d = g._yt_get("videos", {"part": "snippet", "id": ma}) or {}
        if not d.get("items"): return None
        p["id"] = d["items"][0]["snippet"]["channelId"]
    elif m := re.search(r"@([^/?\s]+)", s): p["forHandle"] = "@" + m.group(1)
    else:
        d = g._yt_get("search", {"part": "snippet", "q": s, "type": "channel", "maxResults": 1}, cost=100) or {}
        if not d.get("items"): return None
        p["id"] = d["items"][0]["snippet"]["channelId"]
    return next(iter((g._yt_get("channels", p) or {}).get("items") or []), None)


def _ds_phat(ma: str) -> list[dict]:
    """50 video moi nhat cua 1 danh sach phat, kem giay phep."""
    import gemini_youtube as g
    d = g._yt_get("playlistItems", {"part": "contentDetails", "playlistId": ma, "maxResults": 50}) or {}
    ids = [x["contentDetails"]["videoId"] for x in d.get("items") or []]
    d = (g._yt_get("videos", {"part": "snippet,statistics,contentDetails,status", "id": ",".join(ids)}) or {}) if ids else {}
    return [{"id": x["id"], "ten": x["snippet"]["title"], "ngay": x["snippet"]["publishedAt"], "view": int((x.get("statistics") or {}).get("viewCount") or 0),
             "giay": g._iso_giay((x.get("contentDetails") or {}).get("duration", "")), "cc": (x.get("status") or {}).get("license") == "creativeCommon"} for x in d.get("items") or []]


def _tuoi(ngay: str) -> float: return (dt.datetime.now(dt.timezone.utc) - dt.datetime.fromisoformat(ngay.replace("Z", "+00:00"))).total_seconds() / 86400


def tom_kenh(sh: list[dict], dai: list[dict]) -> dict:
    """So do cua 1 kenh. Bo video duoi 2 ngay khoi trung vi (chua du view)."""
    cu = [v for v in sh if _tuoi(v["ngay"]) >= 2]; ra = {"shorts_doc": len(sh)}
    if cu:
        vw = [v["view"] for v in cu]
        ra.update(trung_vi_view=int(stt.median(vw)), ty_le_tren_5k=f"{100 * sum(x >= DAT_VIEW for x in vw) // len(vw)}%", trung_vi_giay=int(stt.median(v["giay"] for v in cu)))
        if len(cu) >= 20: ra["trung_vi_10_bai_moi"], ra["trung_vi_bai_cu_hon"] = int(stt.median(vw[:10])), int(stt.median(vw[10:]))
        ra["video_hay"] = [{"link": f"https://youtu.be/{v['id']}", "tieu_de": v["ten"][:80], "view": v["view"], "giay": v["giay"]} for v in sorted(cu, key=lambda v: -v["view"])[:3]]
        ra["tieu_de_moi"] = [v["ten"][:70] for v in sh[:5]]
    tat = sh + dai
    if tat:
        moi = min(_tuoi(v["ngay"]) for v in tat)
        ra.update(bai_cuoi_cach_day=f"{moi:.0f} ngay", bai_30_ngay=sum(_tuoi(v["ngay"]) <= 30 for v in tat),
                  so_bai_60_180_giay=sum(60 < v["giay"] <= 180 for v in tat), so_bai_giay_phep_cc=sum(v["cc"] for v in tat))
    if dai: ra["video_dai"] = {"doc": len(dai), "trung_vi_view": int(stt.median(v["view"] for v in dai)), "trung_vi_phut": round(stt.median(v["giay"] for v in dai) / 60, 1)}
    ra["qua_moc_loc"] = bool(cu) and len(sh) >= DAT_SHORTS and ra["trung_vi_view"] >= DAT_VIEW
    return ra


_so_biet: dict = {}


def _du_an_biet(cid: str, handle: str) -> list[str]:
    """Kenh nay du an da dung / da loai / dang co trong kho chua."""
    if not _so_biet:
        import kho_kenh, tim_link_yt as t
        try: may_khac = {str(x).lower(): 1 for x in kho_kenh.kenh_trong_app()}
        except (Exception, SystemExit): may_khac = {}
        _so_biet.update(tranh=t.bo_tranh(), cham={k["cid"]: k for k in t.tung_dong(t.DANH_GIA)}, bo=kho_kenh.doc_duyet()["bo"], app=may_khac)
    b, h, ra = _so_biet, (handle or "").lower(), []
    if cid in b["tranh"] or h in b["tranh"] or h in b["app"] or f"channel/{cid}".lower() in b["app"]: ra.append("da co nick dung hoac da giao")
    if cid in b["bo"]: ra.append("da loai: " + str(b["bo"][cid])[:140])
    k = b["cham"].get(cid)
    if k: ra.append("da qua bo loc" if k.get("dat") else "bo loc loai: " + str(k.get("bo") or "?")[:140])
    return ra or ["chua tung xet"]


def _do_1_kenh(chu: str) -> dict:
    k = _tim_kenh(chu)
    if not k: return {"kenh": chu, "loi": "khong tim thay kenh nay (co the sai link/@)"}
    sn, st, cid = k["snippet"], k.get("statistics") or {}, k["id"]
    h = sn.get("customUrl") or ""
    return {"ten": sn["title"], "link": f"https://www.youtube.com/{h}" if h.startswith("@") else f"https://www.youtube.com/channel/{cid}",
            "sub": None if st.get("hiddenSubscriberCount") else int(st.get("subscriberCount") or 0), "quoc_gia": sn.get("country") or "khong ghi",
            "tong_video": int(st.get("videoCount") or 0), **tom_kenh(_ds_phat("UUSH" + cid[2:]), _ds_phat("UULF" + cid[2:])), "du_an": _du_an_biet(cid, h)}


def yt_kenh(kenh: list[str]) -> dict:
    import gemini_youtube as g
    if g.yt_quota_con()["con"] < 300: return {"loi": "hom nay het luot doc YouTube, mai do tiep"}
    ds = list(dict.fromkeys(kenh))[:KENH_1_LAN]; _du_an_biet("", "")
    with cf.ThreadPoolExecutor(4) as x: ra = list(x.map(lambda c: _an_toan(_do_1_kenh, c), ds))
    return {"kenh": ra, "ghi_chu": "qua_moc_loc = du 30 Shorts va trung vi tu 5.000 view. Chua gom kiem TikTok (tiktok_kiem)."}


# ---------- TikTok ----------
def _tt_1(chu: str) -> dict:
    import kiem_tich_xanh as kx
    k = _tim_kenh(chu)
    if not k: return {"kenh": chu, "loi": "khong tim thay kenh YouTube nay"}
    r = kx.kiem_http({"cid": k["id"], "handle": k["snippet"].get("customUrl") or "", "ten": k["snippet"]["title"], "sub": int((k.get("statistics") or {}).get("subscriberCount") or 0)})
    tk = {x["u"]: x for x in [*r["xanh"], *r["chu"], *r["gan"]]}
    ra = {"kenh": k["snippet"]["title"], "ket_luan": {"bo": "DA CO TikTok chinh chu", "xem": "co TikTok ten gan giong, can nhin lai", "giu": "chua thay TikTok chinh chu"}[r["ket_luan"]],
          "tai_khoan": [{"at": "@" + x["u"], "ten": x["ten"], "follow": x["follower"], "video": x.get("video"), "tich_xanh": bool(x["xanh"]), "bio": x["bio"][:80]} for x in tk.values()][:5]}
    if r["ddg_loi"] or any("loi:" in x for x in r["nguon"]): ra["thieu"] = "co buoc tim chua tra loi, ket qua chua chac"
    return ra


def tiktok_kiem(kenh: list[str]) -> dict:
    with cf.ThreadPoolExecutor(2) as x: ra = list(x.map(lambda c: _an_toan(_tt_1, c), list(dict.fromkeys(kenh))[:TT_1_LAN]))
    return {"ket_qua": ra, "gioi_han": "Chi tim tai khoan trung ten / chinh chu. KHONG biet co nguoi la dang lai clip hay khong (TikTok chan tim video tu may)."}


def tiktok_ho_so(at: str) -> dict:
    import tim_link_yt as t
    u = re.sub(r".*@", "", (at or "").strip()).split("/")[0].split("?")[0]
    if not re.fullmatch(r"[\w.]{2,24}", u): return {"loi": "can @ten TikTok"}
    co, tt = t.tiktok(u)
    return {"at": "@" + u, "ton_tai": co, **{k: v for k, v in (tt or {}).items() if k in ("ten", "follower", "video", "bio", "xanh")}}


# ---------- So lieu du an ----------
def kho_kenh_tim(chu_de: str = "", so: int = 25) -> dict:
    import kho_kenh as kk
    ds = kk.da_duyet(); theo: dict = {}
    for k in ds: theo[k["chu_de"]] = theo.get(k["chu_de"], 0) + 1
    tu = [re.compile(r"\b" + re.escape(x)) for x in re.split(r"\W+", (chu_de or "").lower()) if x]
    if tu: ds = [k for k in ds if all(x.search(" ".join([k["chu_de"], str(k.get("ngach_nho")), k.get("ten") or "", *(k.get("mau") or [])]).lower()) for x in tu)]
    ra = {"tong_kho": sum(theo.values()), "khop": len(ds)}
    if not tu or not ds: ra["theo_chu_de"] = theo
    if tu: ra.update(cot="link | sub | trung vi view | chu de | tieu de mau", kenh=[f"youtube.com/{k.get('handle') or 'channel/' + k['cid']} | {k.get('sub')} | {k.get('trung_vi_chung')} | {k['chu_de']} | "
                                                                                 + " // ".join(x[:45] for x in (k.get("mau") or [])[:2]) for k in ds[:max(1, min(int(so), 40))]])
    return ra


def so_lieu() -> dict:
    import goi_so_ai, web_nay
    g = goi_so_ai.goi(); ra = {"may_doc": g["may"], "canh": [x[:150] for x in g["canh"]], "chi_so_7n": g["chi_so_7n"], "cho_nguoi_dung_quyet": g["cho_duyet"],
          "thi_nghiem": [f"{x['ma']}: {x['kl']}, chot {x['so']}" for x in g["thi_nghiem"]],
          "chu_de": {"cot": "chu de | so nick | follow/ngay trung binh | follow/ngay trung vi | view trung vi | nick tang/nick do", "ds": [f"{x['cd']} | {x['nick']} | {x['fl']} | {x['fl_tv']} | {x['tv']} | {x['tang']}/{x['mau']}" for x in g["chu_de"]]}}
    ra["ca_cum"] = {m: {**{k: d.get(k) for k in ("ok", "loi", "fl1", "k1", "k10", "xem_tang", "ngay_quet") if not isinstance(d.get(k), (list, dict))},
                        "so_luc": time.strftime("%H:%M %d/%m", time.localtime(d.get("luc") or 0))} for m, d in web_nay._doc_dia().items()}
    ra["ghi_chu"] = "tru ca_cum, moi so khac chi cua may_doc. ca_cum: ok/loi = bai len/loi hom nay, k1/k10 = nick dat 1.000/10.000 follow, xem_tang = view tang 24 gio"
    return ra


def nick(tim: str, may: str = "") -> dict:
    import cum, web_nick
    toi = cum.may_nay()["ma_may"]; s = (tim or "").strip().lstrip("#"); ra, thieu = [], []
    for m in [{"ma": toi}, *cum.ds_may()]:
        if may and m["ma"] != may.upper(): continue
        hoi = (lambda q: json.loads(cum._lay(m["dia_chi"], "/app/api/nick?" + urllib.parse.urlencode(q), 20)))
        try:
            ds = web_nick.tim(s) if m["ma"] == toi else hoi({"tim": s})["ds"]
            if len(ds) == 1:
                d = web_nick.so(ds[0]["id"]) if m["ma"] == toi else hoi({"id": ds[0]["id"]})
                ds = [{**{k: v for k, v in d.items() if k not in ("bai", "chuoi", "tn")}, "follow_14_ngay": (d.get("chuoi") or [])[-14:], "bai": (d.get("bai") or [])[:10]}]
            ra += [{"may": m["ma"], **x} for x in ds]
        except Exception as loi: thieu.append(f"{m['ma']}: {type(loi).__name__}")
    for x in ra:
        if "buff" in str(x.get("thu_muc") or "").lower(): x["luu_y"] = "nick buff: follow mua, khong duoc tinh la tang that"
    return {"nick": ra, "chu_thich": "fl = follow, fl1/fl7 = tang 1/7 ngay, cho = video cho dang, view_tv = trung vi view sau 48 gio, bat = lich dang bat", **({"chua_doc_duoc": thieu} if thieu else {})}


def _ds_tai_lieu() -> dict:
    """Ten → tep. Danh sach dong, Gemini chi chon ten → khong mo duoc tep khac."""
    ra = {"so_tri_thuc": "tai_lieu/cong_ty/04_so_tri_thuc.md", "tong_quan": "tai_lieu/cong_ty/00_tong_quan.md", "luat_tiktok": "tai_lieu/dieu_khoan_tiktok.md"}
    for ten, mau in (("tang_truong", "data/tang_truong/[0-9]*.md"), ("van_hanh", "data/van_hanh/[0-9]*.md"), ("video_bung_no", "data/nghien_cuu/bung_no_[0-9]*.md")):
        ds = sorted(glob.glob(os.path.join(DA, mau)), key=os.path.getmtime)[-3:]
        for i, f in enumerate(reversed(ds)): ra[ten + ("" if not i else f"_{i + 1}")] = os.path.relpath(f, DA)
    return ra


def tai_lieu(ten: str, trang: int = 1) -> dict:
    ds = _ds_tai_lieu()
    if ten not in ds: return {"loi": "khong co tai lieu nay", "co": list(ds)}
    with open(os.path.join(DA, ds[ten]), encoding="utf-8", errors="replace") as f: b = f.read().encode()
    n = BYTE_RA - 900; tong = max(1, -(-len(b) // n)); trang = max(1, min(int(trang), tong))
    return {"tep": os.path.basename(ds[ten]), "trang": f"{trang}/{tong}", "chu": b[(trang - 1) * n:trang * n].decode("utf-8", "ignore")}


def vidiq_kenh(tu_khoa: str, tren_1_phut: bool = False) -> dict:
    import vidiq
    if not vidiq.khoa_api(): return {"loi": "may nay chua co khoa vidIQ, dung yt_tim thay"}
    ds = vidiq.tim_kenh(tu_khoa, 25, bool(tren_1_phut))
    return {"so": len(ds), "kenh": ds, "nho": "chua kiem TikTok, chua do: chon kenh hop roi yt_kenh + tiktok_kiem"} if ds else {"loi": "vidIQ khong ra kenh hoac het diem hom nay, dung yt_tim thay"}


# ---------- MCP ----------
def _vua(r: dict) -> str:
    """JSON vua BYTE_RA: qua dai thi bot duoi danh sach dai nhat va noi ro la da bot."""
    nen = lambda: json.dumps(r, ensure_ascii=False, default=str, separators=(",", ":"))
    chu = nen()
    while len(chu.encode()) > BYTE_RA:
        ds = [v for v in [*r.values(), *(y for v in r.values() if isinstance(v, dict) for y in v.values())] if isinstance(v, list) and len(v) > 1]
        if not ds: return json.dumps({"loi": "ket qua qua dai, hoi hep hon", "dau": chu.encode()[:BYTE_RA - 800].decode("utf-8", "ignore")}, ensure_ascii=False)
        max(ds, key=lambda v: len(str(v))).pop(); r["da_bot"] = r.get("da_bot", 0) + 1; chu = nen()
    return chu


_C = lambda mo: {"type": "string", "description": mo}
_DS = lambda mo, n: {"type": "array", "items": {"type": "string"}, "maxItems": n, "description": mo}
_LK = "@ten, link kenh, link video hoac ma UC... cua kenh YouTube"
CONG_CU = {   # ten: (ham, dang hien tren dien thoai, mo ta, tham so, bat buoc)
    "yt_tim": (yt_tim, "Tìm trên YouTube", "Tim video YouTube that (ban My). Tra view, x (view so voi trung vi cua chinh kenh do, giong outlier cua vidIQ), view_moi_gio (VPH cua vidIQ), do dai, ngay, kenh.",
               {"tu_khoa": _C("tu khoa tieng Anh"), "kieu": {"type": "string", "enum": ["shorts", "moi", "hashtag", "dai"], "description": "shorts = Shorts dung tu khoa; moi = nhieu view nhat 45 ngay qua (ton luot, dung it); hashtag; dai = video 4-20 phut"}}, ["tu_khoa"]),
    "yt_kenh": (yt_kenh, "Đo kênh YouTube", "Do kenh YouTube: sub, trung vi view 50 Shorts moi nhat, xu huong, nhip dang, so bai 60-180 giay, video dai, giay phep CC, video hay nhat, va du an da dung / da loai kenh do chua. LUON do truoc khi gioi thieu kenh.", {"kenh": _DS(_LK, KENH_1_LAN)}, ["kenh"]),
    "vidiq_kenh": (vidiq_kenh, "Tìm kênh trên vidIQ", "Tim kenh Shorts tieng Anh dang song theo chu de bang vidIQ, da loc san nuoc, sub va view 30 ngay. CHI ~4 LAN/NGAY cho ca he thong: moi cau hoi goi toi da 1 lan, khi can danh sach kenh moi.",
                   {"tu_khoa": _C("chu de bang tieng Anh, 2-6 tu"), "tren_1_phut": {"type": "boolean", "description": "true = chi kenh co Shorts trung binh tren 60 giay"}}, ["tu_khoa"]),
    "yt_goi_y": (yt_goi_y, "Lướt bảng tin Shorts", "Luot tiep tu 1 video nhu nguoi xem My: cach tot nhat de tim kenh la, kenh nho cung kieu.", {"video": _C("link video"), "kieu": {"type": "string", "enum": ["bang_tin", "lien_quan"]}}, ["video"]),
    "yt_xem": (yt_xem, "Xem video", "Xem that 1 video YouTube (hinh + tieng) va tra loi cau hoi ve no. Mat 20-90 giay.", {"video": _C("link video"), "hoi": _C("dieu can biet tu video")}, ["video"]),
    "yt_binh_luan": (yt_binh_luan, "Đọc bình luận", "20 binh luan noi bat cua 1 video YouTube.", {"video": _C("link video")}, ["video"]),
    "tiktok_kiem": (tiktok_kiem, "Kiểm trên TikTok", "Kenh YouTube nay da co TikTok chinh chu / tich xanh / trung ten chua. Mat 10-40 giay moi kenh, chi kiem kenh da do dat.", {"kenh": _DS(_LK, TT_1_LAN)}, ["kenh"]),
    "tiktok_ho_so": (tiktok_ho_so, "Xem hồ sơ TikTok", "Doc 1 tai khoan TikTok: follow, so video, bio, tich xanh.", {"at": _C("@ten hoac link TikTok")}, ["at"]),
    "kho_kenh": (kho_kenh_tim, "Xem kho kênh", "Kho kenh YouTube du an DA loc san, chua nick nao dung. Loc bang ten trong theo_chu_de (khong dau) hoac tu tieng Anh trong tieu de; de trong = dem theo chu de.", {"chu_de": _C("tu khoa, khong bat buoc"), "so": {"type": "integer"}}, []),
    "so_lieu": (so_lieu, "Đọc số liệu máy", "So lieu du an hom nay: follow tang, bai len/loi, canh bao, thi nghiem, ket qua tung chu de, viec cho nguoi dung quyet.", {}, []),
    "nick": (nick, "Tra nick", "Tra nick TikTok cua nguoi dung theo so (#504), @ten hoac kenh nguon, ca hai may: follow tung ngay, bai gan day, loi, lich.", {"tim": _C("so nick, @ten hoac @kenh nguon"), "may": _C("M1 hoac M2, khong bat buoc")}, ["tim"]),
    "tai_lieu": (tai_lieu, "Đọc sổ tay dự án", "Doc tai lieu du an. ten: so_tri_thuc (dieu da chung minh / da bac), tong_quan, luat_tiktok, tang_truong, van_hanh, video_bung_no.", {"ten": _C("ten tai lieu"), "trang": {"type": "integer", "description": "tai lieu dai chia trang, mac dinh 1"}}, ["ten"]),
}


def _an_toan(ham, *a, **k):
    try: return ham(*a, **k)
    except (Exception, SystemExit) as loi: return {"loi": f"{type(loi).__name__}: cong cu nay dang hong, thu cach khac"}   # khong tra chi tiet: co the dinh khoa trong link


def goi(ten: str, ts: dict) -> list[dict]:
    """Chay 1 cong cu → noi dung MCP. Tham so la bi bo."""
    if ten not in CONG_CU: return [{"type": "text", "text": '{"loi":"khong co cong cu nay"}'}]
    ham, _, _, tham, bat_buoc = CONG_CU[ten]
    ts = {k: v for k, v in (ts or {}).items() if k in tham and v is not None}
    for k, v in list(ts.items()):
        if tham[k]["type"] == "array": ts[k] = [str(x)[:200] for x in (v if isinstance(v, list) else [v])]
        elif tham[k]["type"] == "string": ts[k] = str(v)[:400]
    if [k for k in bat_buoc if not ts.get(k)]: return [{"type": "text", "text": json.dumps({"loi": "thieu tham so", "can": bat_buoc})}]
    return [{"type": "text", "text": _vua(_an_toan(ham, **ts))}]


def phuc_vu(vao, ra) -> None:
    khoa = threading.Lock()

    def gui(i, **k):
        with khoa: ra.write(json.dumps({"jsonrpc": "2.0", "id": i, **k}, ensure_ascii=False) + "\n"); ra.flush()

    def chay(i, ts): gui(i, result={"content": goi(str(ts.get("name")), ts.get("arguments") or {})})
    with cf.ThreadPoolExecutor(4) as x:
        for dong in vao:
            try: m = json.loads(dong)
            except ValueError: continue
            i, viec, ts = m.get("id"), m.get("method"), m.get("params") or {}
            if i is None: continue
            if viec == "initialize": gui(i, result={"protocolVersion": ts.get("protocolVersion") or "2025-03-26", "capabilities": {"tools": {}}, "serverInfo": {"name": "du_an", "version": "1"}})
            elif viec == "tools/list": gui(i, result={"tools": [{"name": t, "description": c[2], "inputSchema": {"type": "object", "properties": c[3], "required": c[4]}} for t, c in CONG_CU.items()]})
            elif viec == "tools/call": x.submit(chay, i, ts)
            elif viec == "ping": gui(i, result={})
            else: gui(i, error={"code": -32601, "message": "khong ho tro"})


if __name__ == "__main__":
    that, sys.stdout = sys.stdout, sys.stderr       # code cu hay print → khong duoc lan vao duong MCP
    for x in (that, sys.stderr): x.reconfigure(encoding="utf-8")
    if sys.argv[1:2] == ["thu"]:
        t0 = time.time(); kq = goi(sys.argv[2], json.loads(sys.argv[3]) if len(sys.argv) > 3 else {})
        print(kq[0]["text"], f"\n[{time.time() - t0:.1f} giay]", file=that)
    else:
        sys.stdin.reconfigure(encoding="utf-8")
        phuc_vu(sys.stdin, that)
