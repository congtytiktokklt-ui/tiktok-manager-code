"""TAI SAN CHO NICK MANH (23/12, nguoi dung "Dung, mo di"): 100 nick tang follow manh nhat M1 khong nam trong thi nghiem — tu tai video TRUOC gio dang.
Vi sao: YouTube chan theo dai proxy, app tai sat gio hong ~14-15% bai; tu tai truoc duoc 93/94 video vi con gio thu lai. 0 luot AI them.

Giong tai_truoc.py (nap tu thu muc, videoSource='local', contentType='both'), khac:
  - 'giu' = 10-20 video dau hang cho YouTube KHONG bao gio tu tai → het video san thi tam ve YouTube ma khong trung bai.
  - Dau hang cho YouTube la video da tu tai thi KHONG ve YouTube (se trung) → bao dong.
  - Khong doi kenh / gio / so bai. Doi kenh → tu bo nick do ra, ve YouTube.

    py -X utf8 scripts/tai_san.py chon [--so 100] [--loi "<nguoi dung noi gi>"] [--that]    # 1 lan moi may
    py -X utf8 scripts/tai_san.py [--nick 1,2] [--that]       # task 30 phut/lan
    py -X utf8 scripts/tai_san.py mo-them --so 20 --loi "<nguoi dung noi gi>" [--that]   # tong so nick mo them, task tu mo dan
    py -X utf8 scripts/tai_san.py bao                         # bai hong truoc / sau
    py -X utf8 scripts/tai_san.py tra-lai --that              # ve YouTube (chi an toan khi con video 'giu')
"""
import concurrent.futures as cf, datetime as dt, json, os, random, shutil, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import tai_truoc as tt
from tai_truoc import doc, ghi, hoi
KHO = os.path.join(DA, "data", "tai_san"); TEP = os.path.join(KHO, "nick.json"); SO = os.path.join(KHO, "so_video.json")
TRUOT, TRUOT_TOI_DA = os.path.join(KHO, "truot.json"), 5
tt.KHO, tt.PX = KHO, os.path.join(KHO, "suc_khoe_proxy.json")
NGAY_TRU, TRAN_LUOT, TRAN_PHUT, HANG_IT = 2, 30, 20, 40
DOT, MO_KHI_THIEU, DIA_IT = 40, 40, 60   # mo rong: nick/dot, video con thieu toi da, GB trong toi thieu
# 31/12: M1 tai 1 video mot luc het 20 phut chi duoc ~28 video, khong kip 631 nick → 2 video cung luc. App bot tai dung bay nhieu nen tong luot qua proxy khong tang.
# M2 it proxy song (23/12: 3 luong lam ca 50 proxy bi chan) → van 1.
LUONG, TRAN_LUOT_NHANH = {"M1": 2}, 60


def may_nay(): return doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may")


def hang(p):
    return hoi("select video_id,title from channel_videos where profile_id=? and source='youtube' and auto=0 and status='pending' order by sort_seq,published_at,id", (p,))


def ve_youtube(p, cfg, loai):
    """Het tep san → ve lai DUNG kenh dang gan. 01/01 (nguoi dung cho tu lo nick het video): mo khoa bao ve rieng lan luu nay, neu khong nick manh het tep la nam im (#500)."""
    cu = os.environ.get("CHO_DOI_KENH_NICK_NGON"); os.environ["CHO_DOI_KENH_NICK_NGON"] = str(p)
    try: tt.dat(p, cfg, videoSource="youtube", folderPath="", contentType=loai)
    finally:
        if cu is None: os.environ.pop("CHO_DOI_KENH_NICK_NGON", None)
        else: os.environ["CHO_DOI_KENH_NICK_NGON"] = cu


def ve_youtube_duoc(hc, da):
    """Bai app se dang ke tiep khi ve YouTube co phai video minh chua tu tai khong."""
    import loc_noi_dung
    if any(loc_noi_dung.cam_dang(r[1]) for r in hc[:10]): return False   # 28/12: ve YouTube la app tu dang bai nhac Duc Quoc xa
    return bool(hc) and not (da.get(hc[0][0]) or {}).get("tep")


