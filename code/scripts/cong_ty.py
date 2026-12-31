# -*- coding: utf-8 -*-
"""THU KY CONG TY: gom so lieu ca may thanh 3 thu (CHI DOC, khong ghi vao app/DB, khong ton token):
  1. data/cong_ty/tom_tat.md          — ban ngan (~50 dong) cho AI doc thay vi luc log dai
  2. data/cong_ty/bang_dieu_khien.html — bang theo doi cho nguoi dung (mo bang trinh duyet)
  3. data/cong_ty/chi_so.jsonl        — moi ngay 1 dong chi so (de so tuan / xu huong)

Nguon: quet follower (data/sheet_tt_us/quet_DDMM.jsonl), luot xem + bop (data/luot_xem/DDMM.jsonl),
chu de/kenh (data/loc_ngach_DDMM.json), DB app (post_history, lich, profile), dieu tiet, cho_duyet,
Windows task 'TiktokManager*'. Tran suc chua: tran_may.py (cau hinh may).

Chay: py -X utf8 scripts/cong_ty.py          (them --mo de mo bang trong trinh duyet)
"""
import ctypes, shutil, sys, os, json, glob, re, html, statistics as st, subprocess, collections, datetime as dt, socket
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db_app import ket_noi
from tinh_hinh_dang_bai import nhom_loi, gio, acc_da_ban

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RA = os.path.join(DA, "data", "cong_ty")
BAY_GIO = dt.datetime.now().astimezone()
MOC_FL = [(0, 0, "0"), (1, 99, "1–99"), (100, 499, "100–499"), (500, 999, "500–999"),
          (1000, 9999, "1k–10k (đủ giỏ hàng)"), (10000, 10**12, "≥10k (đủ fl Creator Rewards)")]
NHOM_TUOI = [(0, 3), (4, 7), (8, 14), (15, 30), (31, 9999)]


