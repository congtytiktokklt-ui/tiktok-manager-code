"""Chia lại toàn bộ profile cho các acc Nord còn sống (18/10/2026: Acc 1 hết hạn, thêm Acc 4).
Giữ host, chỉ đổi user/pass bằng proxy_set (chỉ ghi DB, không mở phiên Nord). Không in mật khẩu.

Chia đều trong từng nhóm (tình trạng × lô): "bật lịch" / "đăng nhập, chưa lịch" / "chưa đăng nhập" × Lô 1..6 / ngoài lô
→ tải đăng bài chia đều, và lô chưa đăng nhập cũng chia đều (đăng nhập chạy 3 lệnh song song theo acc).
Acc trong BO_ACC (chết) phải dọn hết. Ít lượt đổi nhất: acc đang dư mới phải nhả, chọn rải đều theo id.
Né: profile ĐANG chạy tốt (acc sống) có slot trong [now-20, now+15] phút hoặc đang mở trình duyệt → hoãn, chạy lại sau.
Profile của acc chết thì đổi ngay (để nguyên đằng nào cũng lỗi 407).

Chạy thử:  python -X utf8 chia_lai_acc.py
Làm thật:  python -X utf8 chia_lai_acc.py --that        (sao lưu ../data/sao_luu_chia_lai_acc_<ddmm_HHMM>.json)
Hoàn tác:  python -X utf8 chia_lai_acc.py --hoan-tac <tệp sao lưu>
"""
import sys, os, json, time, sqlite3, datetime as dt
from collections import Counter, defaultdict
sys.stdout.reconfigure(encoding="utf-8"); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp import call
from kiem_trang_thai import lo_cua, uniq

BO_ACC = {6}                 # id nord_accounts đã chết (Acc 1 hết hạn 17/10)
NE_TRUOC, NE_SAU = 20, 15    # phút
DB = __import__("db_app").DB.replace(chr(92), "/")
DU_AN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def doc():
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    acc = {r[0]: dict(id=r[0], nhan=r[1], user=r[2], pw=r[3]) for r in c.execute("select id, label, username, password from nord_accounts")}
    ds = [dict(id=r[0], name=r[1], host=r[2], port=r[3], user=r[4], pw=r[5], ptype=r[6], folder=r[7], dn=bool(uniq(r[8])))
          for r in c.execute("""select id, name, proxy_host, proxy_port, proxy_username, proxy_password, proxy_type, folder_id,
                                tiktok_account from profiles where deleted_at is null and proxy_host<>'' order by id""")]
    lich = {pid: json.loads(ts or "[]") for pid, en, ts in c.execute("select profile_id, enabled, time_slots from profile_schedules") if en}
    c.close()
    theo_user = {a["user"]: a["id"] for a in acc.values()}
    for p in ds: p["acc"] = theo_user.get(p["user"])
    return acc, ds, lich


def sat_gio(slots, bay_gio):
    for s in slots:
        h, m = map(int, s.split(":"))
        for ngay in (-1, 0, 1):
            t = bay_gio.replace(hour=h, minute=m, second=0, microsecond=0) + dt.timedelta(days=ngay)
            if -NE_TRUOC <= (t - bay_gio).total_seconds() / 60 <= NE_SAU: return True
    return False


def rai(ds, n):
    """Chọn n phần tử rải đều theo thứ tự id."""
    return [ds[int((i + 0.5) * len(ds) / n)] for i in range(n)]


def ke_hoach(acc, ds, lich):
    song = sorted(a for a in acc if a not in BO_ACC)
    nhom = defaultdict(list)
    for p in ds:
        tt = "bật lịch" if p["id"] in lich else ("đăng nhập, chưa lịch" if p["dn"] else "chưa đăng nhập")
        nhom[(tt, lo_cua(p["id"], p["folder"]))].append(p)
    tong = Counter()                       # tổng sau chia, để phần dư của mỗi nhóm rơi vào acc đang ít
    doi = []                               # (profile, acc mới)
    for khoa in sorted(nhom, key=lambda k: (-len(nhom[k]), k)):
        ps = nhom[khoa]
        cur = {a: [p for p in ps if p["acc"] == a] for a in song}
        base, du = divmod(len(ps), len(song))
        uu_tien = sorted(song, key=lambda a: (-len(cur[a]), tong[a], a))   # dư cho acc đang giữ nhiều → ít lượt đổi
        dich = {a: base + (1 if a in uu_tien[:du] else 0) for a in song}
        nha = [p for p in ps if p["acc"] not in song]                      # acc chết / lạ: phải đi
        for a in song:
            if len(cur[a]) > dich[a]: nha += rai(cur[a], len(cur[a]) - dich[a])
        thieu = {a: dich[a] - len(cur[a]) for a in song if len(cur[a]) < dich[a]}
        nha.sort(key=lambda p: p["id"])
        for p in nha:                                                       # xoay vòng các acc còn thiếu
            a = max(thieu, key=lambda a: (thieu[a], -a)); thieu[a] -= 1
            if thieu[a] == 0: del thieu[a]
            doi.append((p, a))
        for a in song: tong[a] += dich[a]
        print(f"  {khoa[0]:22} {khoa[1]:20} {len(ps):4} | trước: " +
              " ".join(f"{acc[a]['nhan']} {len(cur[a])}" for a in song) +
              (f" + acc chết {sum(1 for p in ps if p['acc'] not in song)}" if any(p['acc'] not in song for p in ps) else "") +
              " → sau: " + " ".join(f"{dich[a]}" for a in song))
    return song, doi, tong


