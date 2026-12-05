"""GAN KENH + XEP GIO + NAP VIDEO + BAT LICH cho nick moi da dang nhap (ban tong quat cua chuoi_89, 29/11).
Nguoi dung 29/11: "tu bat" lich khi du dieu kien; chu de chon "theo hieu qua" (trong so data/danh_gia_chu_de.json).

    py -X utf8 -u scripts/gan_kenh_moi.py 210,211,212          # THU: lap ke hoach, in ra, KHONG dung vao app
    py -X utf8 -u scripts/gan_kenh_moi.py 210,211,212 --that   # lam that: luu lich TAT → nap → kiem → BAT → ghi so

- Chi nhan profile: folder chinh, da dang nhap (co @ + cookie), CHUA co kenh trong lich, khong phai acc da ban.
- Kenh lay tu kho_kenh.kho() (da loai kenh dang nam trong lich app). Moi chu de chia theo trong so; profile ke nhau khac chu de.
- Gio: xep_gio.xep (2 bai/ngay cach 12 gio; cung server >= 20', cung thanh pho >= 5', khung 3 phut <= 6 bai; chon gio
  co he so cao — tien nghiem gio My + luot xem that, tu hoc — va rai tai render).
- Kenh chia phan nap RIENG mot luot (bai hoc 27/11 + 29/11: chay chung voi kenh Shorts thi diet_videos giet yt-dlp doc video dai).
- Nick co canh bao (it video, thu tai loi...) de TAT, ghi ly do. Ket qua: data/gan_kenh/<moc>/ke_hoach.json + trang_thai.json
"""
import collections, json, os, re, shutil, sys, time
import datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app, kho_kenh
from cau_hinh import doc as doc_cau_hinh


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
    cu = [(pid, [int(x[:2]) * 60 + int(x[3:]) for x in json.loads(ts)], bool(sp))
          for pid, ts, sp in c.execute("select s.profile_id, s.time_slots, s.split_enabled from profile_schedules s join profiles p on p.id=s.profile_id "
                                   "where s.enabled=1 and p.deleted_at is null")]
    return ok, bo, host, cu


def chon_kenh(n):
    """Chon n kenh: chu de theo trong so (mac dinh deu), xen ke; trong chu de: Shorts truoc chia phan, trung vi view cao truoc."""
    ds = kho_kenh.da_duyet(); ts = kho_kenh.doc_danh_gia_cd()["trong_so"]   # chi kenh Claude da duyet OK
    nhom = {}
    for k in ds: nhom.setdefault(k["chu_de"], []).append(k)
    for v in nhom.values(): v.sort(key=lambda k: (bool(k.get("chia_phan")), -(k.get("trung_vi_chung") or 0)))
    w = {cd: float(ts.get(cd, 1.0)) for cd in nhom}
    da = {cd: 0 for cd in nhom}; chon = []
    # 01/12: VONG THU CHU DE MOI (data/thu_chu_de.json) — chu de 'dang_thu' duoc giu cho truoc toi da ty_le_kham_pha
    # so nick moi lo, toi khi du so_nick_muc nick (tinh ca nick da gan truoc do trong kenh_youtube.json).
    thu = kho_kenh.doc_json("thu_chu_de.json", {})
    if thu:
        dang = collections.Counter(e.get("chu_de") for e in kho_kenh.doc_json("kenh_youtube.json", {}).get("phan_cong", []))
        suat = max(1, round(n * float(thu.get("ty_le_kham_pha", 0.15)))) if n >= 2 else 0
        for cd, tt in (thu.get("chu_de") or {}).items():
            while suat > 0 and len(chon) < n and tt.get("trang_thai") in ("tim_kenh", "dang_thu") and nhom.get(cd) \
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


