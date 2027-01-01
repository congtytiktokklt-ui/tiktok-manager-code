# -*- coding: utf-8 -*-
"""KET QUA THAT CUA VIDEO TU LAM (01/01/2027). Chi doc app, 0 luot AI. Task "do video tu lam" 3 gio/lan, chi o may co video tu lam (M1).
Vi sao: do_luot_xem chi do nick DANG BAT lich, ma nick tu lam video thi lich da tat → 25/29 bai khong ai do, day chuyen dung tiep ma khong biet bai nao thang.
Vong: dang → do 3 gio/lan → cham o moc 24 gio so voi MUC THUONG cua chinh nick do → web (Lam video) + tai_lieu/cong_ty/05_ket_qua_video_tu_lam.md → AI doc truoc khi chon phim moi.

    py -X utf8 scripts/ket_qua_tu_lam.py            # THU: in bang cham tu so da co
    py -X utf8 scripts/ket_qua_tu_lam.py --that     # doc so xem moi, ghi so
Cham: lan do DAU TIEN sau 24 gio (chia view_24h) hoac sau 48 gio (chia view_48h), muc thuong = giua 20 bai gan nhat KHONG tu lam cua nick, trong kho_video.
Duoi 24 gio thi chua cham. Duoi IT bai thi chi la dau hieu, khong ket luan.
"""
import collections, json, os, statistics as st, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
KHO = os.path.join(DA, "data", "ket_qua_tu_lam"); DO, MUC = (os.path.join(KHO, x) for x in ("do.json", "muc_thuong.json"))
BAI = os.path.join(DA, "tai_lieu", "cong_ty", "05_ket_qua_video_tu_lam.md")
THEO = 8 * 86400   # do toi 8 ngay tuoi
IT = 15            # duoi 15 bai: chua ket luan (luat_bao_cao muc 5)
DAI = 120          # tu 2 phut: kieu cat dung lai phim dai


def _doc(p, md):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return md


def muc_thuong(nick, tu_lam: set) -> dict:
    """{pid: {"24": [giua, so bai], "48": ...}} tu kho_video, bo bai tu lam / rieng tu / da xoa."""
    gom = collections.defaultdict(list)
    with open(os.path.join(DA, "data", "kho_video", "kho_video.jsonl"), encoding="utf-8") as f:
        for l in f:
            try: x = json.loads(l)
            except ValueError: continue
            if x.get("pid") in nick and x.get("aweme") not in tu_lam and not x.get("rieng_tu") and not x.get("da_xoa"): gom[x["pid"]].append(x)
    ra = {}
    for p, xs in gom.items():
        xs.sort(key=lambda x: x.get("tao") or "")
        for m in ("24", "48"):
            v = [x[f"view_{m}h"] for x in xs if x.get(f"view_{m}h") is not None][-20:]
            if len(v) >= 10: ra.setdefault(str(p), {})[m] = [st.median(v), len(v)]
    return ra


def cham(b: dict | None, muc: dict | None) -> dict | None:
    """{xem, gio, thuong, ti} o moc dau tien sau 24 gio. ti None = nick chua du 10 bai cu de so. None = chua toi 24 gio."""
    d = next((x for x in (b or {}).get("do") or [] if x[0] >= 24), None)
    if not d: return None
    m = ((muc or {}).get("24" if d[0] < 48 else "48") or [None])[0]
    return {"xem": d[1], "gio": round(d[0]), "thuong": round(m) if m else None, "ti": round(d[1] / m, 2) if m else None}


def them_kq(hen: list) -> dict:
    """Gan kq + so xem moi nhat vao tung bai da len (video_tu_lam.da_hen), tra tong. Doc tep, khong goi app."""
    s, muc = _doc(DO, {}), _doc(MUC, {}); ti = []
    for x in hen:
        b = (s.get("bai") or {}).get(str(x.get("bai")))
        if x["tt"] != "len" or not b: continue
        if b.get("do"): x["xem"] = b["do"][-1][1]
        x["giay"] = x.get("giay") or b.get("giay"); k = cham(b, muc.get(str(x["nick"])))
        if k: x["kq"] = k
        if k and k["ti"] is not None: ti.append((k["ti"], x.get("giay") or 0))
    nhom = lambda ds: {"n": len(ds), "hon": sum(t > 1 for t in ds), "giua": round(st.median(ds), 2) if ds else None}
    return {"luc": s.get("luc"), **nhom([t for t, _ in ti]), "dai": nhom([t for t, g in ti if g >= DAI]), "ngan": nhom([t for t, g in ti if 0 < g < DAI]),
            "doi": sum(x["tt"] == "len" and not x.get("kq") for x in hen)}


