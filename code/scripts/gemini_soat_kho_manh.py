"""23/12: cho Gemini 4 (tai khoan Pro, agy) XEM THAT 1 video cua moi kenh DANG GAN DUOC ma chua tung duoc model manh xem.
Vi sao: 23/12 kho 241 kenh gan duoc thi 199 chua ai xem video, 29 chi model nhe xem (model nhe cho lot ~17% kenh xau).
    py -X utf8 scripts/gemini_soat_kho_manh.py [--so 230]           # THU: dem viec
    py -X utf8 scripts/gemini_soat_kho_manh.py --xem-lai --that      # xem lai kenh tung bi loai vi phim / the thao / tre em (luat 25/12)
    py -X utf8 scripts/gemini_soat_kho_manh.py [--so 230] --that    # xem + ghi: xau → kho_kenh_duyet.bo, tot → danh dau gemini4
Dung khi: het --so, han muc tuan Pro duoi HAN_SAN, hoac hong 5 lan lien. Chay lai thi lam tiep phan con."""
import collections, concurrent.futures as cf, datetime as dt, os, re, sys, time
S = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import gemini_youtube as g
import kho_kenh as kk
import khoa_viec
HAN_SAN = 0.45      # chua lai cho viec nguoi dung giao trong tuan


def con_han():
    import antigravity as ag
    h = ag.trang_thai_agy().get("han_con")
    return h is None or h >= HAN_SAN


def xem(k):
    v = g.yt_lay_video_mau(k["cid"], so=2)
    if not v: return k, None, "khong lay duoc video mau"
    x = g.xem_video(v[0]["url"], "soat_kenh", v[0].get("title", ""), f"Channel: {k.get('handle')}", viec_rieng="xem_lai_dat", giay=v[0].get("giay") or 0)
    if x.get("nguon") != "agy_neon" or x.get("dat") is None: return k, None, str(x.get("loi") or "khong phai Gemini 4")[:120]
    return k, x, ""


def xet(x):
    """→ (loai?, ly do). Kho dem khong ai xem truoc → ngach de gay cung khong lay."""
    if g.gemini4_loai(x): return True, g._ly_do_bo(x)
    if g.la_cat_phim_tv(x): return True, "Cảnh cắt từ phim hoặc chương trình truyền hình."
    if g._co(x.get("de_gay")): return True, "Ngách dễ gãy: " + g.canh_bao_gay([x])
    return False, str(x.get("ly_do") or "")[:200]


def bi_loai_luat_cu():
    """25/12: kenh Gemini tung loai vi phim / the thao / tre em, ten khong thuoc ngach de gay → xem lai theo luat moi."""
    import loc_noi_dung, kho_du_lieu
    da = g._doc_json(g.DA_XEM, {}) or {}; bo = kk.doc_duyet()["bo"]
    rx = re.compile(r"phim|thể thao|the thao|trẻ em|tre em|trẻ nhỏ|thiếu nhi|bản quyền|ban quyen|nba|nfl|anime|disney|marvel", re.I)
    return [{**k, "xem_lai": True} for k in kho_du_lieu.doc_kenh_dat()
            if (x := da.get(k["cid"])) and not x.get("dat") and loc_noi_dung.da_xem_luat_moi(x) is None and rx.search(x.get("ly_do") or "")
            and str(bo.get(k["cid"], "Gemini")).startswith("Gemini") and not loc_noi_dung.de_gay(k)]


