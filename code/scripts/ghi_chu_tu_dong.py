"""GHI CHU TU DONG (09/12/2026, nguoi dung: "nhieu cai khong co ghi chu, toi chang nam duoc tinh hinh").
Viet vao o GHI CHU cua tung profile trong Tiktok Manager 1 dong tinh hinh, lay tu the suc khoe nick moi nhat
(data/suc_khoe_nick/<ddmm>.json do scripts/suc_khoe_nick.py cham) + hen bat lich. Mo app la thay ngay nick dang the nao.

    py -X utf8 scripts/ghi_chu_tu_dong.py                 # THU: cham lai suc khoe (chi doc), in 10 mau + so nick se doi, KHONG ghi
    py -X utf8 scripts/ghi_chu_tu_dong.py --that          # ghi that (qua scripts/mcp.py profiles_set_note)
    py -X utf8 scripts/ghi_chu_tu_dong.py 304,628 --that  # chi vai profile
    them --khong-cham : dung the suc khoe da co, khong cham lai

Mau ghi chu:  🤖 🟡 Chậm (view thấp) · 2 bài/ngày · @cakesbysharon (nau an) từ 29/11 · 0 fl · view TB 147
              → Đổi kênh — script lo · 09/12 15:50 ‖ <ghi chú tay cũ>
- Phan sau "‖" la GHI TAY (cua nguoi dung / phien truoc) → GIU NGUYEN. Ghi chu cu khong bat dau bang 🤖 = ghi tay het.
  Muon ghi tay them: viet sau dau ‖ trong app, lan cap nhat sau van giu.
- Bo qua acc DA BAN (luat vang 3) va profile trong thung rac. Ghi chu khong doi thi khong ghi lai.
- Nick folder "buff" (follow mua, 28/12): ghi chu rieng 🟣, cham rieng, KHONG vao the suc khoe / so chung.
- Khong bat/tat lich, khong doi gi khac. Log: data/ghi_chu_tu_dong/<ddmm>.jsonl (ghi chu cu → moi, de khoi phuc).
"""
import json, os, sys, glob, subprocess, datetime as dt

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app

DAU = "🤖"
CAT = " ‖ "
OUT = os.path.join(DA, "data", "ghi_chu_tu_dong"); os.makedirs(OUT, exist_ok=True)


def doc_json(p, mac_dinh):
    try: return json.load(open(p, encoding="utf-8"))
    except (OSError, ValueError): return mac_dinh


def the_moi_nhat():
    ds = sorted(glob.glob(os.path.join(DA, "data", "suc_khoe_nick", "[0-9][0-9][0-9][0-9].json")), key=os.path.getmtime)
    if not ds: return {}, ""
    d = doc_json(ds[-1], {})
    return {int(t["pid"]): t for t in d.get("the", [])}, d.get("luc", "")


def hen_bat():
    """{pid: 'dd/mm HH:MM'} hen tu bat lich chua toi/chua bat."""
    kq = {}
    for e in doc_json(os.path.join(DA, "data", "hen_bat_lich.json"), []):
        if e.get("xong"): continue
        da = set(e.get("da_bat", []))
        try: t = dt.datetime.fromisoformat(e["bat_tu"]).strftime("%d/%m %H:%M")
        except Exception: t = str(e.get("bat_tu"))
        for p in e.get("pids", []):
            if p not in da: kq[int(p)] = t
    return kq


def so_fl(n):
    if n is None: return "? fl"
    return f"{n / 1000:.1f}k fl" if n >= 1000 else f"{n} fl"


def tao_dong(t, hen, bay_gio):
    phan = [f"{DAU} {t.get('den') or '⚪'} {t.get('nhan') or t.get('tinh_trang') or '?'}"]
    if t.get("bat"):
        if "bài/ngày" not in (t.get("nhan") or ""): phan.append(f"{t.get('slot') or '?'} bài/ngày")   # nhan da noi so bai (dieu tiet)
    else: phan.append("lịch TẮT" + (f", tự bật {hen}" if hen else ""))
    if t.get("kenh"):
        cd = f" ({t['chu_de']})" if t.get("chu_de") else ""
        phan.append(f"{t['kenh']}{cd}" + (f" từ {t['gan_kenh']}" if t.get("gan_kenh") else ""))
    else:
        phan.append("chưa có kênh")
    if t.get("so_bai"): phan.append(f"{t['so_bai']} bài")
    fl = so_fl(t.get("fl"))
    if t.get("fl_ngay"): fl += f" (+{t['fl_ngay']}/ngày)"
    phan.append(fl)
    if t.get("view_tv") is not None: phan.append(f"view TB {int(t['view_tv'])}")
    if t.get("bao_ve"): phan.append("🛡 bảo vệ")
    ld = (t.get("ly_do") or "").strip()
    if ld and ld != "tắt lịch" and not ld.startswith("hẹn bật"): phan.append(f"lý do: {ld}")   # bo ly do trung voi 'lich TAT'/'tu bat'
    buoc = t.get("buoc") or ""
    if buoc:
        ai = t.get("ai_lo") or ""
        buoc = f"→ {buoc}" + (f" — {ai}" if ai and ai != "—" else "")
        phan.append(buoc)
    phan.append(bay_gio)
    return " · ".join(phan)


