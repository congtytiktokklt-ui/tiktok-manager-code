"""CANH DANG BAI — task 'cuu proxy ytb', 5 phut/lan (23/12, nguoi dung duyet "sua het"). 0 luot AI.

1. Chuoi loi tai (su_co_dang: >= 5 nick lien tiep loi tai, chua co bai nao thanh cong) hoac loi tai chiem da so 15 phut qua
   → bam 'Kiem tra' go proxy YouTube bi app ghi chet oan NGAY, khong cho toi gio.
   Binh thuong: 2 gio/lan nhu cu. Tran 12 lan/ngay (nguoi dung chot 22/12), hai lan cach nhau >= 20 phut.
2. Ngung dang QUA 30 PHUT / dang lai duoc / may kia khong tra loi → thong bao day len dien thoai (thong_bao.py).
   24/12: 7 ngay 13 lan ngung dang thi 11 lan tu het trong 30 phut → khong bao. Bo han tin "loi tai keo dai / da giam".
4. Tong ket sang 7h15 (1 tin gop ca cum, may phu trach gui). 5. Nick tu 500 follow gap chuyen (canh_nick_ngon).
3. Viec moi o "Can quyet" cua may nay → thong bao day (24/12, nguoi dung duyet). 23h–7h giu lai, 7h bao gop.

    py -X utf8 scripts/canh_dang.py           # THU: chi in se lam gi
    py -X utf8 scripts/canh_dang.py --that
"""
import datetime as dt, json, os, re, sys, time, urllib.request
from contextlib import closing
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
NHO = os.path.join(DA, "data", "canh_app", "canh_dang.json")
TRAN_NGAY, CACH_PHUT, DEU_PHUT = 12, 20, 120
NGUNG_PHUT = 30


def nen_bam(chet_pt, chuoi, so_bam, phut_tu_lan_truoc, nguong=10):
    """→ ly do bam ('' = khong bam)."""
    if chet_pt < nguong or so_bam >= TRAN_NGAY or phut_tu_lan_truoc < CACH_PHUT: return ""
    if chuoi: return "chuỗi lỗi tải"
    return "đến giờ 2 tiếng" if phut_tu_lan_truoc >= DEU_PHUT else ""


def dang_loi_tai(c, nay=None):
    """15 phut qua: >= 6 loi tai va loi tai >= 60% luot."""
    import su_co_dang as sc
    nay = nay or dt.datetime.now(dt.timezone.utc)
    ds = [sc.ma_loi(k, e) for k, e in c.execute("select result, error from post_history where source='scheduler' and result in ('success','failed') and posted_at>=?",
                                              ((nay - dt.timedelta(minutes=15)).strftime("%Y-%m-%dT%H:%M:%S"),))]
    n = ds.count("tai")
    return n >= 6 and n >= .6 * len(ds)


def doc_nho():
    try:
        with open(NHO, encoding="utf-8") as f: d = json.load(f)
    except (OSError, ValueError): d = {}
    hom = dt.date.today().isoformat()
    if d.get("ngay") != hom: d.update(ngay=hom, so=0)
    return d


def ghi_nho(d):
    tam = NHO + ".tam"
    with open(tam, "w", encoding="utf-8") as f: json.dump(d, f)
    os.replace(tam, NHO)


def canh_may_kia(d):
    """May kia khong tra loi 3 luot lien (~15 phut) → bao 1 lan; song lai → bao lai."""
    import cum, thong_bao as tb
    toi = cum.may_nay()["ma_may"]; mat = d.setdefault("mat", {})
    for m in cum.ds_may(ca_may_nay=True):
        if m["ma"] == toi or not m.get("dia_chi"): continue
        ma = "may_tat_" + m["ma"]
        try: urllib.request.urlopen(f"http://{m['dia_chi']}/manifest.webmanifest", timeout=8).read(); song = True
        except OSError: song = False
        if song:
            mat[m["ma"]] = 0
            if tb.quen(ma): tb.tin(f"{m['ma']} đã trở lại", "Web của máy đã trả lời.")
        else:
            mat[m["ma"]] = mat.get(m["ma"], 0) + 1
            if mat[m["ma"]] >= 3: tb.bao(ma, f"{m['ma']} không trả lời", "Mất liên lạc khoảng 15 phút. Có thể mất điện, mất mạng hoặc web bị tắt.", nghi_gio=12)


