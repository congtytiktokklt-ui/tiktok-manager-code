"""KHO KENH YouTube chua dung — dem va tim them (nguoi dung 29/11: tu tim kenh moi + chu de tot moi dem).

    py -X utf8 scripts/kho_kenh.py dem                 # so kenh dung duoc ngay, theo chu de
    py -X utf8 scripts/kho_kenh.py tim [--muc 150]     # thieu thi chay tim_99_link toi khi kho >= muc (chay dem, lau)
    py -X utf8 scripts/kho_kenh.py cho-duyet [120]     # in kenh chua duyet cho Claude doc
    py -X utf8 scripts/kho_kenh.py duyet <tep.json>    # gop ket qua Claude duyet {"ok":[cid], "bo":{cid: ly do}}
CHI kenh Claude duyet OK (data/kho_kenh_duyet.json) moi duoc gan cho nick (29/11: loc tu dong con lot hoat hinh tre em, bong da, meme).

Kenh DUNG DUOC = dat bo loc tim_99_link + loc so bo chuoi_89 (tre em, ban quyen, Nam A, trung chu...)
  - KHONG nam trong bat ky lich nao cua app (profile_schedules — bai hoc 29/11: chi doc link_DA_DUNG.txt thi gan trung)
  - khong thuoc chu de cam (data/danh_gia_chu_de.json "cam", mac dinh: game vui, khac)
  - tieu de mau khong nhieu game/thuong hieu (RE_LOAI_TIEU_DE)
  - kenh >= 100k sub phai da soat tich xanh = 'giu'
Trong so chu de (uu tien chu de hieu qua) doc tu data/danh_gia_chu_de.json — Claude cap nhat moi toi.
"""
from urllib.parse import unquote
import glob, json, os, re, subprocess, sys, time
from collections import Counter
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, loc_giau_mat, chu_de_lon

DANH_GIA_CD = os.path.join(DA, "data", "danh_gia_chu_de.json")
KHO_DUYET = os.path.join(DA, "data", "kho_kenh_duyet.json")   # {"ok": [cid], "bo": {cid: ly_do}} — Claude duyet moi toi
SHORTS_TOI_THIEU = 30
CAM_MAC_DINH = ["khac"]   # 06/12: nguoi dung cho lam game + meme → bo "game vui" khoi danh sach cam
# 29/11 loc tu dong con lot: hoat hinh tre em (Blaze), bong da, meme → loai them theo ten/handle
RE_LOAI_THEM = re.compile(r"(monster ?machines|blaze|paw ?patrol|peppa|spongebob|nick ?jr|disney|pokemon|football|soccer|futbol|slime)", re.I)  # 06/12: bo pov vi nguoi dung muon thu chu de POV (Claude duyet tay)


def doc_json(ten, mac=None):
    """Doc data/<ten> (json), loi/thieu → mac."""
    try: return json.load(open(os.path.join(DA, "data", ten), encoding="utf-8"))
    except (OSError, ValueError): return mac


def thieu_theo_chu_de(muc_cd=20, ds=None):
    """01/12: chu de TOT (trong so >= 1) hoac DANG THU ma kho (qua loc, chua dung) < muc_cd kenh → {chu_de: so kenh dang co}.
    Bai hoc 01/12: tong kho 316 >= 150 nen dem nao cung bo tim, trong khi quan su (tang fl nhanh nhat) chi con 1 kenh duyet."""
    ts, cam = doc_danh_gia_cd()["trong_so"], set(doc_danh_gia_cd()["cam"])
    co = Counter(k["chu_de"] for k in da_duyet(ds))
    can = {cd for cd, w in ts.items() if cd not in cam}   # 14/12 nguoi dung: chu de lon KHONG bo (ke ca trong so thap) — van tim kenh de thu ngach moi
    can |= {cd for cd, t in ((doc_json("thu_chu_de.json", {}) or {}).get("chu_de") or {}).items() if t.get("trang_thai") in ("tim_kenh", "dang_thu", "loc_ngach")}
    return {cd: co.get(cd, 0) for cd in sorted(can) if co.get(cd, 0) < muc_cd}


