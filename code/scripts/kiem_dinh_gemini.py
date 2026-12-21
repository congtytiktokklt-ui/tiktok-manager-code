"""KIEM DINH GEMINI bang ket qua TikTok THAT (19/12/2026).

Hoi: Gemini xem video YouTube co doan dung video/kenh nao ra view tren nick cua minh khong?
Lam mu: Gemini KHONG biet ket qua. So voi cach doan don gian (video nhieu view YouTube hon thi thang).

  py -X utf8 scripts/kiem_dinh_gemini.py tao [--cap 40] [--kenh 25]   # lay cap video + kenh tot/te tu kho_du_lieu.db
  py -X utf8 scripts/kiem_dinh_gemini.py chay [--toi-da 200]          # goi Gemini (co nho, chay lai khong ton luot)
  py -X utf8 scripts/kiem_dinh_gemini.py ket-qua                      # tinh ti le dung → data/gemini_yt/kiem_dinh/tong_ket.json

Thi nghiem:
  TN1 cap video: cung nick + cung kenh, 1 video NO (>=5x trung vi khoi) vs 1 video THUONG (gan trung vi, dang gan ngay).
      a) cham rieng tung video (prompt soat kenh dang dung) → video no co diem cao hon khong?
      b) cho xem CA HAI video 1 lan, hoi video nao se nhieu view hon (thu tu tron ngau nhien).
      Moc so: video nhieu view YouTube hon thi thang.
  TN2 kenh: 25 kenh view that cao nhat vs 25 thap nhat (nick >=7 ngay, >=5 bai) → AUC diem Gemini; moc so: view YouTube trung vi.
"""
from __future__ import annotations

import collections
import datetime as dt
import json
import os
import random
import sqlite3
import statistics as stt
import sys
import time
import urllib.error
import urllib.request

S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")

import cau_hinh_ai  # noqa: E402

OUT = os.path.join(DA, "data", "gemini_yt", "kiem_dinh")
TEP_DE = os.path.join(OUT, "de_bai.json")
MODEL = os.environ.get("KD_MODEL") or "gemini-3.5-flash-lite"   # co dinh 1 model de diem so sanh duoc voi nhau
# 21/12: thu model khac (KD_MODEL=gemini-4-helium) → file ket qua rieng, cung de bai → so sanh cong bang
_DUOI = "" if MODEL == "gemini-3.5-flash-lite" else "_" + MODEL.replace("gemini-", "").replace(".", "")
TEP_KQ = os.path.join(OUT, f"ket_qua{_DUOI}.jsonl")
TEP_TONG = os.path.join(OUT, f"tong_ket{_DUOI}.json")
GIAN_CACH = 4.5                   # giay giua 2 lan goi (goi mien phi ~15 lan/phut)
NGAY_CHOT = 3                     # chi lay video dang >= 3 ngay truoc (view da on dinh)


def _doc(p, mac):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return mac


