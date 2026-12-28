# -*- coding: utf-8 -*-
"""THU KENH "NGUOI MY XEM" (28/12/2026, nguoi dung: "lam ca 2 nhung chia ra lam thu nghiem").

T: kenh co binh luan cham >= 7/10 la nguoi My (gemini_youtube.cham_nguoi_my). C: kenh cham duoi 7. Kenh khong du binh luan: khong dua vao ben nao.
Chi nick M2 dang chet view (du dieu kien doi_kenh_tu_dong.danh_sach) → khong dung nick dang len. Hai nick / hai kenh cung chu de thanh 1 cap,
tung dong xu ai T ai C → khac nhau chi con nguoi xem. Them nhom "giu_kenh" boc ngau nhien, khong lam gi: xem lai doi kenh co hon giu khong.
Ke hoach: data/thu_nguoi_my/ke_hoach.json ("duyet": false thi KHONG doi gi). Ket qua: data/thi_nghiem_nguoi_my_2812.json (web tu so).
doi_kenh_tu_dong (10:40, 14:40) goi chay() ke ca khi TAM_DUNG; chung tran 25 nick/ngay.
    py -X utf8 scripts/thu_nguoi_my.py                 # xem
    py -X utf8 scripts/thu_nguoi_my.py lap [--that]    # chia cap (chi doc app)
    py -X utf8 scripts/thu_nguoi_my.py duyet --that    # nguoi dung da gat → cho chay
"""
import datetime as dt, json, math, os, random, re, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
MUC = os.path.join(DA, "data", "thu_nguoi_my")
DIEM, KH = os.path.join(MUC, "diem_kenh.json"), os.path.join(MUC, "ke_hoach.json")
TEP = os.path.join(DA, "data", "thi_nghiem_nguoi_my_2812.json")
MAY, SO_CAP, NGUONG, PHUT = "M2", 50, 7, 70
SO_NGAY = 10     # so sau khi cap cuoi vao duoc 10 ngay


def doc(p, mac=None):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return mac


def ghi(p, d):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def ghep_kenh(kho, diem):
    """→ (cap [(kenh T, kenh C)] cung chu de, view gan nhau; du {(nhom, chu de): [handle]})."""
    theo = {}
    for k in kho:
        d = (diem.get(k["cid"]) or {}).get("diem")
        if d is not None: theo.setdefault(k["chu_de"], {"T": [], "C": []})["T" if d >= NGUONG else "C"].append(k)
    cap, du = [], {}
    lg = lambda k: math.log1p(k.get("trung_vi_chung") or 0)
    for cd, g in theo.items():
        it, nhieu = sorted((g["T"], g["C"]), key=len); con = list(nhieu)
        for a in it:
            if not con: break
            b = min(con, key=lambda x: abs(lg(x) - lg(a))); con.remove(b)
            cap.append((a, b) if it is g["T"] else (b, a))
        du["C" if it is g["T"] else "T", cd] = [k["handle"] for k in con]
    return cap, du


def chia(nick, cap, tranh, so_cap, rd):
    """nick = [{pid, fl, view_tv}], tranh = {pid: {chu de da thu}} → cap nick + kenh. Nick giong nhau dung canh nhau thanh 1 cap."""
    nick = rd.sample(nick, min(len(nick), 2 * so_cap)); nick.sort(key=lambda x: (x["fl"] != 0, x["view_tv"]))
    cap = list(cap); rd.shuffle(cap); ra = []
    for i in range(0, len(nick) - 1, 2):
        a, b = nick[i], nick[i + 1]
        if rd.random() < .5: a, b = b, a
        cam = tranh.get(a["pid"], set()) | tranh.get(b["pid"], set())
        j = next((j for j, c in enumerate(cap) if c[0]["chu_de"] not in cam), None)
        if j is None: continue
        t, c = cap.pop(j)
        ra.append({"chu_de": t["chu_de"], "T": {"pid": a["pid"], "kenh": t["handle"]}, "C": {"pid": b["pid"], "kenh": c["handle"]}})
    rd.shuffle(ra)     # thu tu lam khong theo do te cua nick
    return ra


def lap(that):
    import cum, doi_kenh_1nick as d1, doi_kenh_tu_dong as dk, nick_0fl
    if cum.may_nay()["ma_may"] != MAY: print("Thử nghiệm này chỉ ở", MAY); return
    if (doc(KH) or {}).get("duyet"): print("Đã duyệt, không chia lại"); return
    ds, tep = dk.danh_sach(); bo = set(nick_0fl.ds_de_xuat_bo() or [])
    ds = [x for x in ds if x["pid"] not in bo]
    diem = doc(DIEM, {}); cap, du = ghep_kenh(d1.ung_vien(None), diem)
    tranh = {x["pid"]: {*nick_0fl.chu_de_da_thu(x["pid"]), dk._kenh_hien_tai(x["pid"])[1]} if x["fl"] == 0 else set() for x in ds}
    rd = random.Random(2812); ra = chia(ds, cap, tranh, SO_CAP, rd)
    trong = {c[n]["pid"] for c in ra for n in "TC"}; con = [x["pid"] for x in ds if x["pid"] not in trong]
    giu = sorted(rd.sample(con, min(len(con), len(ra))))
    import collections
    print(f"{len(ds)} nick đủ điều kiện ({tep}) · {len(cap)} cặp kênh ghép được → {len(ra)} cặp nick, giữ kênh để so {len(giu)} nick")
    print("Chủ đề:", collections.Counter(c["chu_de"] for c in ra).most_common())
    print("Kênh:", sorted({(c["T"]["kenh"], c["C"]["kenh"]) for c in ra})[:8])
    if that: ghi(KH, {"lap": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "duyet": False, "cap": ra, "giu_kenh": giu, "du": {f"{n}|{cd}": v for (n, cd), v in du.items()}})
    else: print("THỬ — thêm --that để ghi kế hoạch")