def jload(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return mac


def cap_nhat_thu_chu_de(so_gan):
    """04/12: chu de thu 'tim_kenh' da co nick gan kenh → tu chuyen 'dang_thu' (ghi lich_su, sao luu truoc khi ghi).
    06/12: chi may PHU TRACH viec "nghien_cuu_chu_de" ghi (cac may ngang hang, viec nay tu chuyen sang may khac khi may do tat);
    thu_chu_de.json la tri thuc co CHU: may khac nhan nguyen ban cua may phu trach qua kho_chung.py. Tra ve dict chu_de."""
    p = os.path.join(DA, "data", "thu_chu_de.json")
    d = jload(p, {}) or {}
    thu = d.get("chu_de") or {}
    doi = [cd_ for cd_, t in thu.items() if t.get("trang_thai") == "tim_kenh" and so_gan.get(cd_, 0) > 0]
    if doi:
        try:
            sys.path.insert(0, os.path.join(DA, "scripts")); import cum
            if not cum.phu_trach("nghien_cuu_chu_de"): doi = []
        except Exception: doi = []
    if doi:
        os.makedirs(os.path.join(DA, "data", "sao_luu"), exist_ok=True)
        shutil.copy2(p, os.path.join(DA, "data", "sao_luu", f"thu_chu_de_{BAY_GIO:%d%m_%H%M}.json"))
        hom_nay = BAY_GIO.strftime("%Y-%m-%d")
        for cd_ in doi:
            thu[cd_]["trang_thai"] = "dang_thu"; thu[cd_].setdefault("bat_dau_thu", hom_nay)
            d.setdefault("lich_su", []).append({"ngay": hom_nay, "chu_de": cd_, "tu": "tim_kenh", "toi": "dang_thu",
                                                "so_lieu": f"da gan {so_gan[cd_]} nick (cong_ty.py tu chuyen)"})
        tmp = p + ".tmp"
        json.dump(d, open(tmp, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        os.replace(tmp, p)
    return thu


def ngay_tu_ten(f):
    """quet_0112.jsonl -> date; nam = nam gan nhat khong vuot hom nay."""
    m = re.search(r"(\d{2})(\d{2})\.json", os.path.basename(f))
    if not m: return None
    d, th = int(m.group(1)), int(m.group(2))
    for nam in (BAY_GIO.year, BAY_GIO.year - 1):
        try:
            x = dt.date(nam, th, d)
            if x <= BAY_GIO.date(): return x
        except ValueError: return None
    return None


def cac_file(mau):
    ds = [(ngay_tu_ten(f), f) for f in glob.glob(mau)]
    return sorted([x for x in ds if x[0]], key=lambda x: x[0])


def doc_quet(f):
    from chat_luong_quet import hop_le
    tep = os.path.join(os.path.dirname(f), "ds_" + os.path.basename(f)[:-6] + ".json")
    ten = {int(x["pid"]): str(x["uid"]).casefold() for x in (jload(tep, []) or [])
           if isinstance(x, dict) and str(x.get("pid")).isdigit() and x.get("uid")}
    fl, chet, ko_doc, nick = {}, set(), set(), {}
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l)
        except ValueError: continue
        if not isinstance(d, dict) or not str(d.get("pid")).isdigit(): continue
        p = int(d["pid"])
        if ten and ten.get(p) != str(d.get("uid_db") or "").casefold(): continue
        if hop_le(d):
            fl[p] = d["fl"]; nick[p] = d.get("nick") or d.get("uid") or ""
        elif d.get("code") == 10221: chet.add(p)
        else: ko_doc.add(p)
    return fl, chet - fl.keys(), ko_doc - fl.keys(), nick


def gio_quet(f):
    """{pid: thoi diem doc fl (UTC)} cua 1 file quet — de quy +fl ve 24h that (06/12: lan quet cach 17,6h lam +fl/nick tut gia)."""
    ra = {}
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("code") == 0 and d.get("fl") is not None and d.get("luc"):
            try: ra[d.get("pid")] = dt.datetime.fromisoformat(d["luc"].replace("Z", "+00:00"))
            except ValueError: pass
    return ra


def tang_24h_tb(tang, g_nay, g_truoc, toi_thieu_gio=6.0):
    """→ (+fl/nick/24h that, so gio TB giua 2 lan quet). Moi nick chia cho so gio THAT giua 2 lan doc (>= toi_thieu_gio de khong
    nhan to). Nick thieu gio → dung 24h."""
    tong_fl = tong_gio = 0.0; n = 0
    for p, t in tang.items():
        a, b = g_nay.get(p), g_truoc.get(p)
        h = (a - b).total_seconds() / 3600 if a and b else 24.0
        h = max(h, toi_thieu_gio)
        tong_fl += t; tong_gio += h; n += 1
    if not n: return None, None
    return round(tong_fl / tong_gio * 24, 2), round(tong_gio / n, 1)


def tang_24h(tang, g_nay, g_truoc, toi_thieu_gio=6.0):
    """Tong follow tang, tung nick quy ve 24 gio that. 31/12: hai lan quet cach 20 toi 31 gio → cot 28/12 tren web cao gia 18.103, that 15.867."""
    tong = 0.0
    for p, t in tang.items():
        a, b = g_nay.get(p), g_truoc.get(p)
        tong += t * 24 / max((a - b).total_seconds() / 3600 if a and b else 24.0, toi_thieu_gio)
    return round(tong)


def bu_24h(lich_su, qs, ban, so_ngay=15):
    """Dong cu chua quy ve 24 gio (thieu 'tang_fl_tho') → tinh lai tu hai tep quet lien nhau, giu so tho."""
    import nick_buff
    theo = {x["ngay"]: x for x in lich_su}
    for (_, f0), (n1, f1), (n2, f2) in list(zip(qs, qs[1:], qs[2:]))[-so_ngay:]:
        x = theo.get(str(n2))
        if not x or "tang_fl_tho" in x or x.get("tang_fl_1n") is None or (n2 - n1).days != 1: continue
        k, a, b = doc_quet(f0)[0], doc_quet(f1)[0], nick_buff.bo(doc_quet(f2)[0])
        tang = {p: b[p] - a[p] for p in b if p in a and p not in ban and (a[p] or k.get(p, 0) < 10) and (b[p] or a[p] < 10)}   # 0 sau khi co >= 10 = doc nham, nhu main
        if not tang: continue
        x["tang_fl_tho"] = x["tang_fl_1n"]; x["tang_fl_1n"] = tang_24h(tang, gio_quet(f2), gio_quet(f1))


def trung_vi(xs): return st.median(xs) if xs else 0


def pct(a, b): return 100.0 * a / b if b else 0.0


def den(gt, xanh, vang, cao_la_tot=True):
    if gt is None: return "⚪"
    if cao_la_tot: return "🟢" if gt >= xanh else ("🟡" if gt >= vang else "🔴")
    return "🟢" if gt <= xanh else ("🟡" if gt <= vang else "🔴")


def _web_dang_song(cong: int = 8686) -> bool:
    """Web tra loi tren cong nay khong (task web bi ghi -1 khi bi dung de khoi dong lai)."""
    try:
        with socket.create_connection(("127.0.0.1", cong), timeout=1):
            return True
    except OSError:
        return False


def task_windows():
    lenh = ("Get-ScheduledTask | ? TaskName -like 'TiktokManager*' | % { $i = $_ | Get-ScheduledTaskInfo; "
            "'{0}|{1}|{2:yyyy-MM-dd HH:mm}|{3}' -f $_.TaskName, $_.State, $i.LastRunTime, $i.LastTaskResult }")
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command", lenh], capture_output=True, text=True, errors="replace", timeout=60)
        ds = []
        for l in r.stdout.splitlines():
            p = l.strip().split("|")
            if len(p) == 4:
                ma = int(p[3]) if p[3].lstrip("-").isdigit() else -1
                tt = "chưa tới giờ" if ma == 267011 else ("OK" if ma == 0 else ("đang chạy" if ma == 267009 else ("dừng giữa chừng (quá giờ)" if ma == 267014 else ("máy khác phụ trách" if ma == 9 else f"LỖI {ma}"))))   # 9 = cum.MA_NHUONG
                ten = p[0].replace("TiktokManager - ", "")
                if p[1] == "Running":
                    tt = "đang chạy" if ma in (0, 267009) else f"đang chạy (mã lượt gần nhất {ma})"
                if ten == "web bang dieu khien" and ma not in (0, 267009) and _web_dang_song():
                    tt = "OK"   # 09/12: web van tra loi (task bi dung de khoi dong lai, khong phai loi)
                if p[1] == "Disabled": tt = "tạm tắt"   # 04/12: task tat co chu dich (vd nick moi gac lo 03/12) khong tinh la loi
                ds.append({"ten": ten, "lan_cuoi": p[2] if not p[2].startswith("1999") else "-", "ket_qua": tt})
        if r.returncode or not ds:
            return []
        return ds
    except (OSError, ValueError, subprocess.SubprocessError):
        return []


def main():
    ch = jload(os.path.join(RA, "cau_hinh.json"), {})
    # 22/12 nguoi dung chot: tran = CHI cau hinh may (CPU, RAM, o dia), khong tinh Nord / proxy / luat gio dang (tran_may.py)
    so_bai = int((jload(os.path.join(DA, "data", "cau_hinh.json"), {}) or {}).get("so_bai_ngay", 2) or 2)
    import tran_may
    may_tran = tran_may.lay(so_bai)
    tran = ch.get("tran_nick") or may_tran["tran"]
    c = ket_noi()
    ban = acc_da_ban(c)

    # ---- 1. Follower: hom nay, hom qua, 7 ngay truoc
    qs = cac_file(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl"))
    if not qs: raise SystemExit("Chưa có file quét follower nào")
    ngay_q, f_nay = qs[-1]
    fl, chet, ko_doc, nick = doc_quet(f_nay)
    fl = {p: v for p, v in fl.items() if p not in ban}
    fl_qua = doc_quet(qs[-2][1])[0] if len(qs) >= 2 else {}
    ngay_qua = qs[-2][0] if len(qs) >= 2 else None
    f7 = [x for x in qs[:-1] if (ngay_q - x[0]).days >= 7]
    fl_7, ngay_7 = (doc_quet(f7[-1][1])[0], f7[-1][0]) if f7 else ({}, None)

    # 25/12: 0 fl sau khi dang co >= 10 = TikTok tra nham → bo, neu khong hom sau tang gia (#24 "+649")
    fl_kia = doc_quet(qs[-3][1])[0] if len(qs) >= 3 else {}
    fl_qua = {p: v for p, v in fl_qua.items() if v or fl_kia.get(p, 0) < 10}
    fl = {p: v for p, v in fl.items() if v or fl_qua.get(p, 0) < 10}
    import nick_buff
    fl_ca = fl; fl = nick_buff.bo(fl)   # 26/12: nick buff (follow mua) khong tinh vao so chung; fl_ca chi de canh nick tut / mat
    chung = [p for p in fl if p in fl_qua]
    tang_1 = {p: fl[p] - fl_qua[p] for p in chung}
    chung7 = [p for p in fl if p in fl_7]
    tang_7 = {p: fl[p] - fl_7[p] for p in chung7}
    tb24, gio_tb = tang_24h_tb(tang_1, gio_quet(f_nay), gio_quet(qs[-2][1])) if len(qs) >= 2 else (None, None)

    pheu = []
    for a, b, ten in MOC_FL:
        pheu.append({"moc": ten, "so": sum(1 for v in fl.values() if a <= v <= b)})

    # ---- 2. Tuoi nick (tu luot dang thanh cong dau tien) + lich + dang bai 24h
    dau = {}   # tuoi nick = so ngay tu luc gan kenh (kenh_youtube.json); post_history bi app don nen chi la du phong
    for p, t in c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id"):
        dau[p] = (BAY_GIO - gio(t)).days
    for e in (jload(os.path.join(DA, "data", "kenh_youtube.json"), {}) or {}).get("phan_cong", []):
        try: dau[e["profile_id"]] = (BAY_GIO.date() - dt.date.fromisoformat(e["ngay_gan"][:10])).days
        except (KeyError, TypeError, ValueError): pass
    bat = {p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1")} - ban
    slot = 0
    for p, s in c.execute("select profile_id, time_slots from profile_schedules where enabled=1"):
        if p in ban: continue
        try: slot += len(json.loads(s or "[]"))
        except ValueError: pass
    moc24 = (BAY_GIO - dt.timedelta(hours=24)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    ok24, loi24, nloi = 0, 0, collections.Counter()
    for p, kq, e in c.execute("select profile_id, result, coalesce(error,'') from post_history where posted_at >= ?", (moc24,)):
        if p in ban: continue
        if kq == "success": ok24 += 1
        else: loi24 += 1; nloi[nhom_loi(e)] += 1
    moc3 = (BAY_GIO - dt.timedelta(hours=3)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    ok3 = loi3 = 0
    for p, kq in c.execute("select profile_id, result from post_history where posted_at >= ?", (moc3,)):
        if p in ban: continue
        if kq == "success": ok3 += 1
        else: loi3 += 1
    trong = {p for (p, ck, ta) in c.execute("select id, cookie, tiktok_account from profiles where deleted_at is null")
             if not ck and not (ta or "").strip("{} ")}
    kho = len(trong & set(jload(os.path.join(DA, "data", "buoi_sang", "kho_dang_ky.json"), []) or []))   # nhu buoi_sang

    theo_tuoi = []
    for a, b in NHOM_TUOI:
        ps = [p for p in fl if p in dau and a <= dau[p] <= b]
        if not ps: continue
        t1 = [tang_1[p] for p in ps if p in tang_1]
        theo_tuoi.append({"tuoi": f"{a}–{b} ngày" if b < 9999 else f">{a - 1} ngày", "so": len(ps),
                          "fl_tv": trung_vi([fl[p] for p in ps]), "tang1_tb": round(sum(t1) / len(t1), 1) if t1 else None})

    # ---- 3. Luot xem + bop (file do view moi nhat)
    lx = cac_file(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl"))
    view_tv, ty_bop, so_vid, top_vid, ngay_lx = None, None, 0, [], None
    view_nick = {}
    viral = 0   # 02/12: video >= 10k view dang trong 7 ngay (chi so 8)
    if lx:
        from do_luot_xem import tep_do_xong
        f_lx = tep_do_xong() or lx[-1][1]; ngay_lx = ngay_tu_ten(f_lx)   # 22/12: sang doc tep dang do do → view nhay 328/1443, bao dong gia
        plays, bop, co_co = [], 0, 0
        moi_nick = {}   # 06/12: moi nick CHI LAY dong doc duoc moi nhat (chay lai/do lai khong tinh 2 lan)
        for l in open(f_lx, encoding="utf-8"):
            try: d = json.loads(l)
            except ValueError: continue
            if d.get("ok") or d.get("pid") not in moi_nick: moi_nick[d.get("pid")] = d
        for p, d in moi_nick.items():
            if p in ban: continue
            vs = [v for v in (d.get("video") or []) if not v.get("isDelete")]
            # 06/12: chi video 1–7 ngay tuoi (truoc: moi video >=24h ke ca video thang truoc/kenh cu → so "view TV" lech, khong so duoc giua cac ngay)
            gia = [v for v in vs if 86400 <= BAY_GIO.timestamp() - (v.get("createTime") or 0) <= 7 * 86400]
            for v in gia:
                plays.append(v.get("play") or 0)
                if v.get("shadow") not in (None, ""): co_co += 1   # 22/12: doc trang cong khai khong co co → khong tinh la "0% bi bop"
                if v.get("shadow") == "yes" or v.get("penaltyFlag"): bop += 1
            if gia: view_nick[p] = max(v.get("play") or 0 for v in gia)
            for v in vs: top_vid.append((v.get("play") or 0, p, (v.get("desc") or "")[:50]))
            viral += sum(1 for v in vs if (v.get("play") or 0) >= 10000 and BAY_GIO.timestamp() - (v.get("createTime") or 0) <= 7 * 86400)
        so_vid = len(plays); view_tv = trung_vi(plays); ty_bop = pct(bop, co_co) if co_co >= 0.5 * so_vid and so_vid else None   # chua ro khi hon nua video mat co
        top_vid = sorted(top_vid, reverse=True)[:5]

    # ---- 4. Chu de (ngach) tu loc_ngach moi nhat
    ln = cac_file(os.path.join(DA, "data", "loc_ngach_*.json"))
    cd, kenh = {}, {}
    if ln:
        for r in jload(ln[-1][1], []) or []:
            cd[r["pid"]] = r.get("chu_de") or "chua ro"; kenh[r["pid"]] = r.get("kenh") or ""
    # 04/12: chu de lay tu kenh_youtube.json phan_cong (gan kenh MOI NHAT) de het tre 1 ngay;
    # loc_ngach dem truoc chi la du phong (truoc day 54 nick gan 03-04/12 thanh "chua ro").
    gan_cd = {}
    for e in (jload(os.path.join(DA, "data", "kenh_youtube.json"), {}) or {}).get("phan_cong", []):
        if e.get("profile_id") is not None and e.get("chu_de"):
            gan_cd[e["profile_id"]] = e["chu_de"]; kenh[e["profile_id"]] = e.get("kenh") or kenh.get(e["profile_id"], "")
    cd.update(gan_cd)
    so_gan = collections.Counter(c_ for p, c_ in gan_cd.items() if p not in ban)   # so nick dang gan (ca nick chua co so fl)
    theo_cd = collections.defaultdict(list)
    for p in fl: theo_cd[cd.get(p, "chua ro")].append(p)
    bang_cd = []
    for ten in set(theo_cd) | set(so_gan):
        ps = theo_cd.get(ten, [])
        t1 = [tang_1[p] for p in ps if p in tang_1]
        vn = [view_nick[p] for p in ps if p in view_nick]
        bang_cd.append({"chu_de": ten, "so": len(ps), "so_gan": so_gan.get(ten, 0), "fl_tv": trung_vi([fl[p] for p in ps]) if ps else 0,
                        "tang1_tb": round(sum(t1) / len(t1), 1) if t1 else 0, "view_max_tv": trung_vi(vn) if vn else 0})
    bang_cd.sort(key=lambda x: (-x["tang1_tb"], -x["so_gan"]))
    thu = cap_nhat_thu_chu_de(so_gan)
    for x in bang_cd:
        if x["chu_de"] in thu: x["chu_de"] += f" (thử: {thu[x['chu_de']].get('trang_thai')})"
    cho_thu = [f"{cd_} [{t.get('trang_thai')}]" for cd_, t in thu.items()
               if t.get("trang_thai") in ("tim_kenh", "dang_thu") and not so_gan.get(cd_)]

    # ---- 4b. Thi nghiem: Chrome 150 vs 158 (moi nick), nuoi vs khong nuoi (id >= 398: chan = nuoi)
    chrome = {p: str(v or "?") for p, v in c.execute("select id, chrome_version from profiles where deleted_at is null")}
    def nhom_tn(ten, ps):
        ps = [p for p in ps if p in fl]
        t1 = [tang_1[p] for p in ps if p in tang_1]
        return f"{ten}: {len(ps)} nick, fl TV {trung_vi([fl[p] for p in ps])}, +{(sum(t1) / len(t1)) if t1 else 0:.1f}/ngày"
    tn = [nhom_tn(f"Chrome {v}", [p for p in fl if chrome.get(p) == v]) for v in sorted({chrome.get(p) for p in fl})]
    tn = [x + " (số thô — nhóm khác tuổi nick/chủ đề, chưa kết luận được)" for x in tn]
    moi = [p for p in fl if p >= 398]
    if moi:
        da_dang = {p for (p,) in c.execute("select distinct profile_id from post_history where result='success'")}
        def nhom_nuoi(ten, ps): return nhom_tn(ten, ps) + f" — mới {sum(1 for p in ps if p in da_dang)} nick đã đăng bài"
        tn += [nhom_nuoi("id≥398 nuôi", [p for p in moi if p % 2 == 0]), nhom_nuoi("id≥398 không nuôi", [p for p in moi if p % 2 == 1])]

    # ---- 5. Noi bat + du bao cham 1k
    top_tang = sorted(tang_1.items(), key=lambda x: -x[1])[:8]
    toc = {}   # fl/ngay: uu tien 7 ngay, khong co thi 1 ngay
    for p in fl:
        # 05/12: than trong — co ca 2 thi lay toc CHAM hon (truoc lay TB 7 ngay → #15 "con 1 ngay" du hom qua chi +61)
        ts = []
        if p in tang_7: ts.append(tang_7[p] / max(1, (ngay_q - ngay_7).days))
        if p in tang_1: ts.append(tang_1[p] / max(1, (ngay_q - ngay_qua).days))
        if ts: toc[p] = min(ts)
    sap_1k = []
    for p, v in fl.items():
        if v < 1000 and toc.get(p, 0) > 0:
            n = (1000 - v) / toc[p]
            if n <= 30: sap_1k.append((round(n), p, v, round(toc[p], 1)))
    sap_1k.sort()
    dung_yen = sum(1 for p in fl if dau.get(p, 0) >= 7 and tang_1.get(p, 1) <= 0)
    # 02/12: chi so 2 — nick MOI qua moc trong tuan (so voi quet 7 ngay truoc, chua du thi quet cu nhat)
    fl_goc, ngay_goc = (fl_7, ngay_7) if fl_7 else (doc_quet(qs[0][1])[0], qs[0][0])
    qua_moc = {m: sum(1 for p, v in fl.items() if p in fl_goc and fl_goc[p] < m <= v) for m in (100, 500, 1000, 10000)}
    # 24/12: moc qua trong 1 ngay (tin tong ket sang) + nick tu 500 follow cho canh_dang.py canh. So 0 = TikTok tra nham (#24 574 → 0, that 619) → bo qua
    lien = bool(ngay_qua and (ngay_q - ngay_qua).days == 1)
    qua_moc_1n = {m: sum(1 for p, v in fl.items() if 0 < fl_qua.get(p, 0) < m <= v) for m in (500, 1000, 2000)} if lien else None
    top_1n = max(((g, p) for p, g in tang_1.items() if g > 0 and fl_qua.get(p, 0) > 0 and p not in ban), default=None) if lien else None
    ngon = {"ngay": str(ngay_q), "nick": {p: v for p, v in fl_ca.items() if v >= 500},
            "tut": {p: {"fl": v, "qua": fl_qua[p]} for p, v in fl_ca.items() if v > 0 and fl_qua.get(p, 0) >= 500 and fl_qua[p] - v >= max(30, .05 * fl_qua[p])},
            "mat": {p: fl_qua[p] for p in chet if p not in ban and fl_qua.get(p, 0) >= 500}}
    with open(os.path.join(RA, "nick_500.json.tam"), "w", encoding="utf-8") as f: json.dump(ngon, f)
    os.replace(os.path.join(RA, "nick_500.json.tam"), os.path.join(RA, "nick_500.json"))
    # 02/12: chi so 12 — RAM, o dia
    class _Mem(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ("tp", "ap", "tpf", "apf", "tv", "av", "aev")]
    mem = _Mem(); mem.dwLength = ctypes.sizeof(_Mem)
    ram = mem.dwMemoryLoad if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(mem)) else None
    o = shutil.disk_usage(os.environ.get("APPDATA", DA))
    o_trong = round(o.free / 2**30)
    tong_tang1 = sum(tang_1.values())

    # ---- 6. Lich su chi so + den tung phong
    f_cs = os.path.join(RA, "chi_so.jsonl")
    lich_su = []
    if os.path.exists(f_cs):
        for l in open(f_cs, encoding="utf-8"):
            try: lich_su.append(json.loads(l))
            except ValueError: pass
    hom = {"ngay": str(ngay_q), "nick_doc": len(fl), "tong_fl": sum(fl.values()), "tang_fl_tho": tong_tang1,
           "tang_fl_1n": tang_24h(tang_1, gio_quet(f_nay), gio_quet(qs[-2][1])) if len(qs) >= 2 else tong_tang1,   # 31/12: quy ve 24 gio
           "tang_fl_tb_nick": tb24 if tb24 is not None else (round(tong_tang1 / len(chung), 2) if chung else None),   # 06/12: quy ve 24h that
           "tang_fl_tb_nick_tho": round(tong_tang1 / len(chung), 2) if chung else None, "gio_quet_tb": gio_tb,
           "fl_tv": trung_vi(list(fl.values())), "du_gio_hang": sum(1 for v in fl.values() if v >= 1000),
           "du_cr": sum(1 for v in fl.values() if v >= 10000), "da_ban": len(ban), "nick_chet": len(chet),
           "bat_lich": len(bat), "slot_ngay": slot, "ok24": ok24, "loi24": loi24, "ok3": ok3, "loi3": loi3, "view_tv": view_tv,
           "ty_bop": round(ty_bop, 1) if ty_bop is not None else None, "sap_1k_30n": len(sap_1k), "dung_yen": dung_yen,
           "viral_7n": viral, "qua_moc": qua_moc, "qua_moc_1n": qua_moc_1n,
           "top_1n": {"pid": top_1n[1], "tang": top_1n[0], "fl": fl[top_1n[1]]} if top_1n else None, "ram_pct": ram, "o_trong_gb": o_trong}
    # 25/12: quet do dang (vd 2/2.000 nick) → danh dau de web khong hien tong gia. None = khong biet can bao nhieu.
    import chat_luong_quet
    q_fl = chat_luong_quet.so(ngay_q)["fl"]
    hom["can_doc"] = q_fl["can"]; hom["du_doc"] = q_fl["doc"] >= .95 * q_fl["can"] if q_fl["can"] else None
    import kiem_cum
    tasks = task_windows()
    hom["kiem"] = kiem_cum.tinh(tasks, BAY_GIO)
    if ngay_qua and (ngay_q - ngay_qua).days == 1 and tang_1:
        hom["tang"] = sum(x > 0 for x in tang_1.values())
        hom["mau"] = len(tang_1)
    lich_su = [x for x in lich_su if x.get("ngay") != hom["ngay"]] + [hom]
    try:   # 25/12: tong view tang them moi ngay cho bieu do web
        import view_ngay; view_ngay.cap_nhat()
    except Exception as loi: print("view_ngay:", type(loi).__name__)
    try:   # 30/12: nho diem kenh luc gan → sau nay cham lai duoc
        import cham_kenh; cham_kenh.ghi_du_doan()
    except Exception as loi: print("cham_kenh.ghi_du_doan:", type(loi).__name__, loi)
    co = {x["ngay"] for x in lich_su}
    truoc_do = {}
    for ng, f in qs[:-1]:   # bu ngay cu chua co (chi so follower, phan dang bai de 0)
        f_ng = {p: v for p, v in doc_quet(f)[0].items() if p not in ban}
        if str(ng) not in co:
            cg = [p for p in f_ng if p in truoc_do]
            tg1 = sum(f_ng[p] - truoc_do[p] for p in cg)
            lich_su.append({"ngay": str(ng), "nick_doc": len(f_ng), "tong_fl": sum(f_ng.values()), "tang_fl_1n": tg1,
                            "tang_fl_tb_nick": round(tg1 / len(cg), 2) if cg else None, "fl_tv": trung_vi(list(f_ng.values())),
                            "du_gio_hang": sum(1 for v in f_ng.values() if v >= 1000), "ok24": 0, "loi24": 0, "bu": True})
        truoc_do = f_ng
    lich_su.sort(key=lambda x: x["ngay"])
    bu_24h(lich_su, qs, ban)
    # 05/12: ok24/loi24 cua cac ngay DA QUA = dem theo ngay lich gio may (00:00–24:00), khong phai 24h luc chay cuoi
    hom_nay_lich = BAY_GIO.date()
    for x in lich_su:
        try: ng = dt.date.fromisoformat(x["ngay"])
        except (KeyError, ValueError): continue
        if ng >= hom_nay_lich or x is hom: continue
        d0 = dt.datetime.combine(ng, dt.time(), BAY_GIO.tzinfo)
        a_, b_ = (d.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M") for d in (d0, d0 + dt.timedelta(days=1)))
        o_ = l_ = 0
        for p, kq in c.execute("select profile_id, result from post_history where posted_at >= ? and posted_at < ?", (a_, b_)):
            if p in ban: continue
            if kq == "success": o_ += 1
            else: l_ += 1
        if o_ + l_: x["ok24"], x["loi24"] = o_, l_
    os.makedirs(RA, exist_ok=True)
    tam_cs = f_cs + f".{os.getpid()}.tmp"
    with open(tam_cs, "w", encoding="utf-8") as f:
        for x in lich_su: f.write(json.dumps(x, ensure_ascii=False) + "\n")
    os.replace(tam_cs, f_cs)
    truoc = [x.get("tang_fl_tb_nick") for x in lich_su[-8:-1] if x.get("tang_fl_tb_nick") is not None]
    tb_truoc = sum(truoc) / len(truoc) if truoc else None

    ty_loi = pct(loi24, ok24 + loi24)
    task_loi = [t for t in tasks if t["ket_qua"].startswith(("LỖI", "dừng giữa chừng"))]
    cho = jload(os.path.join(DA, "data", "cho_duyet.json"), {}) or {}
    import cho_duyet as _cd  # 08/12: tach viec can nguoi dung quyet / AI tu theo doi
    cho, cho_theo = _cd.chia(cho)
    dt_giam = len(jload(os.path.join(DA, "data", "dieu_tiet", "trang_thai.json"), {}) or {})
    tg = hom["tang_fl_tb_nick"]
    phong = [
        ("Tăng trưởng", den(None if tg is None else (tg / tb_truoc if tb_truoc else (1 if tg > 0 else 0)), 0.8, 0.5),
         f"+{hom['tang_fl_1n']:,} fl/ngày, TB {tg} fl/nick" + (f" (7 ngày trước TB {tb_truoc:.1f})" if tb_truoc else "")),
        ("Thành phẩm", "🟢" if hom["du_gio_hang"] else ("🟡" if sap_1k else "⚪"),
         f"{hom['du_gio_hang']} nick đủ giỏ hàng, {len(sap_1k)} nick dự kiến chạm 1k trong 30 ngày; từ {ngay_goc:%d/%m} qua mốc 100: {qua_moc[100]}, 500: {qua_moc[500]}, 1k: {qua_moc[1000]}"),
        ("Vận hành đăng", den(ty_loi, 8, 15, False), f"24h: {ok24} OK / {loi24} lỗi ({ty_loi:.1f}%)"),
        ("Kiểm định", den(ty_bop, 15, 25, False) if ty_bop is not None else "⚪",
         f"{ty_bop:.0f}% video bị bóp, {viral} video viral ≥10k (7 ngày), {len(chet)} nick chết, {dt_giam} nick đang giảm bài" if ty_bop is not None else f"bóp: chưa rõ (TikTok không cho đọc cờ), {viral} video viral ≥10k (7 ngày), {len(chet)} nick chết, {dt_giam} nick đang giảm bài" if so_vid else "chưa có số đo view"),
        ("Mua hàng / Kho", den(kho, 20, 5), f"kho {kho} profile trống"),
        ("Sức chứa máy", max(den(pct(len(bat), tran) if tran else None, 70, 90, False), den(ram, 80, 92, False), den(o_trong, 60, 25), key="🟢🟡🔴".find),
         (f"{len(bat)}/{tran} nick (trần)" if tran else "chưa đặt trần") + f", RAM {ram}%, ổ trống {o_trong} GB"),
        ("Nhân viên (script)", "🔴" if task_loi else ("🟡" if hom["kiem"]["thieu"] else "🟢") if tasks else "⚪",
         f"{len(tasks)} tác vụ, {len(task_loi)} lỗi hoặc bị dừng, thiếu {len(hom['kiem']['thieu'])} tác vụ" if tasks else "Chưa đọc được tác vụ Windows"),
    ]

    import fl_24h   # 31/12: follow giam nhieu ngay lien thi den vang, du van gan bang TB tuan
    giam = hom["giam_lien"] = fl_24h.giam_lien(lich_su)
    if giam >= fl_24h.NGAY_GIAM: phong[0] = (phong[0][0], "🟡" if phong[0][1] == "🟢" else phong[0][1], f"{phong[0][2]}, giảm {giam} ngày liền")

    # ---- 7. tom_tat.md cho AI
    w = []; a = w.append
    a(f"# Tóm tắt công ty — {BAY_GIO:%d/%m %H:%M} (quét fl {ngay_q:%d/%m}, view {ngay_lx:%d/%m} )" if ngay_lx else f"# Tóm tắt công ty — {BAY_GIO:%d/%m %H:%M}")
    # 04/12: 5 chi so chinh (00_tong_quan muc 3b) — moi bao cao chep nguyen dong nay
    a(f"## 5 chỉ số chính: Đủ 1k: {hom['du_gio_hang']} · sắp 1k (30 ngày): {len(sap_1k)} · +fl/nick/ngày: {hom['tang_fl_tb_nick']} · "
      f"lỗi đăng 24h: {ty_loi:.1f}% · bóp: " + (f"{ty_bop:.1f}%" if ty_bop is not None else "chưa đo"))
    a("## Đèn"); [a(f"- {d} {t}: {m}") for t, d, m in phong]
    a("## Phễu follower (" + f"{len(fl)} nick đọc được)")
    a(" | ".join(f"{x['moc']}: {x['so']}" for x in pheu))
    a(f"Tổng fl {hom['tong_fl']:,} | trung vị {hom['fl_tv']} | +1 ngày {tong_tang1:+,} trên {len(chung)} nick"
      + (f" | +7 ngày {sum(tang_7.values()):+,} trên {len(chung7)} nick" if tang_7 else " | +7 ngày: chưa đủ dữ liệu"))
    a("## Theo tuổi nick: " + " | ".join(f"{x['tuoi']}: {x['so']} nick, fl TV {x['fl_tv']}, +{x['tang1_tb']}/ngày" for x in theo_tuoi))
    a("## Chủ đề (xếp theo +fl/nick/ngày; 'gắn' = số nick đang gắn kênh, 'đọc' = số nick đã có số follower): " + " | ".join(
        f"{x['chu_de']} gắn {x['so_gan']}/đọc {x['so']} +{x['tang1_tb']} fl, view max TV {x['view_max_tv']}" for x in bang_cd))
    a("## Chủ đề đang thử chưa có nick: " + (", ".join(cho_thu) or "không"))
    a("## Thí nghiệm: " + " | ".join(tn))
    a("## Top tăng fl 1 ngày: " + ", ".join(f"#{p} +{t} (={fl[p]}, {cd.get(p,'?')})" for p, t in top_tang))
    a("## Sắp chạm 1k (ngày còn lại): " + (", ".join(f"#{p} {v}fl ~{n}n" for n, p, v, _ in sap_1k[:10]) or "chưa có"))
    a("## Top video: " + "; ".join(f"#{p} {v:,} view '{t}'" for v, p, t in top_vid))
    a(f"## Chất lượng: view TV video≥24h {view_tv} ({so_vid} video), bóp {f'{ty_bop:.1f}%' if ty_bop is not None else 'chưa rõ'}, nick đứng yên (≥7 ngày, +0 fl) {dung_yen}" if so_vid else "## Chất lượng: chưa có")
    a("## Lỗi đăng 24h: " + (", ".join(f"{k} {v}" for k, v in nloi.most_common(4)) or "không"))
    a(f"## Máy: {len(bat)} nick bật lịch, {slot} slot/ngày, trần {tran}, RAM {ram}%, ổ trống {o_trong} GB")
    a(f"## Qua mốc từ {ngay_goc:%d/%m}: " + ", ".join(f"≥{m:,}: {n}" for m, n in qua_moc.items()) + f" | video viral ≥10k (7 ngày): {viral}")
    try:
        sys.path.insert(0, DA); from tool_profile import dieu_phoi as dp
        nghi = float(dp.TEP_NGHI.read_text()) if dp.TEP_NGHI.exists() else 0
        so_cho = len(list(dp.GOC.glob("cho_*.json")))
        a(f"## Điều phối trình duyệt: {so_cho} chỗ đang giữ / tối đa {dp.toi_da()}" + (f", ĐANG NGHỈ 407 tới {dt.datetime.fromtimestamp(nghi):%H:%M}" if nghi > BAY_GIO.timestamp() else ""))
    except Exception as ex: a(f"## Điều phối trình duyệt: không đọc được ({ex})")
    a("## Nhân viên lỗi: " + (", ".join(f"{t['ten']} ({t['ket_qua']})" for t in task_loi) or "không"))
    a("## Chờ người dùng quyết: " + ("; ".join(v.get("viec", k) for k, v in cho.items()) or "không"))
    a("## AI tự theo dõi (không cần người dùng): " + ("; ".join(v.get("viec", k)[:90] for k, v in cho_theo.items()) or "không"))
    a("## Lịch sử (ngày: tổng fl, +fl, TB/nick, đủ 1k, lỗi%): " + " | ".join(
        f"{x['ngay'][5:]}: {x['tong_fl']}, {x['tang_fl_1n']:+}, {x['tang_fl_tb_nick']}, {x['du_gio_hang']}, {pct(x['loi24'], x['ok24'] + x['loi24']):.0f}%" for x in lich_su[-8:]))
    open(os.path.join(RA, "tom_tat.md"), "w", encoding="utf-8").write("\n".join(w) + "\n")

    # ---- 7b. so_lieu.json (04/12): web_bang.py ve tab Tong quan than thien tu file nay (va ban web Cloudflare)
    so_lieu = {
        "luc": BAY_GIO.strftime("%Y-%m-%d %H:%M"), "ngay_quet": str(ngay_q), "ngay_view": str(ngay_lx) if ngay_lx else None,
        "hom": hom, "tran": tran, "tran_may": may_tran, "da_ban": len(ban), "tb_truoc": round(tb_truoc, 2) if tb_truoc else None,
        "pheu": pheu, "phong": [{"ten": t, "den": d, "mo_ta": m} for t, d, m in phong],
        "lich_su": lich_su[-30:], "kho": kho, "dt_giam": dt_giam, "so_vid": so_vid,
        "top_tang": [{"pid": p, "nick": nick.get(p, ""), "chu_de": cd.get(p, "?"), "tang": t, "fl": fl[p]} for p, t in top_tang],
        "sap_1k": [{"pid": p, "nick": nick.get(p, ""), "fl": v, "toc": tc, "con_ngay": n} for n, p, v, tc in sap_1k[:10]],
        "chu_de": bang_cd, "thi_nghiem": tn, "cho_thu": cho_thu, "theo_tuoi": theo_tuoi,
        "top_video": [{"pid": p, "view": v, "noi_dung": t} for v, p, t in top_vid],
        "loi_dang": nloi.most_common(8), "nhan_vien": tasks,
    }
    tep_so = os.path.join(RA, "so_lieu.json")
    tam_so = tep_so + f".{os.getpid()}.tmp"
    with open(tam_so, "w", encoding="utf-8") as f:
        json.dump(so_lieu, f, ensure_ascii=False, indent=1, default=str)
    os.replace(tam_so, tep_so)

    # ---- 8. bang_dieu_khien.html cho nguoi dung
    e = html.escape
    mx = max([x["so"] for x in pheu] + [1])
    the_pheu = "".join(f'<div class="hang"><span class="nhan">{e(x["moc"])}</span><span class="thanh"><i style="width:{max(2, 100 * x["so"] / mx):.0f}%" class="{"vang" if i >= 4 else ""}"></i></span><b>{x["so"]:,}</b></div>' for i, x in enumerate(pheu))
    the_phong = "".join(f'<div class="o"><div class="den">{d}</div><div><b>{e(t)}</b><br><small>{e(m)}</small></div></div>' for t, d, m in phong)
    def bang(dau_cot, dong):
        return '<table><tr>' + "".join(f"<th>{e(h)}</th>" for h in dau_cot) + "</tr>" + "".join(
            "<tr>" + "".join(f"<td>{e(str(o))}</td>" for o in r) + "</tr>" for r in dong) + "</table>"
    spark = lich_su[-14:]
    mxs = max([x["tong_fl"] for x in spark] + [1])
    cot = "".join(f'<div class="cot" title="{x["ngay"]}: {x["tong_fl"]:,} fl"><i style="height:{max(3, 100 * x["tong_fl"] / mxs):.0f}%"></i><small>{x["ngay"][8:]}/{x["ngay"][5:7]}</small></div>' for x in spark)
    can_ban = "".join(f"<li>{e(v.get('viec', k))}<br><small>Đề xuất: {e(v.get('de_xuat', ''))}</small></li>" for k, v in list(cho.items())[:3]) or "<li>Không có</li>"
    trang = f"""<!doctype html><html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="600"><title>Bảng điều khiển công ty</title><style>
:root{{--nen:#f6f7f9;--the:#fff;--chu:#1d2330;--mo:#667085;--vien:#e4e7ec;--chinh:#2563eb;--vang:#d97706}}
@media (prefers-color-scheme:dark){{:root{{--nen:#0f1115;--the:#181b22;--chu:#e6e8ee;--mo:#98a2b3;--vien:#2a2f3a;--chinh:#60a5fa;--vang:#fbbf24}}}}
body{{margin:0;background:var(--nen);color:var(--chu);font:14px/1.45 system-ui,Segoe UI,sans-serif}}
.khung{{max-width:1100px;margin:auto;padding:16px}} h1{{font-size:20px;margin:0 0 4px}} h2{{font-size:15px;margin:0 0 10px}}
.mo{{color:var(--mo)}} .luoi{{display:grid;gap:12px;grid-template-columns:repeat(auto-fit,minmax(300px,1fr))}}
.the{{background:var(--the);border:1px solid var(--vien);border-radius:12px;padding:14px}}
.so-lon{{display:flex;gap:24px;flex-wrap:wrap}} .so-lon div b{{display:block;font-size:26px}}
.hang{{display:grid;grid-template-columns:150px 1fr 60px;gap:8px;align-items:center;margin:5px 0}} .hang b{{text-align:right}}
.thanh{{background:var(--vien);border-radius:6px;height:14px;overflow:hidden}} .thanh i{{display:block;height:100%;background:var(--chinh)}} .thanh i.vang{{background:var(--vang)}}
.o{{display:flex;gap:10px;padding:8px 0;border-bottom:1px solid var(--vien)}} .o:last-child{{border:0}} .den{{font-size:20px}}
table{{width:100%;border-collapse:collapse;font-size:13px}} th,td{{text-align:left;padding:5px 6px;border-bottom:1px solid var(--vien)}} th{{color:var(--mo);font-weight:600}}
.bieu{{display:flex;align-items:flex-end;gap:6px;height:120px}} .cot{{flex:1;display:flex;flex-direction:column;align-items:center;height:100%;justify-content:flex-end}}
.cot i{{display:block;width:100%;background:var(--chinh);border-radius:4px 4px 0 0}} .cot small{{color:var(--mo);font-size:11px}}
ul{{margin:0;padding-left:18px}} li{{margin:4px 0}} small{{color:var(--mo)}} .rong{{grid-column:1/-1}}
@media (max-width:640px){{.hang{{grid-template-columns:110px 1fr 48px}}}}
</style></head><body><div class="khung">
<h1>Bảng điều khiển công ty</h1><div class="mo">Cập nhật {BAY_GIO:%H:%M %d/%m/%Y} · follower quét {ngay_q:%d/%m} · tự làm mới mỗi 10 phút</div><br>
<div class="the so-lon"><div><span class="mo">Đủ giỏ hàng (≥1k)</span><b>{hom['du_gio_hang']}</b></div><div><span class="mo">Sắp chạm 1k (≤30 ngày)</span><b>{len(sap_1k)}</b></div>
<div><span class="mo">Tổng follower</span><b>{hom['tong_fl']:,}</b></div><div><span class="mo">+fl hôm qua</span><b>{tong_tang1:+,}</b></div>
<div><span class="mo">Nick đang chạy / trần</span><b>{len(bat)} / {tran}</b></div><div><span class="mo">Đã bán</span><b>{len(ban)}</b></div></div><br>
<div class="luoi"><div class="the"><h2>Phễu follower</h2>{the_pheu}</div><div class="the"><h2>Các phòng</h2>{the_phong}</div>
<div class="the"><h2>Tổng follower theo ngày</h2><div class="bieu">{cot}</div></div><div class="the"><h2>Cần bạn quyết</h2><ul>{can_ban}</ul></div>
<div class="the"><h2>Tăng mạnh nhất hôm qua</h2>{bang(["Nick", "Chủ đề", "+fl", "fl"], [(f"#{p} @{nick.get(p, '')}", cd.get(p, "?"), f"+{t}", fl[p]) for p, t in top_tang])}</div>
<div class="the"><h2>Sắp chạm 1.000 follower</h2>{bang(["Nick", "fl", "fl/ngày", "còn ~ngày"], [(f"#{p} @{nick.get(p, '')}", v, tc, n) for n, p, v, tc in sap_1k[:8]]) if sap_1k else "<small>Chưa có nick nào trong 30 ngày tới</small>"}</div>
<div class="the rong"><h2>Chủ đề</h2>{bang(["Chủ đề", "Nick gắn kênh", "Nick có số fl", "fl trung vị", "+fl/nick/ngày", "view max trung vị"], [(x["chu_de"], x.get("so_gan", 0), x["so"], x["fl_tv"], x["tang1_tb"], x["view_max_tv"]) for x in bang_cd])}</div>
<div class="the"><h2>Thí nghiệm</h2><ul>{"".join(f"<li>{e(x)}</li>" for x in tn)}</ul><small>Chủ đề thử chưa có nick: {e(", ".join(cho_thu) or "không")}</small></div>
<div class="the"><h2>Theo tuổi nick</h2>{bang(["Tuổi", "Số nick", "fl trung vị", "+fl/ngày"], [(x["tuoi"], x["so"], x["fl_tv"], x["tang1_tb"]) for x in theo_tuoi])}</div>
<div class="the"><h2>Video nhiều view nhất</h2>{bang(["Nick", "View", "Nội dung"], [(f"#{p}", f"{v:,}", t) for v, p, t in top_vid])}</div>
<div class="the"><h2>Lỗi đăng 24 giờ</h2>{bang(["Loại", "Số"], nloi.most_common(6)) if nloi else "<small>Không có</small>"}</div>
<div class="the"><h2>Nhân viên tự chạy</h2>{bang(["Việc", "Lần cuối", "Kết quả"], [(t["ten"], t["lan_cuoi"], t["ket_qua"]) for t in tasks])}</div>
</div></div></body></html>"""
    f_html = os.path.join(RA, "bang_dieu_khien.html")
    open(f_html, "w", encoding="utf-8").write(trang)
    print(open(os.path.join(RA, "tom_tat.md"), encoding="utf-8").read())
    print("Bảng:", f_html)
    if "--mo" in sys.argv: os.startfile(f_html)
    # 05/12: don bay theo ngay — chay lai khi co file do luot xem MOI hon ket qua cu (khoang 1 lan/ngay)
    try:
        f_db = os.path.join(DA, "data", "nghien_cuu", "don_bay_moi_nhat.json")
        lx_ = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)
        if lx_ and (not os.path.exists(f_db) or os.path.getmtime(lx_[-1]) > os.path.getmtime(f_db)):
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(DA, "scripts", "phan_tich_don_bay.py")], cwd=DA, capture_output=True,
                           timeout=600, creationflags=0x08000000)
    except (OSError, subprocess.SubprocessError) as ex: print("phan_tich_don_bay lỗi:", ex)
    # 05/12: tu kiem (so lieu da chuan chua / nghi loi) truoc khi ve web — web doc data/tu_kiem/tu_kiem.json
    try: subprocess.run([sys.executable, "-X", "utf8", os.path.join(DA, "scripts", "tu_kiem.py")], cwd=DA, capture_output=True, timeout=120,
                        creationflags=0x08000000)
    except (OSError, subprocess.SubprocessError) as ex: print("tu_kiem lỗi:", ex)
    # 12/12: BO day web len Cloudflare Pages (nguoi dung: 'khong can day len web nua') — web song qua duong ham congty.kienhieu.id.vn


if __name__ == "__main__":
    main()
