"""VIDEO NHIEU VIEW DANG TRUOC (31/12/2026, nguoi dung "duyệt cả 3").
Tu ~11/12 app nap Shorts voi view = 0 → 'popular' thanh thu tu moi nhat, khong phai hay nhat (data/nghien_cuu/giam_fl_3112).
tai_san.py da biet tai video nhieu view cua CHINH kenh truoc (video_hot_lon). Tep nay chi them NGUOI DUOC DUNG:
  1. nick MOI (chua dang bai nao, hoac bai dau trong 7 ngay) o moi may: tu them dan, moi luot toi da MOI_LUOT nick
  2. M2: 100 nick cu, chia ngau nhien 100 lam / 100 giu → data/thi_nghiem_video_hot_m2_3112.json
Nguon 30.000 toi 1 trieu view, het thi tai_san lay tiep nhu cu. KHONG doi kenh, gio, so bai.
Tu dung: bai bi Trung > 5% (tu 60 bai), tinh rieng tung nhom → nhom do ve thu tu cu, bao web.

    py -X utf8 scripts/hot_truoc.py                       # tinh hinh
    py -X utf8 scripts/hot_truoc.py them [--that]         # them nick moi (tai_san tu goi moi luot)
    py -X utf8 scripts/hot_truoc.py chon-m2 [--that]      # chia 100/100, 1 lan, chi M2
    py -X utf8 scripts/hot_truoc.py dung moi|m2 [--that]  # dung tay
"""
import concurrent.futures as cf, datetime as dt, json, os, random, re, statistics as st, subprocess, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.append(DA)
if S not in sys.path: sys.path.insert(0, S)
from tai_truoc import doc, ghi, hoi, nick_bai_dai, utc
import video_hot_lon as vl
TEP = os.path.join(DA, "data", "tai_san", "hot_truoc.json"); MA = "video_hot_m2_3112"; TN = os.path.join(DA, "data", f"thi_nghiem_{MA}.json")
MOI_LUOT, NGAY_MOI, IT_NHAT, HANG_IT, DU_QUOTA, NGAY_THU, SO_CAP = 20, 7, 6, 20, 800, 10, 100
LOI_DUYET = "31/12 'duyệt cả 3'"


def _so(): return doc(TEP, {"nick": {}, "bo": {}, "dung": {}})


def dang_thu(tn=None) -> dict:
    """{str(pid): [[video_id, tieu de, view], ...]} cho tai_san. Nick da doi kenh thi bo."""
    d = _so(); url = {str(x["pid"]): x["url"] for x in (tn or {}).get("nick", [])}
    return {p: x["ds"] for p, x in d["nick"].items() if x["loai"] not in d["dung"] and (tn is None or url.get(p) == x["url"])}


def cam_chung():
    """Nick khong bao gio dung toi: da ban, beta, buff, bai dai, dang trong thu nghiem khac."""
    import db_app, nick_buff, soi_studio as ss
    from nhom_thu import tn_dang_chay
    from tinh_hinh_dang_bai import acc_da_ban
    c = db_app.ket_noi()
    try: return {int(x) for x in acc_da_ban(c) | ss.acc_beta(c) | tn_dang_chay()} | {int(x) for x in nick_buff.ds()} | nick_bai_dai()
    finally: c.close()


def lich():
    """{pid: (gio dang, kenh, nguon, loai)} nick dang bat lich o folder nuoi."""
    return {r[0]: (json.loads(r[1] or "[]"), r[2], r[3], r[4]) for r in hoi(
        "select s.profile_id,s.time_slots,s.youtube_url,s.video_source,s.content_type from profile_schedules s join profiles p on p.id=s.profile_id join folders f on f.id=p.folder_id "
        "where s.enabled=1 and p.deleted_at is null and f.name='Acc đang nuôi' and s.post_order='popular'")}


def dau_tien(): return dict(hoi("select profile_id,min(posted_at) from post_history where result='success' group by 1"))


def la_moi(luc_dau, moc): return luc_dau is None or luc_dau >= moc