def ghi(lo):
    """lo = [(kenh, ket qua)] → ghi 2 tep 1 lan, co khoa."""
    if not lo: return True
    for _ in range(20):
        if khoa_viec.giu(g.PHIEN, "soat kho gemini manh", file=["data/kho_kenh_duyet.json", "data/gemini_yt/da_xem.json"], gio=0.2): break
        time.sleep(15)
    else: return False
    try:
        da = g._doc_json(g.DA_XEM, {}) or {}
        bo = {}
        for k, x in lo:
            loai, ld = xet(x)
            cu = da.get(k["cid"]) or {"cid": k["cid"], "handle": k.get("handle"), "ten": k.get("ten") or "", "diem": None,
                                      "chu_de_lon": x.get("chu_de_lon"), "ngach_nho": x.get("ngach_nho"), "faceless": x.get("kieu_noi_dung") != "talking_head",
                                      "co_watermark": g._co(x.get("co_watermark")), "vi_pham": g._vi_pham(x), "videos": [x]}
            cu.update(dat=not loai, ly_do=ld, luat=2512, de_gay=g.canh_bao_gay([x]), luc=dt.datetime.now().isoformat(timespec="seconds"),
                      gemini4={"dat": not loai, "ly_do": ld, "diem": x.get("diem_tiem_nang_fl"),
                               "tho": {q: x.get(q) for q in ("dat", "kieu_noi_dung", "vi_pham", "co_watermark", "can_nghe_loi")}})
            da[k["cid"]] = cu
            if loai: bo[k["cid"]] = f"Gemini xem video: {ld[:120]}"
        g._ghi_json(g.DA_XEM, da)
        d = kk.doc_duyet()
        mo = {k["cid"]: d["bo"][k["cid"]] for k, x in lo if k.get("xem_lai") and k["cid"] not in bo and k["cid"] in d["bo"]}
        if bo or mo:
            d.setdefault("mo_lai", {}).update(mo); d["bo"] = {c: l for c, l in d["bo"].items() if c not in mo}     # mo_lai: may kia cung bo ly do cu
            d["bo"].update(bo); d["ok"] = [c for c in d["ok"] if c not in bo]
            g._ghi_json(os.path.join(g.DA, "data", "kho_kenh_duyet.json"), d)
        return True
    finally: khoa_viec.tha(g.PHIEN)


def lam(so, that, xem_lai=False):
    da = g._doc_json(g.DA_XEM, {}) or {}
    kho = kk.da_duyet()
    # 25/12: kenh nguoi dung tu chon thi khong soat lai bang luat chat (the thao / phim / tre em)
    ds = [k for k in kho if not k.get("nguoi_chon") and not (da.get(k["cid"]) or {}).get("gemini4")][:so]
    if xem_lai: ds = bi_loai_luat_cu()[:so]
    else:      # toi da nua suat cho the thao / phim / tre em dang cho xem theo luat moi
        cho = [k for k in kk.da_duyet(kk.kho(cho_xem=True))][:so // 2]
        ds = cho + ds[:so - len(cho)]
    print(f"{dt.datetime.now():%d/%m %H:%M} kho gan duoc {len(kho)}, chua model manh xem → lam {len(ds)}")
    if not that: return
    g._viec_giao[0] = True      # dung tran luot 'giao' (500/ngay) + Gemini 4
    dem = collections.Counter(); hong = 0; lo = []
    with cf.ThreadPoolExecutor(g.AGY_SONG_SONG) as ex:
        for i in range(0, len(ds), 9):
            if not con_han(): print("Han muc tuan Pro thap → dung, lan sau lam tiep"); break
            for k, x, loi in ex.map(xem, ds[i:i + 9]):
                if x is None:
                    dem["chua xem duoc"] += 1; hong += 1; print("  ?", k.get("handle"), loi); continue
                hong = 0; loai, ld = xet(x); dem["bo" if loai else "giu"] += 1; lo.append((k, x))
                print("  BO " if loai else "  GIU", k.get("handle"), k.get("chu_de"), "|", ld[:90])
            if ghi(lo): lo = []
            if hong >= 9: print("Hong lien tiep → dung"); break
    g._viec_giao[0] = False
    if lo and not ghi(lo): print("CHUA GHI DUOC", len(lo), "kenh vi khoa ban")
    print(f"{dt.datetime.now():%d/%m %H:%M} XONG {dict(dem)} | kho gan duoc con {len(kk.da_duyet())}")


if __name__ == "__main__":
    a = sys.argv
    lam(int(a[a.index("--so") + 1]) if "--so" in a else 230, "--that" in a, "--xem-lai" in a)
