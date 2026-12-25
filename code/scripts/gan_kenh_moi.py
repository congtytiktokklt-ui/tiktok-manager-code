"""GAN KENH + XEP GIO + NAP VIDEO + BAT LICH cho nick moi da dang nhap (ban tong quat cua chuoi_89, 29/11).
Nguoi dung 29/11: "tu bat" lich khi du dieu kien; chu de chon "theo hieu qua" (trong so data/danh_gia_chu_de.json).

    py -X utf8 -u scripts/gan_kenh_moi.py 210,211,212          # THU: lap ke hoach, in ra, KHONG dung vao app
    py -X utf8 -u scripts/gan_kenh_moi.py 210,211,212 --that   # lam that: luu lich TAT → nap → kiem → BAT → ghi so

- Chi nhan profile: folder chinh, da dang nhap (co @ + cookie), CHUA co kenh trong lich, khong phai acc da ban.
- Kenh lay tu kho_kenh.kho() (da loai kenh dang nam trong lich app). Moi chu de chia theo trong so; profile ke nhau khac chu de.
- Gio: xep_gio.xep (2 bai/ngay cach 12 gio; cung server >= 20', cung thanh pho >= 5', khung 3 phut <= 6 bai; chon gio
  co he so cao — tien nghiem gio My + luot xem that, tu hoc — va rai tai render).
- Kenh chia phan nap RIENG mot luot (bai hoc 27/11 + 29/11: chay chung voi kenh Shorts thi diet_videos giet yt-dlp doc video dai).
    py -X utf8 -u scripts/gan_kenh_moi.py 407,408 --that --hen-bat-ngay 2   # 04/12: luu lich TAT, HEN tu bat sau 2 ngay
      (nguoi dung 04/12: "dat lich 2 ngay da chua dang voi"). Hen ghi vao data/hen_bat_lich.json; scripts/hen_bat_lich.py
      (goi moi gio tu nick_moi.py) toi han thi bat bang chuoi_89.bat() (ne +-15', kiem trung kenh, kenh khop ke hoach).
- 05/12 MAC DINH cho MOI nick moi (data/cau_hinh.json): nick_moi_cho_ngay=2 (luu TAT, hen bat sau 2 ngay) va
  nick_moi_bai_ngay=1 (chi giu 1 khung gio tot nhat). Co --hen-bat-ngay N / --bai-ngay N de ghi de (N=0 / 2 = cach cu).
- 07/12 THI NGHIEM CHU DE LON -> NGACH NHO: nick TEST moi (phan_lo.la_test) chia deu 15 chu de lon x ngach nho
  (scripts/thi_nghiem_chu_de_lon.py, ds nhom data/thi_nghiem_chu_de_lon_0712.json). Chi tu chay khi trang_thai=dang_gan;
  --thi-nghiem-cdl de xem truoc / ep. Nick trong data/nick_bao_ve.json khong bao gio vao.
    py -X utf8 -u scripts/gan_kenh_moi.py --tiep-do-dang [--that]   # 22/12: lam NOT luot bi cat giua chung (het gio task, mat dien):
      co ke_hoach + trang_thai nhung khong co ket_qua → truoc day nick da co kenh ma khong ghi so, khong hen bat = nam im mai.
- Nick co canh bao (it video, thu tai loi...) de TAT, ghi ly do. Ket qua: data/gan_kenh/<moc>/ke_hoach.json + trang_thai.json
"""
import collections, json, os, re, shutil, sys, time
import datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, kho_kenh
from cau_hinh import doc as doc_cau_hinh
THI_NGHIEM_CDL = "--thi-nghiem-cdl" in sys.argv   # 07/12: ep chia nick TEST vao thi nghiem chu de lon (xem thi_nghiem_chu_de_lon.py)


