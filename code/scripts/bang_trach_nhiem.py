"""BANG TRACH NHIEM — muc tieu + chu + hau qua (09/12, nguoi dung: "luc nao cung phai di len, nhieu acc dung im la bao dong,
lam viec phai co hau qua va muc tieu nhu cong ty lon").

Moi ngay cham 5 chi so theo MUC TIEU trong tai_lieu/cong_ty/07_muc_tieu_trach_nhiem.md, moi chi so co 1 PHONG CHIU TRACH NHIEM.
  🟢 dat muc tieu · 🟡 chua dat nhung tot hon lan cham truoc · 🔴 chua dat va khong tien bo
  HAU QUA: 🔴 2 lan cham lien → them muc "Can ban quyet" tren web (truot_<chi so>) + phong do phien ke PHAI lam ke hoach khac phuc
           truoc moi viec khac (loi dan phong da ghi). 🔴 ca tuan → giam doc CN viet lai quy trinh phong do (sổ quyết định).
NICK DUNG IM (dang >= 7 ngay, lich bat, +0 follower 3 ngay): moi nick phai co HANH DONG trong 48 gio (doi kenh / doi chu de /
  tat lich / vao nick_bao_ve co ly do). Qua 48 gio chua ai dung → "qua han", tinh vao chi so cua Chuyen gia suc khoe nick.

    py -X utf8 scripts/bang_trach_nhiem.py            # cham + in, ghi data/trach_nhiem/<ddmm>.json (khong ghi cho_duyet)
    py -X utf8 scripts/bang_trach_nhiem.py --that     # nhu tren + ghi/xoa muc cho_duyet khi truot 2 lan

Nguon: data/sheet_tt_us/quet_<ddmm>.jsonl (follower), data/luot_xem/<ddmm>.jsonl + diem_<ddmm>.json (view), post_history (loi dang).
Chay sau quet sang + do luot xem (bao cao buoi sang goi). Chi DOC DB.
"""
import collections, datetime as dt, glob, json, os, re, statistics as st, subprocess, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

OUT = os.path.join(DA, "data", "trach_nhiem"); os.makedirs(OUT, exist_ok=True)
DI = os.path.join(OUT, "dung_im.json")          # {pid: {"tu": iso, "kenh": url luc bat dau dung im}}
HOM_NAY = dt.datetime.now()

# Muc tieu (sua o day + ghi lai trong 07_muc_tieu_trach_nhiem.md). huong: "len" = cang cao cang tot, "xuong" = cang thap cang tot
CHI_SO = {
    "fl_ngay":   dict(ten="+Follower/ngày (M1)", chu="Giám đốc điều hành (bao-cao-tuan) + Trưởng ca", muc=1600, huong="len"),
    "fl_nick":   dict(ten="+Follower/nick/ngày (mọi máy, M1 đang ~3,0)", chu="Giám đốc điều hành (bao-cao-tuan) + Trưởng ca", muc=3.0, huong="len"),
    "dung_im":   dict(ten="% nick ≥7 ngày đứng im 3 ngày", chu="Chuyên gia sức khoẻ nick", muc=12.0, huong="xuong"),
    "it_view":   dict(ten="% nick ≥7 ngày dưới 300 view/bài", chu="Phòng Nội dung (nghien-cuu-chu-de)", muc=20.0, huong="xuong"),
    "fl_1k":     dict(ten="Follower / 1.000 view", chu="Phòng Tối ưu tiêu đề & lịch", muc=0.35, huong="len"),
    "loi_dang":  dict(ten="% bài đăng lỗi 24h", chu="Phòng Kỹ thuật", muc=5.0, huong="xuong"),
    "qua_han":   dict(ten="Nick đứng im quá 48h chưa xử lý", chu="Chuyên gia sức khoẻ nick", muc=0, huong="xuong"),
}


MAU_TOI_THIEU = {"fl_nick": 20, "dung_im": 20, "it_view": 20, "fl_1k": 20}   # 10/12: <20 nick truong thanh → khong du de do (6 nick: 4 im = 66.7% la nhieu)
BAI_TOI_THIEU = 50                                              # 10/12: loi_dang can >= 50 bai (M2 chi ~20 bai/ngay: 2 loi = 10%)


