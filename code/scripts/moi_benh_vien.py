"""MOI → BENH VIEN (09/12/2026, nguoi dung: "29 nick tat lich y thu up moi 1 video len xem on chua, chua on thi dua di benh vien").
Nick trong folder "Acc tat lich": dang 1 video MOI (video ke tiep trong hang doi lich cua chinh nick, schedule_trigger — lich van TAT),
>= 24 gio sau do view bai moi (check_post, chi doc). ON = bai moi >= NGUONG_VIEW view va khong co co bop → bao nguoi dung (chua tu bat lich).
CHUA ON → chuyen sang folder "Bệnh viện" (tu tao neu chua co) + ghi vao ghi chu tay (sau '‖') → CHUA ngay (phac do nguoi dung
chon 09/12 "Doi kenh moi"): doi_kenh_1nick (cung chu de, het thi khac chu de) roi BAT lai 1 bai/ngay.

    py -X utf8 -u scripts/moi_benh_vien.py dang            # THU: in nick se dang moi
    py -X utf8 -u scripts/moi_benh_vien.py dang --that     # DANG THAT (cong khai), lan luot, cho ket qua tung nick (post_history)
    py -X utf8 -u scripts/moi_benh_vien.py do              # THU: do view bai moi, in nick nao on / vao benh vien
    py -X utf8 -u scripts/moi_benh_vien.py do --that       # do + chuyen nick chua on sang "Bệnh viện" + chua (doi kenh, 1 bai/ngay)
    py -X utf8 -u scripts/moi_benh_vien.py chua [pid,..] [--that]   # chua tay nick dang o Benh vien (THU: in kenh se chon)

- Bo: acc da ban, nick bi BAN (BO_QUA), nick khong con o folder "Acc tat lich". Gap 407 / Proxy die → DUNG ca luot (luat vang 2).
- Trang thai: data/moi_benh_vien/trang_thai.json (pid → dang_luc, ket_qua, view, ket_luan). Log: data/moi_benh_vien/log.txt
"""
import json, os, re, subprocess, sys, time, datetime as dt

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

OUT = os.path.join(DA, "data", "moi_benh_vien"); os.makedirs(OUT, exist_ok=True)
TT = os.path.join(OUT, "trang_thai.json"); LOG = os.path.join(OUT, "log.txt")
FOLDER_NGUON = "Acc tắt lịch"
FOLDER_BV = "Bệnh viện"
# 09/12: "bệnh viện" thật = 10 điện thoại ở M2 (dien_thoai.py). Chưa duyệt cách đưa nick M1 sang → TẮT tự chuyển folder + đổi kênh,
# chỉ ghi chú "chờ vào viện điện thoại". Bật lại = True khi người dùng chốt.
TU_CHUA_PC = False
BO_QUA = {140: "TikTok báo 'Couldn't find this account' (bị BAN từ 02/12)"}
NGUONG_VIEW = 100          # bai moi >= 100 view sau 24h = thoat 0-view (nick UK chet: 0 view tuyet doi; nick khoe TB ~200+)
CHO_DO_GIO = 24
CHO_KET_QUA_PHUT = 10


def ghi(m):
    m = f"{dt.datetime.now():%d/%m %H:%M} {m}"; print(m)
    open(LOG, "a", encoding="utf-8").write(m + "\n")


def doc(p, md):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return md


