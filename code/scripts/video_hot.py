"""VIDEO HOT NHAT CUA CHINH KENH (23/12, nguoi dung "tim them cach tang toc de du 50 nick 10k").
Tu ~11/12 YouTube bo o luot xem cu cua Shorts → app nap view_count=0 → 'popular' thanh thu tu ngau nhien, va app chi nap ~100 Shorts MOI nhat
(video hot nhat cua kenh thuong khong co trong hang cho). 673 nick hang cho mat view, so trong cung nick: 1/3 bai co view goc cao 2,84% bai >=10k view,
1/3 thap 0,41% (t=5,1; tuong quan) → thu that: T dang video pho bien nhat cua CHINH kenh dang gan, C de nguyen. KHONG doi kenh, khong doi gio.

Lay danh sach Shorts pho bien = danh sach phat UUPS<ma kenh> (YouTube API; app khong nhan link nay nen phai tu tai + nap thu muc nhu tai_truoc.py).
Chi lay video KHONG co trong hang cho / chua dang → tra ve YouTube luc nao cung khong trung bai. 0 luot AI ngoai phan app tu viet tieu de.

    py -X utf8 scripts/video_hot.py chon [--so 40] [--that]   # chia cap T/C (1 lan moi may)
    py -X utf8 scripts/video_hot.py [--nick 1,2] [--that]     # task 30 phut/lan
    py -X utf8 scripts/video_hot.py bao | tra-lai [--giu 619] --that
"""
import concurrent.futures as cf, datetime as dt, json, os, random, re, statistics as st, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import tai_truoc as tt
from tai_truoc import doc, ghi, hoi
TEP = os.path.join(DA, "data", "thi_nghiem_video_hot_2312.json")
KHO = os.path.join(DA, "data", "video_hot"); SO = os.path.join(KHO, "so_video.json"); DS = os.path.join(KHO, "pho_bien.json")
tt.KHO, tt.PX = KHO, os.path.join(KHO, "suc_khoe_proxy.json")
VIEW_MIN, GIAY, CAN_CO, NGAY_TRU, TRAN_LUOT, NGAY_THU = 30_000, (5, 180), 10, 2, 8, 6


def may_nay(): return doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may")


def da_co(p): return {r[0] for r in hoi("select video_id from channel_videos where profile_id=? union select video_id from post_history where profile_id=? and result='success'", (p, p))}


def pho_bien(p, url):
    """[[video_id, tieu de, view, giay]] Shorts pho bien nhat cua kenh dang gan, view giam dan; None = khong doc duoc."""
    import gemini_youtube as gy
    m = re.search(r"youtube\.com/@([^/?]+)", url or "")
    if not m: return None
    from urllib.parse import unquote
    k = gy._yt_get("channels", {"part": "id", "forHandle": "@" + unquote(m[1])})
    if not k or not k.get("items"): return None
    ids = []; trang = None
    for _ in range(2):   # 100 video pho bien nhat la du
        r = gy._yt_get("playlistItems", {"part": "contentDetails", "playlistId": "UUPS" + k["items"][0]["id"][2:], "maxResults": 50, **({"pageToken": trang} if trang else {})})
        if not r: break
        ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]; trang = r.get("nextPageToken")
        if not trang: break
    ra = []
    for i in range(0, len(ids), 50):
        r = gy._yt_get("videos", {"part": "snippet,statistics,contentDetails,status", "id": ",".join(ids[i:i + 50])}) or {}
        for v in r.get("items", []):
            giay = gy._iso_giay(v["contentDetails"].get("duration")) or 0
            if v["status"].get("privacyStatus") == "public" and GIAY[0] <= giay <= GIAY[1]: ra.append([v["id"], v["snippet"]["title"], int(v["statistics"].get("viewCount", 0)), giay])
    return sorted(ra, key=lambda x: -x[2])


def ung(p, ds):
    import loc_noi_dung
    co = da_co(p); return [v for v in ds or [] if not loc_noi_dung.cam_dang(v[1]) and v[0] not in co and v[2] >= VIEW_MIN]


