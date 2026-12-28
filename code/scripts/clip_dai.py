"""CLIP TREN 15 GIAY (23/12, nguoi dung "thu di"): nick dau bang M1 dang qua nua la clip <=15 giay.
Studio 1.266 clip: <=15 giay 0,35 follow/1.000 view, 61-90 giay 1,34 (tuong quan) → thu that: T chi dang clip 16-180 giay, C giu nguyen.
→ data/thi_nghiem_clip_dai_2312.json, so 28/12. 0 luot AI.

App khong bo duoc tung video trong hang cho → dung cach cua tai_truoc.py: tu tai clip dung do dai, dung THU TU hang cho YouTube, nap tu thu muc.
C van de app tu tai → khi so phai xem FOLLOW/BAI THANH CONG va view/bai, vi T con duoc loi it bai hong hon.
Hang cho YouTube giu nguyen nen clip T da dang VAN nam trong do: KHONG dua T ve videoSource='youtube' (se dang trung).
Muon dung thu: 'bo-loc' = van tai san nhung dang theo thu tu goc, khong loc do dai. Het clip thi bo khung do va canh bao, khong ve YouTube.

    py -X utf8 scripts/clip_dai.py chon [--that]      # chia nhom (1 lan)
    py -X utf8 scripts/clip_dai.py [--that]           # task 20 phut/lan: tai du 2 ngay, nap vao app
    py -X utf8 scripts/clip_dai.py bao                # so ket qua
    py -X utf8 scripts/clip_dai.py bo-loc --that      # thoi loc do dai
"""
import concurrent.futures as cf, datetime as dt, json, os, random, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import tai_truoc as tt
from tai_truoc import doc, ghi, hoi
TEP = os.path.join(DA, "data", "thi_nghiem_clip_dai_2312.json")
KHO = os.path.join(DA, "data", "clip_dai"); SO = os.path.join(KHO, "so_video.json"); DO_DAI = os.path.join(KHO, "do_dai.json")
tt.KHO, tt.PX = KHO, os.path.join(KHO, "suc_khoe_proxy.json")   # so rieng, khong tranh ghi voi task tai_truoc
NGAN, DAI, NGAY_TRU, LUONG, TRAN_LUOT = 15, 180, 2, 3, 30
# 34 nick trong 100 nick tang manh nhat 7 ngay co >= nua so bai <=15 giay (23/12)
UNG_VIEN = [732, 240, 527, 334, 65, 58, 443, 647, 34, 64, 679, 72, 347, 205, 545, 173, 330, 260, 360, 104, 669, 839, 156, 382, 754, 158, 734, 207,
            526, 847, 300, 416, 230, 277]


def hang(p):
    import loc_noi_dung
    return [r for r in hoi("select video_id,title from channel_videos where profile_id=? and source='youtube' and auto=0 and status='pending' "
                           "order by sort_seq,published_at,id limit 200", (p,)) if not loc_noi_dung.cam_dang(r[1])]


def do_dai(ids):
    """{video_id: giay} qua YouTube API (50 video = 1 don vi), nho lai."""
    import gemini_youtube as gy
    nho = doc(DO_DAI, {}); thieu = [v for v in dict.fromkeys(ids) if v not in nho]
    for i in range(0, len(thieu), 50):
        lo = thieu[i:i + 50]; r = gy._yt_get("videos", {"part": "contentDetails", "id": ",".join(lo)})
        if r is None: print("  khong doc duoc do dai (YouTube API)"); break
        co = {x["id"]: gy._iso_giay(x["contentDetails"].get("duration")) for x in r.get("items", [])}
        nho.update({v: co.get(v, 0) for v in lo})   # 0 = video khong con
    if thieu: ghi(DO_DAI, nho)
    return nho


def hop(giay): return NGAN < (giay or 0) <= DAI


