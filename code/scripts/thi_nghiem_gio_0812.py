"""08/12/2026 THI NGHIEM GIO DANG (nguoi dung: "Co, thu 30 nick"): 12-14h gio My ET = 00:00-02:59 VN.
Thiet ke cua Phong Toi uu (data/toi_uu/0712.md): 30 nick THU (id chan) doi 1 trong 2 gio dang vao 00:00-02:59 VN,
30 nick DOI CHUNG (id le, cung chu de) giu nguyen. Giu so bai/ngay + luat gian cach (xep_gio). So ket qua 18/12.

    py -X utf8 -u scripts/thi_nghiem_gio_0812.py             # THU (khong ghi gi)
    py -X utf8 -u scripts/thi_nghiem_gio_0812.py --that      # chon nhom, ghi data/thi_nghiem_gio_0812.json, doi gio
    py -X utf8 -u scripts/thi_nghiem_gio_0812.py --tiep      # lam not nick bi hoan (sat gio dang) / loi
    py -X utf8 -u scripts/thi_nghiem_gio_0812.py --hoan-tac  # tra gio cu cho nhom thu
"""
import datetime as dt, glob, json, os, sqlite3, sys
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
from db_app import DB
import soi_studio as ss
import xep_gio
import gio_theo_khan_gia as g
import de_xuat_chuyen_nick_0612 as dx
import khoa_viec

TEP = os.path.join(DA, "data", "thi_nghiem_gio_0812.json")
CUA_SO = range(0, 180)   # 00:00-02:59 VN
SO_NHOM, FL_DUOI, NGAY_SO = 30, 50, "2026-12-18"
phut = lambda s: int(s[:2]) * 60 + int(s[3:5])
cach = lambda a, b: min((a - b) % 1440, (b - a) % 1440)


def doc(p, mac):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac


def nick_da_dung():
    """Moi pid nam trong thi nghiem khac / A-B nuoi / da doi gio theo khan gia / dang giam bai / 0 view."""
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
    for f in glob.glob(os.path.join(DA, "data", "thi_nghiem*.json")):
        if os.path.abspath(f) != os.path.abspath(TEP): so_trong(doc(f, {}))
    for f in ("khan_gia/gio_dat.json", "dieu_tiet/trang_thai.json", "0view/trang_thai.json"):
        so_trong(doc(os.path.join(DA, "data", f), {}))
    return ra


