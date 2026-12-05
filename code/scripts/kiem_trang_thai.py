"""Kiểm trạng thái TOÀN BỘ profile trên máy, chỉ đọc profiles.db (mode=ro): không mở profile, không tốn phiên Nord.
Theo lô: đăng nhập, lịch, hàng đợi video, bài đăng 24 giờ qua, acc Nord, server trùng, luật lịch 16/10
(chung server ≥20 phút, chung thành phố ≥5 phút, ≤6 slot/3 phút), dung lượng thư mục profile.
Dùng: python -X utf8 kiem_trang_thai.py [--khong-do-dia]
Ghi báo cáo: ../data/trang_thai_may_<ddmm_HHMM>.md (và in ra màn hình).
"""
import sys, os, json, sqlite3, shutil, datetime as dt
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding="utf-8")
THU_MUC_APP = os.path.expandvars(r"%APPDATA%\tiktokmanager")
DB = os.path.join(THU_MUC_APP, "profiles.db").replace("\\", "/")
DU_AN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VN = dt.timezone(dt.timedelta(hours=7))
LO = [  # (tên, id từ, id đến) — lô 1, 2 không liền dải, lấy từ dong_lo12.json
    ("Lô 3", 238, 337), ("Lô 4", 338, 437), ("Lô 5", 438, 587), ("Lô 6", 588, 887), ("Lô 7", 888, 987), ("Lô 8", 988, 1088)]

dong12 = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "dong_lo12.json"), encoding="utf-8"))
L1, L2 = {int(k) for k in dong12["lo1"]}, {int(k) for k in dong12["lo2"]}


def lo_cua(pid, folder):
    if pid in L1: return "Lô 1"
    if pid in L2: return "Lô 2"
    for ten, a, b in LO:
        if a <= pid <= b: return ten
    return f"Ngoài lô (folder {folder})"


def uniq(ta):
    try: return (json.loads(ta or "{}").get("user") or {}).get("uniqueId")
    except ValueError: return None


def phut(t): return int(t[:2]) * 60 + int(t[3:5])


def gio_vn(s):
    """'2026-10-17T00:53:18.677Z' → '17/10 07:53' (giờ VN)."""
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(VN).strftime("%d/%m %H:%M")


def kc(a, b): d = abs(a - b) % 1440; return min(d, 1440 - d)


def kich_thuoc(duong):
    tong = 0
    for goc, _, tep in os.walk(duong):
        for f in tep:
            try: tong += os.path.getsize(os.path.join(goc, f))
            except OSError: pass
    return tong