def lap_ke_hoach(pids, thu_muc):
    import chuoi_89 as c
    ok, bo, host, cu = profile_hop_le(pids)
    kenh = chon_kenh(len(ok))
    n = min(len(ok), len(kenh))
    gan = list(zip(ok[:n], kenh[:n]))
    import xep_gio   # 29/11: xep gio theo diem (gio dep + rai tai), thay chuoi_89.xep_gio
    gio = xep_gio.xep([p for p, _ in gan], {p: bool(k.get("chia_phan")) for p, k in gan}, host, cu) if gan else {}
    kh = {"tao_luc": dt.datetime.now().isoformat(timespec="seconds"), "bo": {str(k): v for k, v in bo.items()},
          "thieu_kenh": [p for p in ok[n:]],
          "gan": [dict(pid=pid, handle=k.get("handle"), kenh=c.t.link(k), cid=k["cid"], ten=k.get("ten"), sub=k.get("sub"),
                       quoc_gia=k.get("quoc_gia"), chu_de=k["chu_de"], chia=bool(k.get("chia_phan")), gio=gio[pid],
                       trung_vi=k.get("trung_vi_chung")) for pid, k in gan]}
    os.makedirs(thu_muc, exist_ok=True)
    json.dump(kh, open(os.path.join(thu_muc, "ke_hoach.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    return kh


def ghi_so(kh, tt):
    """kenh_youtube.json (phan_cong) + link_DA_DUNG.txt cho profile da luu lich OK. Sao luu kenh_youtube.json moi ngay 1 lan."""
    tep = os.path.join(DA, "data", "kenh_youtube.json")
    sao = os.path.join(DA, "data", "sao_luu", f"kenh_youtube_truoc_gan_kenh_{dt.datetime.now():%d%m}.json")
    if not os.path.exists(sao): shutil.copy2(tep, sao)
    k = json.load(open(tep, encoding="utf-8")); hom_nay = f"{dt.date.today():%Y-%m-%d}"; n = 0
    with open(os.path.join(DA, "data", "tim_link_2110", "link_DA_DUNG.txt"), "a", encoding="utf-8") as f:
        for x in kh["gan"]:
            r = tt.get(str(x["pid"]), {})
            if r.get("luu") != "ok" or r.get("ghi"): continue
            k.setdefault("phan_cong", []).append({"profile_id": x["pid"], "kenh": x["handle"], "channel_id": x["cid"], "ten_kenh": x["ten"],
                "sub": x["sub"], "quoc_gia": x["quoc_gia"], "loai": "chia_phan" if x["chia"] else "shorts", "link": x["kenh"],
                "slots": x["gio"], "ngay_gan": hom_nay, "chu_de": x["chu_de"], "bat": r.get("bat")})
            f.write(f"{x['kenh']}\tprofile {x['pid']}\tlay {hom_nay} (gan_kenh_moi)\n"); r["ghi"] = True; n += 1
    json.dump(k, open(tep, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return n


def ap_dung(thu_muc, chi=None, bat=True):
    import chuoi_89 as c
    import nap68, ap_dung_2411 as ad
    # bat=False (co --khong-bat): luu lich TAT + nap, KHONG bat — dung cho nick moi cho warm-up / cho nguoi dung duyet.
    c.KE_HOACH = os.path.join(thu_muc, "ke_hoach.json"); c.TRANG_THAI = os.path.join(thu_muc, "trang_thai.json"); c.BAT_LICH = bat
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
    if bat: c.bat()             # bat not profile bi hoan vi sat gio dang (bo qua khi --khong-bat)
    tt = c.doc_tt(); n = ghi_so(kh, tt); c.luu_tt(tt)
    bat = [x["pid"] for x in kh["gan"] if tt.get(str(x["pid"]), {}).get("bat") == "ok"]
    tat = {x["pid"]: (tt.get(str(x["pid"]), {}).get("canh") or tt.get(str(x["pid"]), {}).get("loi") or "chưa xong")
           for x in kh["gan"] if x["pid"] not in bat}
    kq = {"bat": bat, "de_tat": {str(k): v for k, v in tat.items()}, "ghi_so": n, "thieu_kenh": kh["thieu_kenh"], "bo": kh["bo"]}
    json.dump(kq, open(os.path.join(thu_muc, "ket_qua.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"KET QUA gan kenh: BAT {len(bat)}/{len(kh['gan'])}, de TAT {len(tat)} {tat}, thieu kenh {kh['thieu_kenh']}, bo {kh['bo']}")
    return kq


if __name__ == "__main__":
    so = [a for a in sys.argv[1:] if not a.startswith("--")]
    if not so: sys.exit(__doc__)
    pids = [int(x) for x in so[0].split(",") if x.strip()]
    thu_muc = os.path.join(DA, "data", "gan_kenh", dt.datetime.now().strftime("%d%m_%H%M"))
    kh = lap_ke_hoach(pids, thu_muc)
    for x in kh["gan"]: print(f"  #{x['pid']} ← {x['handle']} [{x['chu_de']}]{' chia phần' if x['chia'] else ''} giờ {x['gio']}")
    print(f"Kế hoạch: gắn {len(kh['gan'])}, thiếu kênh {kh['thieu_kenh']}, bỏ {kh['bo']} → {thu_muc}")
    if "--that" in sys.argv: ap_dung(thu_muc, bat="--khong-bat" not in sys.argv)
    else: print("(THỬ — chưa đụng vào app)")