def ten_da_co(p):
    muc = os.path.join(KHO, "nick", str(p))
    return ({r[0].casefold() for r in hoi("select title from channel_videos where profile_id=? and source='local'", (p,))}
            | {f[:-4].casefold() for f in (os.listdir(muc) if os.path.isdir(muc) else []) if f.endswith(".mp4")})


def dich_tep(p, td):
    """Duong tep chua ai dung; trung ten thi them (2), (3)... de khong de len tep cu."""
    goc = ten = tt.ten_tep(td); co = ten_da_co(p); i = 1
    while ten.casefold() in co: i += 1; ten = f"{goc} ({i})"
    return os.path.join(KHO, "nick", str(p), ten + ".mp4")


def ung(p, hc, giu, da, trung=False):
    """Video duoc phep tu tai: theo thu tu hang cho, bo phan 'giu', bo cai da tai / da dang / trung ten.
    trung=True (goi qua du_trung_ten): lay ca video trung ten tep, dich_tep them (2), (3)."""
    roi = {r[0] for r in hoi("select video_id from post_history where profile_id=? and result='success'", (p,))}
    import loc_noi_dung
    ten = ten_da_co(p)
    return [r for r in hc if not loc_noi_dung.cam_dang(r[1]) and r[0] not in giu and r[0] not in da and r[0] not in roi and (trung or tt.ten_tep(r[1]).casefold() not in ten)]


def cua_minh():
    """{pid: link kenh} nick tai_san dang lo (kenh trong lich khac link nay = da doi kenh, khong con thuoc tai_san)."""
    tn = doc(TEP, None) or {}
    return {x["pid"]: x["url"] for x in tn.get("nick", [])} if tn.get("trang_thai") == "dang_chay" and tn.get("may") == may_nay() else {}


def con_that(p, so=None):
    """01/01: so video CHUA DANG cua nick dang tu tep san = tep san + hang YouTube (ca phan 'giu') tru video da tai / da dang. Dem dong 'pending' la thua."""
    da = (doc(SO, {}) if so is None else so).get(str(p), {}); roi = {r[0] for r in hoi("select video_id from post_history where profile_id=? and result='success'", (p,))}
    return len(tt.ton(p)) + len(tt.chua_nap(p)) + sum(r[0] not in da and r[0] not in roi for r in hang(p))


def du_trung_ten(u, can, p, hc, giu, da):
    """31/12: 'u' (video ten rieng) khong du 'can' thi lay tiep video trung tieu de nhung KHAC ma, chua dang, van chua phan 'giu'.
    Nhieu kenh dat 1 tieu de cho moi video → truoc day bao nham "sap het video", 8/9 the 25-30/12 deu phai gat tay tung nick (co "trung_ten" cu, nay thua)."""
    if len(u) >= can: return u
    co = {v[0] for v in u}
    return u + [v for v in ung(p, hc, giu, da, True) if v[0] not in co]