def chon(that):
    if os.path.exists(TEP): print("da chon roi"); return
    import nap_dung as nd
    q = {p: [r[0] for r in hang(p)] for p in UNG_VIEN}; dd = do_dai([v for x in q.values() for v in x])
    from web_do import fl_theo_ngay
    ds = fl_theo_ngay(); h = max(ds); b = ds[(dt.date.fromisoformat(h) - dt.timedelta(days=7)).isoformat()]
    uv = []
    for p in UNG_VIEN:
        bat = hoi("select enabled,video_source,time_slots from profile_schedules where profile_id=?", (p,))[0]
        ngan = sum(0 < dd.get(v, 0) <= NGAN for v in q[p][:12]); dai = sum(hop(dd.get(v)) for v in q[p])
        if bat[0] and bat[1] == "youtube" and ngan >= 4 and dai >= 15:   # doi moi co khac that + du clip dai cho 4 ngay
            uv.append({"pid": p, "fl": ds[h][p], "tang7": ds[h][p] - b[p], "slot": len(json.loads(bat[2])), "ngan_12_bai_toi": ngan})
    uv.sort(key=lambda x: -x["tang7"]); rd = random.Random(2312); nick = []
    for i in range(0, len(uv), 2):
        c = uv[i:i + 2]
        if len(c) == 1: nick.append({**c[0], "nhom": "C", "cap": i // 2}); continue
        rd.shuffle(c)
        nick += [{**x, "nhom": n, "cap": i // 2, **({"goc": nd.cau_hinh(x["pid"])} if n == "T" else {})} for n, x in zip("TC", c)]
    for n in "TC":
        g = [x for x in nick if x["nhom"] == n]
        print(n, len(g), "nick", [x["pid"] for x in g], "| follow", sum(x["fl"] for x in g), "| +7 ngay", sum(x["tang7"] for x in g), "| khung/ngay", sum(x["slot"] for x in g))
    if not that: print("THU, chua ghi"); return
    ghi(TEP, {"ten": "Nick mạnh chỉ đăng clip trên 15 giây (T) so với giữ nguyên (C)", "bat_dau": f"{dt.date.today()}", "bat_dau_luc": dt.datetime.now().isoformat(" ", "seconds"),
              "so_ket_qua": "2026-12-28", "trang_thai": "dang_chay", "may": doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may"), "loc": True,
              "cach_so": "Chính: follow tăng/bài thành công. Phụ: view 48h/bài, follow/ngày. T được tải sẵn nên ít bài hỏng hơn → không so thẳng follow/ngày. Mẫu nhỏ (8 so 9).",
              "hoan_tac": "py -X utf8 scripts/clip_dai.py bo-loc --that (KHÔNG đưa về youtube: trùng bài)", "nguoi_dung": "23/12 'thử đi'", "nick": nick})


def lam(that):
    import nap_dung as nd, soi_studio as ss
    from mcp import may
    tn = doc(TEP, None)
    if not tn: print("chua chia nhom"); return
    if doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may") != tn["may"]: print("nhom thu o may khac"); return
    T = [x["pid"] for x in tn["nick"] if x["nhom"] == "T"]; so = doc(SO, {}); viec = []
    lich = {r[0]: (r[1], json.loads(r[2] or "[]")) for r in hoi("select profile_id,enabled,time_slots from profile_schedules")}
    T = sorted((p for p in T if lich[p][0]), key=lambda p: tt.phut_toi_gio_dang(lich[p][1]))
    q = {p: hang(p) for p in T}; dd = do_dai([r[0] for x in q.values() for r in x]) if tn.get("loc", True) else {}
    for p in T:
        thieu = max(len(lich[p][1]) * NGAY_TRU, 2) - len(tt.ton(p)) - len(tt.chua_nap(p)); da = so.get(str(p), {})
        if thieu <= 0: continue
        roi = {r[0] for r in hoi("select video_id from post_history where profile_id=? and result='success'", (p,))}
        uv = [r for r in q[p] if r[0] not in da and r[0] not in roi and (not tn.get("loc", True) or hop(dd.get(r[0])))]
        print(f"#{p} can tai {thieu}, con {len(uv)} clip hop"); viec.append([(p, r[0], r[1]) for r in uv[:thieu]])
    viec = [x[i] for i in range(max(map(len, viec), default=0)) for x in viec if i < len(x)][:TRAN_LUOT]   # chia deu: nick nao cung co clip truoc
    if not that: print(f"THU: se tai {len(viec)} video: {[(p, v, dd.get(v)) for p, v, _ in viec][:12]}"); return
    os.makedirs(os.path.join(KHO, "dang_tai"), exist_ok=True)

    def mot(v):
        p, vid, td = v; dich = os.path.join(KHO, "nick", str(p), tt.ten_tep(td) + ".mp4"); t0 = time.time()
        if os.path.exists(dich): dich = f"{dich[:-4]} {random.randint(2, 99)}.mp4"
        try: return v, *tt.tai(vid, dich, tt.proxy_dung()), round(time.time() - t0)
        except Exception as e: return v, None, f"loi {type(e).__name__}", 0, [], 0
    with cf.ThreadPoolExecutor(LUONG) as ex:
        for f in cf.as_completed([ex.submit(mot, v) for v in viec]):
            (p, vid, _), duong, loi, lan, nk, giay = f.result(); tt.ghi_proxy(nk)
            if duong or loi == "video_hong": so.setdefault(str(p), {})[vid] = {"tep": duong, "loi": loi, "giay": dd.get(vid), "luc": dt.datetime.now().isoformat(timespec="seconds")}; ghi(SO, so)
            print(f"  #{p} {vid} {dd.get(vid)}s {'OK' if duong else 'HONG ' + loi} ({lan} lan, {giay}s)")
    for p in T:
        try:
            if ss.sat_gio_dang(lich[p][1], 15): print(f"#{p} sat gio dang, de luot sau"); continue
            cfg = nd.cau_hinh(p); muc = os.path.join(KHO, "nick", str(p)); nap = bool(tt.chua_nap(p))
            if nap: may.json_tool("schedule_import_folder", {"profile": p, "folderPath": muc, "renderMode": "render"})
            n = len(tt.ton(p))
            if n and (nap or cfg["videoSource"] != "local" or cfg["contentType"] != "both"): tt.dat(p, cfg, videoSource="local", folderPath=muc, contentType="both")
            r = hoi("select video_source,content_type,enabled,time_slots from profile_schedules where profile_id=?", (p,))[0]
            if json.loads(r[3]) != cfg["timeSlots"] or not r[2]: print(f"#{p} CANH BAO lich lech sau khi luu", tuple(r))
            if not n: print(f"#{p} CANH BAO het clip tai san, nguon {r[0]}")
            print(f"#{p} san {n} clip, nguon {r[0]}/{r[1]}")
        except Exception as e:
            print(f"#{p} LOI {type(e).__name__}: {str(e)[:160]}")
            if tt.app_tat(e): print("app dang tat, de luot sau"); break
    tt.don()


def bao():
    tn = doc(TEP, None)
    if not tn: print("chua chia nhom"); return
    from web_do import fl_theo_ngay
    ds = fl_theo_ngay(); h = max(ds); dau = ds.get(tn["bat_dau"], {})
    for n in "TC":
        ids = [x["pid"] for x in tn["nick"] if x["nhom"] == n]; m = ",".join("?" * len(ids))
        r = dict(hoi(f"select result,count(*) from post_history where profile_id in ({m}) and posted_at>=? group by 1", (*ids, tt.utc(tn["bat_dau_luc"]))))
        co = [p for p in ids if p in dau and p in ds[h]]; tang = sum(ds[h][p] - dau[p] for p in co); ok = r.get("success", 0)
        print("clip dài  " if n == "T" else "giữ nguyên", f"{len(co)}/{len(ids)} nick có số, +{tang} follow từ {tn['bat_dau']} đến {h}, {ok} bài được, {r.get('failed', 0)} hỏng", f"→ {tang / ok:.2f} follow/bài" if ok else "")


if __name__ == "__main__":
    a = sys.argv[1:]; that = "--that" in a
    if "chon" in a: chon(that)
    elif "bao" in a: bao()
    elif "bo-loc" in a:
        tn = doc(TEP, None); print("se thoi loc do dai cho nhom T")
        if that and tn: tn["loc"] = False; ghi(TEP, tn)
    else:
        print(f"== {dt.datetime.now():%d/%m %H:%M}")
        khoa = os.path.join(KHO, "dang_chay.txt")   # proxy cham → 1 luot co the >20 phut; khong cho 2 luot tai trung clip
        if that and os.path.exists(khoa) and time.time() - os.path.getmtime(khoa) < 2700: print("luot truoc chua xong, bo qua"); sys.exit()
        if that:
            os.makedirs(KHO, exist_ok=True); open(khoa, "w").close()
        try: lam(that)
        finally:
            if that and os.path.exists(khoa): os.remove(khoa)