def fl_moi_nhat():
    f = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)[-1]
    ra = {}
    for l in open(f, encoding="utf-8"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("code") == 0 and d.get("fl") is not None: ra[d["pid"]] = d["fl"]
    return ra


def lap():
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ban, beta, dung, fl = ss.acc_da_ban(c), ss.acc_beta(c), nick_da_dung(), fl_moi_nhat()
    lich, info = g.rang_buoc(c)
    cd_kenh = dx.chu_de_theo_kenh()
    nhom = {}
    for pid, url, folder in c.execute("select p.id, s.youtube_url, p.folder_id from profiles p join profile_schedules s on s.profile_id=p.id "
                                      "where s.enabled=1 and p.deleted_at is null"):
        if folder != 2 or pid >= 398 or pid in ban or pid in beta or pid in dung: continue
        ps = lich.get(pid, ([], False))[0]
        if len(ps) != 2 or any(x in CUA_SO for x in ps) or fl.get(pid, 10**9) >= FL_DUOI: continue
        cd = cd_kenh.get(dx.khoa_kenh(url), "chua ro")
        nhom.setdefault(cd, ([], []))[pid % 2].append(pid)
    # ghep cap chan (thu) - le (doi chung) cung chu de, xen ke chu de, ghep 2 nick fl gan nhau
    cap = {}
    for cd, (chan, le) in nhom.items():
        chan.sort(key=lambda p: fl[p]); le.sort(key=lambda p: fl[p])
        cap[cd] = list(zip(chan, le))
    print("Cap du dieu kien theo chu de:", {cd: len(v) for cd, v in cap.items() if v})
    BMP = xep_gio.bai_moi_phut()
    ra, so_cap = [], 0
    while so_cap < SO_NHOM and any(cap.values()):
        for cd in sorted(cap, key=lambda k: -len(cap[k])):
            if so_cap >= SO_NHOM or not cap[cd]: continue
            thu, dc = cap[cd].pop(0)
            ps = lich[thu][0]
            ok, dem = g.phut_hop_le(thu, lich, info, BMP)
            chon = None
            # doi bai gan khung nhat, giu bai con lai (cach bai moi >= 5 gio)
            for doi in sorted(ps, key=lambda x: min(cach(x, 0), cach(x, 179))):
                giu = ps[1] if doi == ps[0] else ps[0]
                ung = [x for x in ok if x in CUA_SO and cach(x, giu) >= g.CACH_2_BAI]
                if ung:
                    x = min(ung, key=lambda x: (sum(dem[(x + i) % 1440] for i in range(-7, 8)), abs(x - 90)))
                    chon = (doi, giu, x); break
            if not chon: continue
            doi, giu, x = chon
            cu = [g.hhmm(p) for p in ps]
            moi = [g.hhmm(p) for p in sorted([giu, x])]
            lich[thu] = (sorted([giu, x]), lich[thu][1])
            ra.append({"pid": thu, "nhom": "thu", "cap": so_cap, "chu_de": cd, "fl_dau": fl[thu], "slot_cu": cu, "slot_moi": moi,
                       "slot_doi": g.hhmm(doi), "slot_dich": g.hhmm(x), "da_doi": False})
            ra.append({"pid": dc, "nhom": "doi_chung", "cap": so_cap, "chu_de": cd, "fl_dau": fl[dc], "slot_cu": [g.hhmm(p) for p in lich[dc][0]]})
            so_cap += 1
    return ra


def ghi_tep(d): json.dump(d, open(TEP, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def ap(d, hoan_tac=False):
    viec = [n for n in d["nick"] if n["nhom"] == "thu" and n["da_doi"] == hoan_tac]
    pids = [n["pid"] for n in viec]
    if not khoa_viec.giu("toi-uu-gio-0812", "thi nghiem gio dang", nick=pids): sys.exit(2)
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    xong = hoan = loi = 0
    try:
        for n in viec:
            dich = n["slot_cu"] if hoan_tac else n["slot_moi"]
            truoc = n["slot_moi"] if hoan_tac else n["slot_cu"]
            r = c.execute("select time_slots, enabled from profile_schedules where profile_id=?", (n["pid"],)).fetchone()
            if not r or not r[1] or sorted(json.loads(r[0])) != sorted(truoc):
                print(f"  #{n['pid']}: BO — lich da bi viec khac doi ({r})"); loi += 1; continue
            if ss.sat_gio_dang(truoc, 15) or ss.sat_gio_dang(dich, 15):
                print(f"  #{n['pid']}: hoan (sat gio dang)"); hoan += 1; continue
            ok, doc_lai = g.luu(n["pid"], dich)
            if not ok: print(f"  #{n['pid']}: LOI luu, DB = {doc_lai}"); loi += 1; continue
            n["da_doi"] = not hoan_tac; ghi_tep(d); xong += 1
            print(f"  #{n['pid']}: {truoc} -> {dich}")
    finally:
        khoa_viec.tha("toi-uu-gio-0812")
    print(f"Xong {xong} | hoan {hoan} | loi/bo {loi}")


def main():
    if "--tiep" in sys.argv: return ap(doc(TEP, None))
    if "--hoan-tac" in sys.argv: return ap(doc(TEP, None), hoan_tac=True)
    if os.path.exists(TEP): sys.exit("Thi nghiem da lap (data/thi_nghiem_gio_0812.json) — dung --tiep hoac --hoan-tac")
    ra = lap()
    thu = [n for n in ra if n["nhom"] == "thu"]
    for n in thu: print(f"  #{n['pid']} ({n['chu_de']}, {n['fl_dau']} fl): {n['slot_cu']} -> {n['slot_moi']}")
    print(f"Nhom thu {len(thu)} | doi chung {len(ra) - len(thu)}")
    if "--that" not in sys.argv: print("THU — them --that de lam that"); return
    d = {"ten": "gio dang 12-14h ET (00:00-02:59 VN) vs giu nguyen", "bat_dau": dt.date.today().isoformat(), "so_ket_qua": NGAY_SO,
         "nguoi_duyet": "nguoi dung 08/12: 'Co, thu 30 nick'", "nick": ra}
    ghi_tep(d); ap(d)


if __name__ == "__main__":
    main()
