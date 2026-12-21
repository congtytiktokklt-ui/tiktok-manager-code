"""GEMINI + YOUTUBE XEM NOI DUNG THAT (16/12/2026).

Ket hop YouTube Data API v3 (du phong yt-dlp xoay proxy YT) + Gemini Multimodal xem truc tiep video YouTube
(du phong Antigravity CLI `agy` khi het han muc/chua dan khoa).

Lenh:
  py -X utf8 scripts/gemini_youtube.py trang-thai
  py -X utf8 scripts/gemini_youtube.py xem-kenh @handle [--so-video 2] [--that]
  py -X utf8 scripts/gemini_youtube.py soat-kho [--so 20] [--that]
  py -X utf8 scripts/gemini_youtube.py phan-tich-bung-no [--so 5] [--that]
  py -X utf8 scripts/gemini_youtube.py tim-chu-de [--chu-de "ten"] [--so 15] [--that]
  py -X utf8 scripts/gemini_youtube.py soat-tich-xanh-ai [--so 60] [--that]
  py -X utf8 scripts/gemini_youtube.py hang-doi [--that]        # chu de/kenh nguoi dung giao tren web (web tu goi ngay)
  py -X utf8 scripts/gemini_youtube.py hieu-chu-de "chu de tieng Viet"
  py -X utf8 scripts/gemini_youtube.py dem [--that]
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import random
import re
import statistics as stt
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

import cau_hinh_ai
import chu_de_lon as cdl
import db_app

OUT = os.path.join(DA, "data", "gemini_yt")
LOG = os.path.join(OUT, "log.jsonl")
DA_XEM = os.path.join(OUT, "da_xem.json")
HANG_DOI = os.path.join(OUT, "hang_doi.json")
NC_DIR = os.path.join(DA, "data", "nghien_cuu")
TRAN_QUOTA_YT = 8500   # tren 10.000 units/ngay cua YouTube Data API v3
PHIEN = "gemini_yt"


def _doc_json(path: str, mac):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (OSError, ValueError):
        return mac


def _ghi_json(path: str, data) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tam = path + ".tmp"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    os.replace(tam, path)


def _ghi_log(muc: dict) -> None:
    os.makedirs(OUT, exist_ok=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"luc": dt.datetime.now().isoformat(timespec="seconds"), **muc}, ensure_ascii=False) + "\n")


# ---------- Quota YouTube Data API ----------
def _tep_quota_yt() -> str:
    return os.path.join(OUT, f"yt_quota_{dt.date.today():%Y%m%d}.json")


def yt_quota_con() -> dict:
    d = _doc_json(_tep_quota_yt(), {"da_dung": 0, "ngay": dt.date.today().isoformat()})
    if not isinstance(d, dict): d = {"da_dung": 0}
    dung = int(d.get("da_dung") or 0)
    return {"ngay": dt.date.today().isoformat(), "da_dung": dung, "tran": TRAN_QUOTA_YT, "con": max(0, TRAN_QUOTA_YT - dung)}


def _cong_quota_yt(don_vi: int) -> None:
    q = yt_quota_con()
    q["da_dung"] += int(don_vi)
    q["con"] = max(0, TRAN_QUOTA_YT - q["da_dung"])
    _ghi_json(_tep_quota_yt(), q)


def _yt_get(endpoint: str, params: dict, cost: int = 1) -> dict | None:
    k = cau_hinh_ai.lay_khoa().get("youtube_api_key")
    if not k:
        return None
    if yt_quota_con()["con"] < cost:
        return None
    q = urllib.parse.urlencode({**params, "key": k})
    url = f"https://www.googleapis.com/youtube/v3/{endpoint}?{q}"
    try:
        with urllib.request.urlopen(url, timeout=25) as r:
            _cong_quota_yt(cost)
            return json.loads(r.read().decode("utf-8"))
    except urllib.error.HTTPError as loi:
        _ghi_log({"nguon": "youtube_api", "viec": endpoint, "ok": False, "loi": f"HTTP {loi.code}"})
        return None
    except Exception as loi:
        _ghi_log({"nguon": "youtube_api", "viec": endpoint, "ok": False, "loi": str(loi)[:120]})
        return None


def _iso_giay(dur: str) -> int:
    m = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", dur or "")
    if not m: return 0
    return int(m.group(1) or 0) * 3600 + int(m.group(2) or 0) * 60 + int(m.group(3) or 0)


def _proxy_yt_song() -> list[str]:
    """Doc danh sach proxy YouTube dang song tu DB app (khong in ra)."""
    try:
        c = db_app.ket_noi()
        try:
            cf = dict(c.execute("select key, value from config where key like 'ytextract_proxy%'"))
        finally:
            c.close()
        if cf.get("ytextract_proxy_enabled") != "1": return []
        ds = [x.strip() for x in (cf.get("ytextract_proxy_list") or "").splitlines() if x.strip()]
        try: chet = set(json.loads(cf.get("ytextract_proxy_dead") or "[]"))
        except ValueError: chet = set()
        return [x for x in ds if x.split("@")[-1] not in chet]
    except Exception:
        return []


def _yt_api_videos_cua_kenh(uploads_pid: str, max_items: int = 30) -> list[dict]:
    pl = _yt_get("playlistItems", {"part": "contentDetails", "playlistId": uploads_pid, "maxResults": min(50, max_items)}, cost=1)
    vids = [x["contentDetails"]["videoId"] for x in (pl or {}).get("items", []) if (x.get("contentDetails") or {}).get("videoId")]
    if not vids: return []
    vd = _yt_get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(vids[:50])}, cost=1)
    ra = []
    for it in (vd or {}).get("items", []):
        giay = _iso_giay((it.get("contentDetails") or {}).get("duration", ""))
        if giay <= 0 or giay > 180: continue
        sn = it.get("snippet") or {}
        st = it.get("statistics") or {}
        vid = it.get("id")
        ra.append({
            "id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "title": sn.get("title") or "",
            "desc": (sn.get("description") or "")[:300],
            "view": int(st.get("viewCount") or 0),
            "giay": giay,
            "ngay": (sn.get("publishedAt") or "")[:10],
        })
    return ra


def yt_api_tim_kenh(tu_khoa: str, toi_da: int = 20) -> list[dict]:
    """Tim kenh Shorts bang YouTube Data API v3."""
    sr = _yt_get("search", {
        "part": "snippet", "q": tu_khoa, "type": "video", "videoDuration": "short",
        "order": "viewCount", "regionCode": "US", "relevanceLanguage": "en",
        "maxResults": min(50, max(20, toi_da * 2)),
    }, cost=100)
    if not sr: return []
    cids = list(dict.fromkeys((it.get("snippet") or {}).get("channelId") for it in sr.get("items", []) if (it.get("snippet") or {}).get("channelId")))
    if not cids: return []
    ch = _yt_get("channels", {"part": "snippet,statistics,contentDetails", "id": ",".join(cids[:50])}, cost=1)
    if not ch: return []
    ra = []
    for it in ch.get("items", []):
        sn = it.get("snippet") or {}
        st = it.get("statistics") or {}
        if st.get("hiddenSubscriberCount"): continue
        vcount = int(st.get("videoCount") or 0)
        if vcount < 30: continue
        qg = sn.get("country") or ""
        if qg in ("IN", "PK", "BD", "NP", "LK", "ID", "BR", "RU", "EG", "TR", "VN"): continue
        uploads = ((it.get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
        if not uploads: continue
        vids = _yt_api_videos_cua_kenh(uploads, 30)
        if len(vids) < 10: continue
        views = [v["view"] for v in vids]
        tv = int(stt.median(views)) if views else 0
        if tv < 3000: continue
        handle = sn.get("customUrl") or ""
        if handle and not handle.startswith("@"): handle = "@" + handle
        ra.append({
            "cid": it["id"],
            "handle": handle,
            "ten": sn.get("title") or "",
            "sub": int(st.get("subscriberCount") or 0),
            "quoc_gia": qg,
            "so_shorts_mau": len(vids),
            "trung_vi_chung": tv,
            "mau": [v["title"] for v in vids[:20]],
            "video_mau": vids[:6],
            "key": tu_khoa,
        })
        if len(ra) >= toi_da: break
    return ra


def yt_lay_video_mau(cid_hoac_handle: str, so: int = 3) -> list[dict]:
    """Lay `so` video Shorts tieu bieu (tu top den trung vi) cua 1 kenh. Uu tien YT API, du phong yt-dlp xoay proxy."""
    s = (cid_hoac_handle or "").strip()
    if not s: return []
    if cau_hinh_ai.lay_khoa().get("youtube_api_key"):
        params = {"part": "contentDetails"}
        if s.startswith("UC") and len(s) == 24: params["id"] = s
        else: params["forHandle"] = s if s.startswith("@") else "@" + s
        ch = _yt_get("channels", params, cost=1)
        items = (ch or {}).get("items") or []
        if items:
            uploads = ((items[0].get("contentDetails") or {}).get("relatedPlaylists") or {}).get("uploads")
            if uploads:
                vids = _yt_api_videos_cua_kenh(uploads, 30)
                if vids:
                    vids.sort(key=lambda x: -x["view"])
                    chon = [vids[0]]
                    if len(vids) >= 3 and so >= 2: chon.append(vids[len(vids) // 2])
                    if len(vids) >= 5 and so >= 3: chon.append(vids[min(len(vids) - 1, 2)])
                    return chon[:so]

    # Du phong yt-dlp (co xoay proxy YT neu co)
    import yt_dlp
    import tim_link_yt as t
    url = f"https://www.youtube.com/channel/{s}/shorts" if (s.startswith("UC") and len(s) == 24) else f"https://www.youtube.com/{s if s.startswith('@') else '@' + s}/shorts"
    proxies = _proxy_yt_song()
    thu_proxies = ([f"http://{random.choice(proxies)}"] if proxies else []) + [None]
    entries = []
    for px in thu_proxies:
        opt = {"extract_flat": True, "playlistend": 20, "quiet": True, "no_warnings": True, "ignoreconfig": True, "logger": t._Im()}
        if px: opt["proxy"] = px
        try:
            with yt_dlp.YoutubeDL(opt) as y:
                d = y.extract_info(url, download=False)
                entries = d.get("entries") or []
            if entries: break
        except Exception:
            continue
    vids = []
    for e in entries:
        vid = e.get("id")
        if not vid: continue
        vids.append({
            "id": vid,
            "url": f"https://www.youtube.com/watch?v={vid}",
            "title": e.get("title") or "",
            "view": int(e.get("view_count") or 0),
            "giay": int(e.get("duration") or 0),
        })
    if not vids: return []
    vids.sort(key=lambda x: -x["view"])
    chon = [vids[0]]
    if len(vids) >= 3 and so >= 2: chon.append(vids[len(vids) // 2])
    if len(vids) >= 5 and so >= 3: chon.append(vids[min(len(vids) - 1, 2)])
    return chon[:so]


def _yt_phu_de_ngan(video_url: str) -> str:
    """Lay mo ta/phu de ngan khi chay du phong agy CLI (khong tai file video)."""
    try:
        import yt_dlp
        import tim_link_yt as t
        opt = {"quiet": True, "no_warnings": True, "skip_download": True, "ignoreconfig": True, "logger": t._Im()}
        with yt_dlp.YoutubeDL(opt) as y:
            d = y.extract_info(video_url, download=False)
        return f"Title: {d.get('title', '')}\nDuration: {d.get('duration', '?')}s\nDescription: {(d.get('description') or '')[:400]}"
    except Exception:
        return ""


# ---------- Gemini Multimodal ----------
def _tach_json(s: str):
    m = re.search(r"```(?:json)?\s*(.*?)```", s or "", re.S)
    s = m.group(1) if m else (s or "")
    for mo, dong in (("{", "}"), ("[", "]")):
        a, b = s.find(mo), s.rfind(dong)
        if a >= 0 and b > a:
            try: return json.loads(s[a:b + 1])
            except ValueError: pass
    return None


# ---------- 18/12: tu ve sinh model + cau dao ----------
MODEL_TU_TIM = os.path.join(OUT, "model_tu_tim.json")   # {"tat": [model bi 404], "them": [model moi tu tim]}
CAU_DAO_LAN = 5          # hong lien tiep tung ay lan → dung ca lo (khong dot 100 luot vo ich nhu 17/12)
_loi_lien_tiep = 0
GIAN_CACH = 4.2          # giay giua 2 lan goi API
_lan_goi_cuoi = [0.0]


def _tim_model_moi(key: str, bo: set) -> list[str]:
    """Hoi Google danh sach model, lay flash/flash-lite ban so moi nhat chua bi 404. Danh sach Google tra van co model da tat → loc bang `bo`."""
    try:
        rq = urllib.request.Request("https://generativelanguage.googleapis.com/v1beta/models?pageSize=200", headers={"x-goog-api-key": key})
        with urllib.request.urlopen(rq, timeout=30) as r:
            j = json.loads(r.read().decode("utf-8"))
    except Exception:
        return []
    ung = []
    for m in j.get("models") or []:
        ten = (m.get("name") or "").replace("models/", "")
        km = re.fullmatch(r"gemini-(\d+(?:\.\d+)?)-flash(-lite)?", ten)
        if km and "generateContent" in (m.get("supportedGenerationMethods") or []) and ten not in bo:
            ung.append((float(km.group(1)), not km.group(2), ten))   # so moi truoc, flash truoc lite
    return [t for _, _, t in sorted(ung, reverse=True)][:3]


def _ngay_google() -> str:
    """Han muc mien phi Gemini reset luc 0h gio Thai Binh Duong (~15h VN) → tinh ngay theo UTC-8, khong theo ngay VN."""
    return (dt.datetime.utcnow() - dt.timedelta(hours=8)).date().isoformat()


_model_cuoi = [""]   # model vua tra loi thanh cong (de biet Gemini 4 hay da lui model du phong)


def gemini4_api_con_luot() -> bool:
    """Gemini 4 API (goi mien phi 20 luot/ngay) hom nay chua bao het han muc."""
    tu_tim = _doc_json(MODEL_TU_TIM, {}) or {}
    return (tu_tim.get("het_han_muc") or {}).get(cau_hinh_ai.MODEL_GEMINI_4) != _ngay_google()


def gemini4_con_luot() -> bool:
    """Con duong Gemini 4 nao xem video duoc hom nay (agy Neon tai khoan Pro, hoac API Helium)."""
    return agy_video_con_luot() or gemini4_api_con_luot()


def _co(x) -> bool:
    """Gemini hay tra "false"/"none"/["none"] dang chuoi → doc dung y."""
    if isinstance(x, str): return x.strip().lower() not in ("", "false", "no", "none", "n/a", "khong", "không", "0")
    if isinstance(x, list): return any(_co(i) for i in x)
    return bool(x)


def gemini4_loai(x4: dict) -> bool:
    """Ket luan Gemini 4 xem lai: loai neu noi khong dat / nguoi noi truoc camera / co vi pham that / dinh logo."""
    return (not _co(x4.get("dat"))) or x4.get("kieu_noi_dung") == "talking_head" or _co(x4.get("vi_pham")) or _co(x4.get("co_watermark"))


def la_gemini4(m: str) -> bool:
    return bool(m) and (m.startswith("gemini-4") or m.startswith("agy:"))


# ---------- Gemini 4 Neon qua Antigravity CLI (tai khoan Google Pro) ----------
# 21/12: agy KHONG mo duoc link YouTube (chi doc tieu de) nhung XEM duoc file video + NGHE file am thanh tren may:
# thu that 1 Short: Neon ta dung tung giay (tay xam, dat set vang, chu tren man), nghe ra loi hat Anh-Tay Ban Nha; ~12-25 giay/lan,
# ~0,5-1% han muc TUAN/lan → tran AGY_VIDEO_TRAN_NGAY lan/ngay/may, chua lai AGY_VIDEO_HAN_SAN cho viec antigravity khac.
# 21/12 so tren 6 kenh Neon da loai + 2 kenh tot: helium-low dung 7/8, ~0,01% han muc tuan/video (gan nhu mien phi);
# hydrogen-low 6/8, ~0,5%/video; neon-low bat du 8/8 nhung ton hon nhieu → dung helium-low (nguoi dung: "dung con re ma ngon")
AGY_VIDEO_MODEL = "gemini-helium-low"
AGY_VIDEO_VIEC = {"xem_bung_no", "xem_lai_dat", "chat_web"}
AGY_VIDEO_TRAN_NGAY = 40
AGY_VIDEO_HAN_SAN = 0.35
AGY_VIDEO_DEM = os.path.join(OUT, "agy_video_dem.json")


def _agy_video_dem() -> dict:
    d = _doc_json(AGY_VIDEO_DEM, {}) or {}
    return d if d.get("ngay") == dt.date.today().isoformat() else {"ngay": dt.date.today().isoformat(), "n": 0, "hong": 0}


def agy_video_con_luot() -> bool:
    try:
        import antigravity as ag
    except Exception:
        return False
    if not os.path.exists(ag.AGY): return False
    d = _agy_video_dem()
    if d["n"] >= AGY_VIDEO_TRAN_NGAY or d.get("hong", 0) >= 5: return False
    st = ag.trang_thai_agy()   # nho dem 30 phut
    return bool(st.get("da_dang_nhap")) and (st.get("han_con") is None or st["han_con"] >= AGY_VIDEO_HAN_SAN)


def _tai_short(url: str, thu_muc: str) -> tuple[str | None, str | None]:
    """Tai video (khong tieng, <=480p) + tieng rieng ve thu_muc. May chua co ffmpeg nen khong ghep."""
    import subprocess
    def tai(fmt: str, ten: str, proxy: str | None) -> str | None:
        lenh = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--js-runtimes", "node", "-q", "--no-warnings",
                "--max-filesize", "40M", "-f", fmt, "-o", os.path.join(thu_muc, ten + ".%(ext)s"), url]
        if proxy: lenh[3:3] = ["--proxy", proxy]
        try:
            subprocess.run(lenh, capture_output=True, text=True, timeout=150, creationflags=0x08000000)
        except (OSError, subprocess.SubprocessError):
            return None
        f = next((os.path.join(thu_muc, x) for x in os.listdir(thu_muc) if x.startswith(ten + ".") and not x.endswith(".part")), None)
        return f
    for proxy in [None, *(_proxy_yt_song()[:2])]:
        v = tai("bv[height<=480][vcodec^=avc1]/bv[height<=720]/b", "video", proxy)
        if v:
            return v, tai("ba[ext=m4a]/ba", "am", proxy)
    return None, None


def _agy_xem_video(parts: list[dict], schema_json: bool, viec: str) -> tuple[dict | list | None, str, str]:
    import shutil, subprocess
    import antigravity as ag
    url = next((p["fileData"]["fileUri"] for p in parts if "fileData" in p), "")
    chu = "\n".join(p["text"] for p in parts if "text" in p)
    thu_muc = os.path.join(ag.OUT, "lam_viec", f"vid_{os.getpid()}_{int(time.time())}")
    os.makedirs(thu_muc, exist_ok=True)
    t0 = time.time()
    d = _agy_video_dem()
    try:
        v, am = _tai_short(url, thu_muc)
        if not v:
            _ghi_log({"nguon": "agy_video", "viec": viec, "ok": False, "loi": "khong tai duoc video"})
            return None, "khong tai duoc video", "agy_video_loi"
        mo_dau = (f"Open and WATCH the local video file {os.path.basename(v)} in the current folder (view its frames)"
                  + (f" and LISTEN to the local audio file {os.path.basename(am)} (same video's soundtrack)" if am else " (no audio file available)")
                  + f". They are the YouTube Short {url}. Do NOT run shell commands, do NOT write files, do NOT browse.\n\n")
        lenh = [ag.AGY, "-p", mo_dau + chu, "--model", AGY_VIDEO_MODEL, "--output-format", "text", "--print-timeout", "240s"]
        r = subprocess.run(lenh, cwd=thu_muc, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=330, creationflags=0x08000000)
        tl = (r.stdout or "").strip()
        kq = _tach_json(tl) if schema_json else None
        ok = bool(tl) and (kq is not None or not schema_json) and "CANNOT" not in tl[:40]
        d["n"] += 1
        d["hong"] = 0 if ok else d.get("hong", 0) + 1
        _ghi_json(AGY_VIDEO_DEM, d)
        _ghi_log({"nguon": "agy_video", "viec": viec, "model": AGY_VIDEO_MODEL, "giay": round(time.time() - t0, 1), "ok": ok,
                  "co_am": bool(am), "loi": None if ok else (tl or r.stderr or "")[-200:]})
        if ok:
            _model_cuoi[0] = "agy:" + AGY_VIDEO_MODEL
            return kq, tl, "agy_neon"
        return None, tl or (r.stderr or "")[-200:], "agy_video_loi"
    except subprocess.TimeoutExpired:
        d["n"] += 1; d["hong"] = d.get("hong", 0) + 1; _ghi_json(AGY_VIDEO_DEM, d)
        _ghi_log({"nguon": "agy_video", "viec": viec, "ok": False, "loi": "het gio"})
        return None, "agy het gio", "agy_video_loi"
    finally:
        shutil.rmtree(thu_muc, ignore_errors=True)


def gemini_goi(parts: list[dict], schema_json: bool = True, model: str | None = None, timeout: int = 120, viec: str = "hoi") -> tuple[dict | list | None, str, str]:
    """Goi Gemini (API → agy (chi viec khong co video) → Chrome Gemini Pro) + cau dao: hong lien tiep CAU_DAO_LAN lan → tra loi ngay."""
    global _loi_lien_tiep
    if _loi_lien_tiep >= CAU_DAO_LAN:
        return None, f"CAU DAO: Gemini hong {_loi_lien_tiep} lan lien tiep → dung lo nay, lan sau chay lai", "cau_dao"
    # 21/12: viec video gia tri cao → Gemini 4 Neon (agy, tai khoan Pro) truoc; hong/het luot → API nhu cu
    if (not model and viec in AGY_VIDEO_VIEC and any("fileData" in p for p in parts) and agy_video_con_luot()):
        kq, tl, nguon = _agy_xem_video(parts, schema_json, viec)
        if nguon == "agy_neon" and ((kq is not None) if schema_json else bool((tl or "").strip())):
            _loi_lien_tiep = 0
            return kq, tl, nguon
    kq, tl, nguon = _gemini_goi_1(parts, schema_json, model, timeout, viec)
    ok = (kq is not None) if schema_json else bool((tl or "").strip()) and nguon not in ("none", "gemini_web_loi")
    _loi_lien_tiep = 0 if ok else _loi_lien_tiep + 1
    if _loi_lien_tiep == CAU_DAO_LAN:
        print(f"  !! CAU DAO Gemini: hong {CAU_DAO_LAN} lan lien tiep ({str(tl)[:120]}) → bo qua phan con lai cua lo")
        _ghi_log({"nguon": "cau_dao", "viec": viec, "ok": False, "loi": str(tl)[:200]})
    return kq, tl, nguon


def _gemini_goi_1(parts: list[dict], schema_json: bool = True, model: str | None = None, timeout: int = 120, viec: str = "hoi") -> tuple[dict | list | None, str, str]:
    """Goi Gemini API (uu tien) -> (kq_json, text_tho, nguon). Tu dong du phong `agy` CLI khi chua co khoa hoac het han muc."""
    cfg = cau_hinh_ai.lay_khoa()
    key = cfg["gemini_api_key"]
    # 18/12: thu lan luot model chinh → du phong; model bi tat (404) / qua tai (429, 503) / het gio → sang model sau
    tu_tim = _doc_json(MODEL_TU_TIM, {}) or {}
    tat = set(tu_tim.get("tat") or []) | set(cau_hinh_ai.MODEL_DA_TAT)
    # 21/12: viec can hieu sau (chu de nguoi dung, video no, chat, xem lai kenh dat) → Gemini 4 truoc, het 20 luot/ngay thi lui
    dau = model or cau_hinh_ai.MODEL_THEO_VIEC.get(viec) or cfg["gemini_model"]
    ds_model = [m for m in dict.fromkeys([dau, cfg["gemini_model"], *cfg.get("gemini_model_du_phong", []), *(tu_tim.get("them") or [])]) if m not in tat]
    # 19/12: model het han muc NGAY (429 quota, goi mien phi) → day xuong cuoi danh sach toi het ngay, khoi dot 2 luot/video
    hom_nay = _ngay_google()
    het_ngay = {m for m, d in (tu_tim.get("het_han_muc") or {}).items() if d == hom_nay}
    ds_model = [m for m in ds_model if m not in het_ngay] + [m for m in ds_model if m in het_ngay]
    da_tim = co_404 = False
    if key:
        body = {"contents": [{"parts": parts}]}
        if schema_json:
            body["generationConfig"] = {"responseMimeType": "application/json", "temperature": 0.2}
        data = json.dumps(body).encode("utf-8")
        i = 0
        while True:
            if i >= len(ds_model):
                # het model ma co model bi 404 (hoac danh sach rong) → hoi Google model moi 1 lan, nho lai cho lan sau
                if da_tim or not (co_404 or not ds_model):
                    break
                da_tim = True
                moi = [m for m in _tim_model_moi(key, tat | set(ds_model))]
                if not moi:
                    break
                tu_tim["them"] = list(dict.fromkeys([*(tu_tim.get("them") or []), *moi]))
                _ghi_json(MODEL_TU_TIM, tu_tim)
                _ghi_log({"nguon": "gemini_api", "viec": "tu_tim_model", "ok": True, "loi": f"them {moi}"})
                ds_model += moi
            mod = ds_model[i]
            i += 1
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{mod}:generateContent"
            for lan in range(2):
                # 19/12: goi mien phi ~15 luot/phut → giu >= GIAN_CACH giay giua 2 lan goi (trong 1 tien trinh)
                cho = GIAN_CACH - (time.time() - _lan_goi_cuoi[0])
                if cho > 0: time.sleep(cho)
                _lan_goi_cuoi[0] = time.time()
                t0 = time.time()
                rq = urllib.request.Request(url, data=data, method="POST", headers={"Content-Type": "application/json", "x-goog-api-key": key})
                try:
                    with urllib.request.urlopen(rq, timeout=timeout) as r:
                        j = json.loads(r.read().decode("utf-8"))
                    ung = (j.get("candidates") or [{}])[0]
                    txt = "".join(p.get("text", "") for p in ((ung.get("content") or {}).get("parts") or []))
                    tok = (j.get("usageMetadata") or {}).get("totalTokenCount")
                    kq = _tach_json(txt) if schema_json else None
                    if not txt.strip() or (schema_json and kq is None):
                        # tra rong (bi chan an toan / video khong doc duoc) hoac JSON hong → thu model sau
                        _ghi_log({"nguon": "gemini_api", "viec": viec, "model": mod, "giay": round(time.time() - t0, 1), "token": tok, "ok": False,
                                  "loi": f"tra rong/JSON hong ({ung.get('finishReason') or (j.get('promptFeedback') or {}).get('blockReason') or '?'})"})
                        break
                    _ghi_log({"nguon": "gemini_api", "viec": viec, "model": mod, "giay": round(time.time() - t0, 1), "token": tok, "ok": True})
                    _model_cuoi[0] = mod
                    return kq, txt, "gemini_api"
                except urllib.error.HTTPError as loi:
                    err_body = ""
                    try: err_body = loi.read().decode("utf-8", "replace")[:300]
                    except Exception: pass
                    _ghi_log({"nguon": "gemini_api", "viec": viec, "model": mod, "giay": round(time.time() - t0, 1), "ok": False, "loi": f"HTTP {loi.code}: {err_body}"})
                    if loi.code == 404:
                        # model bi Google tat → ghi nho, lan sau khoi thu
                        tat.add(mod)
                        co_404 = True
                        tu_tim["tat"] = sorted(set(tu_tim.get("tat") or []) | {mod})
                        tu_tim["them"] = [m for m in (tu_tim.get("them") or []) if m != mod]
                        _ghi_json(MODEL_TU_TIM, tu_tim)
                    if loi.code == 429 and "quota" in err_body.lower():
                        tu_tim = _doc_json(MODEL_TU_TIM, {}) or tu_tim
                        tu_tim["het_han_muc"] = {**{m: d for m, d in (tu_tim.get("het_han_muc") or {}).items() if d == hom_nay}, mod: hom_nay}
                        _ghi_json(MODEL_TU_TIM, tu_tim)
                        break
                    if loi.code in (429, 500, 503) and lan == 0:
                        time.sleep(4)
                        continue
                    break
                except Exception as loi:
                    _ghi_log({"nguon": "gemini_api", "viec": viec, "model": mod, "giay": round(time.time() - t0, 1), "ok": False, "loi": str(loi)[:150]})
                    break

    # Du phong Tang 2 (Antigravity CLI local hoac M2) & Tang 3 (Chrome Gemini Pro)
    chu_parts = []
    yt_url = ""
    prompt_tho = []
    for p in parts:
        if p.get("fileData", {}).get("fileUri"):
            u = p["fileData"]["fileUri"]
            if not yt_url: yt_url = u
            extra = _yt_phu_de_ngan(u)
            chu_parts.append(f"YouTube URL: {u}\n{extra}")
        elif p.get("text"):
            chu_parts.append(p["text"])
            prompt_tho.append(p["text"])
    prompt_full = "\n\n".join(chu_parts)
    # 18/12: agy la agent → hay tu chay lenh (yt-dlp) bi tu choi roi tra rong. Bat tra loi thang.
    prompt_agy = ("Do NOT run commands, read files or use any tool. Answer directly from the information below "
                  "(you may use web search only). Reply with the final answer only.\n\n" + prompt_full)

    import antigravity as ag
    # 18/12: agy KHONG xem duoc video (chi doc tieu de/mo ta) va 17/12 tra rong 97/102 lan → viec co video bo qua agy, sang Chrome Gemini Pro
    if yt_url:
        pass
    elif os.path.exists(ag.AGY) and ag.trang_thai_agy().get("da_dang_nhap"):
        kq, tl = ag.hoi(viec, prompt_agy, gio=min(timeout, 600))
        _ghi_log({"nguon": "agy_cli", "viec": viec, "ok": bool(kq or tl)})
        if kq or tl:
            return kq, tl, "agy_cli"
    else:
        try:
            import cum
            if cum.may_nay()["ma_may"] != "M2":
                m2_st = cau_hinh_ai._agy_m2_nhanh(thu_ket_noi=False)
                if m2_st.get("da_dang_nhap"):
                    kq, tl = ag.hoi_tu_xa(viec, prompt_agy, may="M2", gio=min(timeout, 300))
                    _ghi_log({"nguon": "agy_m2", "viec": viec, "ok": bool(kq or tl)})
                    if kq or tl:
                        return kq, tl, "agy_m2"
        except Exception:
            pass

    import gemini_web as gw
    gw_st = gw.trang_thai()
    if gw_st.get("san_sang"):
        cau = "\n\n".join(prompt_tho) or prompt_full
        if yt_url and schema_json:
            # 18/12: Gemini web doi khi KHONG mo duoc video ma van doan theo tieu de → bat khai thật, khong xem duoc = loi
            cau += ('\nAlso add field "da_xem_duoc": true ONLY if you actually watched the video frames; '
                    'false if you could not access the video and are guessing from the title.')
        for lan in range(2 if yt_url else 1):
            kq, tl, st = gw.hoi(cau, youtube_url=yt_url, timeout=max(300, timeout))
            khong_xem = bool(yt_url) and isinstance(kq, dict) and kq.get("da_xem_duoc") is not True
            _ghi_log({"nguon": "gemini_web", "viec": viec, "ok": st == "ok" and kq is not None and not khong_xem,
                      **({"loi": "khong xem duoc video (doan theo tieu de)"} if khong_xem else {})})
            if st == "ok" and not khong_xem:
                return kq, tl, "gemini_web"
            if st != "ok" and st not in ("rong", "loi"):
                break   # chua dang nhap / captcha / het tran → khong thu lai
        return None, ("Gemini web khong xem duoc video" if khong_xem else tl), "gemini_web_loi"

    ly_do = (
        "Ca 3 tang Gemini deu chua san sang: "
        "(1) chua dan gemini_api_key; "
        "(2) agy M2 chua dang nhap lai; "
        "(3) Chrome Gemini Pro chua dang nhap (chay: py -X utf8 scripts/gemini_web.py dang-nhap)."
    )
    return None, ly_do, "none"


def xem_video(video_url: str, muc_dich: str = "soat_kenh", tieu_de: str = "", ngu_canh: str = "", viec_rieng: str | None = None) -> dict:
    """Cho Gemini xem truc tiep 1 video YouTube qua fileData/fileUri."""
    if muc_dich == "bung_no":
        prompt = (
            "Watch this YouTube Short carefully (visuals, pacing, audio, hook, on-screen text). "
            f"Context: This video went VIRAL when reposted to our US TikTok channel. {ngu_canh}\n"
            "Analyze WHY it retains viewers and converts followers.\n"
            "Return ONLY JSON: {\"hook_3s\": \"what happens in first 3 seconds (write in simple Vietnamese)\", \"vi_sao_viral\": \"core psychological trigger (simple Vietnamese)\", "
            "\"kieu_noi_dung\": \"short style\", \"can_nghe_loi\": false, \"goi_y_caption\": \"high-CTR US TikTok caption + 3 hashtags\", "
            "\"goi_y_series\": \"how to turn this into Part 1/2/3 or replicate\", \"chu_de_chinh\": \"broad theme\", \"ngach_chinh\": \"specific niche\"}"
        )
    else:
        prompt = (
            "Watch this YouTube Short carefully (visuals, audio, on-screen text, watermarks, language). "
            "We repost Shorts onto faceless US TikTok accounts to grow followers fast.\n"
            "HARD REJECT if ANY of: kids/cartoons for children, copyrighted movie/TV/anime/pro sports/music video clips, "
            "real civilian gun violence/gore/sexual, politics/gambling/alcohol, heavy TikTok/other watermark, "
            "non-English spoken content required to understand, or talking-head expert/personal-brand vlog.\n"
            f"Title: {tieu_de}\n{ngu_canh}\n"
            "Return ONLY JSON: {\"dat\": true, \"diem_tiem_nang_fl\": 8, \"chu_de_lon\": \"one of: quan su, sinh ton / cau ca, do an, meo vat / DIY, nghe thuat / thu cong, thu cung, nha cua / xay dung, xe / may moc, xe nho / cam trai trong xe, noi that / nha nho, me va be, thuy sinh, nha may / san xuat, satisfying, khoa hoc / su that, the thao, lich su, du lich, hai\", "
            "\"ngach_nho\": \"short sub-niche\", \"kieu_noi_dung\": \"faceless_visual|pov|asmr|compilation|talking_head|other\", "
            "\"can_nghe_loi\": false, \"co_watermark\": false, \"vi_pham\": [], \"hook_3s\": \"\", \"goi_y_caption\": \"\", \"ly_do\": \"1 short sentence in simple Vietnamese\"}\n"
            "co_watermark = true ONLY for a TikTok/Instagram/other-platform watermark or a big logo covering the video; "
            "a small faint creator name/logo does NOT count. vi_pham = list of hard-reject reasons only (empty list if none).\n"
            "Be consistent: if ly_do mentions any hard-reject reason, dat MUST be false."
        )
    parts = [
        {"fileData": {"mimeType": "video/*", "fileUri": video_url}},
        {"text": prompt},
    ]
    kq, tl, nguon = gemini_goi(parts, schema_json=True, viec=viec_rieng or f"xem_{muc_dich}")
    if isinstance(kq, dict):
        return {**kq, "url": video_url, "nguon": nguon}
    return {"dat": None, "loi": (tl or "khong doc duoc JSON")[:200], "url": video_url, "nguon": nguon}


# ---------- 1. Xem kenh & Soat kho ----------
def xem_kenh(handle_hoac_cid: str, so_video: int = 2, that: bool = False, thong_tin: dict | None = None) -> dict:
    vids = yt_lay_video_mau(handle_hoac_cid, so=so_video)
    if not vids:
        return {"id": handle_hoac_cid, "dat": None, "loi": "Khong lay duoc video mau"}
    kq_vids = [xem_video(v["url"], "soat_kenh", v.get("title", ""), f"Channel: {handle_hoac_cid}") for v in vids]
    hop_le = [x for x in kq_vids if x.get("dat") is not None]
    if not hop_le:
        return {"id": handle_hoac_cid, "dat": None, "loi": kq_vids[0].get("loi", "Gemini loi"), "videos": kq_vids}
    vi_pham = sorted({vp for x in hop_le for vp in (x.get("vi_pham") or []) if vp})
    co_wm = any(x.get("co_watermark") for x in hop_le)
    diem = round(sum(float(x.get("diem_tiem_nang_fl") or 5) for x in hop_le) / len(hop_le), 1)
    # 21/12: Gemini hay tra dat=true ma ly_do lai noi "talking-head ... fails" (@heybrandonb) → co video nguoi noi truoc camera la BO
    co_mat = any(x.get("kieu_noi_dung") == "talking_head" for x in hop_le)
    dat = all(x.get("dat") for x in hop_le) and not vi_pham and diem >= 6.0 and not co_wm and not co_mat
    # 21/12: kenh model nhe cho DAT → Gemini 4 (hieu video ky hon, vd nhan ra hoat hinh tre em ma lite chi ta "nhan vat de thuong")
    # xem lai 1 video truoc khi dua nguoi dung chon. Het 20 luot/ngay thi bo qua buoc nay.
    xem_lai = None
    if dat and gemini4_con_luot():
        v = vids[-1]
        _model_cuoi[0] = ""
        x4 = xem_video(v["url"], "soat_kenh", v.get("title", ""), f"Channel: {handle_hoac_cid}", viec_rieng="xem_lai_dat")
        if x4.get("dat") is not None and la_gemini4(_model_cuoi[0]):
            loai4 = gemini4_loai(x4)
            xem_lai = {"dat": not loai4, "ly_do": str(x4.get("ly_do") or "")[:200], "diem": x4.get("diem_tiem_nang_fl"),
                       "tho": {k: x4.get(k) for k in ("dat", "kieu_noi_dung", "vi_pham", "co_watermark", "can_nghe_loi")}}
            if loai4:
                dat = False
    cds = collections.Counter(x.get("chu_de_lon") for x in hop_le if x.get("chu_de_lon"))
    cd_lon = cds.most_common(1)[0][0] if cds else ""
    ngach = next((x.get("ngach_nho") for x in hop_le if x.get("ngach_nho")), "")
    tong = {
        "cid": (thong_tin or {}).get("cid") or (handle_hoac_cid if handle_hoac_cid.startswith("UC") else ""),
        "handle": (thong_tin or {}).get("handle") or (handle_hoac_cid if handle_hoac_cid.startswith("@") else ""),
        "ten": (thong_tin or {}).get("ten") or "",
        "dat": dat,
        "diem": diem,
        "chu_de_lon": cd_lon,
        "ngach_nho": ngach,
        "faceless": all(x.get("kieu_noi_dung") != "talking_head" for x in hop_le),
        "co_watermark": co_wm,
        "vi_pham": vi_pham,
        "hook_3s": next((x.get("hook_3s") for x in hop_le if x.get("hook_3s")), ""),
        "goi_y_caption": next((x.get("goi_y_caption") for x in hop_le if x.get("goi_y_caption")), ""),
        # 21/12: 1 ly do (video bi loai neu co) thay vi noi 2 cau tieng Anh mau thuan nhau
        "ly_do": (f"Gemini 4 xem lại: {xem_lai['ly_do']}" if xem_lai and not xem_lai["dat"] else
                  str(next((x.get("ly_do") for x in hop_le if not x.get("dat") or x.get("kieu_noi_dung") == "talking_head"),
                           hop_le[0].get("ly_do")) or "")[:220]),
        "gemini4": xem_lai,
        "videos": kq_vids,
        "luc": dt.datetime.now().isoformat(timespec="seconds"),
    }
    if that and tong["cid"]:
        da = _doc_json(DA_XEM, {}) or {}
        da[tong["cid"]] = tong
        _ghi_json(DA_XEM, da)
    return tong


def soat_kho(so: int = 20, that: bool = False) -> list[dict]:
    import kho_kenh as kk
    import khoa_viec
    da = _doc_json(DA_XEM, {}) or {}
    ds = [k for k in kk.cho_duyet(10 ** 6) if k["cid"] not in da][:so]
    if not ds:
        print("Khong con kenh moi nao can Gemini xem.")
        return []
    print(f"Gemini se xem video that cho {len(ds)} kenh uu tien...")
    ket_qua = []
    bo_moi, sua_moi = {}, {}
    for k in ds:
        r = xem_kenh(k["cid"], so_video=2, that=that, thong_tin=k)
        ket_qua.append(r)
        if r.get("dat") is None:
            print(f"  ? {k.get('handle')}: {r.get('loi')}")
            continue
        tt = "DAT" if r["dat"] else "BO "
        print(f"  {tt} {k.get('handle'):26} | diem {r['diem']} | {r['chu_de_lon']} > {r['ngach_nho']} | {r['ly_do'][:70]}")
        if not r["dat"]:
            bo_moi[k["cid"]] = f"Gemini xem video: {r['ly_do'][:120]}"
        elif r["chu_de_lon"] in cdl.LON_SANG_NHAN:
            nhan_dung = cdl.LON_SANG_NHAN[r["chu_de_lon"]]
            if nhan_dung != k.get("chu_de"):
                sua_moi[k["cid"]] = {"chu_de": nhan_dung, "cu": k.get("chu_de"), "handle": k.get("handle"), "nguon": "gemini_video"}
    if that and (bo_moi or sua_moi):
        f_duyet = os.path.join(DA, "data", "kho_kenh_duyet.json")
        f_nhan = os.path.join(DA, "data", "kho_kenh_nhan_sua.json")
        if khoa_viec.giu(PHIEN, "soat kho gemini", file=["data/kho_kenh_duyet.json", "data/kho_kenh_nhan_sua.json"], gio=1):
            try:
                if bo_moi:
                    d = kk.doc_duyet()
                    d["bo"].update(bo_moi)
                    d["ok"] = [c for c in d["ok"] if c not in bo_moi]
                    _ghi_json(f_duyet, d)
                if sua_moi:
                    ns = _doc_json(f_nhan, {}) or {}
                    ns.setdefault("sua", {}).update(sua_moi)
                    _ghi_json(f_nhan, ns)
            finally:
                khoa_viec.tha(PHIEN)
        print(f"Da ghi kho: bo {len(bo_moi)}, sua nhan {len(sua_moi)}")
    return ket_qua


# ---------- 2. Phan tich video bung no ----------
def _tim_yt_url_cua_video(pid: int, desc: str, ts_ngay: str = "") -> str | None:
    """Doi chieu post_history trong profiles.db tim link YouTube goc cua bai da dang."""
    try:
        c = db_app.ket_noi()
        try:
            rows = c.execute(
                "select video_url, title, caption from post_history where profile_id=? and result='success' and coalesce(video_url,'')!='' order by id desc limit 40",
                (int(pid),),
            ).fetchall()
        finally:
            c.close()
        d_low = (desc or "").lower()[:40]
        for url, tit, cap in rows:
            if "youtube.com" in (url or "") or "youtu.be" in (url or ""):
                if not d_low or (tit and tit.lower()[:20] in d_low) or (cap and cap.lower()[:20] in d_low):
                    return url
        for url, _, _ in rows:
            if "youtube.com" in (url or "") or "youtu.be" in (url or ""):
                return url
    except Exception:
        pass
    return None


def phan_tich_bung_no(so: int = 5, that: bool = False) -> list[dict]:
    bn = _doc_json(os.path.join(NC_DIR, "bung_no_moi_nhat.json"), {}) or {}
    vids = (bn.get("video_no") or [])[:25]
    if not vids:
        print("Chua co du lieu video bung no (data/nghien_cuu/bung_no_moi_nhat.json).")
        return []
    kq = []
    da_co_url = set()
    for v in vids:
        if len(kq) >= so: break
        yt_url = _tim_yt_url_cua_video(v["pid"], v.get("desc", ""), v.get("ngay_dang", ""))
        if not yt_url or yt_url in da_co_url: continue
        da_co_url.add(yt_url)
        nc = f"Profile #{v['pid']} ({v.get('chu_de')}), {v.get('view'):,} TikTok views, {v.get('giay')}s, caption: {v.get('desc', '')[:100]}"
        r = xem_video(yt_url, "bung_no", ngu_canh=nc)
        r.update({"pid": v["pid"], "tiktok_view": v.get("view"), "chu_de": v.get("chu_de"), "kenh": v.get("kenh")})
        kq.append(r)
        print(f"  [BUNG NO] #{v['pid']} {v.get('view'):,} view -> {r.get('vi_sao_viral') or r.get('loi')}")
    if that and kq:
        dd = dt.datetime.now().strftime("%d%m")
        out_j = {"luc": dt.datetime.now().isoformat(timespec="seconds"), "ds": kq}
        _ghi_json(os.path.join(NC_DIR, f"gemini_bung_no_{dd}.json"), out_j)
        _ghi_json(os.path.join(NC_DIR, "gemini_bung_no_moi_nhat.json"), out_j)
        md_lines = [f"# Gemini phân tích Video Bùng Nổ ({dt.datetime.now():%d/%m %H:%M})", ""]
        for x in kq:
            md_lines.append(f"## #{x['pid']} · {x.get('tiktok_view', 0):,} view · {x.get('chu_de', '')}")
            if x.get("loi"):
                md_lines.append(f"- Lỗi: {x['loi']}")
            else:
                md_lines.append(f"- **Hook 3s:** {x.get('hook_3s', '')}")
                md_lines.append(f"- **Vì sao viral:** {x.get('vi_sao_viral', '')}")
                md_lines.append(f"- **Gợi ý caption:** {x.get('goi_y_caption', '')}")
                md_lines.append(f"- **Nhân rộng series:** {x.get('goi_y_series', '')}")
            md_lines.append("")
        os.makedirs(NC_DIR, exist_ok=True)
        with open(os.path.join(NC_DIR, f"gemini_bung_no_{dd}.md"), "w", encoding="utf-8") as f:
            f.write("\n".join(md_lines))
    return kq


# ---------- 3. Tim & nghien cuu chu de bat ky ----------
def tim_chu_de(chu_de: str | None = None, so: int = 12, that: bool = False,
               tu_khoa: list[str] | None = None, thong_ke: dict | None = None) -> list[dict]:
    """tu_khoa: dung thay CHU_DE (21/12: chu de nguoi dung go tieng Viet → Gemini dich ra tu khoa tieng Anh).
    thong_ke: dict truyen vao de ghi lai so ung vien / ly do bi loai cho web hien."""
    import kho_kenh as kk
    import tim_99_link as m
    t = m.t
    cds = [chu_de] if chu_de else list(kk.thieu_theo_chu_de().keys())[:3]
    if not cds:
        print("Khong chu de nao thieu kenh.")
        return []
    tranh = t.bo_tranh()
    da_cham = {k["cid"] for k in t.doc_jsonl(t.DANH_GIA)}
    tk = thong_ke if thong_ke is not None else {}
    for k_ in ("ung_vien", "da_cham_truoc", "rot_loc", "gemini_bo", "gemini_loi", "dat"):
        tk.setdefault(k_, 0)
    tk.setdefault("bo_vi", [])
    kq_tong = []
    for cd in cds:
        keys = (tu_khoa or m.CHU_DE.get(cd) or [cd.replace("-", " ")])[:8]
        print(f"== Tim chu de '{cd}' ({len(keys)} tu khoa: {', '.join(keys)})...")
        ung_vien = {}
        for kw in keys:
            api_ks = yt_api_tim_kenh(kw, toi_da=10)
            if api_ks:
                for k in api_ks: ung_vien.setdefault(k["cid"], k)
            else:
                try:
                    for c in t.tim_kenh(kw + " shorts")[:8]:
                        ung_vien.setdefault(c["cid"], {**c, "key": kw})
                except Exception:
                    pass
        tk["ung_vien"] += len(ung_vien)
        tk["da_cham_truoc"] += sum(1 for cid in ung_vien if cid in da_cham or cid in tranh)
        moi = [k for cid, k in ung_vien.items() if cid not in da_cham and cid not in tranh][:so]
        for k in moi:
            try:
                dg = k if k.get("video_mau") and k.get("trung_vi_chung") else t.danh_gia(dict(k, nguon="gemini_yt"), tranh)
            except Exception as loi:
                print(f"  {k.get('handle')}: loi loc ({loi})")
                continue
            if not dg.get("dat") and not k.get("video_mau"):
                tk["rot_loc"] += 1
                continue
            xm = xem_kenh(k["cid"], so_video=2, that=that, thong_tin=dg)
            if xm.get("dat") is None:
                # 18/12: Gemini loi → KHONG duyet (17/12 lot 31 kenh chua xem), de lan sau xem lai
                tk["gemini_loi"] += 1
                print(f"  HOAN (Gemini loi) {k.get('handle')}: {str(xm.get('loi'))[:120]}")
                continue
            if xm.get("dat") is False:
                tk["gemini_bo"] += 1
                if len(tk["bo_vi"]) < 6:
                    tk["bo_vi"].append({"handle": k.get("handle") or k.get("cid"), "ly_do": str(xm.get("ly_do") or "")[:140]})
                print(f"  BO (Gemini video) {k.get('handle')}: {xm.get('ly_do')}")
                continue
            tk["dat"] += 1
            dg["dat"] = True
            dg["nguon"] = "gemini_yt"
            dg["gemini"] = {"diem": xm.get("diem"), "ngach": xm.get("ngach_nho"), "hook": xm.get("hook_3s")}
            kq_tong.append(dg)
            print(f"  DAT {dg.get('handle')} | sub {dg.get('sub')} | TV {dg.get('trung_vi_chung')} | diem {xm.get('diem')}")
            if that:
                with open(t.DANH_GIA, "a", encoding="utf-8") as f:
                    f.write(json.dumps(dg, ensure_ascii=False) + "\n")
                da_cham.add(k["cid"])
    return kq_tong


# ---------- 4. Soat tich xanh AI ----------
def soat_tich_xanh_ai(so: int = 60, that: bool = False) -> dict:
    import kiem_tich_xanh as kx
    kq = kx.ket_qua()
    xem_ds = [x for x in kq.values() if x.get("ket_luan") == "xem"][:so]
    if not xem_ds:
        print("Khong con kenh 'xem' nao trong kiem_tich_xanh.")
        return {}
    cap_nhat = {}
    for i in range(0, len(xem_ds), 20):
        lo = xem_ds[i:i + 20]
        dong = []
        for x in lo:
            cands = [f"@{a.get('u')} (ten='{a.get('ten')}', fl={a.get('follower')}, xanh={bool(a.get('xanh'))}, bio={str(a.get('bio') or '')[:60]})"
                     for a in (x.get("xanh") or []) + (x.get("chu") or [])[:3]]
            dong.append(f"{x['cid']} | YT: {x.get('handle')} / '{x.get('ten')}' ({x.get('sub')} sub) | TikTok: {'; '.join(cands)}")
        prompt = (
            "You are verifying whether a YouTube channel already has an official TikTok account.\n"
            "For each item: return 'bo' if the TikTok account belongs to the SAME creator/brand; "
            "'giu' if the TikTok account is clearly a DIFFERENT person/company/unrelated brand; "
            "'xem' if uncertain. Give confidence do_tin (0.0 to 1.0).\n"
            "Return ONLY JSON: {\"ket_qua\": [{\"cid\": \"...\", \"kl\": \"giu|bo|xem\", \"tk\": \"@handle_if_bo\", \"do_tin\": 0.9, \"ly_do\": \"short\"}]}\n\n"
            + "\n".join(dong)
        )
        res, _, _ = gemini_goi([{"text": prompt}], schema_json=True, viec="soat_tich_xanh_ai")
        for item in (res or {}).get("ket_qua", []):
            cid = item.get("cid")
            kl = item.get("kl")
            if cid and kl in ("giu", "bo") and float(item.get("do_tin") or 0) >= 0.85:
                cap_nhat[cid] = (kl, item.get("tk") or None, f"Gemini AI ({item.get('do_tin')}): {item.get('ly_do', '')[:100]}")
    print(f"Gemini soat {len(xem_ds)} kenh 'xem' -> chot chac chan {len(cap_nhat)} (giu {sum(1 for v in cap_nhat.values() if v[0]=='giu')}, bo {sum(1 for v in cap_nhat.values() if v[0]=='bo')})")
    if that and cap_nhat:
        kx.luu_quyet_dinh(cap_nhat)
    return cap_nhat


# ---------- 5. Hang doi & Dem & Chat ----------
CHAY_LOCK = os.path.join(OUT, "hang_doi_dang_chay.json")   # chan 2 lan chay hang doi cung luc (web + dem)


def hieu_chu_de(muc: str) -> dict | None:
    """21/12: nguoi dung go chu de tieng Viet tu do ('review phim marvel', 'ishow speed ban nghi sao?') → truoc day tim YouTube
    bang nguyen cau tieng Viet → 0 kenh. Gio Gemini doc y → tu khoa tieng Anh + nhan xet hop luat dang lai khong."""
    prompt = (
        "A Vietnamese operator runs faceless US TikTok accounts that REPOST YouTube Shorts to gain followers.\n"
        "HARD RULES for source channels: no kids/cartoons, no copyrighted movie/TV/anime/pro-sports/music-video clips, "
        "no talking-head personal-brand vlogs or celebrity/streamer clips (their own team posts them on TikTok), "
        "no politics/gambling/gore, content must work without understanding speech.\n"
        f"The operator typed this topic idea (Vietnamese, may contain typos or a question): \"{muc}\"\n"
        "Tasks: 1) understand the idea; 2) say honestly (in simple Vietnamese, max 3 sentences) whether it fits the rules and "
        "has follower potential on US TikTok, and if it breaks a rule propose the closest SAFE variant; "
        "3) give 6-8 English YouTube search phrases that find ORIGINAL faceless Shorts channels for the safe variant "
        "(specific niche phrases, add 'shorts' where useful).\n"
        "Return ONLY JSON: {\"ten_gon\": \"short Vietnamese name of the topic\", \"hop_luat\": true, "
        "\"nhan_xet\": \"Vietnamese\", \"tu_khoa\": [\"...\"]}"
    )
    res, tl, nguon = gemini_goi([{"text": prompt}], schema_json=True, viec="hieu_chu_de")
    if not isinstance(res, dict):
        print(f"  Gemini khong hieu duoc chu de ({nguon}): {str(tl)[:150]}")
        return None
    kw = [str(x).strip() for x in (res.get("tu_khoa") or []) if str(x).strip()][:8]
    if not kw:
        return None
    return {"ten_gon": str(res.get("ten_gon") or muc)[:60], "hop_luat": bool(res.get("hop_luat", True)),
            "nhan_xet": str(res.get("nhan_xet") or "")[:400], "tu_khoa": kw, "nguon": nguon}


def _sua_muc_hang_doi(khoa: tuple, sua: dict) -> None:
    """Doc lai file roi sua dung 1 muc (khong ghi de muc web vua them trong luc dang chay)."""
    hd = _doc_json(HANG_DOI, {"ds": []}) or {"ds": []}
    for it in hd.get("ds") or []:
        if (it.get("noi_dung"), it.get("luc")) == khoa and it.get("trang_thai") != "xong":
            it.update(sua)
            break
    _ghi_json(HANG_DOI, hd)


def xu_ly_hang_doi(that: bool = False) -> int:
    if that:
        lk = _doc_json(CHAY_LOCK, {}) or {}
        try:
            cu = (time.time() - float(lk.get("ts") or 0)) < 90 * 60
        except (TypeError, ValueError):
            cu = False
        if cu:
            print(f"Hang doi dang chay tu {lk.get('luc')} → bo qua lan nay.")
            return 0
        _ghi_json(CHAY_LOCK, {"ts": time.time(), "luc": dt.datetime.now().isoformat(timespec="seconds"), "pid": os.getpid()})
    try:
        return _xu_ly_hang_doi(that)
    finally:
        if that:
            try: os.remove(CHAY_LOCK)
            except OSError: pass


def _xu_ly_hang_doi(that: bool) -> int:
    hd = _doc_json(HANG_DOI, {"ds": []}) or {"ds": []}
    cho = [dict(it) for it in (hd.get("ds") or []) if it.get("trang_thai") in ("cho", "dang_chay")]
    xong = 0
    for item in cho:
        kieu = item.get("kieu") or "chu_de"
        muc = (item.get("noi_dung") or "").strip()
        if not muc: continue
        khoa = (item.get("noi_dung"), item.get("luc"))
        print(f"== Hang doi: {muc}")
        if that:
            _sua_muc_hang_doi(khoa, {"trang_thai": "dang_chay", "ket_qua": "Gemini đang xử lý…"})
        sua = {}
        if kieu == "kenh" or muc.startswith("@"):
            r = xem_kenh(muc, so_video=2, that=that)
            if r.get("dat") is None:
                sua["ket_qua"] = f"Chưa xem được kênh: {str(r.get('loi') or '')[:120]}"
            else:
                sua["ket_qua"] = (f"{'✅ ĐẠT' if r.get('dat') else '✖ BỎ'} {r.get('diem')}/10 · {r.get('chu_de_lon') or ''} › "
                                  f"{r.get('ngach_nho') or ''} · {str(r.get('ly_do') or '')[:160]}")
        else:
            hieu = hieu_chu_de(muc)
            if not hieu:
                lan = int(item.get("lan_thu") or 0) + 1
                if lan < 3:
                    if that:
                        _sua_muc_hang_doi(khoa, {"trang_thai": "cho", "lan_thu": lan,
                                                 "ket_qua": f"Gemini tạm lỗi/hết lượt, sẽ thử lại (lần {lan}/3)."})
                    continue
                hieu = {"ten_gon": muc, "hop_luat": True, "nhan_xet": "Gemini không phản hồi, đã tìm bằng chính câu bạn gõ.",
                        "tu_khoa": [muc]}
            tk = {}
            rs = tim_chu_de(muc, so=12, that=that, tu_khoa=hieu["tu_khoa"], thong_ke=tk)
            sua.update({
                "ten_gon": hieu["ten_gon"], "hop_luat": hieu["hop_luat"], "nhan_xet": hieu["nhan_xet"], "tu_khoa": hieu["tu_khoa"],
                "thong_ke": {k: v for k, v in tk.items() if k != "bo_vi"}, "bo_vi": tk.get("bo_vi") or [],
                "kenh_dat": [{"handle": d.get("handle") or d.get("cid"), "cid": d.get("cid"), "sub": d.get("sub"),
                              "trung_vi": d.get("trung_vi_chung"), "diem": (d.get("gemini") or {}).get("diem"),
                              "ngach": (d.get("gemini") or {}).get("ngach")} for d in rs],
                "ket_qua": (f"Tìm {tk.get('ung_vien', 0)} kênh · đã chấm trước {tk.get('da_cham_truoc', 0)} · rớt lọc số "
                            f"{tk.get('rot_loc', 0)} · Gemini bỏ {tk.get('gemini_bo', 0)} · ĐẠT {len(rs)}"
                            + (" (chờ bạn bấm “Dùng cho nick” ở mục Kênh Gemini đề xuất)" if rs else "")),
            })
        sua["trang_thai"] = "xong"
        sua["xong_luc"] = dt.datetime.now().isoformat(timespec="seconds")
        if that:
            _sua_muc_hang_doi(khoa, sua)
        else:
            print(json.dumps(sua, ensure_ascii=False, indent=1)[:1500])
        xong += 1
    return xong


def dem(that: bool = False) -> dict:
    print(f"[{dt.datetime.now():%d/%m %H:%M}] GEMINI + YOUTUBE DEM ({'THAT' if that else 'THU'})")
    tx = soat_tich_xanh_ai(40, that)
    # 20/12: moi dem chi soat 20 kenh/may trong khi nick dung 25+/ngay (luat doi kenh + nick moi + nick het video) → M1 20/12
    # kho da duyet = 0 (163 kenh cho duyet) → 120 nick chet view + 14 nick het video khong co kenh thay. Kho it thi soat nhieu.
    try:
        import kho_kenh as kk
        con = len(kk.da_duyet())
    except Exception:
        con = 0
    sk = soat_kho(20 if con >= 80 else 80, that)
    bn = phan_tich_bung_no(5, that)
    hd = xu_ly_hang_doi(that)
    cd = tim_chu_de(None, so=10, that=that)
    return {"tich_xanh": len(tx), "soat_kho": len(sk), "bung_no": len(bn), "hang_doi": hd, "tim_chu_de": len(cd)}


def _dem_gemini4() -> int:
    """So lan Gemini 4 tra loi thanh cong trong ngay Google hien tai (doc duoi log)."""
    n, ngay = 0, _ngay_google()
    try:
        with open(LOG, encoding="utf-8") as f:
            for l in f.readlines()[-800:]:
                if cau_hinh_ai.MODEL_GEMINI_4 not in l or '"ok": true' not in l: continue
                try: x = json.loads(l)
                except ValueError: continue
                t = dt.datetime.fromisoformat(x["luc"]) - dt.timedelta(hours=15)   # gio VN (UTC+7) → UTC-8
                if t.date().isoformat() == ngay: n += 1
    except (OSError, KeyError, ValueError):
        pass
    return n


def trang_thai() -> dict:
    k = cau_hinh_ai.kiem(thu_ket_noi=False)
    da = _doc_json(DA_XEM, {}) or {}
    hd = _doc_json(HANG_DOI, {"ds": []}) or {"ds": []}
    bn = _doc_json(os.path.join(NC_DIR, "gemini_bung_no_moi_nhat.json"), {}) or {}
    logs = []
    try:
        with open(LOG, encoding="utf-8") as f:
            for l in f.read().splitlines()[-10:]:
                try: logs.append(json.loads(l))
                except ValueError: pass
    except OSError:
        pass
    return {
        "cau_hinh": k,
        "yt_quota": yt_quota_con(),
        "da_xem": len(da),
        "gemini4": {"model": cau_hinh_ai.MODEL_GEMINI_4, "con_luot": gemini4_api_con_luot(), "da_dung": _dem_gemini4(),
                    "agy_model": AGY_VIDEO_MODEL, "agy_da_xem": _agy_video_dem()["n"], "agy_tran": AGY_VIDEO_TRAN_NGAY,
                    "agy_con": agy_video_con_luot()},
        "hang_doi_cho": sum(1 for x in (hd.get("ds") or []) if x.get("trang_thai") == "cho"),
        "bung_no_luc": bn.get("luc"),
        "log_gan_nhat": logs[-5:],
    }


def chat_nhanh(cau_hoi: str, lich_su: list[dict] | None = None) -> str:
    """Tra loi chat web bang Gemini (nap san goi so + phan tich bung no moi nhat)."""
    import goi_so_ai
    try:
        g = goi_so_ai.goi()
        tom = json.dumps({k: g[k] for k in ("may", "den", "canh", "chu_de", "thi_nghiem") if k in g}, ensure_ascii=False)[:3500]
    except Exception:
        tom = ""
    bn = _doc_json(os.path.join(NC_DIR, "gemini_bung_no_moi_nhat.json"), {}) or {}
    bn_tom = json.dumps((bn.get("ds") or [])[:3], ensure_ascii=False)[:2000]
    ls_txt = "\n".join(f"{m.get('ai')}: {m.get('chu', '')[:300]}" for m in (lich_su or [])[-4:])
    prompt = (
        "Ban la tro ly nghien cuu YouTube & tang truong TikTok US cua nguoi dung (tra loi tieng Viet don gian, ngan gon, de doc tren dien thoai).\n"
        f"So lieu may hien tai: {tom}\n"
        f"Video bung no Gemini moi xem: {bn_tom}\n"
        f"Lich su gan day:\n{ls_txt}\n\n"
        f"Cau hoi nguoi dung: {cau_hoi}"
    )
    parts = [{"text": prompt}]
    m_url = re.search(r"https?://(?:www\.)?(?:youtube\.com/(?:watch\?v=|shorts/)|youtu\.be/)\S+", cau_hoi or "")
    if m_url:
        parts.insert(0, {"fileData": {"mimeType": "video/*", "fileUri": m_url.group(0)}})
    _, txt, nguon = gemini_goi(parts, schema_json=False, viec="chat_web")
    return txt or f"({nguon}) Khong co phan hoi."


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    a = sys.argv[1:]
    that = "--that" in a
    def lay(ten, mac):
        return a[a.index(ten) + 1] if ten in a and a.index(ten) + 1 < len(a) else mac
    cmd = a[0] if a else "trang-thai"
    if cmd == "trang-thai":
        print(json.dumps(trang_thai(), ensure_ascii=False, indent=2))
    elif cmd == "xem-kenh" and len(a) >= 2:
        print(json.dumps(xem_kenh(a[1], int(lay("--so-video", 2)), that), ensure_ascii=False, indent=2))
    elif cmd == "soat-kho":
        soat_kho(int(lay("--so", 20)), that)
    elif cmd == "phan-tich-bung-no":
        phan_tich_bung_no(int(lay("--so", 5)), that)
    elif cmd == "tim-chu-de":
        tim_chu_de(lay("--chu-de", None), int(lay("--so", 12)), that)
    elif cmd == "soat-tich-xanh-ai":
        soat_tich_xanh_ai(int(lay("--so", 60)), that)
    elif cmd == "hang-doi":
        print(xu_ly_hang_doi(that))
    elif cmd == "hieu-chu-de" and len(a) >= 2:
        print(json.dumps(hieu_chu_de(a[1]), ensure_ascii=False, indent=2))
    elif cmd == "dem":
        print(json.dumps(dem(that), ensure_ascii=False, indent=2))
    else:
        sys.exit(__doc__)