def profile_hop_le(pids):
    c = db_app.ket_noi(); cfg = doc_cau_hinh()
    fid = c.execute("select id from folders where name=?", (cfg["folder_chinh"],)).fetchone()[0]
    try: da_ban = {int(x) for x in json.load(open(os.path.join(DA, "data", "da_ban.json"), encoding="utf-8"))}
    except Exception: da_ban = set()
    co_kenh = {r[0] for r in c.execute("select profile_id from profile_schedules where youtube_url is not null and youtube_url != ''")}
    ok, bo = [], {}
    for pid in pids:
        r = c.execute("select folder_id, coalesce(tiktok_account,''), coalesce(cookie,'') from profiles where id=? and deleted_at is null", (pid,)).fetchone()
        if not r: bo[pid] = "không có profile"
        elif r[0] != fid: bo[pid] = "không ở folder chính"
        elif pid in da_ban: bo[pid] = "acc đã bán"
        elif not r[1] or not r[2]: bo[pid] = "chưa đăng nhập"
        elif pid in co_kenh: bo[pid] = "đã có kênh"
        else: ok.append(pid)
    host = {r[0]: (r[1] or "").split(".")[0] for r in c.execute("select id, proxy_host from profiles")}
    # 19/12: 'chiem 25 phut' chi lich chia phan khong phai 'short' (xep_gio.chiem_25)
    import xep_gio
    cu = [(pid, [int(x[:2]) * 60 + int(x[3:]) for x in json.loads(ts)], xep_gio.chiem_25(sp, ct))
          for pid, ts, sp, ct in c.execute("select s.profile_id, s.time_slots, s.split_enabled, s.content_type from profile_schedules s "
                                           "join profiles p on p.id=s.profile_id where s.enabled=1 and p.deleted_at is null")]
    return ok, bo, host, cu


def chon_kenh(n, chi_manh=False, tru_cid=()):
    """Chon n kenh: chu de theo trong so (mac dinh deu), xen ke; trong chu de: Shorts truoc chia phan, trung vi view cao truoc.
    04/12:
      - chi_manh=True (nick production, 70%): CHI ngach manh (trong so >= 1.0) + KHONG thu ngach moi.
      - tru_cid: cid da gan o luot truoc (tranh gan trung 1 kenh cho 2 nick khi goi 2 lan)."""
    import lua_chu_de
    if n <= 0:
        return []
    tru = set(tru_cid)
    ds = [k for k in kho_kenh.da_duyet() if k["cid"] not in tru]   # chi kenh Claude da duyet OK
    danh_gia = kho_kenh.doc_danh_gia_cd()
    so = lua_chu_de.so_moi()
    ts = lua_chu_de.uu_tien(danh_gia["trong_so"],so)
    ds = [k for k in ds if k["chu_de"] not in danh_gia["cam"]]
    if chi_manh:
        manh = {cd for cd,w in ts.items() if float(w)>=1}
        # Ngach dang kem chi thu o lo thu nghiem, khong duoc huong diem cua nhom lon.
        ds = [k for k in ds if k["chu_de"] in manh and lua_chu_de.lech_ngach(k,so)>=0]
    nhom = {}
    for k in ds: nhom.setdefault(k["chu_de"], []).append(k)
    # 08/12 de xuat D (nguoi dung duyet): uu tien kenh Shorts, roi kenh NHO < 50k sub (view TV 489 vs 213 kenh >=200k, Trung it hon), roi view
    import mo_bai
    def thu_tu_mo(k):
        thu=lua_chu_de.thu_tu(k,so)
        # Giu uu tien loai video va ngach. Xet ba mau mo dau truoc so nguoi dang ky.
        return (*thu[:2],-mo_bai.mau_kenh(k),*thu[2:])
    for v in nhom.values(): v.sort(key=thu_tu_mo)
    # 06/12: may "chu_de_rieng" (data/may.json) → chu de khong co trong trong_so cua may nay = 0 (khong lay chu de cua may khac)
    import cum
    w = {cd: float(ts.get(cd, 0.0 if cum.chu_de_rieng() else 1.0)) for cd in nhom}
    da = {cd: 0 for cd in nhom}; chon = []
    # 01/12: VONG THU CHU DE MOI (data/thu_chu_de.json) — chu de 'dang_thu' duoc giu cho truoc toi da ty_le_kham_pha
    # so nick moi lo, toi khi du so_nick_muc nick (tinh ca nick da gan truoc do trong kenh_youtube.json).
    # 04/12: chi nhom TEST mo vong thu ngach moi; production (chi_manh) bo qua.
    thu = kho_kenh.doc_json("thu_chu_de.json", {}) if not chi_manh else {}
    if thu:
        dang = collections.Counter(e.get("chu_de") for e in kho_kenh.doc_json("kenh_youtube.json", {}).get("phan_cong", []))
        suat = max(1, round(n * float(thu.get("ty_le_kham_pha", 0.15)))) if n >= 2 else 0
        for cd, tt in (thu.get("chu_de") or {}).items():
            while suat > 0 and len(chon) < n and w.get(cd,0)>0 and tt.get("trang_thai") in ("tim_kenh", "dang_thu", "loc_ngach") and nhom.get(cd) \
                    and dang[cd] + da.get(cd, 0) < int(tt.get("so_nick_muc", 6)):
                chon.append(nhom[cd].pop(0)); da[cd] = da.get(cd, 0) + 1; suat -= 1
    while len(chon) < n and any(nhom.values()):
        con = [cd for cd in nhom if nhom[cd] and w[cd] > 0]
        if not con: break
        cd = min(con, key=lambda c: (da[c] + 1) / w[c])          # chu de dang "thieu" nhat so voi trong so
        if chon and chon[-1]["chu_de"] == cd and len(con) > 1:   # tranh 2 profile ke nhau cung chu de
            cd = min((c for c in con if c != cd), key=lambda c: (da[c] + 1) / w[c])
        chon.append(nhom[cd].pop(0)); da[cd] += 1
    return chon


