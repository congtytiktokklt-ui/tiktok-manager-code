"""TAI TRUOC VIDEO (23/12, nguoi dung "lam di"): tu tai video YouTube ve o dia TRUOC gio dang, app chi con dung + viet tieu de + dang.
Thu 20 nick (T) so voi 20 nick de app tu tai (C), 7 ngay → data/thi_nghiem_tai_truoc_2312.json. 0 luot AI.

App: schedule_import_folder nap mp4 vao hang cho (ten tep = tieu de goc cho AI) va dat videoSource='local'. O che do 'local' app chi lay
video nguon thu muc + loc theo loai noi dung (mp4 nap vao luon la loai 'video') → phai de contentType='both'. Hang cho YouTube giu nguyen.
Video lay tu vi tri >= TU_VI_TRI trong hang cho YouTube de luc quay ve khong dang lai ngay video da dang.
Proxy: thu toi 5 cai khac nhau; loi thoang qua KHONG gach; bi YouTube chan thi nghi 30 phut. Khong dung mang may.

    py -X utf8 scripts/tai_truoc.py chon --that           # chon 20 cap, bia ngau nhien (1 lan)
    py -X utf8 scripts/tai_truoc.py [--nick 1,2] [--that] # task 30 phut/lan: tai du 2 ngay, nap vao app, don tep da dang
    py -X utf8 scripts/tai_truoc.py bao                   # so ket qua
    py -X utf8 scripts/tai_truoc.py tra-lai --that        # dua ca nhom T ve YouTube nhu cu
"""
import concurrent.futures as cf, datetime as dt, json, os, random, re, statistics as st, subprocess, sys, time
from contextlib import closing
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app
TEP = os.path.join(DA, "data", "thi_nghiem_tai_truoc_2312.json")
KHO = os.path.join(DA, "data", "tai_truoc"); SO = os.path.join(KHO, "so_video.json"); PX = os.path.join(KHO, "suc_khoe_proxy.json")
FF = os.path.expandvars(r"%APPDATA%\tiktokmanager\bin")
SO_CAP, TU_VI_TRI, NGAY_TRU, LUONG, TRAN_LUOT = 20, 40, 2, 3, 40


def doc(p, md):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return md


