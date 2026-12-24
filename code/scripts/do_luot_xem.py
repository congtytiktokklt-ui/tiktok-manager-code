"""DO LUOT XEM + CO BI BOP tung video qua check_post (API cua app, KHONG mo trinh duyet) → cham diem chu de (29/11).

    py -X utf8 -u scripts/do_luot_xem.py [--chi 30,31]     # do (mac dinh: moi nick dang BAT lich, tru acc da ban)
    py -X utf8 -u scripts/do_luot_xem.py --tinh            # chi tinh lai diem tu file da do hom nay

Moi video: play, like, share, shadow/shadowReason (bi bop), penaltyFlag, riskWarn, isPrivate.
LUU Y (luat vang 6): day chi la TIN HIEU them. Video co co bop / penalty → dua nick vao danh sach soi Studio;
  khong co co KHONG co nghia la "sach" (app tung bao sach sai).
Nhip: 1 nick / 3 giay trong moi nhom proxy (acc Nord); 20/12: cac nhom chay song song, mac dinh 4 luong (--luong N).
Gap 407 / Proxy die → DUNG ca luot (luat vang 2), chay lai tu doc tiep nick con thieu.
Ket qua:
  data/luot_xem/<ddmm>.jsonl          moi dong 1 nick: pid, video [...]
  data/luot_xem/diem_<ddmm>.json      theo nick (view trung vi 6 bai gan nhat, so co bop) + theo chu de + trong_so de xuat
  data/vi_pham_studio/ds_co_bop_<ddmm>.txt   pid nick co video bi gan co → buoi_sang soi Studio cung nick hut
"""
import glob, json, os, re, statistics, sys, threading, time
import datetime as dt
from concurrent.futures import ThreadPoolExecutor
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app
from mcp import call

OUT = os.path.join(DA, "data", "luot_xem"); os.makedirs(OUT, exist_ok=True)
DDMM = dt.datetime.now().strftime("%d%m")
TEP = os.path.join(OUT, f"{DDMM}.jsonl")
NHIP = 3
LUONG = 1   # 21/12 VE LAI 1: luot dau tien chay 4 luong (21/12 08:04, ca M1+M2 cung luc) → 3 nick dau OK roi TikTok bat
            # "tai khoan doc" (reader, x-tt-token trong app, src/tiktok/reader.rs) xac minh captcha [bdturing] → 943/946 nick loi.
            # 20/12 truoc do 1 luong: 3.419 lan doc OK. Muon tang lai: --luong N, thu nho truoc.
GIU =("awemeId", "createTime", "play", "like", "comment", "share", "save", "isPrivate", "isDelete", "shadow", "shadowReason",
       "riskWarn", "penaltyFlag", "duration", "desc")


def ds_nick():
    c = db_app.ket_noi()
    from tinh_hinh_dang_bai import acc_da_ban
    try:
        ban = acc_da_ban(c)
        return [p for p, in c.execute("""select distinct s.profile_id from profile_schedules s
                join profiles p on p.id=s.profile_id where s.enabled=1 and p.deleted_at is null
                order by s.profile_id""") if p not in ban]
    finally:
        c.close()


def co_bop(v):
    return (v.get("shadow") not in (None, "", "no")) or v.get("penaltyFlag") or v.get("riskWarn")


# 22/12: tu 21/12 TikTok chan reader cua app → doc trang cong khai, KHONG co co bop. Truoc day mat co = "sach" → tra/tang bai oan.
# So tren 18.904 video >= 24h co co that (toi 20/12): >= 50 view chi 0,4% bi bop; 5–49 view 16%; 0–4 view 70%.
# → mat co ma >= 50 view = sach; duoi 50 view = CHUA RO (khong giam bai, cung khong duoc tinh la sach de tra/tang bai).
VIEW_CHAC_SACH = 50


def mat_co(v):
    return v.get("shadow") in (None, "")


def chua_ro_bop(v):
    return mat_co(v) and not co_bop(v) and (v.get("play") or 0) < VIEW_CHAC_SACH


