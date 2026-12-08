# -*- coding: utf-8 -*-
"""08/12/2026 Phong Toi uu — MO RONG THI NGHIEM GIO DANG ra NUA MAY (khoi 'CACH LAM MOI' 08/12: ap nhanh nua may, hoan tac duoc).
Gio 12-14h My ET = 00:00-02:59 VN. Lo dau (30 thu / 30 doi chung, data/thi_nghiem_gio_0812.json) GIU NGUYEN, khong doi.
Lo nay: moi nick con lai du dieu kien (folder nuoi, id<398, dang 2 bai/ngay, chua co gio nao trong khung, khong o thi nghiem
khac tru thi nghiem CTA cheo doc lap, khong khan gia/giam bai/0 view/ban/beta) chia 50/50 bang md5('gio1208b-pid')
(thi_nghiem.nhom) → T doi 1 trong 2 gio vao 00:00-02:59 VN (giu bai con lai, cach >= CACH_2_BAI, giu luat gian cach);
C giu nguyen. 08/12 CHAY THU: chi 11/31 nick T xep duoc gio hop le (khung da ~242 bai, vuong luat gian cach proxy/thanh pho) → KHONG AP. Dung lai khi khung thoang.
08/12 toi BAN 2 (nguoi dung "Co, mo rong"): khung gian 23:00-03:59 VN (11-16h ET, van la trua My), lay ca nick id>=398 va nick
1 bai/ngay (doi chinh bai do), chi loai nick dang o thi nghiem DONG CHAM GIO (lo 1, khan gia, 3 bai, 0 view) + ban/beta; thi nghiem
noi dung (CTA, hashtag, kenh nho) cheo doc lap bang md5 rieng nen giu. Nick da co bai trong khung (233/~400) khong vao (khong co gi de doi).
So (neu ap): doc som 12/12 (lo bai 09-10/12 du 48h), ket luan 15/12 gop voi lo dau (lo dau van ket luan 18/12).

    py -X utf8 -u scripts/thi_nghiem_gio_nua_0812.py             # THU (khong ghi gi)
    py -X utf8 -u scripts/thi_nghiem_gio_nua_0812.py --that      # ghi data/thi_nghiem_gio_nua_0812.json + so_50_50, doi gio nhom T
    py -X utf8 -u scripts/thi_nghiem_gio_nua_0812.py --tiep      # lam not nick bi hoan (sat gio dang / dang bi CTA ghi)
    py -X utf8 -u scripts/thi_nghiem_gio_nua_0812.py --hoan-tac  # tra gio cu cho nhom T
"""
import datetime as dt, json, os, sqlite3, sys
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
from db_app import DB
import soi_studio as ss
import xep_gio
import gio_theo_khan_gia as g
import de_xuat_chuyen_nick_0612 as dx
import khoa_viec
import thi_nghiem as tn
import thi_nghiem_gio_0812 as lo1

TEN = "gio1208b"
TEP = os.path.join(DA, "data", "thi_nghiem_gio_nua_0812.json")
PHIEN = "toi-uu-gio-nua-0812"
CUA_SO = set(range(23 * 60, 1440)) | set(range(0, 4 * 60))   # 23:00-03:59 VN (ban 2)
TAM = 90   # 01:30 VN — uu tien gan giua khung
NGAY_DOC_SOM, NGAY_SO = "2026-12-12", "2026-12-20"   # ban 2: gop lo 1 ~105/nhom → 12 ngay cho +25% (thi_nghiem.py)
cach = lo1.cach


def nick_cta_dang_ghi():
    """Nick nhom T cua thi nghiem CTA chua ghi xong (phien CTA con dang schedule_save) → khong dung luc nay."""
    t = set(tn.doc_so()["thi_nghiem"].get("cta1208", {}).get("T", []))
    xong = {int(k) for k in lo1.doc(os.path.join(DA, "data", "thi_nghiem_cta_0812.json"), {})}
    return t - xong


DONG_GIO = ["data/thi_nghiem_gio_0812.json", "data/khan_gia/gio_dat.json", "data/thi_nghiem_3bai_0812.json", "data/0view/trang_thai.json"]


def nick_da_dung():
    """Ban 2: chi nick o thi nghiem/viec DONG CHAM GIO DANG (lo 1, khan gia, 3 bai/ngay, 0 view). Thi nghiem noi dung cheo doc lap."""
    ra = set()
    def so_trong(o):
        if isinstance(o, dict):
            for k, v in o.items():
                if str(k).isdigit(): ra.add(int(k))
                if k in ("pid", "id") and isinstance(v, int): ra.add(v)
                so_trong(v)
        elif isinstance(o, list):
            for v in o:
                if isinstance(v, int) and 2 < v < 2000: ra.add(v)
                else: so_trong(v)
    for f in DONG_GIO: so_trong(lo1.doc(os.path.join(DA, f), {}))
    return ra


def kc(x):
    """Khoang cach (phut, vong ngay) tu x toi giua khung 01:30."""
    return min(abs(x - TAM), 1440 - abs(x - TAM))