def canh_ngung(d, suc, may, tb, luc, tu_go=False):
    """Chi bao khi ngung dang lien tuc >= NGUNG_PHUT; dang lai duoc thi bao 1 lan neu truoc do da bao."""
    import su_co_dang as sc
    ma = "ngung_dang_" + may
    if suc["cho"]:
        tu = d.setdefault("ngung_tu", luc)
        if luc - tu >= NGUNG_PHUT * 60:
            tb.bao(ma, f"{may} không đăng được bài", f"Đã {gio_phut(luc - tu)}. {sc.bao(suc)}. Bài gần nhất: {suc['cuoi'] or 'chưa có trong 24 giờ'}."
                   + (" Máy đang tự gỡ proxy." if tu_go else ""), nghi_gio=6)
    elif not suc["lien"] and suc["ngan"]["ok"]:
        d.pop("ngung_tu", None)
        if tb.quen(ma): tb.tin(f"{may} đã đăng lại được", f"Bài gần nhất: {suc['cuoi']}.")


def gio_phut(giay):
    p = int(giay // 60)
    return f"{p // 60} giờ {p % 60} phút" if p >= 60 else f"{p} phút"


def so(n): return f"{n:,}".replace(",", ".")


def chu_tong_ket(ds):
    """ds = [(ma may, chi_so | None)] → (tieu de, noi dung). None = may chua co so hom nay."""
    co = [(m, x) for m, x in ds if x]
    tang = sum(x.get("tang_fl_1n") or 0 for _, x in co); ok = sum(x.get("ok24") or 0 for _, x in co); loi = sum(x.get("loi24") or 0 for _, x in co)
    dong = ["Follow: " + " · ".join(f"{m} {(x.get('tang_fl_1n') or 0):+,}".replace(",", ".") for m, x in co)]
    if co and all(isinstance(x.get("qua_moc_1n"), dict) for _, x in co):
        moc = [(g, sum(x["qua_moc_1n"].get(str(g), 0) for _, x in co)) for g in (500, 1000, 2000)]
        if any(n for _, n in moc): dong.append("Nick mới qua " + ", ".join(f"{so(g)}: {n}" for g, n in moc if n))
    dong.append(f"24 giờ: đăng {so(ok)} bài" + (f", lỗi {100 * loi / (ok + loi):.0f}%" if ok + loi else ""))
    thieu = [m for m, x in ds if not x]
    if thieu: dong.append("Chưa có số: " + ", ".join(thieu))
    return f"Sáng nay: {tang:+,} follow".replace(",", "."), "\n".join(dong)


def tong_ket_sang(d, tb, nay=None, lay=None):
    """1 tin/ngay tu 7h15. Thieu so 1 may thi cho toi 8h30 roi gui kem ghi chu 'chua co so'. Qua 11h thi thoi."""
    import cum
    nay = nay or dt.datetime.now(); hom = nay.date().isoformat(); phut = nay.hour * 60 + nay.minute
    if d.get("tong_ket") == hom or not 435 <= phut < 660 or not cum.phu_trach("tong_ket_sang"): return
    ds = []
    for x in (lay or cum.tong_quan_ca_cum)():
        cs = x.get("chi_so") or {}
        ds.append((x.get("ma_may"), cs if cs.get("ngay") == hom else None))
    if not any(cs for _, cs in ds) or (phut < 510 and not all(cs for _, cs in ds)): return
    if tb.gui(*chu_tong_ket(ds), "/app")[0]: d["tong_ket"] = hom; print("đã gửi tổng kết sáng")


CAM_DANG, MAT_DN = re.compile(r"Community Guideline|prevented from posting", re.I), re.compile(r"Login expired", re.I)


def canh_nick_ngon(d, c, may, tb, luc=None, tep=None):
    """Nick tu 500 follow (cong_ty.py ghi nick_500.json moi gio): tut follow, khong con doc duoc, bi cam dang, mat dang nhap.
    Moi (nick, chuyen) bao 1 lan trong 3 ngay. Loi dang chi tinh khi luot GAN NHAT cua nick la loi do."""
    luc = luc or time.time()
    try:
        with open(tep or os.path.join(DA, "data", "cong_ty", "nick_500.json"), encoding="utf-8") as f: g = json.load(f)
    except (OSError, ValueError): return
    chuyen = {(int(p), "tut"): f"follow tụt {so(x['qua'])} → {so(x['fl'])}" for p, x in g.get("tut", {}).items()}
    chuyen.update({(int(p), "mat"): f"TikTok báo không còn tài khoản (trước có {so(fl)} follow)" for p, fl in g.get("mat", {}).items()})
    tu = dt.datetime.fromtimestamp(luc - 86400, dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    for p, fl in g.get("nick", {}).items():
        r = c.execute("select result, error from post_history where profile_id=? and posted_at>=? order by posted_at desc, id desc limit 1", (int(p), tu)).fetchone()
        if not r or r[0] == "success": continue
        if CAM_DANG.search(r[1] or ""): chuyen[int(p), "cam"] = f"{so(fl)} follow, bị TikTok cấm đăng tạm thời"
        elif MAT_DN.search(r[1] or ""): chuyen[int(p), "dn"] = f"{so(fl)} follow, mất đăng nhập"
    nho = d.setdefault("nick_ngon", {})
    for k in [k for k, v in nho.items() if luc - v > 3 * 86400]: nho.pop(k)
    moi = [(k, v) for k, v in chuyen.items() if f"{k[0]}_{k[1]}" not in nho]
    if not moi or tb.dem_khuya(luc): return
    if len(moi) == 1: gui = (f"{may} #{moi[0][0][0]} gặp chuyện", moi[0][1][0].upper() + moi[0][1][1:] + ".", f"/nick?may={may}&id={moi[0][0][0]}")
    else: gui = (f"{may}: {len(moi)} nick tốt gặp chuyện", "\n".join(f"#{k[0]}: {v}" for k, v in moi[:4]), "/app")
    if tb.gui(*gui)[0]:
        for k, _ in moi: nho[f"{k[0]}_{k[1]}"] = luc


def viec_moi(q, nho, luc):
    """Viec "quyet" chua bao. nho: ma → [luc bao, con trong danh sach]. Viec mat di roi quay lai trong 1 gio: doi du 1 gio moi bao."""
    for k in nho:
        if k not in q: nho[k][1] = False
    return [k for k in q if k not in nho or (not nho[k][1] and luc - nho[k][0] >= 3600)]


def canh_can_quyet(d, may, tb, nay=None):
    """So voi danh sach da bao, khong gan vao cho_duyet.py vi nhieu script ghi thang tep. Gui hong → khong danh dau, 5 phut sau thu lai."""
    import cho_duyet as cd
    nay = nay or dt.datetime.now(); luc = nay.timestamp()
    with open(cd.TEP, encoding="utf-8") as f: q = cd.chia(json.load(f))[0]   # doc loi → bao loi, khong coi la danh sach trong
    nho = d.setdefault("quyet", {})
    moi = viec_moi(q, nho, luc)
    if not moi or nay.hour >= 23 or nay.hour < 7: return
    chu = [" ".join(str(q[k].get("viec", "")).replace("**", "").split()) for k in moi]
    if len(moi) == 1: tieu_de, noi = f"{may} có việc cần bạn quyết", chu[0][:200]
    else: tieu_de, noi = f"{may} có {len(moi)} việc cần bạn quyết", "\n".join("• " + c[:80] for c in chu[:3]) + (f"\nvà {len(moi) - 3} việc khác" if len(moi) > 3 else "")
    if tb.gui(tieu_de, noi, "/can-quyet")[0]:
        for k in moi: nho[k] = [luc, True]
        print(f"đã báo điện thoại {len(moi)} việc cần quyết")
    for k in [k for k, v in nho.items() if not v[1] and luc - v[0] > 7 * 86400]: nho.pop(k)


def main():
    that = "--that" in sys.argv
    import cum, db_app, hoi_sinh_proxy_yt as hs, su_co_dang as sc, thong_bao as tb
    may = cum.may_nay()["ma_may"]; d = doc_nho()
    with closing(db_app.ket_noi()) as c: suc, day = sc.doc(c), dang_loi_tai(c)
    tong, chet, bat = hs.dem_chet()
    cuoi = max(d.get("luc_bam", 0), os.path.getmtime(hs.TEP_BAM) if os.path.exists(hs.TEP_BAM) else 0)
    ly_do = nen_bam(100 * chet / tong if bat and tong else 0, suc["cho"] == "tai" or day, d["so"], (time.time() - cuoi) / 60)
    print(f"{dt.datetime.now():%d/%m %H:%M} proxy chết {chet}/{tong} · sự cố '{suc['cho'] or '-'}' · lỗi tải dày {day} · đã bấm {d['so']}/{TRAN_NGAY} · {'BẤM: ' + ly_do if ly_do else 'không bấm'}")
    if not that: return 0
    canh_ngung(d, suc, may, tb, time.time(), bool(ly_do))
    if ly_do:
        d["so"] += 1; d["luc_bam"] = time.time(); ghi_nho(d)
        hs.chay(True)
    try: canh_may_kia(d)
    except Exception as loi: print("canh may kia loi", type(loi).__name__)
    try: canh_can_quyet(d, may, tb)
    except Exception as loi: print("canh can quyet loi", type(loi).__name__)
    try:
        with closing(db_app.ket_noi()) as c: canh_nick_ngon(d, c, may, tb)
    except Exception as loi: print("canh nick ngon loi", type(loi).__name__)
    try: tong_ket_sang(d, tb)
    except Exception as loi: print("tong ket sang loi", type(loi).__name__)
    try: tb.xa_hen()
    except Exception as loi: print("xa tin hen loi", type(loi).__name__)
    ghi_nho(d)
    return int(hs.HONG)


if __name__ == "__main__": sys.exit(main())