def tep_do_xong(toi_da_ngay=2):
    """Tep luot xem MOI NHAT da do XONG (co diem_<ddmm>.json, buoc cuoi cua lan do), khong cu qua `toi_da_ngay` ngay; khong co → None.
    22/12: 08:10/08:20 doc nham tep hom nay moi do duoc ~15% nick."""
    for f in sorted(glob.glob(os.path.join(OUT, "[0-9]*.jsonl")), key=os.path.getmtime, reverse=True):
        diem = os.path.join(OUT, f"diem_{os.path.basename(f)[:-6]}.json")
        if time.time() - os.path.getmtime(f) > toi_da_ngay * 86400: return None
        if os.path.exists(diem) and abs(os.path.getmtime(diem) - os.path.getmtime(f)) < 2 * 86400: return f
    return None


def view_da_tung_doc():
    """awemeId -> view cao nhat tung doc duoc trong moi file cu."""
    co = {}
    for f in glob.glob(os.path.join(OUT, "[0-9]*.jsonl")):
        for d in open(f, encoding="utf-8", errors="replace"):
            try: x = json.loads(d)
            except ValueError: continue
            if not isinstance(x, dict) or not isinstance(x.get("video"), list): continue
            for a in x.get("video") or []:
                if not isinstance(a, dict): continue
                co[a.get("awemeId")] = max(co.get(a.get("awemeId"), 0), a.get("play") or 0)
    return co


def doc_sai(vids, co):
    """07/12: check_post doi khi tra MOI video play=0 va like=0 (#141/#177/#197 bi soi_0view dung oan). View khong tu mat,
    nen neu truoc do co video >= 20 view thi day la DOC LOI, khong phai 0 view that."""
    return bool(vids) and all(not v.get("play") and not v.get("like") for v in vids) and any(co.get(v.get("awemeId"), 0) >= 20 for v in vids)


def dong_da_do(tep):
    # Mat dien giua dong khong duoc lam hong ca luot. Giu ban tot neu co.
    ds = {}
    with open(tep, encoding="utf-8", errors="replace") as f:
        for dong in f:
            try:
                x = json.loads(dong)
            except ValueError:
                continue
            if not isinstance(x, dict) or type(x.get("pid")) is not int or type(x.get("ok")) is not bool:
                continue
            if not isinstance(x.get("video"), list) or not all(isinstance(v, dict) for v in x["video"]):
                continue
            p = x["pid"]
            if x["ok"] or not ds.get(p, {}).get("ok"):
                ds[p] = x
    return ds


_UID = {}
MAY_CHU_BAN = "Máy chủ kiểm tra đang bận"   # 24/12: check_post cua app hong ca 2 may → 0/1006 nick doc duoc ma van ghi "do xong"
BAN_TOI_DA = 5      # ban lien tiep chung nay nick → ca luot con lai doc yt-dlp, khong hoi app nua
DU_PT = 50          # doc duoc duoi % nay → KHONG ghi diem (coi nhu chua do xong), ma thoat 3 de buoi_sang chay lai
_reader_hong = threading.Event()   # 21/12: reader cua app bi TikTok bat captcha → ca luot chuyen sang yt-dlp


def uid_cua(pid):
    if not _UID:
        qs = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)
        for f in qs[-3:]:
            for l in open(f, encoding="utf-8"):
                try: r = json.loads(l)
                except ValueError: continue
                if r.get("uid"): _UID[r["pid"]] = r["uid"]
    return _UID.get(pid)


def doc_ytdlp(pid):
    """21/12 DU PHONG khi check_post bao 'session reader het han' (TikTok bat tai khoan doc cua app xac minh captcha):
    doc trang cong khai @nick bang yt-dlp (~2,6 giay/nick, thu 10/10 OK). Co play/like/comment/share/save/thoi luong;
    KHONG co co bop (shadow/penalty = None → khong dua vao soi Studio)."""
    import yt_dlp
    u = uid_cua(pid)
    if not u: return {"pid": pid, "ok": False, "video": [], "loi": "ytdlp: khong biet @"}
    opt = {"extract_flat": True, "playlistend": 30, "quiet": True, "no_warnings": True, "skip_download": True, "ignoreconfig": True}
    try:
        with yt_dlp.YoutubeDL(opt) as y: d = y.extract_info(f"https://www.tiktok.com/@{u}", download=False)
    except Exception as e:
        return {"pid": pid, "ok": False, "video": [], "loi": f"ytdlp: {str(e)[:150]}"}
    vids = [{"awemeId": e.get("id"), "createTime": e.get("timestamp"), "play": e.get("view_count"), "like": e.get("like_count"),
             "comment": e.get("comment_count"), "share": e.get("repost_count"), "save": e.get("save_count"), "isPrivate": False,
             "isDelete": False, "shadow": None, "shadowReason": "", "riskWarn": None, "penaltyFlag": None,
             "duration": int((e.get("duration") or 0) * 1000), "desc": e.get("description") or e.get("title") or ""}
            for e in (d.get("entries") or [])]
    return {"pid": pid, "ok": True, "video": vids, "loi": "", "nguon": "ytdlp"}