def lap():
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ban, beta, dung, fl = ss.acc_da_ban(c), ss.acc_beta(c), nick_da_dung(), lo1.fl_moi_nhat()
    lich, info = g.rang_buoc(c)
    cd_kenh = dx.chu_de_theo_kenh()
    BMP = xep_gio.bai_moi_phut()
    ra = []
    for pid, url, folder in c.execute("select p.id, s.youtube_url, p.folder_id from profiles p join profile_schedules s on s.profile_id=p.id "
                                      "where s.enabled=1 and p.deleted_at is null order by p.id"):
        if folder != 2 or pid in ban or pid in beta or pid in dung: continue
        ps = lich.get(pid, ([], False))[0]
        if len(ps) not in (1, 2) or any(x in CUA_SO for x in ps): continue
        cd = cd_kenh.get(dx.khoa_kenh(url), "chua ro")
        n = {"pid": pid, "nhom": "thu" if tn.nhom(TEN, pid) == "T" else "doi_chung", "chu_de": cd, "fl_dau": fl.get(pid),
             "slot_cu": [g.hhmm(p) for p in ps]}
        if n["nhom"] == "thu":
            ok, dem = g.phut_hop_le(pid, lich, info, BMP)
            chon = None
            for doi in sorted(ps, key=kc):
                giu = [p for p in ps if p != doi]
                ung = [x for x in ok if x in CUA_SO and all(cach(x, y) >= g.CACH_2_BAI for y in giu)]
                if ung:
                    x = min(ung, key=lambda x: (sum(dem[(x + i) % 1440] for i in range(-7, 8)), kc(x)))
                    chon = (doi, giu, x); break
            if not chon:
                print(f"  #{pid}: khong tim duoc phut hop le trong khung → bo khoi thi nghiem"); continue
            doi, giu, x = chon
            moi = sorted(giu + [x])
            lich[pid] = (moi, lich[pid][1])   # de nick sau tinh tai dung
            n.update(slot_moi=[g.hhmm(p) for p in moi], slot_doi=g.hhmm(doi), slot_dich=g.hhmm(x), da_doi=False)
        ra.append(n)
    return ra


def ap(d, hoan_tac=False):
    lo1.TEP = TEP   # lo1.ap/ghi_tep ghi vao file lo nay
    cta = nick_cta_dang_ghi()
    viec = [n for n in d["nick"] if n["nhom"] == "thu" and n["da_doi"] == hoan_tac]
    hoan = [n["pid"] for n in viec if n["pid"] in cta]
    if hoan: print(f"Hoan (CTA dang ghi lich): {hoan}")
    tam = [n for n in viec if n["pid"] in cta]
    for n in tam: n["da_doi"] = None      # lo1.ap chi lam nick co da_doi == hoan_tac → tam bo qua
    # lo1.ap dung ten khoa rieng cua no → doi tam ten phien
    goc_giu, goc_tha = khoa_viec.giu, khoa_viec.tha
    khoa_viec.giu = lambda phien, viec, **k: goc_giu(PHIEN, "thi nghiem gio dang nua may", **k)
    khoa_viec.tha = lambda phien, viec=None: goc_tha(PHIEN)
    try: lo1.ap(d, hoan_tac)
    finally:
        khoa_viec.giu, khoa_viec.tha = goc_giu, goc_tha
        for n in tam: n["da_doi"] = hoan_tac
        lo1.ghi_tep(d)


def main():
    if "--tiep" in sys.argv: return ap(lo1.doc(TEP, None))
    if "--hoan-tac" in sys.argv: return ap(lo1.doc(TEP, None), hoan_tac=True)
    if os.path.exists(TEP): sys.exit("Thi nghiem da lap (data/thi_nghiem_gio_nua_0812.json) — dung --tiep hoac --hoan-tac")
    ra = lap()
    thu = [n for n in ra if n["nhom"] == "thu"]
    for n in thu: print(f"  #{n['pid']} ({n['chu_de']}, {n['fl_dau']} fl): {n['slot_cu']} -> {n['slot_moi']}")
    cd = {}
    for n in ra: cd.setdefault(n["chu_de"], [0, 0])[n["nhom"] != "thu"] += 1
    print("Chu de [thu, doi chung]:", cd)
    print(f"Nhom thu {len(thu)} | doi chung {len(ra) - len(thu)} | CTA dang ghi (se hoan): {sorted(nick_cta_dang_ghi() & {n['pid'] for n in thu})}")
    if "--that" not in sys.argv: print("THU — them --that de lam that"); return
    d = {"ten": "gio dang trua My 11-16h ET (23:00-03:59 VN) vs giu nguyen — lo 2, nua may (md5 gio1208b, ban 2)", "bat_dau": dt.date.today().isoformat(),
         "doc_som": NGAY_DOC_SOM, "so_ket_qua": NGAY_SO, "lo_dau": "data/thi_nghiem_gio_0812.json (so 18/12, giu nguyen)",
         "nguoi_duyet": "nguoi dung 08/12 toi: 'Co, mo rong' (mo rong gio dang ra nua may)",
         "cach_so": "view 48h bai doi vs bai cung nick truoc 08/12 va vs nhom doi chung, theo lo ngay; phu: % 0 view, % Trung, +fl/ngay, fl/1k view",
         "hoan_tac": "py -X utf8 scripts/thi_nghiem_gio_nua_0812.py --hoan-tac", "nick": ra}
    lo1.TEP = TEP
    lo1.ghi_tep(d)
    s = tn.doc_so()
    s["thi_nghiem"][TEN] = dict(mo_ta="Giờ đăng trưa Mỹ 11–16h ET (23:00–03:59 VN) cho 1 bài/ngày vs giữ nguyên — lô 2 nửa máy", loai="nhanh",
                                bat_dau=d["bat_dau"], ngay_so=NGAY_SO, so_ngay=12, hieu_ung=0.25,
                                T=[n["pid"] for n in thu], C=[n["pid"] for n in ra if n["nhom"] != "thu"],
                                trang_thai="dang_chay", buoc_ap="ap_nua", tep="data/thi_nghiem_gio_nua_0812.json")
    tn.luu_so(s)
    ap(d)


if __name__ == "__main__":
    main()