def loc(so, da_co=()):
    """Toi da 'so' nick tang manh nhat, ngoai thi nghiem / da ban / da co trong danh sach. 'giu' tinh NGAY LUC MO vi hang cho troi theo bai dang."""
    import db_app, nhom_thu, soi_studio as ss, web_do
    from tinh_hinh_dang_bai import acc_da_ban
    c = db_app.ket_noi(); cam = {int(x) for x in acc_da_ban(c) | ss.acc_beta(c) | nhom_thu.tn_dang_chay()} | set(da_co); c.close()
    cam |= {int(k) for k in doc(os.path.join(DA, "data", "video_hot", "pho_bien.json"), {})}   # video_hot dang tu tai rieng
    ds = web_do.fl_theo_ngay(); h = max(ds); b = ds.get(f"{dt.date.fromisoformat(h) - dt.timedelta(days=3)}", {}); nick = []
    lich = {r[0]: r for r in hoi("select s.profile_id,s.time_slots,s.youtube_url from profile_schedules s join profiles p on p.id=s.profile_id join folders f on f.id=p.folder_id where s.enabled=1 "
                                 "and p.deleted_at is null and f.name='Acc đang nuôi' and s.video_source='youtube' and s.content_type='short'")}
    for p in sorted((p for p in ds[h] if p in b and p in lich and p not in cam), key=lambda p: b[p] - ds[h][p]):
        hc = hang(p); ts = json.loads(lich[p][1] or "[]")
        if len(hc) < HANG_IT or not ts: continue
        r = dict(hoi("select result,count(*) from post_history where profile_id=? and posted_at>=date('now','-7 days') group by 1", (p,)))
        nick.append({"pid": p, "url": lich[p][2], "slot": len(ts), "tang3": ds[h][p] - b[p], "fl": ds[h][p], "hong7": r.get("failed", 0), "dang7": sum(r.values()),
                     "giu": [v[0] for v in hc[:min(20, len(hc) // 4)]]})
        if len(nick) == so: break
    if nick: print(f"{len(nick)} nick | tang 3 ngay {sum(x['tang3'] for x in nick)} (thap nhat {nick[-1]['tang3']}) | {sum(x['slot'] for x in nick)} bai/ngay | 7 ngay hong {sum(x['hong7'] for x in nick)}/{sum(x['dang7'] for x in nick)}")
    return nick


def chon(that, so, loi="23/12 'Đúng, mở đi'"):
    if os.path.exists(TEP): print("da chon roi"); return
    import nap_dung as nd
    nick = loc(so)
    if not that: print("THU, chua ghi", [x["pid"] for x in nick[:10]]); return
    for x in nick: x["goc"] = nd.cau_hinh(x["pid"])
    ghi(TEP, {"bat_dau": dt.datetime.now().isoformat(" ", "seconds"), "may": may_nay(), "trang_thai": "dang_chay", "nguoi_dung": loi, "nick": nick})


def hong_gan_day(tn):
    """(bai hong, tong bai) dang tu tep san trong 24 gio qua."""
    m = ",".join(str(x["pid"]) for x in tn["nick"]); moc = tt.utc(f"{dt.datetime.now() - dt.timedelta(days=1):%Y-%m-%d %H:%M:%S}")
    r = dict(hoi(f"select result,count(*) from post_history where profile_id in ({m}) and posted_at>=? and (coalesce(video_id,'')='' or video_id like 'local_%') group by 1", (moc,)))
    return r.get("failed", 0), sum(r.values())


def trong_dot(tn, ds):
    # Duyet theo nick + kenh. Khong lay nick khac bu vao neu mot nick het dieu kien.
    duyet = tn.get("dot_duyet")
    if duyet is None: return ds
    return sorted([x for x in ds if str(x["pid"]) in duyet and duyet[str(x["pid"])] == x["url"]],
                  key=lambda x: (x["pid"] not in (tn.get("uu_tien") or []), -x["hong7"], -x["tang3"]))   # 30/12: nick manh nguoi dung gat thi mo truoc


def lap_dot(tn, so, that, loi):
    if not tn or tn["may"] != may_nay() or tn["trang_thai"] != "dang_chay": sys.exit("Sai may hoac chua chay")
    if so <= 0 or (that and not loi.strip()): sys.exit("Thieu so nick / loi duyet")
    ds = loc(so + 1, {x["pid"] for x in tn["nick"]})
    if len(ds) != so: sys.exit("So nick hop le da thay doi, kiem lai")
    tn["dot_duyet"] = {str(x["pid"]): x["url"] for x in ds}
    tn["mo_them"] = sum("dot" in x for x in tn["nick"]) + len(ds)
    tn.pop("mo_xong", None)
    tn["nguoi_dung_2"] = loi
    print("Dot da loc", len(ds), "nick, muc mo them luy ke", tn["mo_them"])
    if that: ghi(TEP, tn)


def chua_mo(tn, con_thieu):
    """Ly do chua nen them nick luc nay; "" = them duoc."""
    trong = shutil.disk_usage(DA).free // 2**30; h, t = hong_gan_day(tn)
    return f"con thieu {con_thieu} video" if con_thieu > MO_KHI_THIEU else f"o dia con {trong} GB" if trong < DIA_IT else f"bai tu tep hong {h}/{t}" if t >= 30 and h > .08 * t else ""


def nhieu_view(that, tn, con_thieu):
    """31/12 (nguoi dung 'duyệt cả 3'): nick moi duoc tai video nhieu view cua chinh kenh truoc (hot_truoc.py). → so nick vua them."""
    if chua_mo(tn, con_thieu): return 0
    try: import hot_truoc; return hot_truoc.them(that, tn)
    except Exception as e: print(f"hot_truoc LOI {type(e).__name__}: {str(e)[:160]}"); return 0


def truot_mai(vid, loi):
    """31/12: vai video truot 'thoang_qua' moi luot, luon nam dau hang → moi luot mat ~5 phut. Truot du TRUOT_TOI_DA luot → coi nhu video hong, lay video ke tiep."""
    if loi != "thoang_qua": return loi
    d = doc(TRUOT, {}); d[vid] = d.get(vid, 0) + 1; ghi(TRUOT, d)
    return "video_hong" if d[vid] >= TRUOT_TOI_DA else loi


def lay_dot(viec, n):
    """Lay toi da n viec dau hang, moi nick 1 viec → hai video cung ten cua 1 nick khong ghi de tep nhau."""
    ra = []; co = set()
    for v in viec:
        if len(ra) == n: break
        if v[0] not in co: co.add(v[0]); ra.append(v)
    for v in ra: viec.remove(v)
    return ra


def mo_rong(that, tn, con_thieu):
    """24/12 (nguoi dung 'dung'): them dan DOT nick/luot toi tn['mo_them'], chi khi kho cu da gan du, o dia con cho va bai tu tep it hong."""
    can = tn.get("mo_them", 0) - sum("dot" in x for x in tn["nick"])
    if can <= 0: return
    # Het ung vien chi la tam thoi. Moi 6 gio kiem tra lai trong han muc da duyet.
    if tn.get("mo_xong") and dt.datetime.now() - dt.datetime.fromisoformat(tn["mo_xong"]) < dt.timedelta(hours=6): return
    if ly := chua_mo(tn, con_thieu): print(f"chua mo them nick: {ly}"); return
    import nap_dung as nd
    so = min(DOT, can)
    ds = loc(sys.maxsize if "dot_duyet" in tn else so, {x["pid"] for x in tn["nick"]})
    nick = trong_dot(tn, ds)[:so]
    if not that: print("THU mo them", [x["pid"] for x in nick]); return
    if not nick: tn["mo_xong"] = f"{dt.datetime.now():%Y-%m-%d %H:%M}"; ghi(TEP, tn); print("het nick hop le de mo them"); return
    tn.pop("mo_xong", None)
    for x in nick: x["goc"] = nd.cau_hinh(x["pid"]); x["dot"] = f"{dt.datetime.now():%Y-%m-%d %H:%M}"
    tn["nick"] += nick; ghi(TEP, tn); print(f"MO THEM {len(nick)} nick, tong {len(tn['nick'])}")


def bao_dong(p, m):
    """01/01 nguoi dung: nick het video thi may / AI tu lo, dung hoi → the 'theo_doi' han hom nay, phien Van hanh 12:00 xu ly (doi_kenh_het_video.py chi-dinh)."""
    print(f"#{p} CANH BAO {m}")
    subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", f"tai_san_{p}", f"Nick #{p}: {m}",
                    "AI tự lo, không hỏi người dùng: chọn kênh cùng nội dung bằng doi_kenh_het_video.py chi-dinh", "--theo-doi", f"--han={dt.date.today()}"],
                   cwd=DA, timeout=120, creationflags=0x08000000, capture_output=True)


def lam(that, chi=None):
    import nap_dung as nd, soi_studio as ss, khoa_viec
    from mcp import may
    tn = doc(TEP, None); t0 = time.time()
    if not tn or tn["may"] != may_nay() or tn["trang_thai"] != "dang_chay": print("khong co danh sach dang chay o may nay"); return
    so = doc(SO, {}); lich = {r[0]: r for r in hoi("select profile_id,enabled,time_slots,youtube_url,video_source from profile_schedules")}
    import video_hot_lon as vl
    vl.canh(); hot = vl.dang_thu()   # 30/12: nhom T tai video nhieu view cua chinh kenh truoc
    try:
        import hot_truoc
        if that: hot_truoc.canh(True)
        hot = {**hot_truoc.dang_thu(tn), **hot}   # 31/12: nick moi + 100 nick M2
    except Exception as e: print(f"hot_truoc LOI {type(e).__name__}: {str(e)[:160]}")
    dai = tt.nick_bai_dai(); T = [x for x in tn["nick"] if (not chi or x["pid"] in chi) and x["pid"] not in dai and lich.get(x["pid"]) and lich[x["pid"]][1] and json.loads(lich[x["pid"]][2] or "[]")]
    T.sort(key=lambda x: tt.phut_toi_gio_dang(json.loads(lich[x["pid"]][2]))); viec = []
    for x in T:
        p = x["pid"]
        if lich[p][3] != x["url"]: continue
        sl = len(json.loads(lich[p][2])); thieu = max(sl * NGAY_TRU, 2) - len(tt.ton(p)) - len(tt.chua_nap(p))
        if thieu > 0:
            tu = (p, hang(p), set(x["giu"]), so.get(str(p), {})); u = ung(*tu)
            if str(p) in hot: u = vl.uu_tien(p, x["giu"], hot[str(p)], u)
            rieng = len(u); u = du_trung_ten(u, sl * NGAY_TRU, *tu)
            if len(u) > rieng: print(f"#{p} con {rieng} video ten rieng, lay them tu {len(u) - rieng} video trung tieu de")
            if len(u) < sl * NGAY_TRU and that and not x.get("bao_it"): x["bao_it"] = True; ghi(TEP, tn); bao_dong(p, f"kênh nguồn sắp hết video (còn {len(u)}, đã tính cả video trùng tên)")
        else: u = []
        viec.append([(p, *v) for v in u[:thieu]])
    con = sum(map(len, viec)); viec = [x[i] for i in range(max(map(len, viec), default=0)) for x in viec if i < len(x)][:TRAN_LUOT_NHANH if (luong := LUONG.get(may_nay(), 1)) > 1 else TRAN_LUOT]   # chia deu, nick sap toi gio truoc
    print(f"{len(T)} nick, con thieu {con} video, luot nay toi da {len(viec)}")
    if not chi and not nhieu_view(that, tn, con): mo_rong(that, tn, con)   # nick moi vao luot sau
    if not that: print("THU", [(p, v) for p, v, _ in viec[:6]]); return
    os.makedirs(os.path.join(KHO, "dang_tai"), exist_ok=True); chan = 0
    def mot(v):
        try: return (*v, *tt.tai(v[1], dich_tep(v[0], v[2]), tt.proxy_dung()[:2]))
        except Exception as e: return (*v, None, f"loi {type(e).__name__}", 0, [])
    with cf.ThreadPoolExecutor(luong) as ex:
        while viec:
            if time.time() - t0 > TRAN_PHUT * 60: print("  het gio, de luot sau"); break
            if shutil.disk_usage(DA).free < DIA_IT * 2**30: print("  dung tai, dia con it"); break
            for p, vid, td, duong, loi, lan, nk in ex.map(mot, lay_dot(viec, luong)):   # so sach chi ghi o luong chinh
                tt.ghi_proxy(nk); loi = truot_mai(vid, loi)
                if duong or loi == "video_hong": so.setdefault(str(p), {})[vid] = {"tep": duong, "loi": loi, "luc": dt.datetime.now().isoformat(timespec="seconds")}; ghi(SO, so)
                print(f"  #{p} {vid} {'OK' if duong else 'HONG ' + loi} ({lan} lan)")
                chan += loi in ("chan", "het proxy")
            if chan >= 3: print("  YouTube dang chan proxy, de luot sau"); break
    dem = 0
    for x in T:
        p = x["pid"]; phien = f"tai-san-{os.getpid()}"; r = hoi("select enabled,time_slots,youtube_url,video_source from profile_schedules where profile_id=?", (p,))[0]
        doi = r[2] != x["url"]; nap = bool(tt.chua_nap(p)) and not doi; n = len(tt.ton(p)) if not doi else 0
        can = nap or n and r[3] != "local" or not n and r[3] == "local"
        if not can: dem += n > 0; continue
        if ss.sat_gio_dang(json.loads(r[1]), 15): print(f"#{p} sat gio dang, de luot sau"); continue
        if not khoa_viec.giu(phien, "nap video tai san", nick=[p], gio=.2): continue
        try:
            cfg = nd.cau_hinh(p); muc = os.path.join(KHO, "nick", str(p))
            if not cfg["enabled"] or cfg["youtubeUrl"] != r[2]: continue
            if nap: may.json_tool("schedule_import_folder", {"profile": p, "folderPath": muc, "renderMode": "render"})
            n = len(tt.ton(p)) if not doi else 0
            if n: tt.dat(p, cfg, videoSource="local", folderPath=muc, contentType="both")
            elif cfg["videoSource"] == "local":
                if doi or ve_youtube_duoc(hang(p), so.get(str(p), {})): ve_youtube(p, cfg, x["goc"]["contentType"]); print(f"#{p} het video san → tam ve YouTube")
                elif ung(p, hang(p), set(x["giu"]), so.get(str(p), {}), True): print(f"#{p} chua tai duoc video nao, luot sau tai tiep")   # 28/12: con video sach thi chua phai het
                else: bao_dong(p, "hết video sẵn và hết phần dự phòng, nick đang không có gì để đăng")
            sau = nd.cau_hinh(p); lech = [k for k in nd.NHAN if sau.get(k) != cfg.get(k) and k not in ("videoSource", "folderPath", "contentType")]
            if lech: print(f"#{p} CANH BAO lich lech {lech}")
            dem += n > 0; print(f"#{p} san {n} video, nguon {sau['videoSource']}")
        except Exception as e:
            print(f"#{p} LOI {type(e).__name__}: {str(e)[:160]}")
            if tt.app_tat(e): print("app dang tat, de luot sau"); break
        finally: khoa_viec.tha(phien)
    print(f"{dem}/{len(T)} nick co san video"); tt.don()


def bao():
    tn = doc(TEP, None)
    if not tn: print("chua chon"); return
    tn = {**tn, "nick": [x for x in tn["nick"] if "hot_luc" not in x]}   # 31/12: nick cua hot_truoc.py xem rieng
    n2 = [x for x in tn["nick"] if "dot" in x]
    if n2:
        h = t = 0
        for x in n2:
            r = dict(hoi("select result,count(*) from post_history where profile_id=? and posted_at>=? and (coalesce(video_id,'')='' or video_id like 'local_%') group by 1", (x["pid"], tt.utc(x["dot"] + ":00"))))
            h += r.get("failed", 0); t += sum(r.values())
        print(f"mở thêm từ {n2[0]['dot'][:10]}: {len(n2)}/{tn.get('mo_them')} nick, 7 ngày trước hỏng {sum(x['hong7'] for x in n2)}/{sum(x['dang7'] for x in n2)}, từ tệp sẵn {t} bài hỏng {h}")
    tn = {**tn, "nick": [x for x in tn["nick"] if "dot" not in x]}
    ids = [x["pid"] for x in tn["nick"]]; m = ",".join(map(str, ids)); moc = tt.utc(tn["bat_dau"])
    print(f"7 ngày trước: hỏng {sum(x['hong7'] for x in tn['nick'])}/{sum(x['dang7'] for x in tn['nick'])}")
    ph = hoi(f"select result,coalesce(video_id,'') in ('') or video_id like 'local_%',count(*) from post_history where profile_id in ({m}) and posted_at>=? group by 1,2", (moc,))
    for tep, ten in ((1, "từ tệp tải sẵn"), (0, "app tự tải")):
        d = {r[0]: r[2] for r in ph if bool(r[1]) == bool(tep)}; print(f"từ {tn['bat_dau'][:16]}, {ten}: {sum(d.values())} bài, hỏng {d.get('failed', 0)}")


def tra_lai(that):
    import nap_dung as nd
    tn = doc(TEP, None); so = doc(SO, {})
    for x in (tn or {}).get("nick", []):
        p = x["pid"]; cfg = nd.cau_hinh(p)
        if cfg["videoSource"] != "local" or p in tt.nick_bai_dai(): continue
        ok = ve_youtube_duoc(hang(p), so.get(str(p), {})); print("tra" if ok else "KHONG tra (se trung bai)", p)
        if that and ok: tt.dat(p, cfg, videoSource="youtube", folderPath="", contentType=x["goc"]["contentType"])
    if that and tn: tn["trang_thai"] = "da_dung"; ghi(TEP, tn)


if __name__ == "__main__":
    a = sys.argv[1:]; that = "--that" in a
    if "chon" in a: chon(that, int(a[a.index("--so") + 1]) if "--so" in a else 100, *([a[a.index("--loi") + 1]] if "--loi" in a else []))
    elif "bao" in a: bao()
    elif "lap-dot" in a:
        if os.path.exists(os.path.join(KHO, "dang_chay.txt")) and that: sys.exit("Dang tai, doi luot nay xong")
        lap_dot(doc(TEP, None), int(a[a.index("--so") + 1]), that, a[a.index("--loi") + 1] if "--loi" in a else "")
    elif "mo-them" in a:   # dat dich mo rong; task tu them dan. Lam that phai co --loi (25/12: truoc ghi cung loi duyet cua M1)
        if that and "--loi" not in a: sys.exit('thieu --loi "<nguoi dung noi gi>"')
        n = int(a[a.index("--so") + 1]); tn = doc(TEP, None); ds = loc(n, {x["pid"] for x in tn["nick"]}); print(f"hop le luc nay {len(ds)}")
        if that: tn.pop("dot_duyet", None); tn["mo_them"] = n; tn.pop("mo_xong", None); tn["nguoi_dung_2"] = a[a.index("--loi") + 1]; ghi(TEP, tn); print("da dat dich", n)
    elif "tra-lai" in a: tra_lai(that)
    else:
        print(f"== {dt.datetime.now():%d/%m %H:%M}"); khoa = os.path.join(KHO, "dang_chay.txt")
        if that and os.path.exists(khoa) and time.time() - os.path.getmtime(khoa) < 2700: print("luot truoc chua xong, bo qua"); sys.exit()
        if that: os.makedirs(KHO, exist_ok=True); open(khoa, "w").close()
        try:
            lam(that, {int(i) for i in a[a.index("--nick") + 1].split(",")} if "--nick" in a else None)
            if that and "--nick" not in a:
                try: import video_hot_lon; video_hot_lon.tu_mo()
                except Exception as e: print(f"video_hot_lon LOI {type(e).__name__}: {str(e)[:160]}")
                try: import mo_thu; mo_thu.canh(True)   # 30/12: thu nghiem AI tu mo xau di → tu tra ve cu
                except Exception as e: print(f"mo_thu LOI {type(e).__name__}: {str(e)[:160]}")
        finally:
            if that and os.path.exists(khoa): os.remove(khoa)