def doc_duyet():
    try:
        with open(KHO_DUYET, encoding="utf-8") as f: d = json.load(f)
    except (OSError, ValueError): d = {}
    d.setdefault("ok", []); d.setdefault("bo", {})
    return d


def cho_duyet(n=120):
    """Kenh trong kho CHUA duoc Claude duyet (ok/bo) — de Claude doc ten + tieu de mau va quyet.
    02/12: xep theo UU TIEN CHU DE truoc (chu de dang thu + trong so cao + it kenh OK), roi moi toi view,
    de chu de tot nhat (vd quan su 65 kho / 5 OK) khong bi ket cuoi hang."""
    d = doc_duyet(); xong = set(d["ok"]) | set(d["bo"])
    ds = kho()
    ok_cd = Counter(k["chu_de"] for k in ds if k["cid"] in set(d["ok"]))
    ts = (doc_danh_gia_cd().get("trong_so") or {})
    thu = {cd for cd, t in ((doc_json("thu_chu_de.json", {}) or {}).get("chu_de") or {}).items() if t.get("trang_thai") in ("tim_kenh", "dang_thu", "loc_ngach")}
    def diem(cd):
        return (1.3 if cd in thu else float(ts.get(cd, 1.0))) + (0.5 if ok_cd[cd] < 10 else 0)
    cho = [k for k in ds if k["cid"] not in xong]
    return sorted(cho, key=lambda k: (-diem(k["chu_de"]), -(k.get("trung_vi_chung") or 0)))[:n]


def doc_danh_gia_cd():
    try: d = json.load(open(DANH_GIA_CD, encoding="utf-8"))
    except (OSError, ValueError): d = {}
    d.setdefault("cam", CAM_MAC_DINH); d.setdefault("trong_so", {})
    return d


def kenh_trong_ke_hoach(gio=12):
    """21/12: kenh da chia cho nick moi trong data/gan_kenh/*/ke_hoach.json (tao trong `gio` gio) nhung CHUA luu vao app.
    19/12 ke hoach lap 15:44, 18:00 moi luu; 16:08 doi_kenh_1nick lay dung 8 kenh do → 8 nick moi trung kenh, khong bat duoc lich."""
    ds = []
    for t in glob.glob(os.path.join(DA, "data", "gan_kenh", "*", "ke_hoach.json")):
        try:
            if time.time() - os.path.getmtime(t) > gio * 3600: continue
            with open(t, encoding="utf-8") as f: gan = json.load(f).get("gan") or []
            for x in gan:
                if x.get("handle"): ds.append(f"https://www.youtube.com/{x['handle']}")
                if x.get("cid"): ds.append(f"https://www.youtube.com/channel/{x['cid']}")
        except (OSError, ValueError, AttributeError): continue
    return ds


def kenh_trong_app():
    """Tap @handle / channel/<id> (chu thuong) dang nam trong lich cua app (bat hay tat)
    + kenh cac MAY KHAC trong cum dang dung (02/12, scripts/cum.py — chua co data/cum.json thi khong co gi them)."""
    c = db_app.ket_noi(); ds = [u for (u,) in c.execute("select youtube_url from profile_schedules where youtube_url is not null and youtube_url != ''")]
    try:
        import cum
        if cum.ds_may(): ds += list(cum.kenh_may_khac())
    except Exception as loi:
        print(f"  [kho_kenh] khong hoi duoc cum: {loi}", file=sys.stderr)
    ds += kenh_trong_ke_hoach()
    ra = set()
    for u in ds:
        m = re.search(r"youtube\.com/(@[^/?]+|channel/[^/?]+)", u or "", re.I)
        # 06/12: giai ma %xx (link app luu "@%EC%82..." con kho luu "@사천꾹") — truoc day kenh ten unicode bi gan trung 2 nick (#6, #549)
        if m: ra.add(unquote(m.group(1)).lower())
    return ra