def main():
    acc, ds, lich = doc()
    if "--hoan-tac" in sys.argv:
        cu = json.load(open(sys.argv[sys.argv.index("--hoan-tac") + 1], encoding="utf-8"))
        items = [{"profile": r["id"], "proxy": f"https://{r['host']}:{r['port']}:{r['user']}:{r['pw']}"} for r in cu]
        for i in range(0, len(items), 10):
            r = call("proxy_set", {"items": items[i:i + 10]})["result"]
            if r.get("isError"): print("LỖI", r); sys.exit(1)
        print(f"Đã hoàn tác {len(items)} profile"); return

    print("Trước:", dict(Counter(acc[p['acc']]['nhan'] if p['acc'] in acc else '?' for p in ds)))
    song, doi, tong = ke_hoach(acc, ds, lich)
    bay_gio = dt.datetime.now()
    mo = call("browser_running", {})["result"]["content"][0]["text"].replace(" ", "")
    lam, hoan = [], []
    for p, a in doi:
        dang_tot = p["acc"] in song
        if dang_tot and (sat_gio(lich.get(p["id"], []), bay_gio) or f'"id":{p["id"]},' in mo or f'"profileId":{p["id"]},' in mo):
            hoan.append(p["id"])
        else:
            lam.append((p, a))
    print(f"Sau khi chia (dự kiến): " + ", ".join(f"{acc[a]['nhan']} {tong[a]}" for a in song))
    print(f"Đổi {len(doi)} profile: làm ngay {len(lam)}, hoãn vì sát giờ đăng/đang mở {len(hoan)} {hoan}")
    print("  từ → tới:", dict(Counter(f"{acc[p['acc']]['nhan'] if p['acc'] in acc else '?'} → {acc[a]['nhan']}" for p, a in lam)))
    sai_kieu = [p["id"] for p, _ in lam if p["ptype"] != "https" or p["port"] != 89]
    if sai_kieu: print("  ! kiểu/cổng không phải https:89:", sai_kieu)
    if "--that" not in sys.argv:
        print("Chạy thử: chưa đổi gì."); return

    tep = os.path.join(DU_AN, "data", f"sao_luu_chia_lai_acc_{bay_gio:%d%m_%H%M}.json")
    json.dump([{k: p[k] for k in ("id", "name", "host", "port", "user", "pw")} for p, _ in lam],
              open(tep, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("Sao lưu:", tep, f"({len(json.load(open(tep, encoding='utf-8')))} profile)")
    for i in range(0, len(lam), 10):
        items = [{"profile": p["id"], "proxy": f"https://{p['host']}:{p['port']}:{acc[a]['user']}:{acc[a]['pw']}"} for p, a in lam[i:i + 10]]
        r = call("proxy_set", {"items": items})["result"]
        if r.get("isError"): print("LỖI proxy_set", str(r)[:300]); sys.exit(1)
        time.sleep(1)
    acc2, ds2, _ = doc()
    moi = {p["id"]: p for p in ds2}
    sai = [p["id"] for p, a in lam if not (moi[p["id"]]["host"] == p["host"] and moi[p["id"]]["port"] == 89
                                           and moi[p["id"]]["ptype"] == "https" and moi[p["id"]]["acc"] == a
                                           and moi[p["id"]]["pw"] == acc[a]["pw"])]
    print(f"Đọc lại DB: {len(lam) - len(sai)}/{len(lam)} đúng (giữ server, đúng user/pass acc mới); sai: {sai or 0}")
    print("Sau:", dict(Counter(acc2[p['acc']]['nhan'] if p['acc'] in acc2 else '?' for p in ds2)))


if __name__ == "__main__":
    main()