def ghi(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tam", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    for i in range(10):   # 23/12: Windows/virus scan khoa tep trong tich tac → WinError 5, ca luot chet giua chung
        try: return os.replace(p + ".tam", p)
        except PermissionError:
            if i == 9: raise
            time.sleep(.3)


def hoi(sql, ts=()):
    with closing(db_app.ket_noi()) as c: return c.execute(sql, ts).fetchall()


def utc(s):
    """Gio may 'YYYY-mm-dd HH:MM:SS' → dang post_history.posted_at cua app (UTC, '...T..Z')."""
    return dt.datetime.fromisoformat(s).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")


def ten_tep(tieu_de):
    """Tieu de → ten tep Windows hop le, giu chu + emoji (app lay ten tep lam tieu de goc)."""
    t = re.sub(r'[<>:"/\\|?*\x00-\x1f]+', " ", tieu_de or "")
    t = re.sub(r"\s+", " ", t).strip()
    while len(t.encode("utf-8")) > 180: t = t[:-1]
    return t.rstrip(". ") or "video"


def app_tat(e):
    """25/12: app dong (dang nang cap / vua mat dien) → dung ca luot, truoc day thu lai tung nick va ghi hang tram dong loi."""
    return isinstance(e, ConnectionRefusedError) or isinstance(getattr(e, "reason", None), ConnectionRefusedError) or "Không nối được Tiktok Manager" in str(e)


def loai_loi(e):
    e = e or ""
    if "not a bot" in e or "Sign in to confirm" in e and "age" not in e: return "chan"
    if re.search(r"Private video|removed|unavailable|not available|age|copyright|members-only|terminated", e, re.I): return "video_hong"
    return "thoang_qua"


def dem_dai(sk, dai):
    """{dai IP: [so lan tai duoc, so lan hong]}."""
    dem = {}
    for k, x in sk.items():
        q = dem.setdefault(dai(k), [0, 0]); q[0] += x.get("ok", 0); q[1] += x.get("hong", 0)
    return dem


def sk_khac():
    """So proxy cua cac viec tai KHAC cung may, cong don tung proxy; nghi_toi = lan bi chan muon nhat."""
    ra = {}
    for v in ("tai_san", "video_hot", "clip_dai", "tai_truoc"):
        p = os.path.join(DA, "data", v, "suc_khoe_proxy.json")
        if os.path.normcase(p) == os.path.normcase(PX): continue
        for k, x in doc(p, {}).items():
            q = ra.setdefault(k, {"ok": 0, "hong": 0, "nghi_toi": 0})
            q["ok"] += x.get("ok", 0); q["hong"] += x.get("hong", 0); q["nghi_toi"] = max(q["nghi_toi"], x.get("nghi_toi", 0))
    return ra


def proxy_dung():
    ds = [x.strip() for x in ((dict(hoi("select key,value from config where key='ytextract_proxy_list'")).get("ytextract_proxy_list")) or "").splitlines() if x.strip()]
    sk = doc(PX, {}); khac = sk_khac(); gio = time.time()
    khoa = lambda p: p.split("@")[-1]
    ds = [p for p in ds if max(sk.get(khoa(p), {}).get("nghi_toi", 0), khac.get(khoa(p), {}).get("nghi_toi", 0)) < gio]
    # 23/12: YouTube chan theo DAI dia chi (163.61.x duoc 3/67, 160.187.x duoc 83/92) → dai thu >=8 lan ma duoc <20% thi bo qua,
    # thinh thoang (5%) van thu lai de biet dai da het bi chan. Chi anh huong phan tu tai, khong dong vao danh sach cua app.
    dai = lambda k: k.split("//")[-1].rsplit(":", 1)[0].rsplit(".", 2)[0]
    dem = dem_dai(sk, dai)
    for k, v in dem_dai(khac, dai).items():   # 25/12: viec tai moi mo chua co so rieng → muon so cua cac viec tai khac cung may
        if sum(dem.get(k, (0, 0))) < 8: dem[k] = v
    hong = {d for d, (o, h) in dem.items() if o + h >= 8 and o < .2 * (o + h)}
    if random.random() >= .05: ds = [p for p in ds if dai(khoa(p)) not in hong] or ds
    def diem(p):   # ty le tai duoc (them 1/2 de proxy chua dung van duoc thu), xao nhe
        # 25/12: cong ca so cua viec tai khac — M2 chi 4/50 proxy tai duoc, viec moi mo boc trung cai hong ca 6 lan dau
        x, y = sk.get(khoa(p), {}), khac.get(khoa(p), {}); o = x.get("ok", 0) + y.get("ok", 0); h = x.get("hong", 0) + y.get("hong", 0)
        return (o + 1) / (o + h + 2) + random.random() * .35
    return sorted(ds, key=diem, reverse=True)


def tai(vid, dich, ds):
    """→ (duong dan | None, loai loi, so lan thu, [(proxy, ket qua)])."""
    nk = []; loi = "het proxy"
    for i, p in enumerate(ds[:5], 1):
        goc = os.path.join(KHO, "dang_tai", vid)
        lenh = [sys.executable, "-m", "yt_dlp", "--ignore-config", "--js-runtimes", "node", "-q", "--no-warnings", "--socket-timeout", "20", "--proxy", p,
                "--ffmpeg-location", FF, "-S", "res:1080,vcodec:h264,acodec:aac", "-f", "bv*+ba/b", "--merge-output-format", "mp4", "--max-filesize", "600M",
                "--no-mtime", "-o", goc + ".%(ext)s", "https://www.youtube.com/watch?v=" + vid]
        try: e = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300, creationflags=0x08000000).stderr
        except subprocess.TimeoutExpired: e = "het gio"
        if os.path.exists(goc + ".mp4") and os.path.getsize(goc + ".mp4") > 50_000 and co_hinh_tieng(goc + ".mp4"):
            os.makedirs(os.path.dirname(dich), exist_ok=True); os.replace(goc + ".mp4", dich)
            return dich, "", i, nk + [(p, "ok")]
        loi = loai_loi(e); nk.append((p, loi))
        if loi == "video_hong": break
    return None, loi, len(nk), nk


