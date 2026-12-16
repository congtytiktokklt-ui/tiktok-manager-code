"""LOC KENH GIAU MAT (06/12, nguoi dung: nau an chi lay kenh giau mat, khong can Claude duyet tay).

Khong co thu vien nhan dien mat tren may (khong cv2/PIL) → cham theo ten kenh + tieu de mau:
  - dau hieu LO MAT: ten co chef/mom/grandma/vlog/'s kitchen/with <ten nguoi>...; tieu de ngoi thu nhat (I/my/we/let's/join me...),
    mukbang, reaction, review → >= 30% tieu de mau thi 'lo_mat'
  - dau hieu GIAU MAT: asmr, no talking, pov, hands, satisfying, recipe, street food, bbq...
Tra ve 'lo_mat' | 'giau_mat' | 'khong_ro'. Kho kenh chi loai 'lo_mat' (khong_ro van cho qua).
Day la heuristic, co the sai: kiem lai bang so lieu thuc (view/follow) chu khong dua vao no mot minh.

    py -X utf8 scripts/loc_giau_mat.py nau-an      # cham kenh nau an trong kho + kenh dang dung
"""
import json, os, re, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

RE_TEN_LO = re.compile(r"(\bchef\b|\bmom\b|\bmama\b|grandma|grandpa|\bnana\b|\bvlog|mukbang|\bwith (?!asmr)[a-z]+\b|'s (kitchen|cooking|cookin|bbq|baking)|\bfamily\b|\bcouple\b|\bshow\b)", re.I)
RE_TIEU_LO = re.compile(r"(\bi\b|\bi'm\b|\bi've\b|\bmy\b|\bwe\b|\bour\b|\blet'?s\b|join me|come with me|today i|mukbang|reaction|review|\bvlog|\bhey guys\b|\bsubscribe\b|\bgiveaway\b|\bq&a\b|storytime)", re.I)
RE_GIAU = re.compile(r"(asmr|no talking|no talk|\bpov\b|hands?\b|satisfying|street food|\bbbq\b|smok(ed|er)|sizzl|crispy|cinematic|silent|relaxing)", re.I)


CACHE = os.path.join(DA, "data", "giau_mat.json")   # {cid: {"mat": so anh co mat, "n": so anh doc, "ngay": ...}}
SO_ANH, NGUONG_MAT = 8, 3   # 8 anh bia Shorts moi nhat; >= 3 anh co mat nguoi (>= 8% be ngang) → lo mat


def doc_cache():
    try: return json.load(open(CACHE, encoding="utf-8"))
    except (OSError, ValueError): return {}


def kiem_anh(cid):
    """06/12: tai 8 anh bia Shorts moi nhat cua kenh, dem anh co khuon mat (OpenCV Haar). Tra {mat, n} hoac None neu loi mang."""
    import datetime, cv2, numpy as np, yt_dlp
    from curl_cffi import requests as cr
    try:
        with yt_dlp.YoutubeDL({"extract_flat": True, "playlistend": SO_ANH, "quiet": True, "no_warnings": True, "skip_download": True, "ignoreconfig": True}) as y:
            d = y.extract_info(f"https://www.youtube.com/channel/{cid}/shorts", download=False)
    except Exception: return None
    ids = [e["id"] for e in (d.get("entries") or []) if e.get("id")][:SO_ANH]
    cas = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    mat = n = 0
    for v in ids:
        try:
            r = cr.get(f"https://i.ytimg.com/vi/{v}/hqdefault.jpg", timeout=20)
            im = cv2.imdecode(np.frombuffer(r.content, np.uint8), cv2.IMREAD_GRAYSCALE)
            if im is None: continue
            n += 1
            h, w = im.shape   # Shorts doc nam giua khung 16:9 → cat giua + phong 2x truoc khi do mat
            giua = cv2.resize(im[:, int(w * 0.28):int(w * 0.72)], None, fx=2, fy=2, interpolation=cv2.INTER_CUBIC)
            fs = cas.detectMultiScale(giua, 1.08, 5, minSize=(50, 50))
            if len(fs): mat += 1
        except Exception: continue
    if not n: return None
    kq = {"mat": mat, "n": n, "ngay": datetime.date.today().isoformat()}
    c = doc_cache(); c[cid] = kq
    json.dump(c, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    return kq


def cham(k):
    a = doc_cache().get(k.get("cid"))
    if a and a["n"] >= 4:   # co anh bia that → tin anh hon ten/tieu de
        if a["mat"] >= NGUONG_MAT: return "lo_mat", f"{a['mat']}/{a['n']} anh bia co mat nguoi"
        return "giau_mat", f"{a['mat']}/{a['n']} anh bia co mat"
    ten = (k.get("ten") or "") + " " + (k.get("handle") or "")
    mau = [m for m in (k.get("mau") or []) if m]
    if RE_TEN_LO.search(ten): return "lo_mat", "ten kenh co dau hieu nguoi/chef"
    if mau:
        lo = sum(1 for m in mau if RE_TIEU_LO.search(m)); gm = sum(1 for m in mau if RE_GIAU.search(m))
        if lo / len(mau) >= 0.3: return "lo_mat", f"{lo}/{len(mau)} tieu de ngoi thu nhat/vlog"
        if gm / len(mau) >= 0.3: return "giau_mat", f"{gm}/{len(mau)} tieu de asmr/pov/street food"
    return "khong_ro", ""


def la_nau_an(cd): return (cd or "").startswith("nau an") or cd in ("an uong - y kien gay soc",)


def quet(cids):
    """Cham anh bia cho danh sach cid chua co trong cache (cham 1 kenh/lan, nghi nhe de khong bi YouTube chan)."""
    import time
    c = doc_cache(); ra = {}
    for cid in cids:
        if cid in c: ra[cid] = c[cid]; continue
        ra[cid] = kiem_anh(cid); time.sleep(1.5)
    return ra


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "quet-nau-an":
    # cham anh bia cho kenh nau an dang chay trong app (chi doc DB) → data/giau_mat.json
    import db_app, glob, tim_link_yt as t
    by = {}
    for f in glob.glob(os.path.join(DA, "data", "tim_link_*", "danh_gia.jsonl")):
        for k in t.doc_jsonl(f): by[(k.get("handle") or "").lower()] = k
    d = json.load(open(os.path.join(DA, "data", "chuoi_99", "ke_hoach.json"), encoding="utf-8"))
    hs = [x["handle"].lower() for x in d["gan"] if "nau an" in str(x.get("chu_de"))]
    cids = [by[h]["cid"] for h in hs if h in by]
    print(len(cids), "kenh nau an can cham", flush=True)
    kq = quet(cids)
    dem = {}
    for cid, a in kq.items():
        v = "loi" if not a else ("lo_mat" if a["mat"] >= NGUONG_MAT else "giau_mat")
        dem[v] = dem.get(v, 0) + 1
    print(dem)
    sys.exit()

if __name__ == "__main__":
    import kho_kenh
    from collections import Counter
    ds = [k for k in kho_kenh.kho() if la_nau_an(k["chu_de"])]
    dem = Counter(); 
    for k in ds:
        kq, ly = cham(k); dem[kq] += 1
    print("Kho nau an qua loc:", len(ds), dict(dem))
