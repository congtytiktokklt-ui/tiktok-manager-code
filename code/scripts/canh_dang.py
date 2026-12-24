"""CANH DANG BAI — task 'cuu proxy ytb', 5 phut/lan (23/12, nguoi dung duyet "sua het"). 0 luot AI.

1. Chuoi loi tai (su_co_dang: >= 5 nick lien tiep loi tai, chua co bai nao thanh cong) hoac loi tai chiem da so 15 phut qua
   → bam 'Kiem tra' go proxy YouTube bi app ghi chet oan NGAY, khong cho toi gio.
   Binh thuong: 2 gio/lan nhu cu. Tran 12 lan/ngay (nguoi dung chot 22/12), hai lan cach nhau >= 20 phut.
2. Ngung dang / dang lai duoc / may kia khong tra loi → thong bao day len dien thoai (thong_bao.py).
3. Viec moi o "Can quyet" cua may nay → thong bao day (24/12, nguoi dung duyet). 23h–7h giu lai, 7h bao gop.

    py -X utf8 scripts/canh_dang.py           # THU: chi in se lam gi
    py -X utf8 scripts/canh_dang.py --that
"""
import datetime as dt, json, os, sys, time, urllib.request
from contextlib import closing
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
NHO = os.path.join(DA, "data", "canh_app", "canh_dang.json")
TRAN_NGAY, CACH_PHUT, DEU_PHUT = 12, 20, 120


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
            if tb.quen(ma): tb.bao(ma + "_lai", f"{m['ma']} đã trở lại", "Web của máy đã trả lời.", nghi_gio=0)
        else:
            mat[m["ma"]] = mat.get(m["ma"], 0) + 1
            if mat[m["ma"]] >= 3: tb.bao(ma, f"{m['ma']} không trả lời", "Mất liên lạc khoảng 15 phút. Có thể mất điện, mất mạng hoặc web bị tắt.", nghi_gio=12)


def muc_tai(suc):
    a = suc["ngan"]
    if a["tong"] < 10 or suc["cho"]: return ""
    if a["tai"] >= 5 and a["tai"] >= .20*a["tong"]: return "cao"
    if a["tai"] <= .05*a["tong"] and a["ok"] >= .9*a["tong"]: return "on"
    return ""


def canh_tai(d, suc, may, tb, luc):
    # Hai lan cach nhau it nhat 10 phut. Khong bao hoi phuc chi vi het luot dang.
    muc = muc_tai(suc)
    if d.get("muc_tai") != muc:
        d.update(muc_tai=muc, tu_luc=luc)
    if not muc or luc-d.get("tu_luc",luc)<600: return
    ma = "loi_tai_keo_dai_" + may
    a = suc["ngan"]
    if muc=="cao":
        tb.bao(ma, f"{may} lỗi tải kéo dài",
               f"{a['tai']}/{a['tong']} lượt trong 30 phút. Xem kết quả bù và nick cần xử lý trên web.", nghi_gio=4)
    elif tb.quen(ma):
        tb.bao(ma+"_lai", f"{may} đã giảm lỗi tải",
               f"30 phút qua đăng được {a['ok']}/{a['tong']} lượt.", nghi_gio=1)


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
    try: canh_tai(d,suc,may,tb,time.time())
    except Exception as loi: print("canh tai loi",type(loi).__name__)
    ma = "ngung_dang_" + may
    if suc["cho"]:
        tb.bao(ma, f"{may} đang không đăng được bài", f"{sc.bao(suc)}. Bài gần nhất: {suc['cuoi'] or 'chưa có trong 24 giờ'}." + (" Máy đang tự gỡ proxy." if ly_do else ""))
    elif not suc["lien"] and suc["ngan"]["ok"] and tb.quen(ma):
        tb.bao(ma + "_lai", f"{may} đã đăng lại được", f"Bài gần nhất: {suc['cuoi']}.", nghi_gio=0)
    if ly_do:
        d["so"] += 1; d["luc_bam"] = time.time(); ghi_nho(d)
        hs.chay(True)
    try: canh_may_kia(d)
    except Exception as loi: print("canh may kia loi", type(loi).__name__)
    try: canh_can_quyet(d, may, tb)
    except Exception as loi: print("canh can quyet loi", type(loi).__name__)
    ghi_nho(d)
    return int(hs.HONG)


if __name__ == "__main__": sys.exit(main())