def co_hinh_tieng(p):
    r = subprocess.run([os.path.join(FF, "ffprobe.exe"), "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", p],
                       capture_output=True, text=True, errors="replace", timeout=60, creationflags=0x08000000)
    return "video" in r.stdout


def ghi_proxy(nk):
    sk = doc(PX, {})
    for p, k in nk:
        if k == "video_hong": continue
        x = sk.setdefault(p.split("@")[-1], {"ok": 0, "hong": 0})
        x["ok" if k == "ok" else "hong"] += 1
        if k == "chan": x["nghi_toi"] = time.time() + 1800
    ghi(PX, sk)


def ton(pid):
    """Video tai san con cho + tep con that tren o dia."""
    return [r for r in hoi("select id,local_path from channel_videos where profile_id=? and source='local' and auto=0 and status in ('pending','posting')", (pid,)) if os.path.exists(r[1])]


def nick_bai_dai():
    """29/12: nick da chuyen sang beta_dai.py (thu muc data/beta_dai/nick) → tai_truoc / tai_san khong dung toi, neu khong se nap lai video kenh cu."""
    return {r[0] for r in hoi("select profile_id from profile_schedules where coalesce(folder_path,'') like '%beta_dai%nick%'")}


def chua_nap(pid):
    """Tep mp4 trong thu muc nick ma app chua biet."""
    muc = os.path.join(KHO, "nick", str(pid))
    if not os.path.isdir(muc): return []
    co = {os.path.normcase(r[0]) for r in hoi("select local_path from channel_videos where profile_id=? and source='local'", (pid,))}
    return [f for f in os.listdir(muc) if f.endswith(".mp4") and os.path.normcase(os.path.join(muc, f)) not in co]


def phut_toi_gio_dang(slots):
    n = dt.datetime.now(); b = n.hour * 60 + n.minute
    return min(((int(s[:2]) * 60 + int(s[3:5]) - b) % 1440 for s in slots), default=1440)


def dat(pid, cfg, **moi):
    import nap_dung as nd
    from mcp import call
    r = call("schedule_save", {"profile": pid, **{k: cfg[k] for k in nd.NHAN if k in cfg}, **moi})
    if (r.get("result") or {}).get("isError"): raise RuntimeError(r["result"]["content"][0]["text"][:200])