def chon(that, so):
    if os.path.exists(TEP): print("da chon roi"); return
    import nhom_thu, nap_dung as nd, soi_studio as ss, db_app
    from tinh_hinh_dang_bai import acc_da_ban
    from tool_profile import bao_ve_kenh
    from web_do import fl_theo_ngay
    c = db_app.ket_noi(); cam = {int(x) for x in acc_da_ban(c) | ss.acc_beta(c) | nhom_thu.tn_dang_chay() | set(bao_ve_kenh.danh_sach())}
    fl = fl_theo_ngay(); fl = fl[max(fl)]
    dem = dict(hoi("select profile_id,count(*) from post_history where result='success' group by 1"))
    uv = []
    for p, url, ts in hoi("select s.profile_id,s.youtube_url,s.time_slots from profile_schedules s join profiles p on p.id=s.profile_id join folders f on f.id=p.folder_id where s.enabled=1 "
                          "and p.deleted_at is null and f.name='Acc đang nuôi' and s.video_source='youtube' and s.content_type='short' and s.post_order='popular' and not exists "
                          "(select 1 from channel_videos v where v.profile_id=s.profile_id and v.source='youtube' and v.status='pending' and v.view_count>0)"):
        if p not in cam and p in fl and dem.get(p, 0) >= 3 and json.loads(ts or "[]"): uv.append({"pid": p, "url": url, "slot": len(json.loads(ts)), "fl": fl[p], "bai": dem[p]})
    print("nick hang cho mat luot xem, du dieu kien:", len(uv))
    rd = random.Random(2312); rd.shuffle(uv); uv = uv[:so * 4]
    with cf.ThreadPoolExecutor(8) as ex: kq = list(ex.map(lambda x: pho_bien(x["pid"], x["url"]), uv))
    kho = {}; tot = []
    for x, d in zip(uv, kq):
        u = ung(x["pid"], d)
        if len(u) >= CAN_CO: x["co"] = len(u); x["view_tv"] = int(st.median(v[2] for v in u[:12])); kho[str(x["pid"])] = d; tot.append(x)
    print(f"doc {len(uv)} kenh: {sum(d is None for d in kq)} khong doc duoc, {len(tot)} nick co >={CAN_CO} video hot chua co trong hang cho")
    tot.sort(key=lambda x: (x["slot"], x["bai"], x["fl"]))
    cap = [c2 for i in range(0, len(tot) - 1, 2) if (c2 := tot[i:i + 2])[0]["slot"] == c2[1]["slot"]][:so]; nick = []
    for i, c2 in enumerate(cap):
        rd.shuffle(c2)
        nick += [{**x, "nhom": n, "cap": i, **({"goc": nd.cau_hinh(x["pid"])} if n == "T" and that else {})} for n, x in zip("TC", c2)]
    for n in "TC":
        g = [x for x in nick if x["nhom"] == n]
        if g: print(n, len(g), "nick | bai/ngay", sum(x["slot"] for x in g), "| fl tv", st.median(x["fl"] for x in g), "| da dang tv", st.median(x["bai"] for x in g), "| view goc 12 bai hot nhat tv", int(st.median(x["view_tv"] for x in g)))
    if not that: print("THU, chua ghi"); return
    ghi(DS, {str(x["pid"]): kho[str(x["pid"])] for x in nick if x["nhom"] == "T"})
    ghi(TEP, {"ten": "Đăng video hot nhất của chính kênh (T) so với hàng chờ hiện tại (C)", "bat_dau": f"{dt.date.today()}", "bat_dau_luc": dt.datetime.now().isoformat(" ", "seconds"),
              "so_ket_qua": f"{dt.date.today() + dt.timedelta(days=NGAY_THU)}", "trang_thai": "dang_chay", "may": may_nay(),
              "cach_so": "Chính: % bài đạt 1.000 và 10.000 view sau 48h. Phụ: follow/bài thành công. T được tải sẵn nên ít bài hỏng hơn → không so thẳng follow/ngày.",
              "hoan_tac": "py -X utf8 scripts/video_hot.py tra-lai --that", "nick": nick})