NICK_DOC = None   # dat trong cham() = so nick doc duoc follower hom nay


def muc_may(ma, mac_dinh):
    """10/12: muc tieu theo MAY. data/may.json "muc_tieu": {"fl_ngay": 10} dat rieng; may lab (ty_le_test >= 0.5) khong cham
    +Follower/ngay theo moc 1600 cua M1 (khong bao gio dat → do vinh vien, che tin hieu that) → None = chi THEO DOI."""
    try: m = json.load(open(os.path.join(DA, "data", "may.json"), encoding="utf-8"))
    except (OSError, ValueError): return mac_dinh
    mt = m.get("muc_tieu")   # may.json con dung "muc_tieu": "fl"|"view" (so_cum.py) → chi doc khi la bang so
    if isinstance(mt, dict) and mt.get(ma) is not None: return mt[ma]
    if ma == "fl_ngay" and (m.get("ty_le_test") or 0) >= 0.5: return None
    if ma == "fl_ngay" and NICK_DOC is not None and NICK_DOC < 300: return None   # 11/12: moc 1600 la quy mo M1 (~650 nick); may < 300 nick do bang fl_nick
    return mac_dinh


def quet(ngay):
    f = os.path.join(DA, "data", "sheet_tt_us", f"quet_{ngay:%d%m}.jsonl")
    if not os.path.exists(f): return None
    return {x["pid"]: x for x in map(json.loads, open(f, encoding="utf-8")) if x.get("fl") is not None and x["fl"] < 1e6}


def moi_nhat_quet():
    for i in range(0, 4):
        q = quet(HOM_NAY - dt.timedelta(days=i))
        if q: return HOM_NAY - dt.timedelta(days=i), q
    return None, None