def nap(ds, giu_cu):
    """ds [(pid, url, so bai/ngay)] → {pid: video dung duoc}; None = khong doc duoc kenh."""
    import video_hot as vh
    with cf.ThreadPoolExecutor(6) as ex: kq = list(ex.map(lambda x: vh.pho_bien(x[0], x[1]), ds))
    return {x[0]: None if d is None else [[v[0], v[1], v[2]] for v in vl.con_dung(x[0], giu_cu.get(x[0], []), d)] for x, d in zip(ds, kq)}


def muc_tai_san(p, l):
    """Dong moi cho data/tai_san/nick.json, giong tai_san.loc nhung khong doi follow. 'hot_luc' thay 'dot' → khong an vao muc mo them da duyet."""
    import nap_dung as nd, tai_san as t
    hc = t.hang(p)
    if len(hc) < HANG_IT: return None
    r = dict(hoi("select result,count(*) from post_history where profile_id=? and posted_at>=date('now','-7 days') group by 1", (p,)))
    return {"pid": p, "url": l[1], "slot": len(l[0]), "tang3": 0, "fl": 0, "hong7": r.get("failed", 0), "dang7": sum(r.values()),
            "giu": [v[0] for v in hc[:min(20, len(hc) // 4)]], "goc": nd.cau_hinh(p), "hot_luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}"}


def ghep(tn, d, kho, L, loai, vao):
    """Ghi nick vao so hot + danh sach tai san. → so nick them. Nick ngoai danh sach chi nhan khi dang nguon YouTube / short (nguon khac: script khac dang lo)."""
    co = {x["pid"]: x for x in tn["nick"]}; n = 0
    for p, v in kho.items():
        if p not in co:
            if L[p][2] != "youtube" or L[p][3] != "short": continue
            m = muc_tai_san(p, L[p])
            if not m: continue
            tn["nick"].append(m)
        elif co[p]["url"] != L[p][1]: continue
        d["nick"][str(p)] = {"url": L[p][1], "loai": loai, "vao": vao, "ds": v}; n += 1
    return n


def them(that, tn):
    """Goi tu tai_san moi luot khi kho gan du: them toi da MOI_LUOT nick moi. → so nick them (tn da doi, nguoi goi khong can ghi lai)."""
    import gemini_youtube as gy, tai_san as t
    d = _so(); hom = f"{dt.date.today()}"
    if "moi" in d["dung"] or gy.yt_quota_con()["con"] < DU_QUOTA: return 0
    moc = utc(f"{dt.datetime.now() - dt.timedelta(days=NGAY_MOI):%Y-%m-%d %H:%M:%S}"); dau, L, cam = dau_tien(), lich(), cam_chung()
    bo = {p for p, x in d["bo"].items() if x["url"] == L.get(int(p), (0, None))[1] and (x["ly"] == "it video" or x["luc"] == hom)}
    co = {x["pid"]: x["giu"] for x in tn["nick"]}
    uv = [p for p, l in L.items() if l[0] and p not in cam and str(p) not in bo and str(p) not in d["nick"] and la_moi(dau.get(p), moc) and (p in co or l[2] == "youtube" and l[3] == "short")]
    uv.sort(key=lambda p: (dau.get(p) is not None, -p)); chon = uv[:MOI_LUOT]   # chua dang bai nao → truoc
    print(f"nick moi chua co video nhieu view: {len(uv)}, luot nay {len(chon)}")
    if not chon or not that: return 0
    kho = nap([(p, L[p][1], len(L[p][0])) for p in chon], co)
    for p, v in kho.items():
        if v is None or len(v) < IT_NHAT: d["bo"][str(p)] = {"url": L[p][1], "luc": hom, "ly": "khong doc duoc" if v is None else "it video"}
    n = ghep(tn, d, {p: v for p, v in kho.items() if v and len(v) >= IT_NHAT}, L, "moi", hom)
    for p, v in kho.items():   # du video nhung hang cho qua ngan → khong hoi lai moi luot
        if v and len(v) >= IT_NHAT and str(p) not in d["nick"]: d["bo"][str(p)] = {"url": L[p][1], "luc": hom, "ly": "hang cho ngan"}
    ghi(t.TEP, tn); ghi(TEP, d); print(f"THEM video nhieu view cho {n} nick moi, bo {len(kho) - n}")
    return n


def trung(loai, d=None):
    """(bai bi Trung, tong bai) cua 1 nhom, bai dang SAU ngay vao."""
    import web_do
    d = d or _so(); kv = web_do.kho_video()
    R = [r for p, x in d["nick"].items() if x["loai"] == loai for r in kv.get(int(p), []) if (r.get("ngay") or "") > x["vao"] and r.get("trung") is not None]
    return sum(bool(r["trung"]) for r in R), len(R)


def dung(loai, ly, that=True):
    d = _so(); d["dung"][loai] = f"{dt.datetime.now():%Y-%m-%d %H:%M} {ly}"
    if that: ghi(TEP, d)
    print("DUNG" if that else "THU dung", loai, ly)


def canh(that):
    """Trung qua nguong → nhom do tu dung va bao web."""
    d = _so()
    for loai, ten in (("moi", "nick mới"), ("m2", "100 nick máy 2")):
        if loai in d["dung"] or not any(x["loai"] == loai for x in d["nick"].values()): continue
        a, n = trung(loai, d)
        if n < vl.TRUNG_MAU or a <= vl.TRUNG_TOI_DA * n: continue
        dung(loai, f"Trung {a}/{n}", that)
        if that:
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", f"hot_truoc_{loai}", f"Đăng video nhiều view trước ở {ten}: {a}/{n} bài bị Trùng, đã tự dừng và về cách cũ",
                            "Không cần làm gì, AI Tăng trưởng xem lại.", "--theo-doi"], cwd=DA, timeout=120, creationflags=0x08000000, capture_output=True)


def ket_khung():
    """Nick dang ket 1 khung gio (sap duoc noi, viec 2) → khong dua vao thu nghiem, vi nick trong thu nghiem khong duoc doi so bai."""
    ra = set(); moc = {f"{dt.date.today() - dt.timedelta(days=i):%d/%m}" for i in range(3)}
    try: L = open(os.path.join(DA, "data", "dieu_tiet", "tang_bai_log.txt"), encoding="utf-8", errors="replace").read().splitlines()
    except OSError: return ra
    for l in L:
        m = re.match(r"(\d\d/\d\d) \S+ #(\d+): không tìm được khung", l)
        if m and m[1] in moc: ra.add(int(m[2]))
    return ra


def chon_m2(that):
    import gemini_youtube as gy, tai_san as t, web_do as w
    from tool_profile import bao_ve_kenh
    if doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may") != "M2": print("chi chay o M2"); return
    if os.path.exists(TN): print("da chia roi"); return
    tn = doc(t.TEP, None); d = _so(); L = lich(); dau = dau_tien(); cam = cam_chung() | set(bao_ve_kenh.danh_sach()) | ket_khung(); co = {x["pid"]: x for x in tn["nick"]}
    moc = utc(f"{dt.datetime.now() - dt.timedelta(days=NGAY_MOI):%Y-%m-%d %H:%M:%S}"); kv, fl = w.kho_video(), w.fl_theo_ngay(); fl = fl[max(fl)]
    tu = (dt.date.today() - dt.timedelta(days=12)).isoformat(); uv = []
    for p, l in L.items():
        if not l[0] or p in cam or la_moi(dau.get(p), moc) or not 0 <= fl.get(p, -1) < 5000: continue
        nhom = "san" if p in co and l[2] == "local" and co[p]["url"] == l[1] else "yt" if l[2] == "youtube" and l[3] == "short" and p not in co else None
        v = [k for r in kv.get(p, []) if (r.get("ngay") or "") >= tu and (k := w._view48(r)) is not None]
        if nhom and len(v) >= 4 and (nhom == "san" or len(t.hang(p)) >= HANG_IT): uv.append({"pid": p, "url": l[1], "slot": len(l[0]), "nguon": nhom, "fl": fl[p], "view": round(st.geometric_mean([k + 1 for k in v]))})
    rd = random.Random(3112); rd.shuffle(uv); print("nick du dieu kien", len(uv), "| tai san", sum(x["nguon"] == "san" for x in uv))
    lay = uv[:min(len(uv), 360, max(0, (gy.yt_quota_con()["con"] - DU_QUOTA) // 5))]
    kho = nap([(x["pid"], x["url"], x["slot"]) for x in lay], {p: x["giu"] for p, x in co.items()})
    hong = sum(v is None for v in kho.values()); tot = [{**x, "co": len(kho[x["pid"]])} for x in lay if kho[x["pid"]] and len(kho[x["pid"]]) >= max(8, x["slot"] * 6)]
    print(f"doc {len(lay)} kenh, hong {hong}, du video nhieu view {len(tot)}")
    nh = lambda x: (x["nguon"], x["slot"]); tot.sort(key=lambda x: (*nh(x), x["view"])); cap = []; i = 0
    while i + 1 < len(tot):
        if nh(tot[i]) == nh(tot[i + 1]): cap.append([tot[i], tot[i + 1]]); i += 2
        else: i += 1
    if hong > .15 * max(1, len(lay)) or len(cap) < 50: print(f"CHUA CHIA: {len(cap)} cap, hong {hong}"); return
    cap = rd.sample(cap, min(SO_CAP, len(cap))); vao = f"{dt.date.today() + dt.timedelta(days=1)}"; het = f"{dt.date.today() + dt.timedelta(days=NGAY_THU + 1)}"; nick = []
    for i, c in enumerate(cap):
        rd.shuffle(c); nick += [{**x, "nhom": n, "cap": i, "vao": vao} for n, x in zip("TC", c)]
    for n in "TC":
        g = [x for x in nick if x["nhom"] == n]; print(n, len(g), "nick | bai/ngay", sum(x["slot"] for x in g), "| view truoc tv", st.median(x["view"] for x in g), "| fl tv", st.median(x["fl"] for x in g))
    if not that: print("THU, chua ghi"); return
    n = ghep(tn, d, {x["pid"]: kho[x["pid"]] for x in nick if x["nhom"] == "T"}, L, "m2", vao)
    if n != len(cap): print(f"DUNG, chi ghep duoc {n}/{len(cap)}, chua ghi"); return
    ghi(TN, {"ten": "Máy 2: đăng video nhiều view nhất của kênh trước so với giữ thứ tự cũ", "bat_dau": f"{dt.date.today()}", "bat_dau_luc": dt.datetime.now().isoformat(" ", "seconds"), "so_ket_qua": het,
             "trang_thai": "dang_chay", "may": "M2", "chinh": "view", "cach_so": "Chính: lượt xem sau 48 giờ, trừ mức sẵn có của từng nick (so_thi_nghiem.cong_bang). Phụ: follow, tỷ lệ Trùng (>5% tự dừng).",
             "hoan_tac": "py -X utf8 scripts/hot_truoc.py dung m2 --that", "nguoi_dung": LOI_DUYET, "nick": nick})
    ghi(t.TEP, tn); ghi(TEP, d); print("da ghi", n, "nick lam")


def tinh_hinh():
    d = _so(); so = doc(os.path.join(DA, "data", "tai_san", "so_video.json"), {})
    for loai in ("moi", "m2"):
        N = {p: x for p, x in d["nick"].items() if x["loai"] == loai}
        if not N: print(loai, "chua co nick"); continue
        tai = sum(1 for p, x in N.items() for v in x["ds"] if (so.get(p, {}).get(v[0]) or {}).get("tep")); a, n = trung(loai, d)
        print(loai, len(N), "nick | da tai", tai, "video nhieu view | Trung", f"{a}/{n}", "|", d["dung"].get(loai, "dang chay"))
    ly = [x["ly"] for x in d["bo"].values()]; print("nick moi khong dung duoc:", {k: ly.count(k) for k in set(ly)})


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    a = sys.argv[1:]; that = "--that" in a
    if a[:1] == ["them"]:
        import tai_san as t
        if that and os.path.exists(os.path.join(t.KHO, "dang_chay.txt")): sys.exit("tai_san dang chay, doi luot nay xong")
        them(that, doc(t.TEP, None))
    elif a[:1] == ["chon-m2"]:
        import tai_san as t
        if that and os.path.exists(os.path.join(t.KHO, "dang_chay.txt")): sys.exit("tai_san dang chay, doi luot nay xong")
        chon_m2(that)
    elif a[:1] == ["dung"] and a[1:2] and a[1] in ("moi", "m2"): dung(a[1], "dung tay", that)
    else: tinh_hinh()