def lam(that, chi=None):
    import loc_noi_dung
    import nap_dung as nd
    from mcp import may
    tn = doc(TEP, None)
    if not tn: print("chua chon nick"); return
    if doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may") != tn["may"]: print("nhom thu o may khac"); return
    if tn["trang_thai"] not in ("dang_chay", "da_chot_thang"): print("thi nghiem da dung"); return   # 30/12 chot THANG: nhom T van tai san tiep
    if tn.get("mo_dau"):   # chot an toan: vai nick truoc, dang that duoc >= 2 bai tu tep tai san moi mo ca nhom
        ds = ",".join(str(int(x)) for x in tn["mo_dau"])
        # 23/12: app ghi post_history.video_id RONG cho bai tu tep → truoc day dem mai ra 0, ket o 3 nick
        ok = hoi(f"select count(*) from channel_videos where source='local' and status='posted' and profile_id in ({ds}) and posted_at>=?", (utc(tn["bat_dau_luc"]),))[0][0]
        hong = hoi(f"select count(*) from post_history where result='failed' and (coalesce(video_id,'')='' or video_id like 'local_%') and profile_id in ({ds}) and posted_at>=?", (utc(tn["bat_dau_luc"]),))[0][0]; print("mo dau:", tn["mo_dau"], "dang duoc", ok, "hong", hong)
        if ok >= 2 and ok > hong:
            if that: tn["mo_dau_xong"] = tn.pop("mo_dau"); tn["mo_rong_luc"] = dt.datetime.now().isoformat(" ", "seconds"); ghi(TEP, tn)
            print("→ mo ca nhom")
        elif hong >= 2:
            print("→ hong, tra ve YouTube")
            if that:
                tra_lai(True)
                subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", "tai_truoc_hong", "Thử tải video sẵn: bài đăng từ tệp tải sẵn bị hỏng, đã tự trả các nick về như cũ",
                                "Nhắn chat: xem lỗi tải video sẵn"], cwd=DA, timeout=120, creationflags=0x08000000)
            return
        else: chi = (chi or set(tn["mo_dau"])) & set(tn["mo_dau"])
    elif "mo_dau_xong" not in tn: print("tep thu nghiem thieu chot mo_dau, dung"); return
    so = doc(SO, {}); viec = []; T = [x for x in tn["nick"] if x["nhom"] == "T" and (not chi or x["pid"] in chi) and x["pid"] not in nick_bai_dai()]
    lich = {r[0]: r for r in hoi("select profile_id,enabled,time_slots,video_source,content_type,youtube_url from profile_schedules")}
    doi = {x["pid"] for x in T if x["pid"] in lich and lich[x["pid"]][5] != x["goc"]["youtubeUrl"]}   # da chot → nick co the bi doi kenh: khong nap / dang tiep video kenh cu
    T.sort(key=lambda x: phut_toi_gio_dang(json.loads(lich[x["pid"]][2] or "[]")))
    for x in T:
        p = x["pid"]; sl = json.loads(lich[p][2] or "[]")
        if not lich[p][1]: print(f"#{p} lich tat, bo qua"); continue
        if p in doi: continue
        thieu = max(len(sl) * NGAY_TRU, 2) - len(ton(p)) - len(chua_nap(p)); da = so.get(str(p), {})
        if thieu <= 0: continue
        dang_dang = {r[0] for r in hoi("select video_id from post_history where profile_id=? and result='success'", (p,))}
        uv = hoi("select video_id,title,sort_seq from channel_videos where profile_id=? and source='youtube' and auto=0 and status='pending' and video_type='shorts' order by sort_seq,published_at,id", (p,))
        uv = [r for r in uv[TU_VI_TRI:] if r[0] not in da and r[0] not in dang_dang and not loc_noi_dung.cam_dang(r[1])][:thieu]
        viec += [(p, r[0], r[1]) for r in uv]
        print(f"#{p} con {len(ton(p))}, can tai them {thieu}, co {len(uv)}")
    viec = viec[:TRAN_LUOT]
    if not that: print(f"THU: se tai {len(viec)} video"); return
    os.makedirs(os.path.join(KHO, "dang_tai"), exist_ok=True)
    def mot(v):
        p, vid, td = v; dich = os.path.join(KHO, "nick", str(p), ten_tep(td) + ".mp4")
        if os.path.exists(dich): dich = dich[:-4] + " " + str(random.randint(2, 99)) + ".mp4"
        t0 = time.time()
        try: return v, *tai(vid, dich, proxy_dung()), round(time.time() - t0)
        except Exception as e: return v, None, f"loi {type(e).__name__}", 0, [], 0
    with cf.ThreadPoolExecutor(LUONG) as ex:
        for f in cf.as_completed([ex.submit(mot, v) for v in viec]):
            (p, vid, td), duong, loi, lan, nk, giay = f.result(); ghi_proxy(nk)
            if duong or loi == "video_hong": so.setdefault(str(p), {})[vid] = {"tep": duong, "loi": loi, "luc": dt.datetime.now().isoformat(timespec="seconds")}; ghi(SO, so)
            with open(os.path.join(KHO, "nhat_ky.jsonl"), "a", encoding="utf-8") as g:
                g.write(json.dumps({"luc": dt.datetime.now().isoformat(timespec="seconds"), "pid": p, "vid": vid, "ok": bool(duong), "loi": loi, "lan_thu": lan, "giay": giay}) + "\n")
            print(f"  #{p} {vid} {'OK' if duong else 'HONG ' + loi} ({lan} lan, {giay}s)")
    for x in T:
        p = x["pid"]
        if not lich[p][1]: continue
        try:
            cfg = nd.cau_hinh(p); muc = os.path.join(KHO, "nick", str(p))
            if p in doi:
                if cfg["videoSource"] == "local" and os.path.normcase(cfg.get("folderPath") or "") == os.path.normcase(muc):
                    dat(p, cfg, videoSource="youtube", folderPath="", contentType=x["goc"]["contentType"]); print(f"#{p} da doi kenh → ve YouTube")
                continue
            nap = bool(chua_nap(p))
            if nap: may.json_tool("schedule_import_folder", {"profile": p, "folderPath": muc, "renderMode": "render"})
            n = len(ton(p))
            if n:
                if nap or cfg["videoSource"] != "local" or cfg["contentType"] != "both": dat(p, cfg, videoSource="local", folderPath=muc, contentType="both")
            elif cfg["videoSource"] == "local" and phut_toi_gio_dang(cfg["timeSlots"]) <= 45:   # het hang → ve YouTube, khong de lo gio
                dat(p, cfg, videoSource="youtube", folderPath="", contentType=x["goc"]["contentType"]); print(f"#{p} het video tai san → tam ve YouTube")
            r = hoi("select video_source,content_type,enabled,time_slots from profile_schedules where profile_id=?", (p,))[0]
            if json.loads(r[3]) != cfg["timeSlots"] or not r[2]: print(f"#{p} CANH BAO lich lech sau khi luu", tuple(r))
            print(f"#{p} san {n} video, nguon {r[0]}/{r[1]}")
        except Exception as e:
            print(f"#{p} LOI {type(e).__name__}: {str(e)[:160]}")
            if app_tat(e): print("app dang tat, de luot sau"); break
    don()