def do(pids):
    xong = set()
    co = view_da_tung_doc()
    if os.path.exists(TEP):
        # 05/12: chi tinh "xong" nick doc DUOC — nick loi (vd reader het han bdturing, 142 nick sang 05/12) chay lai se do lai
        xong = {p for p, x in dong_da_do(TEP).items() if x["ok"]}
        if os.path.getsize(TEP):
            with open(TEP, "rb+") as f:
                f.seek(-1, 2)
                if f.read() != b"\n":
                    f.write(b"\n")
    con = [p for p in pids if p not in xong]
    nhom = nhom_theo_proxy(con)
    print(f"Đo lượt xem {len(con)} nick (đã có {len(xong)}) — {min(LUONG, len(nhom) or 1)} luồng, {len(nhom)} nhóm proxy")
    khoa_ghi = threading.Lock(); dung = threading.Event(); dem = [0]; ban = [0]
    with open(TEP, "a", encoding="utf-8") as f:
        def ghi(d):
            with khoa_ghi:
                f.write(json.dumps(d, ensure_ascii=False) + "\n"); f.flush()

        def do_1(pid):
            if _reader_hong.is_set():
                ghi(doc_ytdlp(pid)); return
            try:
                t = call("check_post", {"profile": pid, "count": 30}, timeout=90)["result"]["content"][0]["text"]
            except Exception as e:
                t = f"loi {e!r}"
            # 01/12: chi xet loi proxy khi KET QUA KHONG thanh cong — truoc day khop nham so view "407"/chu trong caption
            # (dung nham 2 ngay lien: 137/320 va 86/321 nick)
            try: thanh_cong = bool((json.loads(t).get("result") or {}).get("success"))
            except Exception: thanh_cong = False
            if not thanh_cong and re.search(r"\b407\b|Proxy die|aborted", t):
                if not dung.is_set():
                    dung.set(); print(f"DỪNG: #{pid} gặp lỗi proxy ({t[:100]}) — chờ 15 phút rồi chạy lại lệnh này (tự đọc tiếp)")
                return
            if "session reader" in t:   # 21/12: reader app bi TikTok chan → doc nick nay + ca luot con lai bang yt-dlp
                if not _reader_hong.is_set(): _reader_hong.set(); print(f"  #{pid}: reader của app bị TikTok chặn → chuyển sang đọc trang công khai (yt-dlp)")
                ghi(doc_ytdlp(pid)); return
            if not thanh_cong and MAY_CHU_BAN in t:
                with khoa_ghi: ban[0] += 1; n = ban[0]
                if n >= BAN_TOI_DA and not _reader_hong.is_set(): _reader_hong.set(); print(f"  #{pid}: máy chủ kiểm tra của app bận {n} nick liền → chuyển sang đọc trang công khai (yt-dlp)")
                ghi(doc_ytdlp(pid)); return
            ban[0] = 0
            try:
                d = json.loads(t); r = d.get("result") or {}
                vids = [{k: v.get(k) for k in GIU} for v in r.get("awemeList") or []]
                if r.get("success") and doc_sai(vids, co):   # ok=False → moi noi bo qua, chay lai se do lai
                    ghi({"pid": pid, "ok": False, "video": [], "loi": "doc loi: toan 0 view/0 like du truoc do co view"})
                    print(f"  #{pid}: số đọc về toàn 0 dù trước đó có view → coi là ĐỌC LỖI")
                else:
                    ghi({"pid": pid, "ok": bool(r.get("success")), "video": vids, "loi": "" if r.get("success") else str(r)[:200]})
            except ValueError:
                ghi({"pid": pid, "ok": False, "video": [], "loi": t[:200]})

        def chay_nhom(ds):
            # 1 nhom = 1 acc Nord / 1 proxy: do TUAN TU trong nhom (moi acc 1 ket noi mot luc), cac nhom chay song song
            for pid in ds:
                if dung.is_set(): return
                do_1(pid)
                with khoa_ghi:
                    dem[0] += 1
                    if dem[0] % 25 == 0: print(f"  {dem[0]}/{len(con)}")
                time.sleep(NHIP)

        with ThreadPoolExecutor(max_workers=max(1, min(LUONG, len(nhom) or 1))) as ex:
            list(ex.map(chay_nhom, nhom))
    return not dung.is_set()


