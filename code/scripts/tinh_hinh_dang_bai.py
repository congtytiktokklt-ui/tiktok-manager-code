"""Tình hình đăng bài: 24 giờ qua so với các ngày gần đây. CHỈ ĐỌC profiles.db (mode=ro), không mở profile, không tốn phiên Nord.
Chạy được ở mọi máy (đường dẫn DB lấy qua db_app.py, acc đã bán nhận theo TÊN folder có chữ 'BÁN' + data/da_ban.json).

    python -X utf8 scripts/tinh_hinh_dang_bai.py              # so với 7 ngày trước
    python -X utf8 scripts/tinh_hinh_dang_bai.py --ngay 14    # so với 14 ngày trước

In ra màn hình và ghi data/tinh_hinh_dang_bai_<ddmm_HHMM>.md. Gồm:
  1. Bảng từng ngày (giờ máy): tổng lượt, OK, lỗi, % lỗi, profile có bài OK.
  2. 24 giờ qua so với TRUNG BÌNH mỗi 24 giờ của N ngày trước đó (OK, lỗi, % lỗi) → TĂNG/GIẢM bất thường.
  3. Nhóm lỗi 24 giờ qua so với trung bình N ngày trước (lỗi tải video, hết phiên, proxy Nord, bị cấm đăng...).
  4. Khoảng lặng > 45 phút không có lượt đăng nào trong 24 giờ qua (mất điện / app treo / lịch kẹt).
  5. Profile cần xem: lịch bật mà 48 giờ không có bài OK; >= 2 lượt cuối liền đều lỗi; hết video / còn < 9 video chờ.

"""
import argparse, json, os, re, sys, unicodedata
import datetime as dt
from collections import Counter, defaultdict

if __name__ == "__main__" and hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db_app import ket_noi

DU_AN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NGUONG_LANG = 45      # phút không có lượt đăng nào thì coi là khoảng lặng
IT_VIDEO = 9          # còn ít hơn số này video chờ thì báo sắp hết

NHOM_LOI = [  # (tên nhóm, mẫu) — xét theo thứ tự, khớp mẫu đầu tiên
    ("Lỗi ký web (HTTP 400 thiếu url)", r"(?i)service ký web.*400.*missing\s+['\"]?url"),
    ("Lỗi tải video (YouTube / proxy YouTube / cookie)", r"Không thể tải video|dlsrv|yt-dlp"),
    ("Hết phiên đăng nhập (Login expired)", r"Login expired"),
    ("Acc bị khoá / ban", r"temporarily suspended|banned"),
    ("Bị cấm đăng tạm thời (vi phạm, code 21)", r"Community Guideline|prevented from posting"),
    ("Proxy Nord chặn (407 / aborted)", r"\b407\b|stream has been aborted|Proxy die|Proxy connection ended"),
    ("Mạng / proxy chập chờn (timeout, reset)", r"ETIMEDOUT|ECONNRESET|ECONNABORTED|ENOTFOUND|ECONNREFUSED|socket hang up|ERR_CANCELED|TLS"),
    ("TikTok trả lỗi HTTP", r"HTTP \d+"),
    ("File video mất / render lỗi", r"File local|[Rr]ender"),
]


def nhom_loi(e):
    for ten, mau in NHOM_LOI:
        if re.search(mau, e or ""): return ten
    return "Khác: " + re.sub(r"\s+", " ", (e or "(trống)"))[:60]


def gio(s):
    """'2026-11-24T16:27:49.245Z' → datetime giờ máy."""
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone()


