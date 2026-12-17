"""SAN KENH ANH EM TU NICK & VIDEO DANG NO (16/12/2026).

Doc bung_no_moi_nhat.json (+ Studio follow_moi) -> trich/sinh tu khoa ngach hep tu video dang no -> tim video ngan top view
va kenh cung ngach tren YouTube -> cham qua bo loc chuan (tim_99_link + loc_noi_dung + TikTok trong) -> nap kho kenh.

    py -X utf8 scripts/san_kenh_no.py --thu --so-key 2 --so-kenh 5
    py -X utf8 scripts/san_kenh_no.py --that --so-key 8 --so-kenh 20
"""
from __future__ import annotations

import argparse
import collections
import datetime as dt
import json
import os
import re
import sys
import time
import unicodedata

S = os.path.dirname(os.path.abspath(__file__))
DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

NC_DIR = os.path.join(DA, "data", "nghien_cuu")
TU_KHOA_FILE = os.path.join(DA, "data", "tu_khoa_tim_kenh.json")
SAN_LOG_KEY = os.path.join(DA, "data", "tim_link_99", "san_key_xong.json")

_STOP = {
    "the", "and", "for", "with", "this", "that", "when", "what", "how", "why", "from", "into", "your",
    "you", "are", "was", "were", "have", "has", "had", "just", "will", "can", "all", "out", "about",
    "shorts", "short", "viral", "fyp", "trending", "video", "part", "less", "more", "best", "real",
    "check", "pulls", "aside", "walks", "casually", "after", "before", "one", "two", "day", "days",
}


def _doc_json(p: str, mac):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return mac


def _ghi_json(p: str, d) -> None:
    os.makedirs(os.path.dirname(p), exist_ok=True)
    tam = p + ".tmp"
    with open(tam, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tam, p)


def _sach_tu(s: str) -> list[str]:
    s = re.sub(r"https?://\S+", " ", s or "")
    s = re.sub(r"#\S+", " ", s)
    return [w.lower() for w in re.findall(r"[A-Za-z][A-Za-z0-9']{2,18}", s) if w.lower() not in _STOP]


def _gemini_goi_y_key(top_vids: list[dict]) -> dict[str, list[str]]:
    """Neu co 1 trong 3 tang Gemini san sang, nho sinh them 15 tu khoa ngach hep."""
    try:
        import cau_hinh_ai, gemini_youtube
        st = cau_hinh_ai.kiem(thu_ket_noi=False)
        co = (
            st.get("gemini_co")
            or (st.get("agy_local") or {}).get("da_dang_nhap")
            or (st.get("agy_m2") or {}).get("da_dang_nhap")
            or (st.get("gemini_web") or {}).get("san_sang")
        )
        if not co:
            return {}
        tom = [
            f"- {v.get('chu_de_lon', v.get('chu_de', '?'))} / {v.get('ngach', '?')}: {(v.get('tieu_de') or v.get('desc') or '')[:90]} ({v.get('view', 0):,} views)"
            for v in top_vids[:8]
        ]
        prompt = (
            "These reposted YouTube Shorts are currently going VIRAL on our US TikTok accounts:\n"
            + "\n".join(tom)
            + "\nGive 15 narrow, specific English YouTube Shorts search keywords (2-4 words each) to find SIMILAR faceless high-view YouTube Shorts channels.\n"
            'Return ONLY JSON: {"tu_khoa": [{"chu_de": "broad topic", "key": "narrow english keyword"}]}'
        )
        kq, _, _ = gemini_youtube.gemini_goi([{"text": prompt}], schema_json=True, timeout=60, viec="san_kenh_no_key")
        ra = collections.defaultdict(list)
        if isinstance(kq, dict):
            for x in kq.get("tu_khoa") or []:
                ky = str(x.get("key") or "").strip().lower()
                cd = str(x.get("chu_de") or "khac").strip().lower()
                if ky and len(ky.split()) >= 2:
                    ra[cd].append(ky)
        return dict(ra)
    except Exception:
        return {}