def don():
    """Xoa tep da dang > 1 ngay (chi trong data/tai_truoc/nick)."""
    moc = (dt.datetime.now() - dt.timedelta(days=1)).isoformat()[:10]; goc = os.path.join(KHO, "nick") + os.sep
    for (p,) in hoi("select local_path from channel_videos where source='local' and status='posted' and posted_at<?", (moc,)):
        if p and os.path.normcase(p).startswith(os.path.normcase(goc)) and os.path.exists(p): os.remove(p)


def chon(that):
    from tang_bai import tn_dang_chay
    if os.path.exists(TEP): print("da chon roi"); return
    tn = {int(x) for x in tn_dang_chay()}
    import so_thi_nghiem as z
    for t in z.doc()[0]:
        if not t["da_chot"]: tn |= {int(p) for p in (t["C"] if t["ma"] == "cap_ai2012" else (*t["T"], *t["C"]))}   # cap_ai T = dung AI nhu nick thuong
    bv = {int(k) for k in (doc(os.path.join(DA, "data", "nick_bao_ve.json"), {}) or {}).get("nick", {})}
    lo = {r[0]: (r[1] or 0, r[2]) for r in hoi("select profile_id,sum(result='failed'),count(*) from post_history where posted_at>=date('now','localtime','-7 days') group by 1")}
    dau = dict(hoi("select profile_id,min(posted_at) from post_history where result='success' group by 1")); han = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    fl = {}
    for tep in sorted(os.listdir(os.path.join(DA, "data", "sheet_tt_us")), key=lambda f: os.path.getmtime(os.path.join(DA, "data", "sheet_tt_us", f)))[-40:]:
        if re.fullmatch(r"quet_\d{4}\.jsonl", tep):
            for l in open(os.path.join(DA, "data", "sheet_tt_us", tep), encoding="utf-8"):
                try: x = json.loads(l)
                except ValueError: continue
                if x.get("code") == 0 and x.get("fl") is not None: fl[int(x["pid"])] = x["fl"]
    uv = []
    for p, sl, ct in hoi("select s.profile_id,s.time_slots,s.content_type from profile_schedules s join profiles p on p.id=s.profile_id where s.enabled=1 and s.video_source='youtube' and p.deleted_at is null and p.folder_id in (select id from folders where name='Acc đang nuôi')"):
        n = len(json.loads(sl or "[]"))
        if ct != "short" or p in tn or p in bv or p not in fl or dau.get(p, "9") > han or n < 1 or p not in lo: continue
        cho = hoi("select count(*) from channel_videos where profile_id=? and source='youtube' and auto=0 and status='pending' and video_type='shorts'", (p,))[0][0]
        if cho >= TU_VI_TRI + 30: uv.append({"pid": p, "slot": n, "fl": fl[p], "hong7": lo[p][0], "dang7": lo[p][1]})
    print("nick du dieu kien", len(uv))
    rd = random.Random(2312); uv.sort(key=lambda x: (x["slot"], x["hong7"], x["fl"]))
    cap = [uv[i:i + 2] for i in range(0, len(uv) - 1, 2)]; cap = [c for c in cap if c[0]["slot"] == c[1]["slot"]]; cap = rd.sample(cap, min(SO_CAP, len(cap)))
    import nap_dung as nd
    nick = []
    for i, c in enumerate(cap):
        rd.shuffle(c)
        for n, x in zip("TC", c): nick.append({**x, "nhom": n, "cap": i, **({"goc": nd.cau_hinh(x["pid"])} if n == "T" else {})})
    for n in "TC":
        g = [x for x in nick if x["nhom"] == n]; print(n, len(g), "bai/ngay", sum(x["slot"] for x in g), "fl trung vi", st.median(x["fl"] for x in g), "loi 7 ngay", f"{sum(x['hong7'] for x in g)}/{sum(x['dang7'] for x in g)}")
    if that:
        ghi(TEP, {"ten": "Tải video sẵn trước giờ đăng (T) so với để app tự tải lúc đăng (C)", "bat_dau": f"{dt.date.today()}", "bat_dau_luc": dt.datetime.now().isoformat(" ", "seconds"),
                  "so_ket_qua": f"{dt.date.today() + dt.timedelta(days=7)}", "trang_thai": "dang_chay", "may": doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may"),
                  "cach_so": "Chính: tỷ lệ bài đăng hỏng (post_history). Phụ: +fl/ngày, view.", "hoan_tac": "py -X utf8 scripts/tai_truoc.py tra-lai --that", "nguoi_dung": "23/12 chốt làm", "nick": nick})
    else: print("THU, chua ghi")


