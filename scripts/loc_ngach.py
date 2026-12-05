# -*- coding: utf-8 -*-
"""LOC NGACH: trong tung chu de lon, soi tung NGACH (= 1 kenh YouTube / 1 nick) de tim ngach XAU.
Ghep: view + bi bop (diem_*.json 3 ngay) + ten kenh/chu de/ngay gan (kenh_youtube.json)
      + loi dang 'loi tai video' (post_history) + video bi go 141 (xoa_tay.json).
Loai nick QUA MOI (gan kenh < 2 ngay -> bai chua du 36 gio, chua danh gia duoc).

Ngach XAU (ly do), chi xet nick du tuoi:
  A. BI BOP NANG: ngay gan nhat co so lieu, co_bop >= 70% so video VA view_max (ca 3 ngay) < 500.
  B. KENH LOI TAI: >=3 loi tai video trong 3 ngay VA >=50% luot dang cua nick la loi tai.
  C. BI GO LAP: >=2 video 141 (xoa_tay).

CHI DOC (khong ghi gi vao app/DB). Ket qua ra data/loc_ngach_<DDMM>.md + .json
Chay: py -3 -X utf8 scripts/loc_ngach.py
"""
import sys, os, json, time, collections, datetime as dt
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import db_app
DA = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DDMM = dt.datetime.now().strftime("%d%m")
HOM_NAY = dt.datetime.now()

def jload(p, mac=None):
    try: return json.load(open(p, encoding="utf-8"))
    except Exception: return mac

# 1) kenh (ngach) + chu de + ngay gan
k = jload(os.path.join(DA, "data", "kenh_youtube.json"), {})
info = {}
for e in k.get("phan_cong", []):
    pid = e.get("profile_id")
    if pid is None: continue
    info[int(pid)] = {"kenh": e.get("kenh") or "?", "ten_kenh": e.get("ten_kenh") or "?",
                      "chu_de": e.get("chu_de") or "chua ro", "sub": e.get("sub"),
                      "ngay_gan": e.get("ngay_gan")}

def tuoi_ngay(pid):
    ng = info.get(pid, {}).get("ngay_gan")
    if not ng: return None
    try: return (HOM_NAY - dt.datetime.fromisoformat(ng)).days
    except Exception: return None

# 2) diem: lay 3 file diem_*.json MOI NHAT (theo gio sua) -> tu cuon ngay
import glob
files = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "diem_*.json")), key=os.path.getmtime)
NGAY = [os.path.basename(f)[5:-5] for f in files[-3:]]   # vd ['2911','3011','0112'], cu -> moi
NGAY_MOI_TRUOC = list(reversed(NGAY))                    # moi -> cu (de tim ngay gan nhat co so lieu)
diem = {}
for ng in NGAY:
    d = jload(os.path.join(DA, "data", "luot_xem", f"diem_{ng}.json"))
    if not d: continue
    for pid, v in d.get("nick", {}).items():
        diem.setdefault(int(pid), {})[ng] = v

# 3) loi dang 3 ngay tu post_history
moc = (HOM_NAY - dt.timedelta(days=3)).isoformat()
c = db_app.ket_noi()
dang = collections.defaultdict(lambda: {"ok": 0, "loi": 0, "loi_tai": 0})
for pid, res, err, pa in c.execute(
        "select profile_id, result, error, posted_at from post_history where posted_at >= ?", (moc,)):
    r = dang[pid]
    if res == "success":
        r["ok"] += 1
    else:
        r["loi"] += 1
        e = (err or "").lower()
        if "tải" in e or "tai video" in e or "download" in e or "yt-dlp" in e or "khong the tai" in e:
            r["loi_tai"] += 1
c.close()

# 4) video 141 bi go (xoa_tay): dict video_id -> {profile_id,...} hoac pid -> [..]
xt = jload(os.path.join(DA, "data", "xoa_tay.json"), {})
go141 = collections.Counter()
if isinstance(xt, dict):
    for key, val in xt.items():
        # thu nhieu dang: val co profile_id, hoac key la pid
        pid = None
        if isinstance(val, dict): pid = val.get("profile_id") or val.get("pid")
        if pid is None:
            try: pid = int(key)
            except Exception: pid = None
        if pid is not None: go141[int(pid)] += (len(val) if isinstance(val, list) else 1)
elif isinstance(xt, list):
    for v in xt:
        if isinstance(v, dict) and v.get("profile_id") is not None: go141[int(v["profile_id"])] += 1