def dang_chay_khac():
    """Co tien trinh gan_kenh_moi khac dang song khong (khong tinh chinh minh). Khong doc duoc → coi nhu co."""
    try:
        import psutil
        return any("gan_kenh_moi.py" in " ".join(p.info["cmdline"] or []) and p.info["pid"] not in (os.getpid(), os.getppid())
                   for p in psutil.process_iter(["pid", "cmdline"]))
    except Exception: return True


def luot_do_dang(gio=36, goc=None):
    """Luot --that bi cat trong `gio` gio qua: co trang_thai.json ma khong co ket_qua.json."""
    goc = goc or os.path.join(DA, "data", "gan_kenh"); ra = []
    for d in sorted(os.listdir(goc)) if os.path.isdir(goc) else []:
        t = os.path.join(goc, d); tt = os.path.join(t, "trang_thai.json")
        if (os.path.exists(os.path.join(t, "ke_hoach.json")) and os.path.exists(tt) and not os.path.exists(os.path.join(t, "ket_qua.json"))
                and time.time() - os.path.getmtime(tt) < gio * 3600): ra.append(t)
    return ra


def loc_ke_hoach_cu(gan, lich, hop_le):
    """Ke hoach cu → (muc con lam duoc, {pid: ly do bo}). lich = {pid: youtube_url dang co trong app}.
    Bo nick da doi sang kenh khac, kenh da bi nick khac lay, nick khong con hop le (ban, doi folder, mat dang nhap)."""
    from urllib.parse import unquote
    def cua(u):
        m = re.search(r"youtube\.com/(@[^/?]+|channel/[^/?]+)", u or ""); return unquote(m.group(1)).lower() if m else ""
    chu = collections.defaultdict(set)
    for p, u in lich.items():
        if cua(u): chu[cua(u)].add(p)
    con, bo = [], {}
    for x in gan:
        p = x["pid"]; k = cua(x.get("kenh")) or unquote(x.get("handle") or "").lower(); dang = cua(lich.get(p))
        if not k: bo[p] = "kế hoạch thiếu kênh"
        elif p not in hop_le: bo[p] = "không còn hợp lệ"
        elif dang and dang != k: bo[p] = "đã đổi sang kênh khác"
        elif chu[k] - {p}: bo[p] = "kênh đã gắn cho nick khác"
        else: con.append(x)
    return con, bo


def lam_not(thu_muc, that, hen_bat_ngay):
    tep = os.path.join(thu_muc, "ke_hoach.json"); kh = json.load(open(tep, encoding="utf-8"))
    ok, bo_hl, _, _ = profile_hop_le([x["pid"] for x in kh["gan"]])
    hop_le = set(ok) | {p for p, ly in bo_hl.items() if ly == "đã có kênh"}
    c = db_app.ket_noi()
    lich = dict(c.execute("select profile_id, youtube_url from profile_schedules where youtube_url is not null and youtube_url != ''").fetchall()); c.close()
    con, bo = loc_ke_hoach_cu(kh["gan"], lich, hop_le)
    print(f"LÀM NỐT {os.path.basename(thu_muc)}: {len(con)}/{len(kh['gan'])} nick, bỏ {len(bo)} {bo}")
    if not that: return
    if not os.path.exists(tep + ".goc"): shutil.copy2(tep, tep + ".goc")
    kh["gan"] = con
    with open(tep + ".tmp", "w", encoding="utf-8") as f: json.dump(kh, f, ensure_ascii=False, indent=1)
    os.replace(tep + ".tmp", tep)
    ap_dung(thu_muc, hen_bat_ngay=hen_bat_ngay)


