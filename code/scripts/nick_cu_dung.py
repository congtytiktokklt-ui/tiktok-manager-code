"""NICK CU DUNG — DEM MOI NGAY + LUAT NAO DANG XU LY (21/12/2026, nguoi dung: "nick lau ngay roi ma khong len fl phai co bien phap
xu ly va nghien cuu xem sao nhieu nick len, nhieu nick no view"). Chi doc. Phong Tang truong 15:30 doc dau tien.

Nick cu = video dau >= 14 ngay. Dung = +<= 2 fl trong 7 ngay. Chia nguyen nhan → luat xu ly:
  chua_clip_1k      → doi_kenh_tu_dong (21/12 them dieu kien >= 14 ngay chua clip 1k)
  co_view_khong_fl  → ten_theo_clip.py (A/B 21/12, so 28/12)
  bi_bop            → >= 30% video < 50 view: dieu_tiet / A/B doi kenh 1912
Va kiem luat co CHAY DUOC khong: kho kenh, doi kenh hom qua doi duoc may nick, luot tim kenh dem co xong.
    py -X utf8 scripts/nick_cu_dung.py      → in + data/nghien_cuu/nick_cu_dung_moi_nhat.json
"""
import datetime as dt, glob, json, os, statistics as S, sys, time
SC = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(SC); sys.path.insert(0, SC)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)


def jl(p, mac=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return mac


def doc_jsonl(p):
    d = {}
    for l in open(p, encoding="utf-8"):
        try: r = json.loads(l)
        except ValueError: continue
        d[r.get("pid")] = r
    return d


def main():
    qs = sorted(glob.glob(os.path.join(DA, "data", "sheet_tt_us", "quet_*.jsonl")), key=os.path.getmtime)
    if len(qs) < 8: print("Thiếu tệp quét"); return 1
    b = {p: r["fl"] for p, r in doc_jsonl(qs[-1]).items() if r.get("code") == 0 and r.get("fl") is not None}
    a = {p: r["fl"] for p, r in doc_jsonl(qs[-8]).items() if r.get("code") == 0 and r.get("fl") is not None}
    lx = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)
    hom = dt.date.today().strftime("%d%m")
    if os.path.basename(lx[-1]) == f"{hom}.jsonl" and not os.path.exists(os.path.join(DA, "data", "luot_xem", f"diem_{hom}.json")):
        lx = lx[:-1]   # tep hom nay dang do do
    while lx:   # 21/12: do hong ca may (reader het han, 943/946 nick loi) → lui ve tep gan nhat doc duoc >= 50% nick
        d = doc_jsonl(lx[-1])
        if d and sum(1 for r in d.values() if r.get("ok")) >= 0.5 * len(d): break
        lx = lx[:-1]
    v = {p: [x for x in r.get("video", []) if not x.get("isDelete") and not x.get("isPrivate")]
         for p, r in d.items() if r.get("ok")}
    now = time.time(); nhom = {"chua_clip_1k": [], "co_view_khong_fl": [], "bi_bop": []}; cu = 0; dung = 0; no = 0
    for p, vs in v.items():
        if p not in a or p not in b or len(vs) < 5: continue
        if (now - min(x["createTime"] for x in vs)) / 86400 < 14: continue
        cu += 1; t = b[p] - a[p]
        if t >= 50: no += 1
        if t > 2: continue
        dung += 1; play = [x["play"] for x in vs]
        if sum(1 for x in play if x < 50) / len(play) >= 0.3: nhom["bi_bop"].append(p)
        elif max(play) >= 1000: nhom["co_view_khong_fl"].append(p)
        else: nhom["chua_clip_1k"].append(p)
    # luat co chay duoc khong
    try:
        import kho_kenh; n_kho = kho_kenh.dem(kho_kenh.kho())[0]
    except Exception as loi: n_kho = f"lỗi {loi!r}"[:60]
    hq = (dt.date.today() - dt.timedelta(days=1)).strftime("%d%m")
    dk = {}
    for d in (hq, hom):
        x = jl(os.path.join(DA, "data", "doi_kenh_tu_dong", f"{d}.json"), None)
        if x is not None: dk[d] = {"thu": len(x), "xong": sum(1 for y in x.values() if isinstance(y, dict) and y.get("xong"))}
    lt = jl(os.path.join(DA, "data", "gan_kenh", "lan_tim.json"), {}) or {}
    ra = {"luc": dt.datetime.now().isoformat(timespec="minutes"), "tep_quet": os.path.basename(qs[-1]), "tep_view": os.path.basename(lx[-1]),
          "nick_cu": cu, "dung": dung, "no_50fl_7ngay": no, "theo_nguyen_nhan": {k: len(x) for k, x in nhom.items()},
          "nick": nhom, "kho_kenh": n_kho, "doi_kenh": dk, "tim_kenh_dem": {"bat_dau": lt.get("luc"), "xong": lt.get("xong")}}
    canh = []
    if isinstance(n_kho, int) and n_kho < 60: canh.append(f"kho kênh chỉ còn {n_kho} → luật đổi kênh nghẽn")
    if dk and list(dk.values())[-1]["thu"] >= 5 and list(dk.values())[-1]["xong"] == 0: canh.append("đổi kênh lượt gần nhất đổi 0 nick")
    if not lt.get("xong") or lt["xong"][:10] < (dt.date.today() - dt.timedelta(days=1)).isoformat(): canh.append("lượt tìm kênh đêm qua không xong")
    ra["canh_bao"] = canh
    os.makedirs(os.path.join(DA, "data", "nghien_cuu"), exist_ok=True)
    with open(os.path.join(DA, "data", "nghien_cuu", "nick_cu_dung_moi_nhat.json"), "w", encoding="utf-8") as f:
        json.dump(ra, f, ensure_ascii=False, indent=1)
    print(f"Nick ≥14 ngày: {cu} | đứng (+≤2 fl/7 ngày): {dung} | nổ (+≥50): {no}")
    print("Theo nguyên nhân:", ra["theo_nguyen_nhan"])
    print(f"Kho kênh: {n_kho} | đổi kênh: {dk} | tìm kênh đêm: {ra['tim_kenh_dem']}")
    print("CẢNH BÁO: " + "; ".join(canh) if canh else "Luật xử lý đang chạy được.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