def main():
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    bay_gio = dt.datetime.now(VN)
    moc24 = (bay_gio - dt.timedelta(hours=24)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    acc_nord = {u: l for u, l in c.execute("select username, label from nord_accounts")}
    folder = dict(c.execute("select id, name from folders"))
    ban_do = json.load(open(os.path.join(DU_AN, "data", "nord_thanh_pho_us.json"), encoding="utf-8"))
    tp = {s["hostname"]: city for city, ds in ban_do.items() for s in ds}

    P = {}
    for pid, name, fid, ptype, host, port, user, ta, note, running, udd, pdi in c.execute(
            """select id, name, folder_id, proxy_type, proxy_host, proxy_port, proxy_username, tiktok_account,
               coalesce(note,''), is_running, user_data_dir, profile_dir_id from profiles where deleted_at is null"""):
        P[pid] = dict(name=name, folder=fid, lo=lo_cua(pid, fid), type=ptype or "", host=host or "", port=port,
                      acc=acc_nord.get(user, "khác/không Nord" if host else "không proxy"),
                      at=uniq(ta), note=note, running=running, udd=udd or os.path.join(THU_MUC_APP, "profiles", pdi or "?"))
    xoa = c.execute("select count(*) from profiles where deleted_at is not null").fetchone()[0]
    lich = {pid: dict(bat=bool(en), slot=json.loads(ts or "[]"))
            for pid, en, ts in c.execute("select profile_id, enabled, time_slots from profile_schedules")}
    cho = dict(c.execute("select profile_id, count(*) from channel_videos where status='pending' group by profile_id"))
    bai = defaultdict(list)   # pid -> [(posted_at, result, error)] trong 24 giờ
    for pid, at, res, err in c.execute("select profile_id, posted_at, result, coalesce(error,'') from post_history "
                                       "where posted_at >= ? order by posted_at", (moc24,)):
        bai[pid].append((at, res, err))
    ok_cuoi = dict(c.execute("select profile_id, max(posted_at) from post_history where result='success' group by profile_id"))
    moc48 = (bay_gio - dt.timedelta(hours=48)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    moc_dang = [r[0] for r in c.execute("select posted_at from post_history where posted_at >= ? order by posted_at", (moc48,))]
    c.close()

    out = []
    w = out.append
    w(f"# Trạng thái toàn bộ profile trên máy — {bay_gio:%d/%m/%Y %H:%M}\n")
    w(f"Đọc `profiles.db` (chỉ đọc). **{len(P)} profile đang có**, {xoa} đã xoá. "
      f"Đang mở: {sum(1 for p in P.values() if p['running'])}.\n")
    w("Theo folder: " + ", ".join(f"{folder.get(f, f)} {n}" for f, n in sorted(Counter(p['folder'] for p in P.values()).items())) + "\n")

    # ---- Bảng theo lô
    thu_tu = ["Lô 1", "Lô 2", "Lô 3", "Lô 4", "Lô 5", "Lô 6", "Lô 7", "Lô 8"]
    nhom = defaultdict(list)
    for pid, p in P.items(): nhom[p["lo"]].append(pid)
    ten_lo = [t for t in thu_tu if t in nhom] + sorted(t for t in nhom if t not in thu_tu)
    w("## Theo lô\n")
    cot = sorted({p["acc"] for p in P.values()} & set(acc_nord.values()))   # acc Nord đang có profile
    w("| Lô | ID | Profile | Đăng nhập | Lịch bật | Lịch tắt | Đã đăng nhập, chưa lịch | Bài 24h OK / lỗi | "
      + " / ".join(cot) + " / khác |")
    w("|---|---|---|---|---|---|---|---|---|")
    tong, tong_acc = Counter(), Counter()
    for t in ten_lo:
        ids = sorted(nhom[t])
        dn = [i for i in ids if P[i]["at"]]
        bat = [i for i in ids if lich.get(i, {}).get("bat")]
        tat = [i for i in ids if i in lich and not lich[i]["bat"]]
        chua = [i for i in dn if not lich.get(i, {}).get("bat")]
        ok = sum(1 for i in ids for b in bai[i] if b[1] == "success")
        loi = sum(1 for i in ids for b in bai[i] if b[1] != "success")
        a = Counter(P[i]["acc"] for i in ids)
        khac = len(ids) - sum(a[x] for x in cot)
        w(f"| {t} | {ids[0]}–{ids[-1]} | {len(ids)} | {len(dn)} | {len(bat)} | {len(tat)} | {len(chua)} | {ok} / {loi} | "
          + " / ".join(str(a[x]) for x in cot) + f" / {khac} |")
        tong.update(n=len(ids), dn=len(dn), bat=len(bat), tat=len(tat), chua=len(chua), ok=ok, loi=loi, k=khac)
        tong_acc.update({x: a[x] for x in cot})
    w(f"| **Tổng** | | **{tong['n']}** | **{tong['dn']}** | **{tong['bat']}** | {tong['tat']} | {tong['chua']} | "
      f"{tong['ok']} / {tong['loi']} | " + " / ".join(str(tong_acc[x]) for x in cot) + f" / {tong['k']} |\n")

    w("### Chưa đăng nhập theo lô\n")
    for t in ten_lo:
        ids = [i for i in sorted(nhom[t]) if not P[i]["at"]]
        if ids: w(f"- {t} ({len(ids)}): {rut_gon(ids)}")
    w("\n### Đã đăng nhập nhưng chưa bật lịch\n")
    for t in ten_lo:
        ids = [i for i in sorted(nhom[t]) if P[i]["at"] and not lich.get(i, {}).get("bat")]
        if ids: w(f"- {t} ({len(ids)}): {rut_gon(ids)}")

    # ---- Bất thường về lịch / đăng nhập
    w("\n## Lịch và hàng đợi video\n")
    bat_ids = [i for i, l in lich.items() if l["bat"]]
    ma = [i for i in bat_ids if i not in P]
    w(f"- Lịch bật: **{len(bat_ids)}** ({sum(len(lich[i]['slot']) for i in bat_ids if i in P)} slot/ngày ở profile còn sống).")
    if ma: w(f"- ⚠ Lịch bật nhưng profile đã xoá: {ma}")
    chua_dn = [i for i in bat_ids if i in P and not P[i]["at"]]
    if chua_dn: w(f"- ⚠ Lịch bật nhưng chưa đăng nhập: {chua_dn}")
    het = sorted(i for i in bat_ids if i in P and cho.get(i, 0) == 0)
    sap = sorted((i, cho[i]) for i in bat_ids if i in P and 0 < cho.get(i, 0) < 9)
    w(f"- Lịch bật mà **hết video** (0 chờ): {len(het)} → {het}")
    w(f"- Lịch bật còn < 9 video (dưới 3 ngày): {len(sap)} → " + ", ".join(f"{i} ({n})" for i, n in sap))

    # ---- Bài đăng 24 giờ
    w("\n## Bài đăng 24 giờ qua\n")
    tat_ca = [b for ds in bai.values() for b in ds]
    nok = sum(1 for b in tat_ca if b[1] == "success")
    w(f"- {len(tat_ca)} lượt: **{nok} OK**, {len(tat_ca) - nok} lỗi ({(len(tat_ca) - nok) / max(1, len(tat_ca)):.1%}).")
    nhom_loi = Counter(nhom_loi_cua(b[2]) for b in tat_ca if b[1] != "success")
    for e, n in nhom_loi.most_common(): w(f"  - {e}: {n}")
    loi407 = Counter(P.get(pid, {}).get("acc", "?") for pid, ds in bai.items() for b in ds if "407" in b[2])
    moc60 = (bay_gio - dt.timedelta(minutes=60)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S")
    gan = Counter(P.get(pid, {}).get("acc", "?") for pid, ds in bai.items() for b in ds if "407" in b[2] and b[0] >= moc60)
    if loi407: w(f"- Lỗi 407 trong 24 giờ, theo acc HIỆN TẠI của profile (profile vừa đổi acc thì 407 cũ tính sang acc mới): {dict(loi407)}")
    w(f"- Lỗi 407 trong 60 phút qua: {dict(gan) or 0}")
    lien = []
    for pid, ds in bai.items():
        cuoi = [b for b in ds][-3:]
        if len(cuoi) >= 2 and all(b[1] != "success" for b in cuoi):
            lien.append((pid, len(cuoi), nhom_loi_cua(cuoi[-1][2])))
    w(f"- Profile có ≥2 lượt cuối liền đều lỗi: {len(lien)}" + ("" if not lien else " → " + ", ".join(f"{p} ({n}× {e})" for p, n, e in sorted(lien))))
    im = []
    for i in bat_ids:
        if i not in P: continue
        cuoi = ok_cuoi.get(i)
        if not cuoi or cuoi < moc48: im.append((i, gio_vn(cuoi) if cuoi else "chưa bao giờ"))
    w(f"- Lịch bật nhưng **không có bài OK nào trong 48 giờ**: {len(im)}" + ("" if not im else " → " + ", ".join(f"{i} (OK cuối {t})" for i, t in sorted(im))))
    # app đăng ~28 bài/giờ suốt ngày đêm → khoảng lặng > 45 phút là app/máy dừng
    tu_dt = lambda s: dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    lang = [(a, b) for a, b in zip(moc_dang, moc_dang[1:]) if tu_dt(b) - tu_dt(a) > dt.timedelta(minutes=45)]
    if moc_dang and bay_gio - tu_dt(moc_dang[-1]) > dt.timedelta(minutes=45): lang.append((moc_dang[-1], None))
    w(f"- Khoảng lặng > 45 phút không có lượt đăng nào (48 giờ qua): {len(lang)}"
      + "".join(f"\n  - {gio_vn(a)} → {gio_vn(b) if b else 'bây giờ'}"
                + (f" ({(tu_dt(b) - tu_dt(a)).total_seconds() / 3600:.1f} giờ)" if b else "") for a, b in lang))

    # ---- Proxy / Nord
    w("\n## Proxy Nord\n")
    a_all = Counter(p["acc"] for p in P.values())
    a_bat = Counter(P[i]["acc"] for i in bat_ids if i in P)
    w(f"- Tất cả: " + ", ".join(f"{k} {v}" for k, v in sorted(a_all.items())))
    w(f"- Đang bật lịch: " + ", ".join(f"{k} {v}" for k, v in sorted(a_bat.items())))
    sai = [i for i, p in P.items() if p["acc"].startswith("Acc") and (p["type"] != "https" or str(p["port"]) != "89")]
    if sai: w(f"- ⚠ Nord sai kiểu/cổng (phải https:89): {sai}")
    khong = sorted(i for i, p in P.items() if not p["host"])
    if khong: w(f"- Không có proxy: {rut_gon(khong)}")
    theo_host = defaultdict(list)
    for i, p in P.items():
        if p["host"]: theo_host[p["host"]].append(i)
    trung = {h: sorted(ids) for h, ids in theo_host.items() if len(ids) > 1}
    w(f"- Server dùng chung: {len(trung)} server / {sum(len(v) for v in trung.values())} profile")
    for h, ids in sorted(trung.items(), key=lambda x: x[1]): w(f"  - {h.split('.')[0]} ({tp.get(h, '?')}): {ids}")
    moi = [i for i in nhom.get("Lô 6", []) if len(theo_host[P[i]["host"]]) > 1]
    if "Lô 6" in nhom: w(f"- Lô 6: {len(nhom['Lô 6'])} profile, {len({P[i]['host'] for i in nhom['Lô 6']})} server khác nhau, "
                         f"{len({tp[P[i]['host']] for i in nhom['Lô 6'] if P[i]['host'] in tp})} thành phố "
                         f"(+{sum(1 for i in nhom['Lô 6'] if P[i]['host'] not in tp)} server chưa có trong bản đồ), "
                         f"trùng server với profile khác: {moi or 0}")
    ngoai = sorted(i for i, p in P.items() if p["host"] and p["host"] not in tp)
    w(f"- Thành phố đang dùng: {len({tp.get(p['host']) for p in P.values() if p['host'] in tp})}/55; "
      f"host không có trong bản đồ thành phố US: {len(ngoai)}"
      + (" → " + ", ".join(f"{i} ({P[i]['host'].split('.')[0]})" for i in ngoai) if ngoai else ""))

    # ---- Luật lịch 16/10
    w("\n## Luật lịch 16/10 (lịch đang bật)\n")
    slots = [(phut(t), i) for i in bat_ids if i in P for t in lich[i]["slot"]]
    vp_sv = vp_tp = 0
    vd = []
    for x in range(len(slots)):
        for y in range(x + 1, len(slots)):
            (a, p), (b, q) = slots[x], slots[y]
            if p == q: continue
            d = kc(a, b)
            if P[p]["host"] == P[q]["host"] and d < 20: vp_sv += 1; vd.append(f"chung server {p}-{q} cách {d}′")
            elif tp.get(P[p]["host"]) and tp.get(P[p]["host"]) == tp.get(P[q]["host"]) and d < 5:
                vp_tp += 1; vd.append(f"chung {tp[P[p]['host']]} {p}-{q} cách {d}′")
    dem_phut = Counter(m for m, _ in slots)
    cua_so = max(sum(dem_phut[(m + k) % 1440] for k in range(3)) for m in range(1440)) if slots else 0
    w(f"- {len(slots)} slot/ngày. Vi phạm chung server <20 phút: **{vp_sv}**; chung thành phố <5 phút: **{vp_tp}**; "
      f"nhiều nhất trong 3 phút: **{cua_so}** (luật ≤6).")
    for s in vd[:20]: w(f"  - {s}")

    # ---- Ổ đĩa
    w("\n## Ổ đĩa\n")
    for d in "CDEFGH":
        try: w(f"- Ổ {d}: còn {shutil.disk_usage(d + ':/').free / 2**30:.1f} GB")
        except OSError: pass
    if "--khong-do-dia" not in sys.argv:
        theo_lo = defaultdict(list)
        for i, p in P.items():
            if p["udd"] and os.path.isdir(p["udd"]): theo_lo[p["lo"]].append(kich_thuoc(p["udd"]))
        tong_b = sum(sum(v) for v in theo_lo.values())
        w(f"- Thư mục profile (`%APPDATA%\\tiktokmanager\\profiles`): {sum(len(v) for v in theo_lo.values())} profile còn sống, "
          f"tổng {tong_b / 2**30:.1f} GB")
        for t in ten_lo:
            v = theo_lo.get(t)
            if v: w(f"  - {t}: {len(v)} thư mục, TB {sum(v) / len(v) / 2**20:.0f} MB, lớn nhất {max(v) / 2**20:.0f} MB")
        song = {os.path.normcase(os.path.normpath(p["udd"])) for p in P.values()}
        goc = os.path.join(THU_MUC_APP, "profiles")
        mo_coi = [os.path.join(goc, d) for d in os.listdir(goc)
                  if os.path.isdir(os.path.join(goc, d)) and os.path.normcase(os.path.normpath(os.path.join(goc, d))) not in song]
        w(f"- Thư mục profile không thuộc profile nào còn sống (đã xoá trong app): {len(mo_coi)}, "
          f"{sum(kich_thuoc(d) for d in mo_coi) / 2**30:.2f} GB")
        rt = [os.path.join(THU_MUC_APP, d) for d in os.listdir(THU_MUC_APP) if d.startswith("_render_tmp_")]
        w(f"- Thư mục `_render_tmp_*` của app: {len(rt)}, {sum(kich_thuoc(d) for d in rt) / 2**30:.2f} GB")

    # ---- Note lô
    thieu_note = sorted(i for i, p in P.items() if p["folder"] == 4 and not p["note"].startswith("Lô "))
    w(f"\n## Note lô (folder làm việc chính)\n\n- Thiếu note 'Lô …': {len(thieu_note)}" + (f" → {rut_gon(thieu_note)}" if thieu_note else ""))

    bao_cao = "\n".join(out) + "\n"
    tep = os.path.join(DU_AN, "data", f"trang_thai_may_{bay_gio:%d%m_%H%M}.md")
    open(tep, "w", encoding="utf-8").write(bao_cao)
    print(bao_cao)
    print("Đã ghi", tep)


def nhom_loi_cua(e):
    for khoa, ten in (("Không thể tải video", "Không tải được video (YouTube/proxy YouTube)"), ("407", "Proxy Nord 407"),
                      ("FILE_INPUT_NOT_FOUND", "FILE_INPUT_NOT_FOUND"), ("ECONNRESET", "ECONNRESET (mạng/proxy)"),
                      ("timed out", "Upload timeout"), ("BROWSER_CONNECT", "BROWSER_CONNECT_FAILED"), ("Not connected", "Not connected")):
        if khoa in e: return ten
    return e[:60] or "(trống)"


def rut_gon(ids):
    """[1,2,3,5] → '1–3, 5'"""
    ids, ra, i = sorted(ids), [], 0
    while i < len(ids):
        j = i
        while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1: j += 1
        ra.append(str(ids[i]) if i == j else f"{ids[i]}–{ids[j]}"); i = j + 1
    return ", ".join(ra)


if __name__ == "__main__":
    main()