def lap_ke_hoach(pids, thu_muc, bai_ngay=2):
    import chuoi_89 as c
    import phan_lo
    ok, bo, host, cu = profile_hop_le(pids)
    # 04/12: production (70%) gan TRUOC va chi ngach manh; TEST (30%) gan phan con lai (du moi chu de + thu ngach moi).
    prod = [p for p in ok if not phan_lo.la_test(p)]
    test = [p for p in ok if phan_lo.la_test(p)]
    kenh_prod = chon_kenh(len(prod), chi_manh=True)
    tru = [k["cid"] for k in kenh_prod]
    # 07/12: THI NGHIEM chu de LON -> ngach NHO (scripts/thi_nghiem_chu_de_lon.py): nick TEST moi chia deu 15 chu de lon x ngach,
    # toi khi moi chu de du muc. Chi chay khi trang_thai=dang_gan (nguoi dung duyet) hoac --thi-nghiem-cdl (xem truoc/ep).
    import thi_nghiem_chu_de_lon as tn
    gan_tn = tn.chon_kenh(test, tru_cid=tru) if (THI_NGHIEM_CDL or tn.dang_chay()) and test else []
    co_tn = {p for p, _ in gan_tn}
    test = [p for p in test if p not in co_tn]
    kenh_test = chon_kenh(len(test), tru_cid=tru + [k["cid"] for _, k in gan_tn])
    gan = list(zip(prod, kenh_prod)) + gan_tn + list(zip(test, kenh_test))
    thieu = prod[len(kenh_prod):] + test[len(kenh_test):]
    import xep_gio   # 29/11: xep gio theo diem (gio dep + rai tai), thay chuoi_89.xep_gio
    gio = xep_gio.xep([p for p, _ in gan], {p: bool(k.get("chia_phan")) for p, k in gan}, host, cu, bo_qua=True, bai_ngay=bai_ngay) if gan else {}
    ket = [p for p, _ in gan if p not in gio]   # 11/12: het khung gio → tach rieng ket_gio (khong nham voi thieu_kenh)
    gan = [(p, k) for p, k in gan if p in gio]
    if bai_ngay == 1 and gio:   # 05/12: 1 bai/ngay -> giu khung gio diem cao nhat neu >1 slot
        hs, _, _ = xep_gio.he_so_gio()
        diem = lambda s: hs[xep_gio.gio_et_cua_phut_vn(int(s[:2]) * 60 + int(s[3:5]))]
        gio = {p: (g if len(g) <= 1 else [max(g, key=diem)]) for p, g in gio.items()}
    kh = {"tao_luc": dt.datetime.now().isoformat(timespec="seconds"), "bo": {str(k): v for k, v in bo.items()},
          "thieu_kenh": thieu, "ket_gio": ket,
          "gan": [dict(pid=pid, handle=k.get("handle"), kenh=c.t.link(k), cid=k["cid"], ten=k.get("ten"), sub=k.get("sub"),
                       quoc_gia=k.get("quoc_gia"), chu_de=k["chu_de"], chia=bool(k.get("chia_phan")), gio=gio[pid],
                       trung_vi=k.get("trung_vi_chung"),
                       **({"thi_nghiem": k["thi_nghiem"], "lon": k["lon"], "ngach": k["ngach"]} if k.get("thi_nghiem") else {}))
                  for pid, k in gan]}
    os.makedirs(thu_muc, exist_ok=True)
    json.dump(kh, open(os.path.join(thu_muc, "ke_hoach.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return kh


def ghi_so(kh, tt):
    """kenh_youtube.json (phan_cong) + link_DA_DUNG.txt cho profile da luu lich OK. Sao luu kenh_youtube.json moi ngay 1 lan."""
    tep = os.path.join(DA, "data", "kenh_youtube.json")
    sao = os.path.join(DA, "data", "sao_luu", f"kenh_youtube_truoc_gan_kenh_{dt.datetime.now():%d%m}.json")
    if not os.path.exists(sao): shutil.copy2(tep, sao)
    k = json.load(open(tep, encoding="utf-8")); hom_nay = f"{dt.date.today():%Y-%m-%d}"; n = 0; tn_moi = []
    with open(os.path.join(DA, "data", "tim_link_2110", "link_DA_DUNG.txt"), "a", encoding="utf-8") as f:
        for x in kh["gan"]:
            r = tt.get(str(x["pid"]), {})
            if r.get("luu") != "ok" or r.get("ghi"): continue
            k.setdefault("phan_cong", []).append({"profile_id": x["pid"], "kenh": x["handle"], "channel_id": x["cid"], "ten_kenh": x["ten"],
                "sub": x["sub"], "quoc_gia": x["quoc_gia"], "loai": "chia_phan" if x["chia"] else "shorts", "link": x["kenh"],
                "slots": x["gio"], "ngay_gan": hom_nay, "chu_de": x["chu_de"], "bat": r.get("bat"),
                **({"thi_nghiem": x["thi_nghiem"], "lon": x["lon"], "ngach": x["ngach"]} if x.get("thi_nghiem") else {})})
            if x.get("thi_nghiem") == "chu_de_lon":
                tn_moi.append({"pid": x["pid"], "lon": x["lon"], "ngach": x["ngach"], "cid": x["cid"], "handle": x["handle"],
                               "kenh": x["kenh"], "chu_de": x["chu_de"], "sub": x["sub"], "ngay_gan": hom_nay})
            f.write(f"{x['kenh']}\tprofile {x['pid']}\tlay {hom_nay} (gan_kenh_moi)\n"); r["ghi"] = True; n += 1
    import so_an_toan
    so_an_toan.ghi(tep, k, 2)
    if tn_moi:
        import thi_nghiem_chu_de_lon as tn
        print(f"Thí nghiệm chủ đề lớn: ghi nhận {tn.ghi_nhan(tn_moi)} nick → {tn.TEP}")
    return n


def ap_dung(thu_muc, chi=None, hen_bat_ngay=0):
    import chuoi_89 as c
    import nap68, ap_dung_2411 as ad
    c.KE_HOACH = os.path.join(thu_muc, "ke_hoach.json"); c.TRANG_THAI = os.path.join(thu_muc, "trang_thai.json")
    c.BAT_LICH = not hen_bat_ngay   # 04/12: hen bat -> luu TAT, khong bat ngay
    kh = json.load(open(c.KE_HOACH, encoding="utf-8"))
    if chi: kh_gan = [x for x in kh["gan"] if x["pid"] in chi]
    else: kh_gan = kh["gan"]
    chia = {x["pid"] for x in kh_gan if x["chia"]}; ngan = {x["pid"] for x in kh_gan if not x["chia"]}
    # 29/11: nap 'both' + diet_videos (giet yt-dlp doc tab /videos) KHONG chac — lot video dai 13/61 nick Shorts.
    # Nick Shorts nap bang contentType 'short' → app chi doc tab /shorts (kiem yt-dlp: 100/100 id thuoc tab shorts) nhung
    # gan nhan video_type='video' → voi nick Shorts, dem moi dong la shorts.
    goc_nap, goc_hd = nap68.nap, ad.hang_doi

    def nap_dung_loai(may, pid):
        if pid not in ngan: return goc_nap(may, pid)
        r = may.json_tool("schedule_import_channel", {"profile": pid, "contentType": "short"}, timeout=120)
        job = ((r or {}).get("jobId") or (r or {}).get("id")) if isinstance(r, dict) else None; kq = r
        for _ in range(40):
            if not job: break
            kq = may.json_tool("get_job", {"jobId": job, "wait_seconds": 55}, timeout=90)
            if isinstance(kq, dict) and kq.get("status") not in ("running", "queued", "pending"): break
        g = may.json_tool("schedule_get", {"profile": pid})
        return kq, g.get("videoCount"), g.get("byStatus")

    def hang_doi_dung_loai(conn, pid):
        rows, loai = goc_hd(conn, pid)
        return (rows, {"shorts": len(rows)}) if pid in ngan else (rows, loai)

    nap68.nap, ad.hang_doi = nap_dung_loai, hang_doi_dung_loai
    try:
        if chia: c.ap_dung(chia)    # luot rieng: khong co diet_videos
        if ngan: c.ap_dung(ngan)
    finally:
        nap68.nap, ad.hang_doi = goc_nap, goc_hd
    if not hen_bat_ngay:
        c.bat()                 # bat not profile bi hoan vi sat gio dang
    tt = c.doc_tt(); n = ghi_so(kh, tt); c.luu_tt(tt)
    if hen_bat_ngay:
        hen = [x["pid"] for x in kh["gan"] if tt.get(str(x["pid"]), {}).get("bat") == "de_tat"]
        if hen:
            import hen_bat_lich
            luc = hen_bat_lich.them(thu_muc, hen, hen_bat_ngay)
            print(f"HEN BAT {len(hen)} profile luc {luc}: {hen}")
    bat = [x["pid"] for x in kh["gan"] if tt.get(str(x["pid"]), {}).get("bat") == "ok"]
    tat = {x["pid"]: (tt.get(str(x["pid"]), {}).get("canh") or tt.get(str(x["pid"]), {}).get("loi") or "chưa xong")
           for x in kh["gan"] if x["pid"] not in bat}
    hen_bat = [x["pid"] for x in kh["gan"] if hen_bat_ngay and tt.get(str(x["pid"]), {}).get("bat") == "de_tat"]
    tat = {k: v for k, v in tat.items() if k not in hen_bat}   # 05/12: nick hen bat khong phai "canh bao"
    kq = {"bat": bat, "hen_bat": hen_bat, "de_tat": {str(k): v for k, v in tat.items()}, "ghi_so": n,
          "thieu_kenh": kh["thieu_kenh"], "ket_gio": kh.get("ket_gio", []), "bo": kh["bo"]}
    json.dump(kq, open(os.path.join(thu_muc, "ket_qua.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"KET QUA gan kenh: BAT {len(bat)}/{len(kh['gan'])}, HEN BAT {len(hen_bat)}, de TAT {len(tat)} {tat}, thieu kenh {kh['thieu_kenh']}, ket gio {kh.get('ket_gio', [])}, bo {kh['bo']}")
    return kq


if __name__ == "__main__":
    so = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--tiep-do-dang" in sys.argv:
        if dang_chay_khac(): print("Lượt gắn kênh khác đang chạy → chưa làm nốt"); sys.exit(0)
        hong = 0
        for t in luot_do_dang():   # 26/12: 1 thu muc hong khong lam dung cac thu muc sau
            try: lam_not(t, "--that" in sys.argv, int(doc_cau_hinh().get("nick_moi_cho_ngay", 0) or 0))
            except Exception as e: hong += 1; print(f"LÀM NỐT {os.path.basename(t)} lỗi: {e!r}"[:300])
        sys.exit(1 if hong else 0)
    if not so: sys.exit(__doc__)
    pids = [int(x) for x in so[0].split(",") if x.strip()]
    thu_muc = os.path.join(DA, "data", "gan_kenh", dt.datetime.now().strftime("%d%m_%H%M"))
    cfg = doc_cau_hinh()
    def _co(ten, md):
        return next((int(sys.argv[i + 1]) for i, a in enumerate(sys.argv) if a == ten and i + 1 < len(sys.argv)), md)
    hb = _co("--hen-bat-ngay", int(cfg.get("nick_moi_cho_ngay", 0) or 0))
    bn = _co("--bai-ngay", int(cfg.get("nick_moi_bai_ngay", 2) or 2))
    kh = lap_ke_hoach(pids, thu_muc, bai_ngay=bn)
    for x in kh["gan"]: print(f"  #{x['pid']} ← {x['handle']} [{x['chu_de']}]{' chia phần' if x['chia'] else ''} giờ {x['gio']}"
                              + (f"  ★TN chủ đề lớn: {x['lon']} / {x['ngach']}" if x.get("thi_nghiem") else ""))
    print(f"Kế hoạch: gắn {len(kh['gan'])}, thiếu kênh {kh['thieu_kenh']}, kẹt giờ {kh.get('ket_gio', [])}, bỏ {kh['bo']} → {thu_muc}")
    print(f"({bn} bài/ngày; " + (f"HẸN: lưu lịch TẮT, tự bật sau {hb} ngày)" if hb else "bật ngay)"))
    if "--that" in sys.argv: ap_dung(thu_muc, hen_bat_ngay=hb)
    else: print("(THỬ — chưa đụng vào app)")