def _ghi(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


# ---------- de bai ----------
def _video_sach(ngay_max: str) -> list[dict]:
    c = sqlite3.connect(f"file:{os.path.join(DA, 'data', 'kho_du_lieu.db')}?mode=ro", uri=True)
    ra = []
    for (j,) in c.execute("select json_raw from video_dang where ngay <= ?", (ngay_max,)):
        r = json.loads(j)
        if r.get("play") is None or not r.get("yt_id") or not r.get("kenh"): continue
        if r.get("da_xoa") or r.get("rieng_tu") or r.get("penalty") or r.get("risk") or r.get("trung"): continue
        ra.append(r)
    return ra


def tao(so_cap: int = 40, so_kenh: int = 25) -> dict:
    ngay_max = (dt.date.today() - dt.timedelta(days=NGAY_CHOT)).isoformat()
    vs = _video_sach(ngay_max)
    rd = random.Random(1912)
    khoi = collections.defaultdict(list)
    for r in vs:
        if (r.get("tuoi_nick_luc_dang") or 0) >= 3: khoi[(r["pid"], r["kenh"])].append(r)
    # TN1: cap video
    caps = []
    for (pid, kenh), v in khoi.items():
        if len(v) < 8: continue
        tv = stt.median(x["play"] for x in v)
        no = max(v, key=lambda x: x["play"])
        if no["play"] < max(5 * tv, 1000): continue
        d_no = dt.date.fromisoformat(no["ngay"])
        thuong = [x for x in v if x["yt_id"] != no["yt_id"] and 0.4 * tv <= x["play"] <= 1.3 * max(tv, 1)
                  and abs((dt.date.fromisoformat(x["ngay"]) - d_no).days) <= 7]
        if not thuong: continue
        th = min(thuong, key=lambda x: abs((dt.date.fromisoformat(x["ngay"]) - d_no).days))
        caps.append({"pid": pid, "kenh": kenh, "chu_de": no.get("chu_de"), "trung_vi_khoi": tv,
                     "no": {k: no.get(k) for k in ("yt_id", "yt_title", "play", "yt_view", "giay", "ngay")},
                     "thuong": {k: th.get(k) for k in ("yt_id", "yt_title", "play", "yt_view", "giay", "ngay")}})
    rd.shuffle(caps)
    # moi nick toi da 1 cap, rai deu chu de
    chon, da_nick = [], set()
    for c in caps:
        if c["pid"] in da_nick: continue
        da_nick.add(c["pid"]); chon.append(c)
        if len(chon) >= so_cap: break
    for c in chon: c["no_dung_truoc"] = rd.random() < 0.5   # thu tu khi cho xem ca hai
    # TN2: kenh tot / te (nick >= 7 ngay, khoi >= 5 bai)
    ck = []
    for (pid, kenh), v in khoi.items():
        v7 = [x for x in v if (x.get("tuoi_nick_luc_dang") or 0) >= 7]
        if len(v7) < 5: continue
        ck.append({"pid": pid, "kenh": kenh, "chu_de": v7[0].get("chu_de"), "tv_play": stt.median(x["play"] for x in v7),
                   "tv_yt_view": stt.median(x.get("yt_view") or 0 for x in v7), "so_bai": len(v7),
                   "mau": sorted(({"yt_id": x["yt_id"], "yt_title": x.get("yt_title"), "yt_view": x.get("yt_view") or 0} for x in v7),
                                 key=lambda x: -x["yt_view"])[:1]})
    ck.sort(key=lambda x: -x["tv_play"])
    tot = [dict(x, nhom="tot") for x in ck[:so_kenh]]
    te = [dict(x, nhom="te") for x in ck[-so_kenh:]]
    de = {"luc": dt.datetime.now().isoformat(timespec="seconds"), "ngay_max": ngay_max, "model": MODEL,
          "cap": chon, "kenh": tot + te}
    _ghi(TEP_DE, de)
    print(f"TN1: {len(chon)} cap (tu {len(caps)} khoi co video no) | TN2: {len(tot)} kenh tot (play TV >= {tot[-1]['tv_play']:.0f}) "
          f"vs {len(te)} kenh te (<= {te[0]['tv_play']:.0f})")
    return de


# ---------- goi Gemini ----------
_lan_cuoi = [0.0]


def _goi(parts: list[dict], viec: str) -> tuple[dict | None, str]:
    key = cau_hinh_ai.lay_khoa()["gemini_api_key"]
    body = json.dumps({"contents": [{"parts": parts}],
                       "generationConfig": {"responseMimeType": "application/json", "temperature": 0}}).encode()
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    for lan in range(8):   # 21/12: gemini-4 hay 503 "high demand" chap chon → thu nhieu lan hon
        cho = GIAN_CACH - (time.time() - _lan_cuoi[0])
        if cho > 0: time.sleep(cho)
        _lan_cuoi[0] = time.time()
        try:
            rq = urllib.request.Request(url, data=body, method="POST", headers={"Content-Type": "application/json", "x-goog-api-key": key})
            with urllib.request.urlopen(rq, timeout=180) as r: j = json.loads(r.read().decode())
            txt = "".join(p.get("text", "") for p in (((j.get("candidates") or [{}])[0].get("content") or {}).get("parts") or []))
            try: return json.loads(txt[txt.find("{"): txt.rfind("}") + 1]), ""
            except ValueError: return None, f"JSON hong: {txt[:80]}"
        except urllib.error.HTTPError as e:
            loi = e.read().decode("utf-8", "replace")[:160]
            if e.code == 429 and "quota" in loi.lower() and "per day" in loi.lower(): return None, "HET_HAN_MUC_NGAY"
            if e.code in (429, 500, 503): time.sleep(min(60, 8 * (lan + 1))); continue
            return None, f"HTTP {e.code}: {loi}"
        except Exception as e:
            if lan < 3: time.sleep(5); continue
            return None, str(e)[:120]
    return None, "het lan thu"


def _cham_rieng(yt_id: str, tieu_de: str) -> tuple[dict | None, str]:
    # cung luat loai + cung thang diem voi prompt soat kenh dang chay (gemini_youtube.xem_video), ep 1 model co dinh
    prompt = (
        "Watch this YouTube Short carefully (visuals, audio, on-screen text, watermarks, language). "
        "We repost Shorts onto faceless US TikTok accounts to grow followers fast.\n"
        "HARD REJECT if ANY of: kids/cartoons for children, copyrighted movie/TV/anime/pro sports/music video clips, "
        "real civilian gun violence/gore/sexual, politics/gambling/alcohol, heavy TikTok/other watermark, "
        "non-English spoken content required to understand, or talking-head expert/personal-brand vlog.\n"
        f"Title: {tieu_de}\n"
        "Return ONLY JSON: {\"dat\": true, \"diem_tiem_nang_fl\": 8, \"kieu_noi_dung\": \"faceless_visual|pov|asmr|compilation|talking_head|other\", "
        "\"can_nghe_loi\": false, \"co_watermark\": false, \"vi_pham\": [], \"ly_do\": \"1 concise sentence\"}"
    )
    return _goi([{"fileData": {"mimeType": "video/*", "fileUri": f"https://www.youtube.com/watch?v={yt_id}"}}, {"text": prompt}], "kd_cham")


DAC_TRUNG = ["hook_1s", "nguoi_noi_cam", "can_nghe", "chu_tren_man", "qua_trinh", "ket_bat_ngo", "cat_nhanh", "loop",
             "dong_vat", "tre_em", "xe_may_moc", "vu_khi_quan_su", "do_an", "watermark", "nhac_trend"]


def _dac_trung(yt_id: str, tieu_de: str) -> tuple[dict | None, str]:
    """Gemini chi GHI dac diem khach quan (co/khong) — de du lieu view that tu noi dac diem nao di kem video no."""
    prompt = (
        "Watch this YouTube Short. Describe it OBJECTIVELY with true/false flags (no opinions):\n"
        "hook_1s: something visually striking/moving/unexpected happens in the FIRST second; "
        "nguoi_noi_cam: a person talks to the camera; can_nghe: the speech must be heard to understand it; "
        "chu_tren_man: on-screen text/captions; qua_trinh: shows a process/transformation with a visible result; "
        "ket_bat_ngo: a payoff/reveal/twist near the end; cat_nhanh: cuts or big motion at least every 2 seconds; "
        "loop: the end flows back into the start; dong_vat: animals; tre_em: children; xe_may_moc: vehicles/machines; "
        "vu_khi_quan_su: weapons/military; do_an: food/cooking; watermark: visible logo/watermark of another app; "
        "nhac_trend: trending/popular music track.\n"
        "Also: dung_cuon (1-10): how likely a random US TikTok viewer STOPS scrolling in the first 2 seconds — "
        "use the full range, most videos are 4-6; cam_xuc: one of awe|funny|satisfying|tense|cute|informative|none.\n"
        f"Title: {tieu_de}\n"
        "Return ONLY JSON with exactly these keys: " + ", ".join(DAC_TRUNG) + ", dung_cuon, cam_xuc."
    )
    return _goi([{"fileData": {"mimeType": "video/*", "fileUri": f"https://www.youtube.com/watch?v={yt_id}"}}, {"text": prompt}], "kd_dac_trung")


def _so_cap(id1: str, t1: str, id2: str, t2: str) -> tuple[dict | None, str]:
    prompt = (
        "You will watch TWO YouTube Shorts (Video 1 then Video 2). Both come from the SAME channel and were reposted, a few days apart, "
        "onto the SAME faceless US TikTok account. One of them got far more TikTok views than the other.\n"
        "Judge like a TikTok For You feed: first-second hook, visual surprise, curiosity/payoff, pacing, loopability, "
        "no need to hear words, broad US appeal. Ignore YouTube view counts.\n"
        f"Video 1 title: {t1}\nVideo 2 title: {t2}\n"
        "Return ONLY JSON: {\"thang\": 1 or 2, \"tu_tin\": 0.5-1.0, \"ly_do\": \"1 concise sentence\"}"
    )
    return _goi([{"fileData": {"mimeType": "video/*", "fileUri": f"https://www.youtube.com/watch?v={id1}"}},
                 {"fileData": {"mimeType": "video/*", "fileUri": f"https://www.youtube.com/watch?v={id2}"}},
                 {"text": prompt}], "kd_so_cap")


def _da_co() -> dict:
    ra = {}
    try:
        with open(TEP_KQ, encoding="utf-8") as f:
            for l in f:
                try: x = json.loads(l)
                except ValueError: continue
                if x.get("kq") is not None or x.get("loi") == "VIDEO_HONG": ra[x["khoa"]] = x
    except OSError: pass
    return ra


def _luu(khoa: str, kq, loi: str):
    os.makedirs(OUT, exist_ok=True)
    with open(TEP_KQ, "a", encoding="utf-8") as f:
        f.write(json.dumps({"khoa": khoa, "model": MODEL, "luc": dt.datetime.now().isoformat(timespec="seconds"), "kq": kq, "loi": loi},
                           ensure_ascii=False) + "\n")


def chay(toi_da: int = 200) -> int:
    de = _doc(TEP_DE, None)
    if not de: sys.exit("Chua co de bai → chay: kiem_dinh_gemini.py tao")
    da = _da_co()
    viec = []
    for c in de["cap"]:
        for vai in ("no", "thuong"):
            viec.append((f"cham:{c[vai]['yt_id']}", lambda v=c[vai]: _cham_rieng(v["yt_id"], v.get("yt_title") or "")))
        a, b = (c["no"], c["thuong"]) if c["no_dung_truoc"] else (c["thuong"], c["no"])
        viec.append((f"cap:{a['yt_id']}|{b['yt_id']}", lambda a=a, b=b: _so_cap(a["yt_id"], a.get("yt_title") or "", b["yt_id"], b.get("yt_title") or "")))
    for k in de["kenh"]:
        m = k["mau"][0]
        viec.append((f"cham:{m['yt_id']}", lambda m=m: _cham_rieng(m["yt_id"], m.get("yt_title") or "")))
    for c in de["cap"]:
        for vai in ("no", "thuong"):
            viec.append((f"dt:{c[vai]['yt_id']}", lambda v=c[vai]: _dac_trung(v["yt_id"], v.get("yt_title") or "")))
    for k in de["kenh"]:
        m = k["mau"][0]
        viec.append((f"dt:{m['yt_id']}", lambda m=m: _dac_trung(m["yt_id"], m.get("yt_title") or "")))
    con = [(kh, f) for kh, f in dict(viec).items() if kh not in da]
    print(f"{len(viec)} viec, da co {len(viec) - len(con)}, con {len(con)} → chay toi da {toi_da} ({MODEL})")
    n = 0
    for kh, f in con[:toi_da]:
        kq, loi = f()
        if loi == "HET_HAN_MUC_NGAY":
            print("  Het han muc ngay → dung, mai chay tiep (cac viec da xong duoc nho)"); break
        if kq is None and ("400" in loi or "403" in loi): loi = "VIDEO_HONG"   # video YouTube da xoa/rieng tu
        _luu(kh, kq, loi)
        n += 1
        print(f"  [{n}] {kh[:40]:40} {'OK ' + json.dumps(kq, ensure_ascii=False)[:90] if kq else 'LOI ' + loi[:90]}")
    return n


# ---------- ket qua ----------
def _auc(duong: list[float], am: list[float]) -> float | None:
    if not duong or not am: return None
    t = sum((1.0 if a > b else 0.5 if a == b else 0.0) for a in duong for b in am)
    return round(t / (len(duong) * len(am)), 3)


def ket_qua() -> dict:
    de = _doc(TEP_DE, None)
    if not de: sys.exit("Chua co de bai")
    da = _da_co()
    def diem(yid):
        x = (da.get(f"cham:{yid}") or {}).get("kq") or {}
        d = x.get("diem_tiem_nang_fl")
        try: d = float(d)
        except (TypeError, ValueError): return None
        return 0.0 if x.get("dat") is False else d   # bi loai = 0 diem (dung nhu cach dang dung)
    # TN1a cham rieng
    a_dung = a_hoa = a_tong = 0; yt_dung = yt_tong = 0; b_dung = b_tong = 0; b_tin = []
    for c in de["cap"]:
        dn, dt_ = diem(c["no"]["yt_id"]), diem(c["thuong"]["yt_id"])
        if dn is not None and dt_ is not None:
            a_tong += 1; a_dung += dn > dt_; a_hoa += dn == dt_
        vn, vt = c["no"].get("yt_view") or 0, c["thuong"].get("yt_view") or 0
        if vn != vt: yt_tong += 1; yt_dung += vn > vt
        a, b = (c["no"], c["thuong"]) if c["no_dung_truoc"] else (c["thuong"], c["no"])
        x = (da.get(f"cap:{a['yt_id']}|{b['yt_id']}") or {}).get("kq") or {}
        if x.get("thang") in (1, 2, "1", "2"):
            b_tong += 1
            dung = (int(x["thang"]) == 1) == c["no_dung_truoc"]
            b_dung += dung; b_tin.append((float(x.get("tu_tin") or 0.5), dung))
    tin_cao = [d for t, d in b_tin if t >= 0.8]
    # TN2 kenh
    tot = [diem(k["mau"][0]["yt_id"]) for k in de["kenh"] if k["nhom"] == "tot"]
    te = [diem(k["mau"][0]["yt_id"]) for k in de["kenh"] if k["nhom"] == "te"]
    loai_tot = sum(1 for x in tot if x == 0.0); loai_te = sum(1 for x in te if x == 0.0)
    tot_, te_ = [x for x in tot if x is not None], [x for x in te if x is not None]
    yt_tot = [k["tv_yt_view"] for k in de["kenh"] if k["nhom"] == "tot"]
    yt_te = [k["tv_yt_view"] for k in de["kenh"] if k["nhom"] == "te"]
    tk = {
        "luc": dt.datetime.now().isoformat(timespec="seconds"), "model": MODEL, "ngay_du_lieu_toi": de["ngay_max"],
        "tn1_cham_rieng": {"so_cap": a_tong, "dung": a_dung, "hoa": a_hoa,
                           "ti_le": round((a_dung + 0.5 * a_hoa) / a_tong, 3) if a_tong else None},
        "tn1_so_cap": {"so_cap": b_tong, "dung": b_dung, "ti_le": round(b_dung / b_tong, 3) if b_tong else None,
                       "tu_tin_cao_so": len(tin_cao), "tu_tin_cao_ti_le": round(sum(tin_cao) / len(tin_cao), 3) if tin_cao else None},
        "tn1_moc_yt_view": {"so_cap": yt_tong, "dung": yt_dung, "ti_le": round(yt_dung / yt_tong, 3) if yt_tong else None},
        "tn2_kenh": {"so_tot": len(tot_), "so_te": len(te_), "auc_diem_gemini": _auc(tot_, te_),
                     "auc_moc_yt_view": _auc(yt_tot, yt_te),
                     "gemini_loai_kenh_tot": loai_tot, "gemini_loai_kenh_te": loai_te,
                     "diem_tb_tot": round(stt.mean(tot_), 2) if tot_ else None, "diem_tb_te": round(stt.mean(te_), 2) if te_ else None},
        "doc": "ti_le 0.5 = doan mo; >=0.65 moi dang tin. auc 0.5 = khong phan biet duoc; >=0.65 co ich.",
    }
    # dac trung: cap (no vs thuong) — dem cap ma CHI video no co dac diem vs CHI video thuong co (kiem dau)
    def dt_(yid): return (da.get(f"dt:{yid}") or {}).get("kq") or None
    bang = {}
    for f in DAC_TRUNG + ["dung_cuon"]:
        hon = kem = 0
        for c in de["cap"]:
            a, b = dt_(c["no"]["yt_id"]), dt_(c["thuong"]["yt_id"])
            if not a or not b: continue
            va, vb = a.get(f), b.get(f)
            if f == "dung_cuon":
                try: va, vb = float(va), float(vb)
                except (TypeError, ValueError): continue
            else:
                va, vb = bool(va), bool(vb)
            hon += va > vb; kem += va < vb
        bang[f] = {"no_hon": hon, "thuong_hon": kem}
    tk["tn1_dac_trung_cap"] = bang
    # kenh tot vs te theo dac trung
    bk = {}
    for f in DAC_TRUNG + ["dung_cuon"]:
        def gt(k):
            x = dt_(k["mau"][0]["yt_id"])
            if not x: return None
            try: return float(x.get(f)) if f == "dung_cuon" else (1.0 if x.get(f) else 0.0)
            except (TypeError, ValueError): return None
        t = [v for v in (gt(k) for k in de["kenh"] if k["nhom"] == "tot") if v is not None]
        e = [v for v in (gt(k) for k in de["kenh"] if k["nhom"] == "te") if v is not None]
        bk[f] = {"tot_tb": round(stt.mean(t), 2) if t else None, "te_tb": round(stt.mean(e), 2) if e else None, "auc": _auc(t, e)}
    tk["tn2_dac_trung_kenh"] = bk
    _ghi(TEP_TONG, tk)
    print(json.dumps(tk, ensure_ascii=False, indent=1))
    return tk


if __name__ == "__main__":
    a = sys.argv[1:]
    def lay(ten, mac):
        return a[a.index(ten) + 1] if ten in a and a.index(ten) + 1 < len(a) else mac
    if not a: sys.exit(__doc__)
    if a[0] == "tao": tao(int(lay("--cap", 40)), int(lay("--kenh", 25)))
    elif a[0] == "chay": chay(int(lay("--toi-da", 200)))
    elif a[0] == "ket-qua": ket_qua()
    else: sys.exit(__doc__)
