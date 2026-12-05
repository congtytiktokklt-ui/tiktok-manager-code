"""So sanh A/B nuoi profile THEO TUNG LO NGAY — CHI DOC (DB mode=ro). Khong mo profile, khong ghi app.

05/12 viet lai (nguoi dung: "lo test moi ngay 1 khac nen kiem tra theo ngay hom do", "cu soi 9/12 khong sao"):
  - Ban cu dem "bai/nick" — nuoi khong lam doi so bai, nen thuoc do do vo nghia. Gio so: view trung vi, % video 0 view,
    % video bi co bop, follower/ngay, % nick chet/mat dang nhap.
  - LO = ngay dang bai thanh cong DAU TIEN (gio may). A va B chi so voi nhau TRONG CUNG LO (cung tuoi nick, cung dot mua,
    cung tinh hinh loi tai), roi moi gop cac lo (trung binh theo so nick).
  - Moi lo/moi chi so ghi DO TIN: "du" (moi nhom >= 15 nick va >= 30 video), "so bo" (>= 5 nick), "it" (con lai).

Chay: py -X utf8 scripts/ab_nuoi_sanh.py            # in bang
      py -X utf8 scripts/ab_nuoi_sanh.py --json     # them JSON (cho bao cao / web)
A = nuoi, B = khong nuoi (data/ab_nuoi.json).
"""
import collections, glob, json, os, sqlite3, sys, datetime as dt
from statistics import median

DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(DA, "scripts"))
sys.stdout.reconfigure(encoding="utf-8")
DB = __import__("db_app").DB.replace(chr(92), "/")
TEP = os.path.join(DA, "data", "ab_nuoi.json")
TZ = dt.datetime.now().astimezone().tzinfo

if not os.path.exists(TEP):
    print("Chua co data/ab_nuoi.json -> thi nghiem chua bat dau."); raise SystemExit(0)
cfg = json.load(open(TEP, encoding="utf-8"))
NHOM = {int(x): "A" for x in cfg["nhom"]["A"]} | {int(x): "B" for x in cfg["nhom"]["B"]}
c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)


def ngay_vn(iso):
    return dt.datetime.fromisoformat(iso.replace("Z", "+00:00")).astimezone(TZ).date()


# ---- lo = ngay bai OK dau tien
dau = {}
for p, t in c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id"):
    if p in NHOM: dau[p] = ngay_vn(t)
song = {p for (p,) in c.execute("select id from profiles where deleted_at is null")}
bat = {p for (p,) in c.execute("select profile_id from profile_schedules where enabled=1")}
folder = dict(c.execute("select id, folder_id from profiles"))

# ---- view: file do luot xem moi nhat, chi video >= 24h tuoi
f_lx = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)
vid = collections.defaultdict(list)
if f_lx:
    bay = dt.datetime.now().timestamp()
    for l in open(f_lx[-1], encoding="utf-8"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("pid") not in NHOM or not d.get("video"): continue
        vid[d["pid"]] = [v for v in d["video"] if not v.get("isDelete") and bay - (v.get("createTime") or 0) >= 86400]
# ---- follower: 2 file quet moi nhat
f_q = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)
fl = {}
if f_q:
    for l in open(f_q[-1], encoding="utf-8"):
        try: d = json.loads(l)
        except ValueError: continue
        if d.get("fl") is not None: fl[d["pid"]] = d["fl"]
hom_nay = dt.date.today()


def do_tin(na, nb, va, vb):
    if min(na, nb) >= 15 and min(va, vb) >= 30: return "du"
    if min(na, nb) >= 5: return "so bo"
    return "it"


def chi_so(ps):
    vs = [v for p in ps for v in vid.get(p, [])]
    plays = [v.get("play") or 0 for v in vs]
    flp = [fl[p] / max(1, (hom_nay - dau[p]).days) for p in ps if p in fl]
    chet = [p for p in ps if p not in song or folder.get(p) in (3, 4)]
    return {"nick": len(ps), "video": len(vs),
            "view_tv": median(plays) if plays else None,
            "pt_0view": round(100 * sum(1 for x in plays if x == 0) / len(plays), 1) if plays else None,
            "pt_bop": round(100 * sum(1 for v in vs if v.get("shadow") == "yes" or v.get("penaltyFlag")) / len(vs), 1) if vs else None,
            "fl_ngay": round(sum(flp) / len(flp), 2) if flp else None,
            "pt_chet": round(100 * len(chet) / len(ps), 1) if ps else None}