def cham():
    c = db_app.ket_noi()
    ngay, q0 = moi_nhat_quet()
    if not q0: return None, "không có file quét follower 4 ngày qua"
    global NICK_DOC; NICK_DOC = len(q0)
    q1, q3 = quet(ngay - dt.timedelta(days=1)), quet(ngay - dt.timedelta(days=3))
    lx = os.path.join(DA, "data", "luot_xem", f"{ngay:%d%m}.jsonl")
    vid = {}
    if os.path.exists(lx):
        for l in open(lx, encoding="utf-8"):
            try: x = json.loads(l)
            except ValueError: continue
            if x.get("ok"): vid[x["pid"]] = x.get("video") or []
    try: diem = json.load(open(os.path.join(DA, "data", "luot_xem", f"diem_{ngay:%d%m}.json"), encoding="utf-8"))["nick"]
    except (OSError, ValueError, KeyError): diem = {}
    first = {r[0]: r[1] for r in c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id")}
    lich = {r[0]: (r[1], r[2]) for r in c.execute("select profile_id, enabled, youtube_url from profile_schedules")}
    # nick truong thanh: bai dau >= 7 ngay, lich bat
    tt = []
    for p, x in q0.items():
        if p not in first or not lich.get(p, (0,))[0]: continue
        if (ngay - dt.datetime.fromisoformat(first[p][:19])).days < 7: continue
        tt.append(p)
    kq, mau, cua_so = {}, {}, {}
    if q1:
        chung = [p for p in q0 if p in q1]
        kq["fl_ngay"] = sum(q0[p]["fl"] - q1[p]["fl"] for p in chung)
        if chung: kq["fl_nick"] = round(kq["fl_ngay"] / len(chung), 2); mau["fl_nick"] = len(chung)
    dung = []
    if q3:
        co3 = [p for p in tt if p in q3]
        dung = [p for p in co3 if q0[p]["fl"] - q3[p]["fl"] <= 0]
        kq["dung_im"] = round(100 * len(dung) / max(1, len(co3)), 1); mau["dung_im"] = len(co3); mau["fl_1k"] = len(co3)
        play = sum(sum(a.get("play", 0) for a in vid.get(p, [])) for p in co3)
        tang = sum(max(0, q0[p]["fl"] - q3[p]["fl"]) for p in co3)
        # xap xi: follower tang 3 ngay / tong view cac video doc duoc (6 video gan nhat ~ 3 ngay bai)
        if play: kq["fl_1k"] = round(1000 * tang / play, 3)
    tv = [diem[str(p)]["view_tv6"] for p in tt if str(p) in diem and diem[str(p)].get("view_tv6") is not None]
    if tv: kq["it_view"] = round(100 * sum(1 for v in tv if v < 300) / len(tv), 1); mau["it_view"] = len(tv)   # trung vi ~740 da tot; van de la nhom it view
    for gio in (24, 72, 168):   # 10/12: it hon BAI_TOI_THIEU bai thi mo rong cua so (24h → 72h → 7 ngay)
        t24 = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=gio)).strftime("%Y-%m-%dT%H:%M")
        r = c.execute("select result from post_history where posted_at >= ?", (t24,)).fetchall()
        if len(r) >= BAI_TOI_THIEU: break
    if r:
        kq["loi_dang"] = round(100 * sum(1 for (x,) in r if x != "success") / len(r), 1)
        mau["loi_dang"] = len(r); cua_so["loi_dang"] = gio
    # SLA 48h nick dung im
    try: di = json.load(open(DI, encoding="utf-8"))
    except (OSError, ValueError): di = {}
    try: bao_ve = json.dumps(json.load(open(os.path.join(DA, "data", "nick_bao_ve.json"), encoding="utf-8")))
    except (OSError, ValueError): bao_ve = ""
    moi, qua_han, da_xu_ly = {}, [], []
    for p in dung:
        k = str(p); cu = di.get(k)
        url = lich.get(p, (0, ""))[1] or ""
        if not cu: moi[k] = {"tu": HOM_NAY.isoformat(timespec="minutes"), "kenh": url}; continue
        if cu.get("kenh") != url: da_xu_ly.append(p); moi[k] = {"tu": HOM_NAY.isoformat(timespec="minutes"), "kenh": url}; continue
        if re.search(r"(?<!\d)%s(?!\d)" % k, bao_ve): moi[k] = cu; continue   # nick bao ve: co ly do giu nguyen
        moi[k] = cu
        if (HOM_NAY - dt.datetime.fromisoformat(cu["tu"])).total_seconds() > 48 * 3600: qua_han.append(p)
    for k, cu in di.items():   # het dung im hoac da tat lich / doi kenh → da xu ly
        if k not in moi: da_xu_ly.append(int(k))
    json.dump(moi, open(DI, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    kq["qua_han"] = len(qua_han)
    chi_tiet = {"ngay_quet": f"{ngay:%d/%m}", "nick_truong_thanh": len(tt), "dung_im": sorted(dung), "qua_han": sorted(qua_han),
                "da_xu_ly_tu_lan_truoc": sorted(set(da_xu_ly)), "mau": mau, "cua_so_gio": cua_so}
    return kq, chi_tiet


def den(ma, gt, truoc, mau=None):
    m = CHI_SO[ma]
    if muc_may(ma, m["muc"]) is None: return "⚪"   # chi theo doi (may lab)
    if mau is not None and mau < (MAU_TOI_THIEU.get(ma) or (BAI_TOI_THIEU if ma == "loi_dang" else 0)) and ma != "loi_dang": return "⚪"   # mau nho
    m = dict(m, muc=muc_may(ma, m["muc"]))
    dat = gt >= m["muc"] if m["huong"] == "len" else gt <= m["muc"]
    if dat: return "🟢"
    if truoc is not None and ((gt > truoc) if m["huong"] == "len" else (gt < truoc)): return "🟡"
    return "🔴"


def main():
    that = "--that" in sys.argv
    kq, ct = cham()
    if kq is None: print("Không chấm được:", ct); return
    cu = sorted(glob.glob(os.path.join(OUT, "[0-9]" * 4 + ".json")), key=os.path.getmtime)
    tep = os.path.join(OUT, f"{HOM_NAY:%d%m}.json")
    truoc = None
    for f in reversed(cu):
        if os.path.abspath(f) != os.path.abspath(tep): truoc = json.load(open(f, encoding="utf-8")); break
    bang, do = [], []
    for ma, gt in kq.items():
        tr = (truoc or {}).get("so", {}).get(ma)
        d = den(ma, gt, tr, ct.get("mau", {}).get(ma))
        chuoi_do = ((truoc or {}).get("chuoi_do", {}).get(ma, 0) + 1) if d == "🔴" else 0
        bang.append({"ma": ma, "gt": gt, "truoc": tr, "den": d, "chuoi_do": chuoi_do})
        if chuoi_do >= 2: do.append(ma)
    luu = {"luc": HOM_NAY.isoformat(timespec="minutes"), "so": kq, "den": {b["ma"]: b["den"] for b in bang},
           "chuoi_do": {b["ma"]: b["chuoi_do"] for b in bang}, "chi_tiet": ct}
    json.dump(luu, open(tep, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"BẢNG TRÁCH NHIỆM {HOM_NAY:%d/%m %H:%M} (quét {ct['ngay_quet']}, {ct['nick_truong_thanh']} nick ≥7 ngày)")
    for b in bang:
        m = CHI_SO[b["ma"]]
        ghi_mau = (f" [mẫu {ct['mau'][b['ma']]}" + (f", cửa sổ {ct['cua_so_gio'][b['ma']]}h" if b["ma"] in ct.get("cua_so_gio", {}) else "") + "]") if b["ma"] in ct.get("mau", {}) else ""
        muc_t = muc_may(b["ma"], m["muc"])
        print(f"  {b['den']} {m['ten']}: {b['gt']}{ghi_mau} (mục tiêu {'chỉ THEO DÕI (máy nhỏ, đo bằng fl/nick)' if muc_t is None else ('≥' if m['huong'] == 'len' else '≤') + str(muc_t)}; lần trước {b['truoc']})"
              f" — chủ: {m['chu']}" + (f" — 🔴 {b['chuoi_do']} lần liền → PHẢI KHẮC PHỤC" if b["chuoi_do"] >= 2 else ""))
    print(f"  Nick đứng im: {len(ct['dung_im'])} · quá hạn 48h: {ct['qua_han'][:20]} · đã xử lý từ lần trước: {len(ct['da_xu_ly_tu_lan_truoc'])}")
    if not that: return
    for ma in CHI_SO:
        ma_cd = f"truot_{ma}"
        # 11/12 nguoi dung duyet gon bo may: BO bao dong "truot chi so → nop file khac phuc" (dot phien AI viet file, khong doi nick).
        # Bang cham van tinh + hien tren web. Bat lai: data/cau_hinh.json "bao_dong_truot": true.
        from cau_hinh import doc as _ch
        if ma in do and _ch().get("bao_dong_truot", False):
            m = CHI_SO[ma]; gt = kq[ma]
            them = f"{m['chu']} trượt chỉ số '{m['ten']}' {luu['chuoi_do'][ma]} lần chấm liền: {gt} (mục tiêu {m['muc']})."
            if ma == "qua_han": them += f" Nick quá hạn: {ct['qua_han'][:15]}"
            # 10/12: trượt = việc của PHÒNG AI (nộp kế hoạch khắc phục, data/trach_nhiem/khac_phuc_<ma>_<ddmm>.md), KHÔNG đẩy người dùng.
            # Chỉ lên "Cần bạn quyết" khi đỏ ≥ 7 lần liền (cả tuần) — lúc đó giám đốc CN viết lại quy trình phòng và cần người dùng chốt.
            lenh = [sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "them", ma_cd, them,
                    "Phòng đó phiên kế phải nộp kế hoạch khắc phục (nguyên nhân + 3 việc + ngày đo lại) trước mọi việc khác; "
                    "trượt cả tuần → giám đốc CN viết lại quy trình phòng.", "--khong-day"]
            if luu["chuoi_do"][ma] < 7: lenh.append("--theo-doi")
            subprocess.run(lenh, cwd=DA)
        else:
            subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "cho_duyet.py"), "xong", ma_cd,
                            f"Hết trượt ({HOM_NAY:%d/%m})", "--khong-day"], cwd=DA, capture_output=True)


if __name__ == "__main__":
    main()