def du_so(ds, pids):
    return sum(1 for p in pids if ds.get(p, {}).get("ok")) * 100 >= DU_PT * len(pids)


def nhom_theo_proxy(pids):
    """20/12: nguoi dung "tang luong" — luot do 735 nick tuan tu mat 1,5–2 tieng, chet giua chung thi thieu ca buoi sang.
    Nhom nick theo acc Nord / tai khoan proxy (khong co thi theo server) → moi nhom 1 luong, toi da LUONG nhom chay cung luc.
    Thu 20/12: M2 bu 76 nick 86 giay, M1 bu 178 nick 198 giay, 0 loi proxy (tuan tu sang cung ngay ~7–10 giay/nick)."""
    c = db_app.ket_noi()
    try:
        # khoa nhom: acc Nord trong app → tai khoan proxy (M1 khong ghi nord_account_id) → server → tung nick
        ma = {p: (f"nord{n}" if n else (u or h or f"pid{p}"))
              for p, n, u, h in c.execute("select id, nord_account_id, proxy_username, proxy_host from profiles")}
    finally:
        c.close()
    nhom = {}
    for p in pids:
        nhom.setdefault(ma.get(p, f"pid{p}"), []).append(p)
    return sorted(nhom.values(), key=len, reverse=True)


def tinh():
    """Diem tung nick + tung chu de. Chu de lay tu kenh_youtube.json (phan_cong moi nhat cua profile)."""
    k = json.load(open(os.path.join(DA, "data", "kenh_youtube.json"), encoding="utf-8"))
    cd_cua, tu_ngay = {}, {}
    for e in k.get("phan_cong", []):
        if e.get("profile_id") is not None:
            cd_cua[int(e["profile_id"])] = e.get("chu_de") or "chua ro"
            if e.get("ngay_gan"):   # 29/11: chi tinh video dang SAU ngay gan kenh (video cu cua chu truoc lam lech diem chu de)
                tu_ngay[int(e["profile_id"])] = dt.datetime.fromisoformat(e["ngay_gan"]).timestamp()
    gio_moc = time.time() - 36 * 3600
    nick, bop = {}, []
    for x in dong_da_do(TEP).values():
        if not x["ok"]: nick[x["pid"]] = {"doc_duoc": False, "loi": x.get("loi", "")}; continue
        tat_ca = sorted(x["video"], key=lambda v: -(v.get("createTime") or 0))
        if any(co_bop(a) for a in tat_ca): bop.append(x["pid"])            # danh sach soi: moi co (buoi_sang chi lay nick MOI bi co)
        v = [a for a in tat_ca if (a.get("createTime") or 0) >= tu_ngay.get(x["pid"], 0)]   # cham diem: chi video sau ngay gan kenh
        cu = [a for a in v if (a.get("createTime") or 0) < gio_moc]   # bo video < 36 gio (view chua on dinh)
        gan = cu[:6]
        n_bop = sum(1 for a in v if co_bop(a))
        nick[x["pid"]] = {"doc_duoc": True, "so_video": len(v), "view_tv6": statistics.median([a.get("play") or 0 for a in gan]) if gan else None,
                          "view_max": max([a.get("play") or 0 for a in v] or [0]), "co_bop": n_bop,
                          "ly_do_bop": sorted({a.get("shadowReason") or ("penalty" if a.get("penaltyFlag") else "riskWarn" if a.get("riskWarn") else "")
                                               for a in v if co_bop(a)}),
                          "chu_de": cd_cua.get(x["pid"], "chua ro")}
    theo_cd = {}
    for pid, n in nick.items():
        if not n.get("doc_duoc") or n["view_tv6"] is None: continue
        theo_cd.setdefault(n["chu_de"], []).append(n)
    tong = {}
    tv_all = statistics.median([n["view_tv6"] for v in theo_cd.values() for n in v]) if theo_cd else 0
    for cd, ds in theo_cd.items():
        tv = statistics.median([n["view_tv6"] for n in ds]); ty_le_bop = sum(1 for n in ds if n["co_bop"]) / len(ds)
        # trong so de xuat: view tuong doi so voi trung vi chung (gioi han 0.3–3), tru phat co bop; can >= 5 nick moi tin
        w = max(0.3, min(3.0, (tv / tv_all if tv_all else 1.0) * (1 - min(0.7, ty_le_bop))))
        tong[cd] = {"so_nick": len(ds), "view_tv6_tv": tv, "ty_le_co_bop": round(ty_le_bop, 2), "trong_so_de_xuat": round(w, 2) if len(ds) >= 5 else None}
    kq = {"ngay": DDMM, "view_tv6_chung": tv_all, "theo_chu_de": tong, "nick": {str(k): v for k, v in nick.items()},
          "nick_co_bop": bop,
          "nick_mat_co": sum(1 for x in dong_da_do(TEP).values() if x["ok"] and x["video"] and all(mat_co(a) for a in x["video"])), "khong_doc_duoc": [p for p, n in nick.items() if not n.get("doc_duoc")]}
    dich = os.path.join(OUT, f"diem_{DDMM}.json")
    with open(dich+".tmp", "w", encoding="utf-8") as f:
        json.dump(kq, f, ensure_ascii=False, indent=1)
    os.replace(dich+".tmp", dich)
    with open(os.path.join(DA, "data", "vi_pham_studio", f"ds_co_bop_{DDMM}.txt"), "w", encoding="utf-8") as f: f.write(",".join(map(str, bop)))
    print(f"Đọc được {sum(1 for n in nick.values() if n.get('doc_duoc'))}/{len(nick)} nick; view trung vị chung {tv_all}; nick có cờ bóp: {len(bop)} {bop[:20]}; nick KHÔNG đọc được cờ (chưa rõ): {kq['nick_mat_co']}")
    for cd, t in sorted(tong.items(), key=lambda x: -x[1]["view_tv6_tv"]):
        print(f"  {cd}: {t['so_nick']} nick, view TV {t['view_tv6_tv']}, cờ bóp {t['ty_le_co_bop']:.0%}, trọng số đề xuất {t['trong_so_de_xuat']}")
    return kq