def mau_keo_follow():
    import web_do, hieu_qua_kenh as hq
    kv = hq.loc(web_do.kho_video(), hq.phan_cong())
    cd, ng, _, _ = web_do.chu_de_that(kv)
    con = set(web_do._tuoi_nick(dt.date.today().isoformat()))
    bang, _ = hq.bang(kv, cd, ng, con)
    # Ca hai ky deu co nhieu nick tang hon nen cung tuoi. Phai co follow that tren Studio.
    tot = {(x["cd"], x["ngach"]) for x in web_do.chu_de()["de_xuat"] if x["ngach"]}
    diem = {(x["chu_de"], x["ngach"]): x["fl_1k_tv"] for x in bang
            if (x["chu_de"], x["ngach"]) in tot and x["fl_1k_tv"] > 0 and x["co_follow"] >= 3}
    return chon_mau(kv, cd, ng, diem, con)


def chon_mau(kv, cd, ng, diem, con):
    ds = []
    for p in con:
        nhom = cd.get(p), ng.get(p)
        if nhom not in diem:
            continue
        for r in kv.get(p, []):
            if (r.get("risk") or r.get("penalty") or r.get("trung") or not r.get("yt_title")
                    or (r.get("st_view") or 0) < 1000 or (r.get("st_follow_moi") or 0) < 3):
                continue
            ty_le = 1000 * r["st_follow_moi"] / r["st_view"]
            if ty_le >= diem[nhom]:
                ds.append(dict(pid=p, chu_de=nhom[0], ngach=nhom[1], tieu_de=r["yt_title"],
                               view=r["st_view"], st_follow_moi=r["st_follow_moi"], ty_le=ty_le,
                               diem=diem[nhom]))
    ds.sort(key=lambda x: (-x["diem"], -x["st_follow_moi"], -x["ty_le"], x["pid"]))
    return ds


def chia_deu(ds, so):
    # Moi tu khoa co co hoi duoc cham, tranh tu dau chiem het 15 cho.
    nhom = {}
    for x in ds:
        nhom.setdefault(x["key"], []).append(x)
    return [v[i] for i in range(so) for v in nhom.values() if i < len(v)][:so]