def lam(that, chi=None):
    import nap_dung as nd, soi_studio as ss, khoa_viec
    from mcp import may
    tn = doc(TEP, None)
    if not tn or tn["may"] != may_nay() or tn["trang_thai"] != "dang_chay" and not any(x.get("giu") for x in tn["nick"]): print("khong co nhom thu dang chay o may nay"); return
    so = doc(SO, {}); ds = doc(DS, {}); viec = []; T = []
    lich = {r[0]: r for r in hoi("select profile_id,enabled,time_slots,youtube_url from profile_schedules")}
    for x in tn["nick"]:
        p = x["pid"]
        if x["nhom"] != "T" or x.get("tra_ve") or chi and p not in chi: continue
        if not lich[p][1] or lich[p][3] != x["url"]: print(f"#{p} lich tat hoac da doi kenh, bo qua"); continue
        T.append(x)
    T.sort(key=lambda x: tt.phut_toi_gio_dang(json.loads(lich[x["pid"]][2])))
    for x in T:
        p = x["pid"]; thieu = max(len(json.loads(lich[p][2])) * NGAY_TRU, 2) - len(tt.ton(p)) - len(tt.chua_nap(p)); da = so.get(str(p), {})
        # luot chet giua chung de lai clip da tai ma chua ghi so → so ca theo ten tep, khong tai/dang trung
        muc = os.path.join(KHO, "nick", str(p)); ten = {r[0].casefold() for r in hoi("select title from channel_videos where profile_id=? and source='local'", (p,))}
        ten |= {f[:-4].casefold() for f in (os.listdir(muc) if os.path.isdir(muc) else []) if f.endswith(".mp4")}
        if thieu > 0: viec.append([(p, v) for v in ung(p, ds.get(str(p))) if v[0] not in da and tt.ten_tep(v[1]).casefold() not in ten][:thieu])
    viec = [x[i] for i in range(max(map(len, viec), default=0)) for x in viec if i < len(x)][:TRAN_LUOT]
    if not that: print(f"THU: se tai {len(viec)} video", [(p, v[0], v[2]) for p, v in viec[:6]]); return
    os.makedirs(os.path.join(KHO, "dang_tai"), exist_ok=True)

    def mot(a):
        p, v = a; dich = os.path.join(KHO, "nick", str(p), tt.ten_tep(v[1]) + ".mp4")
        if os.path.exists(dich): dich = f"{dich[:-4]} {random.randint(2, 99)}.mp4"
        try: return a, *tt.tai(v[0], dich, tt.proxy_dung()[:2])
        except Exception as e: return a, None, f"loi {type(e).__name__}", 0, []
    chan = 0   # 23/12: 3 luong x 5 proxy lam ca 50 proxy M2 bi YouTube chan cung luc, app dung chung → tai tung cai, bi chan 2 lan thi nghi toi luot sau
    for a in viec:
        (p, v), duong, loi, lan, nk = mot(a); tt.ghi_proxy(nk)
        if duong or loi == "video_hong": so.setdefault(str(p), {})[v[0]] = {"tep": duong, "loi": loi, "view": v[2], "giay": v[3], "luc": dt.datetime.now().isoformat(timespec="seconds")}; ghi(SO, so)
        print(f"  #{p} {v[0]} {v[2]} view {'OK' if duong else 'HONG ' + loi} ({lan} lan)")
        chan += loi in ("chan", "het proxy")
        if chan >= 2: print("  YouTube dang chan proxy, de luot sau"); break
    for x in T:
        p = x["pid"]; ts = json.loads(lich[p][2]); phien = f"video-hot-{os.getpid()}"
        if ss.sat_gio_dang(ts, 15): print(f"#{p} sat gio dang, de luot sau"); continue
        if not khoa_viec.giu(phien, "nap video hot", nick=[p], gio=.2): continue
        try:
            cfg = nd.cau_hinh(p); muc = os.path.join(KHO, "nick", str(p)); nap = bool(tt.chua_nap(p))
            if not cfg["enabled"] or cfg["youtubeUrl"] != x["url"]: continue
            if nap: may.json_tool("schedule_import_folder", {"profile": p, "folderPath": muc, "renderMode": "render"})
            n = len(tt.ton(p))
            if n and (nap or cfg["videoSource"] != "local" or cfg["contentType"] != "both"): tt.dat(p, cfg, videoSource="local", folderPath=muc, contentType="both")
            elif not n and cfg["videoSource"] == "local": tt.dat(p, cfg, videoSource="youtube", folderPath="", contentType=x["goc"]["contentType"]); print(f"#{p} het video hot → ve YouTube (khong trung bai)")
            sau = nd.cau_hinh(p)
            if any(sau[k] != cfg[k] for k in ("enabled", "timeSlots", "youtubeUrl", "postOrder")): print(f"#{p} CANH BAO lich lech sau khi luu")
            print(f"#{p} san {n} video, nguon {sau['videoSource']}")
        except Exception as e:
            print(f"#{p} LOI {type(e).__name__}: {str(e)[:160]}")
            if tt.app_tat(e): print("app dang tat, de luot sau"); break
        finally: khoa_viec.tha(phien)
    tt.don()