if __name__ == "__main__":
    # Windows tu nha khoa neu tien trinh bi tat ngang.
    import msvcrt
    khoa = open(os.path.join(OUT, "do_luot_xem.lock"), "a+b")
    khoa.seek(0)
    try:
        msvcrt.locking(khoa.fileno(), msvcrt.LK_NBLCK, 1)
    except OSError:
        sys.exit("Đã có lượt đo đang chạy hoặc chưa lấy được khóa.")
    a = sys.argv[1:]
    if "--luong" in a: LUONG = max(1, int(a[a.index("--luong") + 1]))
    if "--tinh" not in a:
        pids = [int(x) for x in a[a.index("--chi") + 1].split(",")] if "--chi" in a else ds_nick()
        if "--chi" not in a:
            ds = os.path.join(OUT, f"ds_{DDMM}.json")
            if not os.path.exists(ds) or dt.date.fromtimestamp(os.path.getmtime(ds)).year != dt.date.today().year:
                with open(ds + ".tmp", "w", encoding="utf-8") as f:
                    json.dump(pids, f)
                os.replace(ds + ".tmp", ds)
        if not do(pids): sys.exit(2)
        if "--chi" not in a and not du_so(dong_da_do(TEP), pids):
            print(f"ĐO CHƯA ĐỦ: đọc được dưới {DU_PT}% nick → không ghi điểm, chạy lại sau"); sys.exit(3)
    tinh()