def sinh_tu_khoa(so_key: int = 8, that=False) -> tuple[list[tuple[str, str]], list[dict]]:
    """-> ([(nhan_kho, key)], top_vids_dung_lam_mau)."""
    import chu_de_lon as cdl
    bn = _doc_json(os.path.join(NC_DIR, "bung_no_moi_nhat.json"), {}) or {}
    vids = list(bn.get("video_no") or [])
    nicks = {x.get("pid"): x for x in (bn.get("nick_no") or []) if x.get("pid")}
    for v in vids:
        n = nicks.get(v.get("pid")) or {}
        v["_score"] = (v.get("st_follow_moi") or 0) * 1000 + (n.get("fl_24h") or 0) * 200 + (v.get("view") or 0)
    vids.sort(key=lambda x: -x.get("_score", 0))
    top_vids = vids[:10]

    cu = _doc_json(SAN_LOG_KEY, {}) or {}
    hom_nay = dt.date.today()
    bo_key = set()
    for k, ng in cu.items():
        try:
            if (hom_nay - dt.date.fromisoformat(ng)).days < 14:
                bo_key.add(k.lower())
        except ValueError:
            pass
    kx_path = os.path.join(DA, "data", "tim_link_99", "key_xong.jsonl")
    if os.path.exists(kx_path):
        with open(kx_path, encoding="utf-8", errors="replace") as f:
            for l in f:
                try: bo_key.add((json.loads(l).get("key") or "").lower())
                except ValueError: pass

    de_xuat = []   # [(nhan_kho, key)]
    ngach_goi_y = {
        "quan su": ["marine corps reality", "military boot camp shorts", "fighter jet cockpit shorts", "army drill sergeant"],
        "do an": ["5 minute breakfast rolls", "easy oven recipe shorts", "quick baking hacks", "crispy street food shorts"],
        "nha cua / xay dung": ["secret truck tailgate gadget", "clever carpentry tools", "house framing shorts", "satisfying bricklaying"],
        "meo vat / DIY": ["balloon twisting tutorial", "bamboo diy craft", "clever workshop jig", "household genius hack"],
        "sinh ton / cau ca": ["solo bushcraft shelter", "primitive survival build", "rain camping shelter", "ultralight camp cooking"],
        "nghe thuat / thu cong": ["satisfying pottery wheel", "polymer clay sculpture shorts", "woodturning bowl satisfying", "miniature painting shorts"],
        "xe nho / cam trai trong xe": ["cozy car camping rain", "stealth van build interior", "minivan camper conversion", "snow storm van camping"],
        "thu cung": ["loyal working dog shorts", "puppy rescue transformation", "funny farm animals shorts"],
    }

    def _ko_dau(s: str) -> str:
        s = (s or "").replace("đ", "d").replace("Đ", "D")
        return "".join(ch for ch in unicodedata.normalize("NFKD", s) if not unicodedata.combining(ch)).lower()

    def map_nhan(cd_text: str) -> str:
        t = _ko_dau(cd_text)
        for k_lon, nhan in cdl.LON_SANG_NHAN.items():
            vn = _ko_dau(cdl.TEN_VN.get(k_lon) or "")
            if k_lon in t or (vn and vn in t) or nhan in t:
                return nhan
        return cdl.NHAN_CU_SANG_LON.get(t, t) if t in cdl.NHAN_CU_SANG_LON else "meo vat - DIY"

    # Giu it nhat nua luot cho kham pha. Moi ngach da co bang chung lay mot tu khoa.
    da_chon = set()
    for v in mau_keo_follow():
        if len(de_xuat) >= so_key // 2:
            break
        tu = _sach_tu(v["tieu_de"])
        k = " ".join(tu[:4]) + " shorts"
        if len(tu) < 2 or k in bo_key or v["ngach"] in da_chon:
            continue
        de_xuat.append((map_nhan(v["chu_de"]), k))
        da_chon.add(v["ngach"])
        print(f"Mau Studio {v['ngach']} #{v['pid']} +{v['st_follow_moi']} / {v['view']} view")
    for v in top_vids:
        td = v.get("tieu_de") or v.get("desc") or ""
        cd = v.get("chu_de") or v.get("chu_de_lon") or ""
        cd_goc = _ko_dau(cd.split("›")[0]).strip()
        nhan = map_nhan(cd)
        tu = _sach_tu(td)
        if len(tu) >= 2:
            k1 = " ".join(tu[:3])
            if not k1.endswith("shorts"): k1 += " shorts"
            de_xuat.append((nhan, k1))
        raw_tags = [str(x).lstrip("#").lower() for x in (v.get("tag") or [])]
        raw_tags += [h.lstrip("#").lower() for h in re.findall(r"#([A-Za-z][A-Za-z0-9]{2,18})", td)]
        tags = [x for x in dict.fromkeys(raw_tags) if x not in ("shorts", "fyp", "viral", "tiktok", "trending") and len(x) >= 3]
        if len(tags) >= 2:
            de_xuat.append((nhan, f"{tags[0]} {tags[1]} shorts"))
        for k_ng, gs in ngach_goi_y.items():
            if k_ng in cd_goc or cd_goc in k_ng:
                for goi in gs:
                    de_xuat.append((nhan, goi))

    # Gemini bo sung neu san sang
    gm_keys = _gemini_goi_y_key(top_vids) if that else {}
    for cd_g, ks in gm_keys.items():
        nhan = map_nhan(cd_g)
        for k in ks:
            de_xuat.append((nhan, k if "short" in k else k + " shorts"))

    # Luu vao tu_khoa_tim_kenh.json & loc trung 14 ngay
    tk_file = _doc_json(TU_KHOA_FILE, {}) or {}
    chon, thay = [], set()
    # Moi chu de mot tu khoa truoc khi lay luot thu hai.
    de_xuat = chia_deu([dict(key=n, tu=k) for n,k in de_xuat if k.lower().strip() not in bo_key], len(de_xuat))
    for x in de_xuat:
        nhan, k = x["key"], x["tu"]
        k = re.sub(r"\s+", " ", k.strip().lower())
        if len(k) < 5 or k in thay or k in bo_key:
            continue
        thay.add(k)
        chon.append((nhan, k))
        tk_file.setdefault(nhan, [])
        if k not in tk_file[nhan]:
            tk_file[nhan].append(k)
        if len(chon) >= so_key:
            break
    if chon and that:
        _ghi_json(TU_KHOA_FILE, tk_file)
    return chon, top_vids