def bao():
    tn = doc(TEP, None)
    if not tn: print("chua chia nhom"); return
    import web_do
    ds = web_do.fl_theo_ngay(); h = max(ds); dau = ds.get(tn["bat_dau"], {}); kv = web_do.kho_video()
    for n in "TC":
        ids = [x["pid"] for x in tn["nick"] if x["nhom"] == n]; m = ",".join("?" * len(ids))
        ok = (hoi(f"select count(*) from channel_videos where source='local' and status='posted' and profile_id in ({m}) and posted_at>=?", (*ids, tt.utc(tn["bat_dau_luc"]))) if n == "T"
              else hoi(f"select count(*) from post_history where result='success' and profile_id in ({m}) and posted_at>=?", (*ids, tt.utc(tn["bat_dau_luc"]))))[0][0]
        v = [web_do._view48(r) for p in ids for r in kv.get(p, []) if (r.get("ngay") or "") > tn["bat_dau"]]; v = [x for x in v if x is not None]
        tang = sum(ds[h][p] - dau[p] for p in ids if p in dau and p in ds[h])
        print("video hot " if n == "T" else "giữ nguyên", f"{len(ids)} nick, {ok} bài, +{tang} follow |", f"{len(v)} bài đủ 48h: {sum(x >= 1000 for x in v) / len(v):.1%} ≥1k, {sum(x >= 10000 for x in v) / len(v):.1%} ≥10k" if v else "chưa bài nào đủ 48h")


def tra_lai(that, giu=frozenset()):
    """Tra nick T ve YouTube (cung kenh). Nick trong giu van dang video hot; thi nghiem dong lai (29/12)."""
    import nap_dung as nd
    tn = doc(TEP, None)
    if not tn: return
    ds = doc(DS, {}); loi = []
    for x in tn["nick"]:
        if x["nhom"] != "T": continue
        p = x["pid"]
        if p in giu: x["giu"] = True; print("giu", p); continue
        cfg = nd.cau_hinh(p)
        if cfg["videoSource"] == "local":
            print("tra", p)
            if not that: continue
            try: tt.dat(p, cfg, videoSource="youtube", folderPath="", contentType=x["goc"]["contentType"])
            except RuntimeError as e:
                if "NICK NGON" not in str(e): raise
                x["giu"] = True; print("giu (nick ngon)", p); continue   # khong tu vuot khoa bao ve
            sau = nd.cau_hinh(p)
            if sau["videoSource"] != "youtube" or any(sau[k] != cfg[k] for k in ("enabled", "timeSlots", "youtubeUrl", "postOrder")): loi.append(p); print("LECH", p); continue
        x["tra_ve"] = True; ds.pop(str(p), None)
    if not that: print("THU, chua ghi"); return
    if not loi: tn["trang_thai"] = "da_chot_bo"
    ghi(DS, ds); ghi(TEP, tn); print("xong, loi:", loi)


if __name__ == "__main__":
    a = sys.argv[1:]; that = "--that" in a
    if "chon" in a: chon(that, int(a[a.index("--so") + 1]) if "--so" in a else 40)
    elif "bao" in a: bao()
    elif "tra-lai" in a: tra_lai(that, {int(i) for i in a[a.index("--giu") + 1].split(",")} if "--giu" in a else frozenset())
    else:
        print(f"== {dt.datetime.now():%d/%m %H:%M}"); khoa = os.path.join(KHO, "dang_chay.txt")
        if that and os.path.exists(khoa) and time.time() - os.path.getmtime(khoa) < 2700: print("luot truoc chua xong, bo qua"); sys.exit()
        if that: os.makedirs(KHO, exist_ok=True); open(khoa, "w").close()
        try: lam(that, {int(i) for i in a[a.index("--nick") + 1].split(",")} if "--nick" in a else None)
        finally:
            if that and os.path.exists(khoa): os.remove(khoa)