def kho(cho_soat=False, cho_xem=False):
    """→ list kenh dung duoc (dict danh_gia + 'chu_de'), sap theo trung vi view giam dan.
    cho_xem=True (25/12): kenh the thao / phim / tre em qua moi luat khac, ten khong thuoc ngach de gay, CHO Gemini xem theo luat moi.
    cho_soat=True: kenh >=100k sub CHUA soat tich xanh nhung da qua moi bo loc khac (22/12, cho kiem_tich_xanh.soat_kho)."""
    import chuoi_89 as c
    import loc_noi_dung
    import kiem_tich_xanh as kx
    con, _ = c.loc_so_bo(noi=True)
    da_xem = doc_json("gemini_yt/da_xem.json", {}) or {}
    tx = {x["cid"]: x["ket_luan"] for x in kx.ket_qua().values()}
    trong_app, cam = kenh_trong_app(), set(doc_danh_gia_cd()["cam"])
    # 06/12: may chia nuoc rieng (data/may.json: "quoc_gia_chi": [...] chi lay nuoc nay / "quoc_gia_loai": [...] bo nuoc nay;
    # kenh chua biet nuoc (None) van qua) — M1/M2 lam nuoc khac nhau, kho kenh danh gia van gop chung
    mj = doc_json("may.json", {}) or {}
    qg_chi = {x.lower() for x in mj.get("quoc_gia_chi") or []}; qg_loai = {x.lower() for x in mj.get("quoc_gia_loai") or []}
    nhan_ai = doc_json("cham_kenh/kenh.json", {}) or {}   # 30/12: ngach nho AI doc tieu de xep, dung truoc nhan tu khoa
    nhan_sua = (doc_json("kho_kenh_nhan_sua.json", {}) or {}).get("sua") or {}
    ra = []
    for k in con:
        qg = (k.get("quoc_gia") or "").lower()
        if qg and ((qg_chi and qg not in qg_chi) or qg in qg_loai): continue
        h = unquote(k.get("handle") or "").lower()
        if h in trong_app or f"channel/{k['cid']}".lower() in trong_app: continue
        lon = k.get("sub") is None or k["sub"] >= c.SUB_TICH_XANH   # 23/12: chua ro sub → van phai soat chinh chu (truoc coi la 0: lot @BBC, @CBSMornings)
        if cho_soat and not (lon and k["cid"] not in tx): continue
        if cho_xem and tx.get(k["cid"]) in ("bo", "xem"): continue
        if not cho_soat and not cho_xem and lon and tx.get(k["cid"]) != "giu": continue
        chon = bool(k.get("nguoi_chon"))   # 25/12: nguoi dung bam Dung tren web → the thao / phim / tre em van lam; cac luat khac giu nguyen
        if loc_noi_dung.ly_do(k, loc_noi_dung.NHOM_NGUOI_CHON): continue   # 14/12: tre em / sung that / phim / khong phai khan gia My / phan cam
        if (k.get("so_shorts_mau") or 0) < SHORTS_TOI_THIEU: continue   # 06/12: chi lam Short, kenh < 30 Shorts trong 60 moi nhat bi loai
        mau = k.get("mau") or []
        # 25/12 nguoi dung duyet noi kho dem: the thao / phim / tre em chi vao kho khi ten khong de gay VA Gemini da xem video theo luat moi
        nguong = max(2, len(mau) // 4)
        if not chon and mau and sum("prank" in s.lower() for s in mau) >= nguong: continue
        can_xem = not chon and bool(k.get("can_xem") or RE_LOAI_THEM.search((k.get("ten") or "") + " " + h) or loc_noi_dung.ly_do(k)
                                    or (mau and sum(1 for s in mau if c.RE_LOAI_TIEU_DE.search(s)) >= nguong))
        if can_xem and loc_noi_dung.de_gay(k): continue
        moi = loc_noi_dung.da_xem_luat_moi(da_xem.get(k["cid"]))
        if cho_xem and not (can_xem and moi is None): continue
        if not cho_xem and can_xem and not moi: continue
        # 07/12: loc NGON NGU theo tieu de mau (lot kenh Hindi/Urdu chu Latin, kenh noi dung Tho Nhi Ky...) — chu_de_lon.tieng_anh
        # 29/12: kenh nguoi dung tu bam Dung (Gemini da xem: khong can hieu loi) → khong loai vi tieu de tieng khac, app viet lai tieu de
        if mau and not chon and not chu_de_lon.tieng_anh(mau)[0]: continue
        cd = c.dung_chu_de(k) or c.m.chu_de_cua(k)
        # 16/12: chuan hoa nhan theo tieu de video that (tranh lech nhan tim tu khoa), uu tien nhan da sua tay
        ngach_nho = "?"
        ai = nhan_ai.get(k["cid"]) or {}; cd_ai = chu_de_lon.nhan_tu_ngach(ai.get("lon"), ai.get("nho"))
        if cd_ai: cd, ngach_nho = cd_ai, ai["nho"]   # 30/12: dung tren ca nhan sua tay 08/12 (33 kenh lech nhau, phan lon nhan AI dung hon)
        elif k["cid"] in nhan_sua: cd = nhan_sua[k["cid"]].get("chu_de") or cd
        elif mau:
            cd_moi, _, ngach_nho = chu_de_lon.chuan_hoa_nhan(mau, cd)
            if ngach_nho != "?": cd = cd_moi or cd
            elif ai: cd = "doi song"   # AI doc roi khong ngach nao hop: dung giu ten tu khoa luc tim (@ChinaInsider "hoat hinh")
        cd_lon = chu_de_lon.NHAN_CU_SANG_LON.get(cd, cd)
        if cd in cam and not chon: continue
        if loc_giau_mat.la_nau_an(cd) and loc_giau_mat.cham(k)[0] == "lo_mat": continue   # 06/12: nau an chi lay kenh giau mat
        ra.append({**k, "chu_de": cd, "chu_de_lon": cd_lon, "ngach_nho": ngach_nho})
    # 21/12 nguoi dung duyet: kenh nguon 20-100k sub len truoc (nick theo kenh >=100k dung 42%, 20-100k chi 13%; kenh nho khong cho soat tich xanh)
    return sorted(ra, key=lambda k: (not (20_000 <= (k.get("sub") or 0) < 100_000), -(k.get("trung_vi_chung") or 0)))


def da_duyet(ds=None, gac=True):
    """06/12 nguoi dung: KHONG can duyet tay. Moi kenh trong kho (da qua bo loc tu dong) deu gan duoc, tru kenh da danh dau 'bo'
    (data/kho_kenh_duyet.json van dung de loai tay khi can)."""
    bo = set(doc_duyet()["bo"])
    # 08/12: kenh da bi THAY khoi nick (doi kenh vi flop / 141 / het video — kenh_youtube.json "kenh_da_dung") khong quay lai kho
    try:
        with open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8") as f:
            kd = json.load(f).get("kenh_da_dung") or []
        bo |= {x.get("channel_id") for x in kd if x.get("channel_id")}
        bo_h = {unquote(str(x.get("kenh") or "")).lower().rstrip("/").split("/")[-1] for x in kd if x.get("kenh")}
    except (OSError, ValueError):
        bo_h = set()
    bo_h |= set(doc_json("cham_kenh/da_dang.json", {}) or {})   # 29/12: kenh nick minh (ca cum) da tung dang → gan lai la trung video
    # 01/01: kenh da hua cho 1 nick (chua doi) thi khong gan cho nick khac
    bo_h |= {str(x.get("handle") or "").lower() for x in (doc_json("kenh_chi_dinh.json", {}) or {}).values() if not x.get("xong")}
    nguon = kho() if ds is None else ds
    ra = [k for k in nguon if k["cid"] not in bo and (k.get("handle") or "").strip()   # 28/12: kenh khong co @ thi khong gan duoc
          and unquote(k.get("handle") or "").lower() not in bo_h]
    # 23/12: kenh Gemini 4 da XEM VIDEO va cho dat dung truoc (thu tu cu giu nguyen trong tung nhom)
    da = doc_json("gemini_yt/da_xem.json", {}) or {}
    ra = sorted(ra, key=lambda k: not ((da.get(k["cid"]) or {}).get("gemini4") or {}).get("dat"))
    if gac:   # 28/12 nguoi dung duyet: kenh cham hang D thi gac lai (khong xoa), moi chu de lon luon con kenh
        try:
            import cham_kenh
            ra = cham_kenh.gac(ra)
        except Exception as loi: print("  [cham_kenh] bỏ qua:", repr(loi)[:120], file=sys.stderr)
    return ra


def dem(ds=None):
    if ds is None: ds = kho()
    ok = {k["cid"] for k in da_duyet(ds)}
    d_duyet = doc_duyet(); xong = set(d_duyet["ok"]) | set(d_duyet["bo"])
    so_cho = sum(1 for k in ds if k["cid"] not in xong)
    theo = Counter(k["chu_de"] for k in ds if k["cid"] in ok)
    print(f"KHO KENH qua loc: {len(ds)} | gan duoc sau loc: {len(ok)} | chua xem tay (co the trung nhom tren): {so_cho}")
    for cd, n in theo.most_common(): print(f"  {cd}: {n}")
    return len(ok), dict(theo)


def xuat_cho_duyet(n=120):
    """In kenh cho duyet dang gon (cid | handle | ten | sub | chu de | 6 tieu de mau) cho Claude doc."""
    for k in cho_duyet(n):
        mau = " || ".join((k.get("mau") or [])[:5])   # 02/12: gon hon de duyet 250 kenh/toi khong ton them token
        print(f"{k['cid']} | {k.get('handle')} | {k.get('ten')} | sub {k.get('sub')} | {k.get('quoc_gia')} | {k['chu_de']}"
              f"{' | chia phan' if k.get('chia_phan') else ''} | {mau[:300]}")


def tim(muc):
    # 20/12: muc 150 qua it — luat doi kenh (25 nick/ngay/may) + nick het video + nick moi dung het kho trong 1 ngay
    # (M1 19/12 18:30 kho 175 → 20/12 con 0, 120 nick chet view + 14 nick het video khong co kenh thay)
    muc = max(muc, 300)
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | % { $_.CommandLine }"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    if "tim_99_link" in r or "tim_link_yt" in r: print("Đang có lượt tìm kênh khác chạy → thoát (không chạy chồng)"); return
    import datetime as dt
    import time
    ra = {"luc": dt.datetime.now().isoformat(timespec="seconds"), "muc": muc, "buoc": []}
    truoc = {k["cid"] for k in da_duyet(kho())}
    def buoc(tep, *tham_so, env=None, gioi_han=None):
        bat_dau = time.monotonic()
        try:
            lenh = [sys.executable, "-X", "utf8", "-u", os.path.join(S, tep), *tham_so]
            ma = subprocess.run(lenh, cwd=DA, env=env, timeout=gioi_han).returncode
        except subprocess.TimeoutExpired:
            print(tep, "het gio", gioi_han, "giay → dung buoc, chay tiep")
            ma = 0
        except OSError as loi:
            print(tep, type(loi).__name__)
            ma = -1
        ra["buoc"].append(dict(tep=tep, ma=ma, giay=round(time.monotonic()-bat_dau)))
        if ma:
            print("Buoc loi", tep, ma)
    # 22/12: tu khoa cu da tim het + viec tim chu de moi khong con ai goi tu 14/12 → moi dem Gemini Pro nghi tu khoa hep moi + ≤2 chu de moi
    buoc("nghi_tu_khoa.py", "--that", gioi_han=25 * 60)
    # 22/12: 6 → 24 key: tu khoa ngach hep (tu video dang no) ra ~1,2 kenh dung duoc/key, tu khoa cu da can
    buoc("san_kenh_no.py", "--that", "--so-key", "24", "--so-kenh", "60", gioi_han=40 * 60)
    # 21/12: nghien_cuu_yt (chu de MOI) chuyen ra SAU tim_99_link + gioi han 90 phut. Dem 20/12 no an ~6 gio, tim_99_link
    # chay cuoi roi bi cat 420' → kho chu de dang no (DIY, nha cua, xe, quan su, nau an) = 0 kenh, luat doi kenh dung han.
    ds = kho()
    n, _ = dem(ds)
    thieu = thieu_theo_chu_de(ds=ds)
    ra["truoc_tim"] = n
    ra["so_chu_de_thieu"] = len(thieu)
    if n < muc or thieu:
        import tim_99_link as m
        dat = set()
        for k in m.t.tung_dong(m.t.DANH_GIA):
            if k.get("dat"): dat.add(k["cid"])
            else: dat.discard(k["cid"])
        muc_tieu = len(dat) + max(int((muc - n) * 2), 20 * len(thieu), 10)
        print(f"Kho {n}/{muc}, co {len(dat)} kenh dat theo lan cham cuoi, muc tieu {muc_tieu}")
        buoc("tim_99_link.py", "--muc-tieu", str(muc_tieu), env={**os.environ, "CHI_CHU_DE": "|".join(thieu)})
    buoc("kiem_tich_xanh.py", "--soat-kho", "--so", "40")
    buoc("nghien_cuu_yt.py", "--tu-dong", "--nhap-kho", gioi_han=90 * 60)
    buoc("kho_du_lieu.py", "dong-bo")
    cuoi = kho()
    sau = {k["cid"] for k in da_duyet(cuoi)}
    ra["gan_duoc"], ra["theo_chu_de"] = dem(cuoi)
    ra.update(moi=len(sau - truoc), roi_kho=len(truoc - sau), dau_ky=len(truoc),
              thieu=thieu_theo_chu_de(ds=cuoi))
    ra["xong"] = dt.datetime.now().isoformat(timespec="seconds")
    tep = os.path.join(DA, "data", "gan_kenh", "lan_tim.json")
    os.makedirs(os.path.dirname(tep), exist_ok=True)
    with open(tep + ".tmp", "w", encoding="utf-8") as f:
        json.dump(ra, f, ensure_ascii=False)
    os.replace(tep + ".tmp", tep)
    return int(any(x["ma"] for x in ra["buoc"]))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] == "dem": dem()
    elif a[0] == "tim": sys.exit(tim(int(a[a.index("--muc") + 1]) if "--muc" in a else 150))
    elif a[0] == "cho-duyet": xuat_cho_duyet(int(a[1]) if len(a) > 1 else 120)
    elif a[0] == "duyet":   # duyet <tep json {"ok":[cid], "bo":{cid: ly do}}> — gop vao kho_kenh_duyet.json
        moi = json.load(open(a[1], encoding="utf-8")); d = doc_duyet()
        d["ok"] = sorted(set(d["ok"]) | set(moi.get("ok", [])) - set(moi.get("bo", {})))
        d["bo"].update(moi.get("bo", {}))
        json.dump(d, open(KHO_DUYET, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print(f"Da gop: ok {len(d['ok'])}, bo {len(d['bo'])}"); dem()
    else: sys.exit(__doc__)