def chay(that: bool = False, so_key: int = 8, so_kenh: int = 20) -> dict:
    import chu_de_lon as cdl
    import kho_du_lieu
    import kho_kenh
    import loc_noi_dung
    import nghien_cuu_yt as nc
    import tim_link_yt as t

    t.OUT = os.path.join(DA, "data", "tim_link_99")
    t.DANH_GIA = os.path.join(t.OUT, "danh_gia.jsonl")
    t.VIEW_TOI_THIEU = 5000
    t.TRUNG_VI_TOI_THIEU = 5000

    keys, mau_no = sinh_tu_khoa(so_key=so_key, that=that)
    print(f"SAN KENH NO ({'THAT' if that else 'THU'}): {len(keys)} tu khoa tu {len(mau_no)} video no")
    for nhan, ky in keys:
        print(f"  + [{nhan}] {ky}")

    tranh = t.bo_tranh()
    trong_app = kho_kenh.kenh_trong_app()
    da_co = {k["cid"] for k in t.tung_dong(t.DANH_GIA) if k.get("cid")}

    ung_vien = collections.OrderedDict()
    for nhan, ky in keys:
        try:
            vs = nc.tim_video(ky)
            for v in vs:
                cid = v.get("cid")
                if not cid or cid in da_co or cid in ung_vien:
                    continue
                ung_vien[cid] = {"cid": cid, "handle": v.get("handle") or "", "ten": v.get("kenh") or "", "key": ky, "nhan_goi_y": nhan}
        except Exception as e:
            print(f"  loi tim video '{ky}': {type(e).__name__} {str(e)[:80]}")
        try:
            for c in t.tim_kenh(ky)[:8]:
                cid = c.get("cid")
                if not cid or cid in da_co or cid in ung_vien:
                    continue
                ung_vien[cid] = {**c, "key": ky, "nhan_goi_y": nhan}
        except Exception as e:
            print(f"  loi tim kenh '{ky}': {type(e).__name__} {str(e)[:80]}")

    ds_check = chia_deu([c for c in ung_vien.values()
                         if (c.get("handle") or "").lower() not in trong_app
                         and f"channel/{c['cid']}".lower() not in trong_app], so_kenh)
    print(f"Tim thay {len(ung_vien)} kenh moi chua co trong danh_gia -> cham {len(ds_check)} kenh")

    ket_qua, dat_ds = [], []
    for i, c in enumerate(ds_check, 1):
        h = (c.get("handle") or "").lower()
        if (h and h in trong_app) or f"channel/{c['cid']}".lower() in trong_app:
            continue
        try:
            kq = t.danh_gia(c, tranh)
        except Exception as e:
            kq = dict(c, loi=f"{type(e).__name__}: {str(e)[:120]}")
        if kq.get("dat"):
            ly_nd = loc_noi_dung.ly_do(kq)
            if ly_nd:
                kq["dat"] = False
                kq["bo"] = ly_nd
        if kq.get("dat"):
            mau = kq.get("mau") or []
            lon, nho, tl = cdl.phan_loai(mau)
            kq["chu_de_lon"] = cdl.TEN_VN.get(lon, lon)
            kq["ngach_nho"] = nho
            tk_st, tk_desc = nc.kiem_tiktok(kq.get("handle"), kq.get("ten"))
            kq["tiktok_trang_thai"] = tk_st
            kq["tiktok_mo_ta"] = tk_desc
            if tk_st == "da_co":
                kq["dat"] = False
                kq["bo"] = f"TikTok da co: {tk_desc}"
            else:
                dat_ds.append(kq)
        ket_qua.append(kq)
        st = "DAT" if kq.get("dat") else (kq.get("bo") or kq.get("loi") or "loai")
        print(f"  [{i}/{len(ds_check)}] {kq.get('handle') or kq['cid']} | TV {kq.get('trung_vi_chung', '-')} | {st[:60]}")

    if that:
        san_log = _doc_json(SAN_LOG_KEY, {}) or {}
        hom_str = dt.date.today().isoformat()
        for _, ky in keys:
            san_log[ky] = hom_str
        _ghi_json(SAN_LOG_KEY, san_log)
        if ket_qua:
            with open(t.DANH_GIA, "a", encoding="utf-8") as f:
                for kq in ket_qua:
                    f.write(json.dumps(kq, ensure_ascii=False) + "\n")
            kho_du_lieu.dong_bo_kenh()
            kho_du_lieu.xuat_kenh_dat_gon()

    dd = dt.datetime.now().strftime("%d%m")
    tom_tat = {
        "luc": dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "that": that,
        "tu_khoa": [{"chu_de": n, "key": k} for n, k in keys],
        "da_cham": len(ket_qua),
        "dat": len(dat_ds),
        "kenh_dat": [
            {
                "cid": k["cid"], "handle": k.get("handle"), "ten": k.get("ten"),
                "sub": k.get("sub"), "trung_vi": k.get("trung_vi_chung"),
                "chu_de_lon": k.get("chu_de_lon"), "ngach_nho": k.get("ngach_nho"),
                "key": k.get("key"), "link": t.link(k),
            }
            for k in sorted(dat_ds, key=lambda x: -(x.get("trung_vi_chung") or 0))
        ],
    }
    if not that:
        print(f"THU: cham {len(ket_qua)}, DAT {len(dat_ds)}. Khong ghi de ket qua that.")
        return tom_tat
    os.makedirs(NC_DIR, exist_ok=True)
    _ghi_json(os.path.join(NC_DIR, f"san_kenh_no_{dd}.json"), tom_tat)
    _ghi_json(os.path.join(NC_DIR, "san_kenh_no_moi_nhat.json"), tom_tat)

    L = [
        f"# Săn kênh anh em từ nick/video nổ — {len(dat_ds)} kênh đạt ({tom_tat['luc']})", "",
        f"Từ khoá ({len(keys)}): " + ", ".join(f"`{k}`" for _, k in keys), "",
        "| Kênh | Sub | View TV | Chủ đề / Ngách | Từ khoá |", "|---|---|---|---|---|",
    ]
    for x in tom_tat["kenh_dat"]:
        L.append(f"| [{x['handle'] or x['ten']}]({x['link']}) | {x.get('sub') or '?'} | {x.get('trung_vi') or 0:,} | {x.get('chu_de_lon')} › {x.get('ngach_nho')} | {x.get('key')} |")
    if not tom_tat["kenh_dat"]:
        L.append("| (Chưa có kênh mới đạt ở lượt này) | — | — | — | — |")
    with open(os.path.join(NC_DIR, f"san_kenh_no_{dd}.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print(f"XONG SAN KENH NO: cham {len(ket_qua)}, DAT {len(dat_ds)}")
    return tom_tat


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--that", action="store_true")
    ap.add_argument("--thu", action="store_true")
    ap.add_argument("--so-key", type=int, default=8)
    ap.add_argument("--so-kenh", type=int, default=20)
    a = ap.parse_args()
    chay(that=bool(a.that and not a.thu), so_key=a.so_key, so_kenh=a.so_kenh)