def duyet(that):
    k = doc(KH)
    if not k or not that: print("chưa có kế hoạch" if not k else "THỬ — thêm --that"); return
    k["duyet"] = True; k["duyet_luc"] = f"{dt.datetime.now():%Y-%m-%d %H:%M}"; ghi(KH, k); print("ĐÃ DUYỆT", len(k["cap"]), "cặp")


def ghi_vao(pid, n, kenh, chu_de, giu):
    d = doc(TEP) or {"ten": "Kênh người Mỹ xem (T) so với kênh ít người Mỹ xem (C)", "bat_dau": f"{dt.date.today()}", "so_ket_qua": "", "trang_thai": "dang_chay",
                     "chinh": "fl", "cach_so": "Chính: follow/ngày và tỷ lệ nick tăng từ ngày đổi kênh. Phụ: % bài từ 1.000 xem. Cặp cùng chủ đề, bốc ngẫu nhiên.",
                     "hoan_tac": "không cần: nick đã chết view từ trước", "nguoi_dung": "28/12 'làm cả 2 nhưng chia ra làm thử nghiệm'", "nick": [], "giu_kenh": giu}
    d["nick"].append({"pid": pid, "nhom": n, "vao": f"{dt.date.today()}", "kenh": kenh, "chu_de": chu_de})
    d["so_ket_qua"] = f"{dt.date.today() + dt.timedelta(days=SO_NGAY)}"
    ghi(TEP, d)


def chay(kq_ngay, luu, tran, bat_dau=None):
    """Goi tu doi_kenh_tu_dong. kq_ngay = {pid: ket qua hom nay} (sua tai cho), luu() ghi tep. → so nick vua doi."""
    import cum
    k = doc(KH)
    if cum.may_nay()["ma_may"] != MAY or not k or k.get("duyet") is not True: return 0
    da = {x["pid"] for x in (doc(TEP) or {}).get("nick") or []}
    if doc(TEP) and doc(TEP)["trang_thai"] != "dang_chay": return 0
    import doi_kenh_tu_dong as dk, nick_0fl
    hop = {x["pid"]: x for x in dk.danh_sach()[0]}; diem = {v["handle"].lower(): v for v in doc(DIEM, {}).values()}
    bat_dau = bat_dau or time.time(); n_doi = 0; dung = {c[n]["kenh"].lower() for c in k["cap"] for n in "TC"}
    for c in k["cap"]:
        hai = [(n, c[n]["pid"]) for n in "TC"]
        if c.get("bo") or all(p in da for _, p in hai): continue
        xong = lambda: sum(1 for v in kq_ngay.values() if v.get("xong"))
        if xong() + 2 > tran or time.time() - bat_dau > PHUT * 60: break
        if not any(p in da for _, p in hai) and any(p not in hop for _, p in hai):   # 1 nick da khoi / tat lich → bo ca cap, khong lech nhom
            c["bo"] = f"{dt.date.today()} nick không còn đủ điều kiện"; ghi(KH, k); continue
        for n, p in hai:
            if p in da or str(p) in kq_ngay: continue
            du = [h for h in k["du"].get(f"{n}|{c['chu_de']}", []) if h.lower() not in dung]
            for h in [c[n]["kenh"], *du][:3]:
                cu, cd_cu = dk._kenh_hien_tai(p)
                r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "doi_kenh_1nick.py"), str(p), "--that", "--kenh", h, "--ly-do",
                                    "thử kênh người Mỹ xem 28/12 (người dùng duyệt)"], capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA)
                out = r.stdout + r.stderr; dung.add(h.lower())
                if "Đã ghi sổ" in out: break
            else:
                kq_ngay[str(p)] = {**hop.get(p, {"pid": p}), "xong": False, "ghi_chu": "thử người Mỹ: " + (out.strip().splitlines() or [""])[-1][:140], "luc": f"{dt.datetime.now():%H:%M}"}
                luu(); print(f"#{p} {n}: chưa đổi được", kq_ngay[str(p)]["ghi_chu"]); continue
            bat = bool(re.search(rf"{p} BẬT ok", out)); moi, cd_moi = dk._kenh_hien_tai(p)
            ghi_vao(p, n, h, cd_moi, k["giu_kenh"]); da.add(p); n_doi += 1
            kq_ngay[str(p)] = {**hop.get(p, {"pid": p}), "xong": True, "kenh": h, "bat": bat, "ghi_chu": f"thử người Mỹ xem, nhóm {n}, điểm {diem.get(h.lower(), {}).get('diem')}" + (", khác chủ đề" if cd_moi != cd_cu else ""),
                               **({"khac_chu_de": True} if cd_moi != cd_cu else {}), "luc": f"{dt.datetime.now():%H:%M}"}
            luu(); print(f"#{p}: {kq_ngay[str(p)]}")
            try: nick_0fl.them_doi(p, cu, moi or h, cd_cu, cd_moi, cd_moi != cd_cu, "thử kênh người Mỹ xem 28/12")
            except Exception as loi: print("  không ghi được lịch sử:", loi)
    return n_doi


def xem():
    k, d = doc(KH) or {}, doc(TEP) or {}
    n = d.get("nick") or []
    print(f"duyệt {k.get('duyet')} · {len(k.get('cap') or [])} cặp · bỏ {sum(bool(c.get('bo')) for c in k.get('cap') or [])} · đã vào T {sum(x['nhom'] == 'T' for x in n)} C {sum(x['nhom'] == 'C' for x in n)} · so {d.get('so_ket_qua')}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
    a = sys.argv[1:]; that = "--that" in a
    lap(that) if "lap" in a else duyet(that) if "duyet" in a else xem()