def do(hen: list, doc_bai, nay=None) -> dict:
    """Doc so xem bai con trong 8 ngay, noi vao so. Nick doc hong thi giu so cu, ghi vao 'hong'."""
    s = _doc(DO, {}); so = s.setdefault("bai", {}); can = collections.defaultdict(list); hong = []
    for x in hen:
        if x["tt"] == "len" and x.get("bai") and (nay or time.time()) - (x["luc"] or 0) < THEO: can[x["nick"]].append(x)
    for p, xs in sorted(can.items()):
        try: L = {str(b["awemeId"]): b for b in doc_bai(p) or []}
        except Exception as e: L = {}; print(f"  #{p} chua doc duoc: {str(e)[:100]}", flush=True)
        if not L: hong.append(p); continue
        for x in xs:
            b = L.get(str(x["bai"]))
            if not b: continue
            g = round(((nay or time.time()) - b["createTime"]) / 3600, 1); y = so.setdefault(str(x["bai"]), {"nick": p, "ma": x["ma"], "ten": x["ten"], "luc": b["createTime"], "do": []})
            y["giay"] = round(b["duration"] / 1000); y["do"].append([g, b["play"], b.get("like"), b.get("comment"), b.get("share")])
    s.update(luc=time.strftime("%Y-%m-%d %H:%M"), doc=len(can) - len(hong), hong=hong); return s


def nhan_xet(k: dict) -> str:
    if not k["n"]: return "Chưa bài nào đủ 24 giờ để chấm."
    return f"{k['hon']}/{k['n']} bài hơn mức thường của nick, bài đứng giữa đạt {round(k['giua'] * 100)}%."


def viet(hen: list, tong: dict, goc, da_dung=()) -> str:
    """Bai cho AI dung video. KHONG ghi gio do de noi dung khong doi thi kho chung khong day lai."""
    L = sorted((x for x in hen if (x.get("kq") or {}).get("ti") is not None), key=lambda x: -x["kq"]["ti"]); n = lambda v: f"{v:,}".replace(",", ".")
    d, g = tong["dai"], tong["ngan"]
    ra = ["# Video tự làm: bài nào thắng, bài nào thua", "", "Máy tự viết (`scripts/ket_qua_tu_lam.py`), đừng sửa tay. ĐỌC TRƯỚC KHI CHỌN PHIM GỐC.",
          "Tỉ lệ = lượt xem ở lần đo đầu tiên sau 24 giờ chia cho mức thường của chính nick đó ở cùng tuổi bài. Trên 1 là thắng.", "", "**Tổng:** " + nhan_xet(tong)]
    for ten, k in (("Từ 2 phút", d), ("Dưới 2 phút", g)):
        if k["n"]: ra.append(f"- {ten}: {k['hon']}/{k['n']} bài hơn mức thường, bài giữa {round(k['giua'] * 100)}%" + (" (ít bài, mới là dấu hiệu)." if k["n"] < IT else "."))
    ra += ["", "| Tỉ lệ | Nick | Dài | Xem / mức thường | Tên bài | Phim gốc |", "|---|---|---|---|---|---|"]
    ra += [f"| {x['kq']['ti']} | #{x['nick']} | {x.get('giay') or '?'}s | {n(x['kq']['xem'])} / {n(x['kq']['thuong'])} | {x['ten'].replace('|', '/')} | {(goc(x) or {}).get('link', '')} |" for x in L]
    return "\n".join(ra + ["", "Cách dùng: xem phim gốc, câu mở đầu của bài trên 1 để học; đừng lặp kiểu chuyện và kiểu mở đầu của bài dưới 0,3 trên cùng nick. Ghi vào `ket_qua.md` phim mới giống bài nào trong bảng."]
                     + (["", "**Phim ĐÃ DÙNG, không nick nào được chọn lại:** " + ", ".join(sorted(da_dung))] if da_dung else []) + [""])


def chay(that: bool) -> int:
    import canh_beta, video_tu_lam as v
    from ghi_ben import ghi_json
    so = v._so_dang()
    if not so: print("may nay khong co video tu lam" if so == [] else "chua doc duoc so dang"); return 0 if so == [] else 1
    hen = v.da_hen(so, time.time())
    if that:
        s = do(hen, canh_beta.doc_bai); os.makedirs(KHO, exist_ok=True); ghi_json(DO, s, 30)
        ghi_json(MUC, {**_doc(MUC, {}), **muc_thuong({x["nick"] for x in hen}, {str(x["bai"]) for x in hen if x.get("bai")})}, 30)
        print(f"{s['luc']} doc {s['doc']} nick, hong {s['hong']}")
    tong = them_kq(hen); print(nhan_xet(tong), tong)
    tep = {str(x.get("ma")): os.path.join(DA, str(x.get("tep") or "")) for x in so}
    def goc(x):
        try: return v._goc(os.path.dirname(tep[x["ma"]]))
        except (KeyError, AttributeError): return None
    chu = viet(hen, tong, goc, v.phim_da_dung())
    if not that: print(chu); return 0
    try: cu = open(BAI, encoding="utf-8").read()
    except OSError: cu = ""
    if tong["n"] and chu != cu:
        with open(BAI, "w", encoding="utf-8", newline="\n") as f: f.write(chu)
    return 1 if s["hong"] and not s["doc"] else 0


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True); sys.exit(chay("--that" in sys.argv[1:]))
