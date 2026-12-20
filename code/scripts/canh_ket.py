"""CANH NICK KET — tu bao nick bat lich dang KET (20/12/2026, doi danh gia + nguoi dung "lam not").

Vi sao: 18–20/12 11 nick nam tren server Nord DA BI GO (bao "Kiem tra phien: timeout" lien 1–4 ngay) va vai nick ket vi
1 video nguon chet chan dau hang (#952 #944 #356 #200 M1, #195 #747 M2) — khong ai thay vi chi la vai dong trong 160 loi/ngay.
CHI DOC DB app; ghi 1 muc "AI dang theo doi" (cho_duyet) + data/canh_ket/<ddmm>.json. Khong doi server/kenh tu dong:
doi server → `py -X utf8 scripts/chung_server_nord.py --id=<nick>` (THU truoc; >20 nick hoi nguoi dung).

    py -X utf8 scripts/canh_ket.py          # in danh sach
    py -X utf8 scripts/canh_ket.py --ghi    # + ghi cho_duyet / tep ket qua (task hang gio)
"""
import datetime as dt
import json, os, re, sys

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8")
import db_app

LIEN = 3   # so lan loi lien tiep gan nhat
RE_PHIEN = re.compile(r"Kiểm tra phiên|Proxy die|407|tunnel|authorization required", re.I)
RE_TAI = re.compile(r"Không thể tải video", re.I)

c = db_app.ket_noi()
bat = {r[0]: r[1] for r in c.execute(
    "select s.profile_id, coalesce(p.proxy_host,'') from profile_schedules s join profiles p on p.id=s.profile_id "
    "where s.enabled=1 and p.deleted_at is null")}
tu = (dt.datetime.utcnow() - dt.timedelta(days=5)).isoformat()
lich = {}
for pid, kq, loi, vid, luc in c.execute("select profile_id, result, coalesce(error,''), video_id, posted_at from post_history "
                                         "where posted_at > ? order by posted_at desc", (tu,)):
    if pid in bat: lich.setdefault(pid, []).append((kq, loi, vid, luc))

phien, video = [], []
for pid, ds in lich.items():
    gan = ds[:LIEN]
    if len(gan) < LIEN or any(k == "success" for k, *_ in gan): continue
    ok_cuoi = next((l[:16] for k, _, _, l in ds if k == "success"), "chưa từng (5 ngày)")
    if all(RE_PHIEN.search(l) for _, l, _, _ in gan):
        phien.append({"pid": pid, "server": bat[pid], "loi_lien": next((i for i, (k, l, _, _) in enumerate(ds) if k == "success" or not RE_PHIEN.search(l)), len(ds)),
                      "ok_cuoi": ok_cuoi})
    elif all(RE_TAI.search(l) for _, l, _, _ in gan) and len({v for _, _, v, _ in gan}) == 1:
        video.append({"pid": pid, "video": gan[0][2], "ok_cuoi": ok_cuoi})

print(f"Nick bật lịch kẹt lỗi phiên/proxy ≥{LIEN} lượt liền: {len(phien)}")
for x in phien: print(f"  #{x['pid']} {x['server']} — {x['loi_lien']} lượt lỗi liền, OK cuối {x['ok_cuoi']}")
print(f"Nick kẹt 1 video không tải được ≥{LIEN} lượt liền: {len(video)}")
for x in video: print(f"  #{x['pid']} video {x['video']} — OK cuối {x['ok_cuoi']}")

if "--ghi" in sys.argv:
    out = os.path.join(DA, "data", "canh_ket"); os.makedirs(out, exist_ok=True)
    with open(os.path.join(out, f"{dt.datetime.now():%d%m}.json"), "w", encoding="utf-8") as f:
        json.dump({"luc": f"{dt.datetime.now():%Y-%m-%d %H:%M}", "phien": phien, "video": video}, f, ensure_ascii=False, indent=1)
    import cho_duyet as cd
    d = cd.doc()
    for ma, ds, viec, lam in (
            ("canh_ket_server", phien, "nick kẹt lỗi phiên/proxy (nghi server Nord bị gỡ)",
             "THỬ `chung_server_nord.py --id=<nick>` rồi --that (≤20 nick tự làm, >20 hỏi người dùng)"),
            ("canh_ket_video", video, "nick kẹt 1 video nguồn không tải được",
             "dang_bu kích qua video chết / đổi nguồn nếu kênh hết video")):
        if ds:
            d[ma] = {"viec": f"{len(ds)} {viec}: " + " ".join(f"#{x['pid']}" for x in ds[:30]),
                     "de_xuat": lam, "tu_ngay": f"{dt.date.today()}", "loai": "theo_doi"}
        else:
            d.pop(ma, None)   # het ket → tu dong tin
    cd.ghi(d)
    print("đã ghi cho_duyet + data/canh_ket/")