def luu(tt): json.dump(tt, open(TT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)


def ds_nick(c):
    fid = c.execute("select id from folders where name=?", (FOLDER_NGUON,)).fetchone()[0]
    da_ban = {int(x) for x in doc(os.path.join(DA, "data", "da_ban.json"), [])}
    return [p for (p,) in c.execute("select id from profiles where deleted_at is null and folder_id=? and coalesce(cookie,'')<>'' order by id", (fid,))
            if p not in da_ban and p not in BO_QUA]


def dang(that):
    from mcp import call
    c = db_app.ket_noi(); tt = doc(TT, {})
    ds = [p for p in ds_nick(c) if str(p) not in tt or tt[str(p)].get("ket_qua") not in ("success",)]
    print(f"Sẽ đăng mồi {len(ds)} nick: {ds} | bỏ: {BO_QUA}")
    if not that: print("(THỬ — chưa đăng. Thêm --that.)"); return
    for i, pid in enumerate(ds, 1):
        luc = dt.datetime.now(dt.timezone.utc).isoformat()
        try: t = json.dumps(call("schedule_trigger", {"profile": pid}, timeout=180), ensure_ascii=False)
        except Exception as e: t = f"loi {e!r}"
        if re.search(r"\b407\b|Proxy die|aborted", t):
            ghi(f"#{pid}: 407/Proxy die khi kích đăng → DỪNG lượt (chờ 15 phút rồi chạy lại 'dang --that')"); return
        kq, loi = "", ""
        for _ in range(CHO_KET_QUA_PHUT * 6):   # cho post_history cua nick co dong moi
            r = db_app.ket_noi().execute("select result, coalesce(error,'') from post_history where profile_id=? and posted_at>=? "
                                         "order by posted_at desc limit 1", (pid, luc[:19])).fetchone()
            if r: kq, loi = r; break
            time.sleep(10)
        tt[str(pid)] = {"dang_luc": luc, "ket_qua": kq or "chua_ro", "loi": loi[:200], "trigger": t[:300]}; luu(tt)
        ghi(f"{i}/{len(ds)} #{pid}: {kq or 'chưa thấy kết quả sau %d phút' % CHO_KET_QUA_PHUT}" + (f" — {loi[:100]}" if loi else ""))
        if re.search(r"\b407\b|Proxy die|aborted", loi):
            ghi("Gặp 407/Proxy die → DỪNG lượt, chờ 15 phút"); return
        time.sleep(20)
    ok = sum(1 for v in tt.values() if v.get("ket_qua") == "success")
    ghi(f"XONG đăng mồi: thành công {ok}/{len(tt)}. Đo view sau {CHO_DO_GIO} giờ: moi_benh_vien.py do --that")


def bai_moi(pid, dang_luc):
    from mcp import call
    t = call("check_post", {"profile": pid, "count": 10}, timeout=90)["result"]["content"][0]["text"]
    if re.search(r"\b407\b|Proxy die|aborted", t): return "407", None
    r = json.loads(t).get("result") or {}
    if not r.get("success"): return "loi: " + t[:120], None
    tat_ca = r.get("awemeList") or []
    import do_luot_xem as dlx   # 07/12: check_post doi khi tra MOI video play=0 like=0 = DOC LOI → khong ket luan, do lai sau
    if dlx.doc_sai(tat_ca, dlx.view_da_tung_doc()): return "đọc lỗi (mọi video 0 view, trước đó có view) → đo lại lượt sau", None
    moc = dt.datetime.fromisoformat(dang_luc).timestamp() - 300
    moi = [v for v in tat_ca if (v.get("createTime") or 0) >= moc]
    return "ok", (max(moi, key=lambda v: v.get("createTime") or 0) if moi else None)


def ghi_chu_tay(may, c, pid, dong):
    """Them 1 dong vao phan GHI TAY (sau '‖') cua ghi chu — ghi_chu_tu_dong.py giu nguyen phan nay."""
    note = (c.execute("select coalesce(note,'') from profiles where id=?", (pid,)).fetchone() or [""])[0]
    if note.startswith("🤖"):
        tu, _, tay = note.partition(" ‖ ")
        note = tu + " ‖ " + (tay + " | " if tay else "") + dong
    else:
        note = (note + " | " if note else "") + dong
    may.json_tool("profiles_set_note", {"profile": pid, "note": note})


def do(that):
    from mcp import call, may
    tt = doc(TT, {}); c = db_app.ket_noi(); bay_gio = time.time()
    on, bv, chua = [], [], []
    for p, v in sorted(tt.items(), key=lambda x: int(x[0])):
        pid = int(p)
        if v.get("ket_luan"): continue
        if v.get("ket_qua") != "success":
            bv.append((pid, f"đăng mồi KHÔNG thành công ({v.get('loi') or v.get('ket_qua')})")); continue
        if bay_gio - dt.datetime.fromisoformat(v["dang_luc"]).timestamp() < CHO_DO_GIO * 3600:
            chua.append(pid); continue
        tr, vid = bai_moi(pid, v["dang_luc"])
        if tr == "407": ghi("check_post gặp 407 → DỪNG đo, chờ 15 phút"); break
        if tr != "ok": chua.append(pid); v["loi_do"] = tr; continue
        if not vid: bv.append((pid, "không thấy bài mồi trên trang (bị gỡ/ẩn?)")); continue
        view = vid.get("play") or 0; v["view"] = view; v["shadow"] = vid.get("shadow")
        if view >= NGUONG_VIEW and not vid.get("shadow"): on.append((pid, view))
        else: bv.append((pid, f"bài mồi {view} view" + (f", cờ {vid.get('shadowReason') or 'bóp'}" if vid.get("shadow") else "")))
        time.sleep(3)
    print(f"ỔN ({len(on)}): {on}\nĐƯA BỆNH VIỆN ({len(bv)}): {bv}\nChưa đủ {CHO_DO_GIO}h / chưa đo được: {chua}")
    if not that: print("(THỬ — chưa chuyển folder. Thêm --that.)"); return
    hom = dt.datetime.now().strftime("%d/%m")
    if bv and not TU_CHUA_PC:
        for p, ly in bv:
            tt[str(p)]["ket_luan"] = "cho_vien_dt"; tt[str(p)]["ly_do"] = ly
            ghi_chu_tay(may, c, p, f"Mồi {hom}: {ly} → CHỜ vào viện (điện thoại M2), lịch vẫn tắt")
        ghi(f"CHỜ vào viện điện thoại {len(bv)} nick (không chuyển folder/đổi kênh): {[p for p, _ in bv]}")
        bv = []
    if bv:
        f = c.execute("select id from folders where name=?", (FOLDER_BV,)).fetchone()
        if not f:
            may.json_tool("folders_create", {"name": FOLDER_BV})
            f = db_app.ket_noi().execute("select id from folders where name=?", (FOLDER_BV,)).fetchone()
        may.json_tool("profiles_move_folder", {"profiles": [p for p, _ in bv], "folderId": f[0]})
        for p, ly in bv:
            tt[str(p)]["ket_luan"] = "benh_vien"; tt[str(p)]["ly_do"] = ly
            ghi_chu_tay(may, c, p, f"Mồi {hom}: {ly} → Bệnh viện")
        ghi(f"Chuyển {len(bv)} nick sang '{FOLDER_BV}': {[p for p, _ in bv]}")
    if bv: chua([p for p, _ in bv], True)
    for p, view in on:
        tt[str(p)]["ket_luan"] = "on"
        ghi_chu_tay(may, c, p, f"Mồi {hom}: {view} view → ỔN, chờ người dùng cho bật lịch")
    if on: ghi(f"ỔN {len(on)} nick (chưa bật lịch, chờ người dùng): {on}")
    luu(tt)


def chua(pids, that):
    """09/12 nguoi dung chon phac do 'Doi kenh moi': nick o Benh vien → doi_kenh_1nick (cung chu de, het thi khac chu de;
    kenh Shorts da duyet, >= 30 Shorts that, nap + thu tai roi tu BAT) → ep 1 khung gio = 1 bai/ngay. Nick da chua thi bo qua."""
    from mcp import may
    from ap_dung_2110 import KHOA
    tt = doc(TT, {}); c = db_app.ket_noi(); hom = dt.datetime.now().strftime("%d/%m")
    fbv = c.execute("select id from folders where name=?", (FOLDER_BV,)).fetchone()
    for pid in pids:
        v = tt.setdefault(str(pid), {})
        if v.get("chua", {}).get("xong"): continue
        if not fbv or c.execute("select folder_id from profiles where id=?", (pid,)).fetchone()[0] != fbv[0]:
            print(f"#{pid}: không ở folder '{FOLDER_BV}' → bỏ"); continue
        if not that:
            r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "doi_kenh_1nick.py"), str(pid)], capture_output=True,
                               text=True, encoding="utf-8", errors="replace", cwd=DA)
            print(f"#{pid} THỬ: " + " | ".join(l.strip() for l in (r.stdout + r.stderr).splitlines() if "→ chọn" in l or "Hết kênh" in l or "Không có" in l or "⚠" in l)); continue
        ly = f"bệnh viện {hom}: {v.get('ly_do') or 'mồi chưa ổn'}"
        kq = {"xong": False}
        for them in ([], ["--khac-chu-de"]):
            r = subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "doi_kenh_1nick.py"), str(pid), "--that", "--ly-do", ly, *them],
                               capture_output=True, text=True, encoding="utf-8", errors="replace", cwd=DA)
            out = r.stdout + r.stderr
            if "Đã ghi sổ" in out:
                kq = {"xong": False, "kenh": (re.findall(r"→ chọn (\S+)", out) or [""])[-1], "khac_chu_de": bool(them),
                      "bat": bool(re.search(rf"{pid} BẬT ok", out)), "canh": (re.findall(r"⚠ (.*)", out) or [""])[-1].strip()}
                break
            if not ("Hết kênh" in out or "Không có kênh" in out): kq["loi"] = (out.strip().splitlines() or [""])[-1][:160]; break
        else:
            kq["loi"] = "không còn kênh đủ 30 Shorts"
        if kq.get("bat"):   # ep 1 bai/ngay: giu khung gio dau
            cf = may.json_tool("schedule_get", {"profile": pid})["config"]
            if len(cf.get("timeSlots") or []) > 1:
                cf["timeSlots"] = cf["timeSlots"][:1]
                may.json_tool("schedule_save", {"profile": pid, "enabled": True, **{k: cf[k] for k in KHOA}})
            g = may.json_tool("schedule_get", {"profile": pid})["config"]
            kq["gio"] = g.get("timeSlots"); kq["xong"] = bool(g.get("enabled")) and len(g.get("timeSlots") or []) == 1
        v["chua"] = kq; luu(tt)
        if kq.get("xong"): dong = f"Chữa {hom}: đổi kênh {kq['kenh']}, 1 bài/ngày {kq['gio'][0]}"
        elif kq.get("kenh"): dong = f"Chữa {hom}: đã đổi kênh {kq['kenh']} nhưng lịch để TẮT ({kq.get('canh') or '?'}) — cần xem"
        else: dong = f"Chữa {hom}: CHƯA đổi được kênh ({kq.get('loi')}) — cần xem"
        ghi_chu_tay(may, db_app.ket_noi(), pid, dong)
        ghi(f"#{pid}: {dong}")


if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "dang": dang("--that" in a)
    elif a and a[0] == "do": do("--that" in a)
    elif a and a[0] == "chua":   # chua tay: moi_benh_vien.py chua [pid,pid] [--that]  (mac dinh: moi nick dang o Benh vien)
        c = db_app.ket_noi(); f = c.execute("select id from folders where name=?", (FOLDER_BV,)).fetchone()
        ds = [int(x) for s in a[1:] if s[:1].isdigit() for x in s.split(",")] or \
             ([p for (p,) in c.execute("select id from profiles where deleted_at is null and folder_id=?", (f[0],))] if f else [])
        chua(ds, "--that" in a)
    else: print(__doc__)