# ---- tong hop tung nick ----
nicks = sorted(set(info) | set(diem))
ket = []
for pid in nicks:
    inf = info.get(pid, {})
    ds = diem.get(pid, {})
    ngay_co = [ng for ng in NGAY if ng in ds]
    view_max = max([ds[ng].get("view_max") or 0 for ng in ngay_co] or [0])
    # ngay gan nhat co so video > 0
    last = None
    for ng in NGAY_MOI_TRUOC:
        if ng in ds and (ds[ng].get("so_video") or 0) > 0 and ds[ng].get("view_tv6") is not None:
            last = ds[ng]; break
    co_bop_last = last.get("co_bop") if last else None
    sv_last = last.get("so_video") if last else None
    view_last = last.get("view_tv6") if last else None
    d = dang.get(pid, {"ok":0,"loi":0,"loi_tai":0})
    tong_dang = d["ok"] + d["loi"]
    tuoi = tuoi_ngay(pid)
    du_tuoi = (tuoi is None) or (tuoi >= 2)   # khong ro ngay -> coi nhu cu

    ly_do = []
    if du_tuoi:
        # A. bi bop nang
        if sv_last and co_bop_last is not None and co_bop_last >= 0.7*sv_last and view_max < 500:
            ly_do.append("bi bop nang")
        # B. kenh loi tai THAT SU (hong): >=3 loi tai VA KHONG dang duoc bai nao (ok=0).
        #    (nick van co bai OK = kenh chay tot, chi dinh bop tai tam thoi -> KHONG tinh)
        if d["loi_tai"] >= 3 and d["ok"] == 0:
            ly_do.append("kenh loi tai (chet)")
        # C. bi go lap
        if go141.get(pid, 0) >= 2:
            ly_do.append("bi go lap")

    # YEU (theo doi, chua den muc bo): du tuoi, khong xau, view cao nhat < 300 VA co >=1 bai bi bop
    yeu = bool(du_tuoi and not ly_do and sv_last and view_max < 300 and (co_bop_last or 0) >= 1)

    ket.append({"pid": pid, "kenh": inf.get("kenh"), "ten_kenh": inf.get("ten_kenh"),
                "chu_de": inf.get("chu_de","chua ro"), "tuoi": tuoi, "du_tuoi": du_tuoi,
                "view_max": view_max, "view_last": view_last, "co_bop_last": co_bop_last,
                "so_video_last": sv_last, "loi_tai_3n": d["loi_tai"], "loi_3n": d["loi"],
                "ok_3n": d["ok"], "go141": go141.get(pid,0), "xau": ly_do, "yeu": yeu})

# ---- bao cao theo chu de ----
theo_cd = collections.defaultdict(list)
for r in ket: theo_cd[r["chu_de"]].append(r)

out = [f"# Lọc ngách theo chủ đề — {HOM_NAY:%d/%m/%Y %H:%M}", "",
       "Ngách = 1 kênh YouTube (1 nick). Chỉ xét nick gắn kênh ≥ 2 ngày. Lý do xấu: bị bóp nặng / kênh lỗi tải / bị gõ lặp.", ""]
tong_xau = 0
for cd in sorted(theo_cd, key=lambda x: -len(theo_cd[x])):
    ds = theo_cd[cd]
    xet = [r for r in ds if r["du_tuoi"]]
    xau = [r for r in ds if r["xau"]]
    yeu = [r for r in ds if r["yeu"]]
    moi = [r for r in ds if not r["du_tuoi"]]
    tong_xau += len(xau)
    out.append(f"## {cd} — {len(ds)} ngách (đánh giá {len(xet)}, quá mới {len(moi)}, **XẤU {len(xau)}**, yếu {len(yeu)})")
    if xau:
        out.append("**Nên bỏ/đổi kênh:**")
        out.append("| pid | kênh | view_max | bóp gần nhất | lỗi tải 3n | gõ141 | tuổi | lý do |")
        out.append("|---|---|---:|---|---:|---:|---:|---|")
        for r in sorted(xau, key=lambda x: (len(x["xau"]), x["view_max"]), reverse=True):
            bop = f"{r['co_bop_last']}/{r['so_video_last']}" if r['so_video_last'] else "-"
            out.append(f"| {r['pid']} | {r['ten_kenh']} ({r['kenh']}) | {r['view_max']} | {bop} | {r['loi_tai_3n']} | {r['go141']} | {r['tuoi']}d | {', '.join(r['xau'])} |")
    if yeu:
        out.append(f"<sub>Yếu (theo dõi): " + ", ".join(f"{r['pid']} {r['ten_kenh']}(bóp {r['co_bop_last']}/{r['so_video_last']}, max {r['view_max']})" for r in sorted(yeu, key=lambda x:x['view_max'])) + "</sub>")
    out.append("")

out.insert(4, f"**TỔNG: {len(ket)} ngách, {sum(1 for r in ket if r['du_tuoi'])} đã đánh giá, {tong_xau} ngách XẤU nên bỏ/đổi, {sum(1 for r in ket if r['yeu'])} ngách yếu theo dõi.**\n")

md = os.path.join(DA, "data", f"loc_ngach_{DDMM}.md")
js = os.path.join(DA, "data", f"loc_ngach_{DDMM}.json")
open(md, "w", encoding="utf-8").write("\n".join(out))
json.dump(ket, open(js, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("\n".join(out))
print(f"\n--> {md}\n--> {js}")