lo = collections.defaultdict(lambda: {"A": [], "B": []})
for p, g in NHOM.items():
    if p in dau: lo[dau[p]][g].append(p)
chua = collections.Counter(g for p, g in NHOM.items() if p not in dau)

bang = []
for ng in sorted(lo):
    a, b = chi_so(lo[ng]["A"]), chi_so(lo[ng]["B"])
    bang.append({"lo": ng.isoformat(), "tuoi_ngay": (hom_nay - ng).days, "A": a, "B": b,
                 "do_tin": do_tin(a["nick"], b["nick"], a["video"], b["video"])})

# ---- gop: trung binh co trong so (so nick nho hon cua 2 nhom trong lo) — chi lo co ca A va B
gop = {}
for k in ("view_tv", "pt_0view", "pt_bop", "fl_ngay", "pt_chet"):
    sa = sb = w = 0
    for r in bang:
        x, y = r["A"][k], r["B"][k]
        if x is None or y is None: continue
        ww = min(r["A"]["nick"], r["B"]["nick"])
        sa += x * ww; sb += y * ww; w += ww
    gop[k] = {"A": round(sa / w, 2) if w else None, "B": round(sb / w, 2) if w else None, "nick_so_duoc": w}
tong_a = sum(r["A"]["nick"] for r in bang); tong_b = sum(r["B"]["nick"] for r in bang)
tong_va = sum(r["A"]["video"] for r in bang); tong_vb = sum(r["B"]["video"] for r in bang)
do_tin_gop = do_tin(tong_a, tong_b, tong_va, tong_vb)

print("=== A/B NUÔI — so theo từng LÔ (ngày đăng bài đầu) ===")
print(f"Nhóm A (nuôi) {sum(1 for g in NHOM.values() if g == 'A')} nick, B (không nuôi) {sum(1 for g in NHOM.values() if g == 'B')} nick; "
      f"chưa đăng bài nào: A {chua['A']}, B {chua['B']} (chưa tính). File view: {os.path.basename(f_lx[-1]) if f_lx else '-'}")
print(f"{'lô':10} {'tuổi':>4} | {'nick A/B':>8} | {'video A/B':>9} | {'view TV A/B':>13} | {'%0view A/B':>11} | {'%bóp A/B':>10} | {'fl/ngày A/B':>11} | độ tin")
f = lambda x: "-" if x is None else (f"{x:g}")
for r in bang:
    A, B = r["A"], r["B"]
    print(f"{r['lo']:10} {r['tuoi_ngay']:>4} | {A['nick']:>3}/{B['nick']:<4} | {A['video']:>4}/{B['video']:<4} | {f(A['view_tv']):>6}/{f(B['view_tv']):<6} | "
          f"{f(A['pt_0view']):>5}/{f(B['pt_0view']):<5} | {f(A['pt_bop']):>4}/{f(B['pt_bop']):<5} | {f(A['fl_ngay']):>5}/{f(B['fl_ngay']):<5} | {r['do_tin']}")
print(f"\nGỘP các lô (trọng số theo số nick so được): " + "; ".join(f"{k} A {v['A']} / B {v['B']}" for k, v in gop.items()))
print(f"ĐỘ TIN TỔNG: {do_tin_gop} (A {tong_a} nick/{tong_va} video, B {tong_b} nick/{tong_vb} video)")
if do_tin_gop == "it":
    print(">> CHƯA kết luận được: mỗi nhóm chưa tới 5 nick đã đăng. Chỉ báo số, ghi 'soi tiếp ngày sau'.")
elif do_tin_gop == "so bo":
    print(">> SƠ BỘ: nêu xu hướng nhưng KHÔNG đổi quy trình; nói rõ cần thêm bao nhiêu nick/ngày.")
if "--json" in sys.argv:
    print("\nJSON:", json.dumps({"lo": bang, "gop": gop, "do_tin": do_tin_gop, "chua_dang": dict(chua)}, ensure_ascii=False))
c.close()