def the_buff():
    """{pid: the} nick buff — cham rieng, khong luu tep. Loi → rong (nick do giu ghi chu cu)."""
    try:
        import suc_khoe_nick
        return {int(t["pid"]): t for t in suc_khoe_nick.cham(chi_buff=True)}
    except Exception as e:
        print("  LỖI chấm nick buff:", repr(e)); return {}


def tao_dong_buff(t, bay_gio):
    """Khong in +fl/ngay (nhay theo dot mua) va khong in buoc doi kenh (script tu dong khong dung nick buff)."""
    x = {**t, "den": "🟣", "nhan": "Nick buff", "ly_do": "", "fl_ngay": None, "ai_lo": "",
         "buoc": "Để riêng, không tính vào số chung"}
    return tao_dong(x, None, bay_gio)


def tach_tay(note):
    note = (note or "").strip()
    if not note: return ""
    if note.startswith(DAU):
        return note.split(CAT, 1)[1].strip() if CAT in note else ""
    return note


def main():
    a = sys.argv[1:]
    that = "--that" in a
    chi = {int(x) for s in a if s[:1].isdigit() for x in s.split(",") if x.strip()}
    if "--khong-cham" not in a:
        print("Chấm lại sức khoẻ nick (chỉ đọc)…")
        subprocess.run([sys.executable, "-X", "utf8", os.path.join(S, "suc_khoe_nick.py")], cwd=DA,
                       stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    the, luc = the_moi_nhat()
    if not the: raise SystemExit("Không có thẻ sức khoẻ (data/suc_khoe_nick/<ddmm>.json) → chạy suc_khoe_nick.py trước")
    hen = hen_bat()
    import nick_buff
    buff = nick_buff.ds(); tb = the_buff() if buff else {}
    c = db_app.ket_noi()
    try: da_ban = {int(x) for x in doc_json(os.path.join(DA, "data", "da_ban.json"), [])}
    except Exception: da_ban = set()
    fo = dict(c.execute("select id, name from folders"))
    fban = {i for i, n in fo.items() if "BÁN" in (n or "").upper()}
    bay_gio = dt.datetime.now().strftime("%d/%m %H:%M")
    doi, giu, bo = [], 0, collections_counter()
    for pid, fid, note, ta in c.execute("select id, folder_id, coalesce(note,''), coalesce(tiktok_account,'') from profiles "
                                        "where deleted_at is null order by id"):
        if chi and pid not in chi: continue
        if pid in da_ban or fid in fban: bo["đã bán"] += 1; continue
        t = the.get(pid)
        if pid in buff and ta:
            if pid not in tb: bo["buff chưa chấm được"] += 1; continue
            moi = tao_dong_buff(tb[pid], bay_gio)
        elif t: moi = tao_dong(t, hen.get(pid), bay_gio)
        elif not ta: moi = f"{DAU} ⚫ Profile trống — chưa đăng nhập acc · → chờ acc mới để đăng nhập · {bay_gio}"   # 09/12
        elif fo.get(fid) not in ("Acc đang nuôi", "Acc tắt lịch"):   # 28/12: cau cu hua "lan cham sau" ma khong bao gio cham
            moi = f"{DAU} ❔ Không chấm: thư mục «{fo.get(fid) or 'không có'}» nằm ngoài nhóm đang nuôi · {bay_gio}"
        else: moi = f"{DAU} ❔ Có acc nhưng chưa có thẻ sức khoẻ (chưa chấm) · → lần chấm sau · {bay_gio}"
        tay = tach_tay(note)
        if tay: moi += CAT + tay
        bo_gio = lambda s: s.split(CAT)[0].rsplit(" · ", 1)[0]   # phan tu dong, bo moc gio cuoi
        if note.startswith(DAU) and bo_gio(note) == bo_gio(moi) and tach_tay(note) == tay:
            giu += 1; continue
        doi.append((pid, note, moi))
    print(f"Thẻ sức khoẻ lúc {luc} | sẽ ghi {len(doi)} profile, giữ nguyên {giu}, bỏ {dict(bo)}")
    for pid, cu, moi in doi[:10]:
        print(f"  #{pid}: {moi}" + (f"\n        (cũ: {cu[:120]})" if cu else ""))
    if not that:
        print("(THỬ — chưa ghi gì vào app. Thêm --that để ghi.)"); return
    from mcp import may
    log = open(os.path.join(OUT, dt.datetime.now().strftime("%d%m") + ".jsonl"), "a", encoding="utf-8")
    ok = loi = 0
    for pid, cu, moi in doi:
        try:
            may.json_tool("profiles_set_note", {"profile": pid, "note": moi})
            ok += 1; log.write(json.dumps({"pid": pid, "cu": cu, "moi": moi, "luc": bay_gio}, ensure_ascii=False) + "\n")
        except Exception as e:
            loi += 1; print(f"  LỖI #{pid}: {e}")
    log.close()
    print(f"ĐÃ GHI {ok}/{len(doi)} ghi chú, lỗi {loi}. Log: {log.name}")


def collections_counter():
    import collections
    return collections.Counter()


if __name__ == "__main__":
    main()