def acc_da_ban(c):
    ban = set()
    f = os.path.join(DU_AN, "data", "da_ban.json")
    if os.path.exists(f): ban |= {int(k) for k in json.load(open(f, encoding="utf-8"))}
    fb = {i for i, n in c.execute("select id, name from folders") if "BÁN" in unicodedata.normalize("NFC", n or "").upper()}
    ban |= {p for p, fo in c.execute("select id, folder_id from profiles") if fo in fb}
    return ban


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ngay", type=int, default=7, help="số ngày trước 24 giờ qua để so (mặc định 7)")
    a = ap.parse_args()
    c = ket_noi()
    bay_gio = dt.datetime.now().astimezone()
    moc24, moc48 = bay_gio - dt.timedelta(hours=24), bay_gio - dt.timedelta(hours=48)
    moc_dau = moc24 - dt.timedelta(days=a.ngay)
    ban = acc_da_ban(c)
    ten = {p: n for p, n in c.execute("select id, name from profiles where deleted_at is null")}
    uid = {}
    for p, ta in c.execute("select id, tiktok_account from profiles where deleted_at is null"):
        try: uid[p] = (json.loads(ta or "{}").get("user") or {}).get("uniqueId") or ""
        except ValueError: uid[p] = ""

    luot = []   # (giờ, pid, ok, lỗi) — bỏ acc đã bán
    moc_sql = (moc_dau - dt.timedelta(days=1)).astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M")
    for p, t, kq, e in c.execute("select profile_id, posted_at, result, coalesce(error,'') from post_history "
                                 "where posted_at >= ? order by posted_at", (moc_sql,)):
        if p in ban: continue
        luot.append((gio(t), p, kq == "success", e))

    out = []
    w = out.append
    w(f"# Tình hình đăng bài — {bay_gio:%d/%m/%Y %H:%M}\n")
    w(f"Đã bỏ {len(ban)} acc đã bán. So 24 giờ qua với trung bình mỗi 24 giờ của {a.ngay} ngày trước đó.\n")

    # 1. Bảng từng ngày (giờ máy)
    w("## 1. Từng ngày\n")
    w("| Ngày | Tổng lượt | OK | Lỗi | % lỗi | Profile có bài OK |")
    w("|---|---:|---:|---:|---:|---:|")
    theo_ngay = defaultdict(lambda: [0, 0, set()])
    for t, p, ok, _ in luot:
        if t < moc_dau.replace(hour=0, minute=0, second=0, microsecond=0): continue
        d = theo_ngay[t.date()]
        d[0 if ok else 1] += 1
        if ok: d[2].add(p)
    for ngay in sorted(theo_ngay):
        o, l, ps = theo_ngay[ngay]
        nhan = f"{ngay:%d/%m}" + (" (hôm nay, chưa hết ngày)" if ngay == bay_gio.date() else "")
        w(f"| {nhan} | {o + l} | {o} | {l} | {100 * l / max(1, o + l):.1f}% | {len(ps)} |")

    # 2. 24 giờ qua so với trung bình
    gan = [x for x in luot if x[0] >= moc24]
    truoc = [x for x in luot if moc_dau <= x[0] < moc24]
    o24, l24 = sum(x[2] for x in gan), sum(not x[2] for x in gan)
    otb, ltb = sum(x[2] for x in truoc) / a.ngay, sum(not x[2] for x in truoc) / a.ngay
    pt24, pttb = 100 * l24 / max(1, o24 + l24), 100 * ltb / max(1, otb + ltb)
    w("\n## 2. 24 giờ qua so với trước đó\n")
    w("| | 24 giờ qua | TB mỗi 24 giờ trước | Chênh |")
    w("|---|---:|---:|---:|")
    w(f"| Bài OK | {o24} | {otb:.0f} | {o24 - otb:+.0f} ({100 * (o24 - otb) / max(1, otb):+.0f}%) |")
    w(f"| Lượt lỗi | {l24} | {ltb:.0f} | {l24 - ltb:+.0f} |")
    w(f"| % lỗi | {pt24:.1f}% | {pttb:.1f}% | {pt24 - pttb:+.1f} điểm |")
    canh = []
    if otb and o24 < 0.85 * otb: canh.append(f"Bài OK GIẢM {100 * (otb - o24) / otb:.0f}% so với trung bình → xem nhóm lỗi + khoảng lặng bên dưới.")
    if pt24 > max(10, 2 * pttb): canh.append(f"% lỗi {pt24:.1f}% cao bất thường (trung bình {pttb:.1f}%).")
    w("\n" + ("\n".join("- ⚠ " + x for x in canh) if canh else "- Bình thường (bài OK không giảm quá 15%, % lỗi không tăng vọt)."))

    # 3. Nhóm lỗi
    n24 = Counter(nhom_loi(x[3]) for x in gan if not x[2])
    ntb = Counter(nhom_loi(x[3]) for x in truoc if not x[2])
    w("\n## 3. Nhóm lỗi\n")
    if not n24 and not ntb: w("Không có lượt lỗi nào.")
    else:
        w("| Nhóm lỗi | 24 giờ qua | TB mỗi 24 giờ trước | Số profile dính (24 giờ) |")
        w("|---|---:|---:|---:|")
        pf_nhom = defaultdict(set)
        for x in gan:
            if not x[2]: pf_nhom[nhom_loi(x[3])].add(x[1])
        for k in sorted(set(n24) | set(ntb), key=lambda k: (-n24[k], -ntb[k])):
            w(f"| {k} | {n24[k]} | {ntb[k] / a.ngay:.1f} | {len(pf_nhom[k])} |")
        # 407 theo acc Nord (proxy_username) trong 24 giờ
        pu = dict(c.execute("select id, coalesce(proxy_username,'') from profiles"))
        nord = Counter(pu.get(x[1], "")[:6] + "…" for x in gan if not x[2] and nhom_loi(x[3]).startswith("Proxy Nord"))
        if nord: w("\nProxy Nord chặn theo acc Nord (6 ký tự đầu của user proxy): " + ", ".join(f"{k} {v}" for k, v in nord.most_common()))

    # 4. Khoảng lặng
    w(f"\n## 4. Khoảng lặng > {NGUONG_LANG} phút (24 giờ qua)\n")
    moc = [moc24] + [x[0] for x in gan] + [bay_gio]
    lang = [(moc[i], moc[i + 1]) for i in range(len(moc) - 1) if (moc[i + 1] - moc[i]).total_seconds() > NGUONG_LANG * 60]
    w("\n".join(f"- {a_:%d/%m %H:%M} → {b_:%d/%m %H:%M} ({(b_ - a_).total_seconds() / 60:.0f} phút)" for a_, b_ in lang)
      if lang else "- Không có (máy đăng đều).")

    # 5. Profile cần xem
    bat = {p for p, en in c.execute("select profile_id, enabled from profile_schedules") if en and p in ten and p not in ban}
    ok_cuoi = {}
    for p, t in c.execute("select profile_id, max(posted_at) from post_history where result='success' group by profile_id"):
        ok_cuoi[p] = gio(t)
    cuoi = defaultdict(list)   # 5 lượt cuối mỗi profile (mới nhất trước)
    for t, p, ok, e in reversed(luot):
        if len(cuoi[p]) < 5: cuoi[p].append((t, ok, e))
    cho = dict(c.execute("select profile_id, count(*) from channel_videos where status='pending' group by profile_id"))

    def nhan(p): return f"#{p} @{uid.get(p) or '?'} ({ten.get(p, '')})"

    w("\n## 5. Profile cần xem (chỉ profile đang BẬT lịch)\n")
    im_tat_ca = sorted(p for p in bat if ok_cuoi.get(p, dt.datetime.min.replace(tzinfo=bay_gio.tzinfo)) < moc48)
    # 17/12: nick 48h khong co LUOT nao (ca OK lan loi) = thuong do moi bat lich, chua toi gio dang dau -> tach rieng, khoi bao dong nham
    co_luot48 = {x[1] for x in luot if x[0] >= moc48}
    chua_toi = [p for p in im_tat_ca if p not in co_luot48]
    im = [p for p in im_tat_ca if p in co_luot48]
    w(f"**Lịch bật mà 48 giờ không có bài OK (có thử mà lỗi): {len(im)}**")
    for p in im:
        e = next((x[2] for x in cuoi[p] if not x[1]), "")
        w(f"- {nhan(p)} — OK cuối: {ok_cuoi[p]:%d/%m %H:%M}" if p in ok_cuoi else f"- {nhan(p)} — chưa từng có bài OK")
        if e: out[-1] += f" — lỗi gần nhất: {nhom_loi(e)}"
    if chua_toi:
        w(f"\n_48 giờ chưa có lượt đăng nào (thường do mới bật lịch, chưa tới giờ đăng đầu — chỉ đáng lo nếu kéo quá 2 ngày): "
          f"{len(chua_toi)} — " + ", ".join(f"#{p}" for p in chua_toi) + "_")
    lien = []
    for p in sorted(bat):
        k = 0
        for _, ok, _e in cuoi[p]:
            if ok: break
            k += 1
        if k >= 2: lien.append((p, k, cuoi[p][0][2]))
    w(f"\n**>= 2 lượt cuối liền đều lỗi: {len(lien)}**")
    for p, k, e in lien: w(f"- {nhan(p)} — {k} lượt liền lỗi — {nhom_loi(e)}")
    het = sorted(p for p in bat if cho.get(p, 0) == 0)
    it = sorted(p for p in bat if 0 < cho.get(p, 0) < IT_VIDEO)
    w(f"\n**Hết video chờ đăng: {len(het)}** " + (", ".join(f"#{p}" for p in het) if het else ""))
    w(f"\n**Còn < {IT_VIDEO} video chờ: {len(it)}** " + (", ".join(f"#{p} ({cho[p]})" for p in it) if it else ""))
    w(f"\n_Lịch đang bật: {len(bat)} profile. Số liệu đọc từ sổ đăng của app (post_history), giờ theo máy._")

    chu = "\n".join(out) + "\n"
    print(chu)
    ra = os.path.join(DU_AN, "data", f"tinh_hinh_dang_bai_{bay_gio:%d%m_%H%M}.md")
    os.makedirs(os.path.dirname(ra), exist_ok=True)
    open(ra, "w", encoding="utf-8").write(chu)
    print("Đã ghi:", ra)


if __name__ == "__main__":
    main()