def bao():
    tn = doc(TEP, None)
    if not tn: print("chua chon nick"); return
    for n in "TC":
        g = [x for x in tn["nick"] if x["nhom"] == n]; print("7 ngày trước,", "tải sẵn" if n == "T" else "app tải", f"hỏng {sum(x['hong7'] for x in g)}/{sum(x['dang7'] for x in g)}")
    if tn.get("mo_dau"): print("đang chạy trước", len(tn["mo_dau"]), "nick, chưa mở đủ nhóm nên chưa so được")
    moc = utc(tn.get("mo_rong_luc") or tn["bat_dau_luc"])   # so tu luc ca 20 nick chay that
    for n in "TC":
        ids = [x["pid"] for x in tn["nick"] if x["nhom"] == n]; h = ",".join("?" * len(ids))
        r = dict(hoi(f"select result,count(*) from post_history where profile_id in ({h}) and posted_at>=? group by 1", (*ids, moc)))
        ds = hoi(f"select count(*) from channel_videos where source='local' and status='posted' and profile_id in ({h}) and posted_at>=?", (*ids, moc))[0][0]
        t = sum(r.values()); print("tải sẵn " if n == "T" else "app tải ", f"{len(ids)} nick, {t} bài, hỏng {r.get('failed', 0)} ({r.get('failed', 0) / t:.0%})" if t else "chưa có bài", f", {ds} bài từ tệp tải sẵn" if n == "T" else "")
    L = [json.loads(l) for l in open(os.path.join(KHO, "nhat_ky.jsonl"), encoding="utf-8")] if os.path.exists(os.path.join(KHO, "nhat_ky.jsonl")) else []
    if L: print(f"tự tải: {sum(x['ok'] for x in L)}/{len(L)} video được, {sum(x['ok'] and x['lan_thu'] == 1 for x in L)} được ngay lần đầu")


def tra_lai(that):
    import nap_dung as nd
    tn = doc(TEP, None)
    for x in tn["nick"]:
        if x["nhom"] != "T" or x["pid"] in nick_bai_dai(): continue
        cfg = nd.cau_hinh(x["pid"])
        if cfg["videoSource"] != "local" : continue
        print("tra", x["pid"], x["goc"]["contentType"])
        if that: dat(x["pid"], cfg, videoSource="youtube", folderPath="", contentType=x["goc"]["contentType"])
    if that: tn["trang_thai"] = "da_dung"; ghi(TEP, tn)


if __name__ == "__main__":
    a = sys.argv[1:]; that = "--that" in a; chi = {int(i) for i in a[a.index("--nick") + 1].split(",")} if "--nick" in a else None
    if "chon" in a: chon(that)
    elif "bao" in a: bao()
    elif "tra-lai" in a: tra_lai(that)
    else: lam(that, chi)
