"""THEO DOI BAI DAU (06/12/2026) — phan biet 2 gia thuyet ve "2 video dau bi co shadow, video 3 sach" (chi doc, khong dung app):
  (A) KHOI DONG: acc moi bi han che ~18 gio / 2 bai dau KE TU BAI DAU cua tung nick (moi nick het co sau ~cung 1 khoang gio)
  (B) SU KIEN CHUNG: tat ca nick het co cung 1 MOC NGAY GIO tuyet doi (du bat dau luc nao)
Lo 348-397 bat dau gan nhu cung luc nen khong phan biet duoc; lo bat dau khac ngay (467-516, nick moi sau nay) se phan biet.

    py -X utf8 scripts/theo_doi_bai_dau.py          # doc data/luot_xem/*.jsonl, cap nhat data/bai_dau/nick.json + bao_cao.md
Buoi_sang goi sau do_luot_xem. Nick vao danh sach khi: bai dang thanh cong dau tien (post_history) trong 30 ngay qua, video som nhat
khop (<=1 ngay) voi lan dang do, va cua so do (<=30 video) con chua bai dau. Co shadow da gan thi KHONG tu go nen ghi nho tich luy.
"""
import collections, datetime as dt, glob, json, os, statistics, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8")
import db_app

OUT = os.path.join(DA, "data", "bai_dau"); os.makedirs(OUT, exist_ok=True)
KHO = os.path.join(OUT, "nick.json"); BC = os.path.join(OUT, "bao_cao.md")
VN = dt.timezone(dt.timedelta(hours=7))


def tai_kho():
    try: return json.load(open(KHO, encoding="utf-8"))
    except (OSError, ValueError): return {}


def main():
    c = db_app.ket_noi()
    gio_bay = dt.datetime.now(dt.timezone.utc)
    dau = {}
    for p, t in c.execute("select profile_id, min(posted_at) from post_history where result='success' group by profile_id"):
        try: dau[p] = dt.datetime.fromisoformat(t.replace("Z", "+00:00")).timestamp()
        except (ValueError, AttributeError): pass
    kho = tai_kho()
    teps = sorted(glob.glob(os.path.join(DA, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)
    for f in teps:   # tu cu den moi → trang thai moi nhat de len
        moi = {}
        for l in open(f, encoding="utf-8"):
            try: x = json.loads(l)
            except ValueError: continue
            if x.get("ok") or x.get("pid") not in moi: moi[x.get("pid")] = x
        for p, x in moi.items():
            if not x.get("ok") or p not in dau: continue
            if (gio_bay.timestamp() - dau[p]) > 30 * 86400: continue
            vs = x.get("video") or []
            if not vs or len(vs) >= 30: continue
            if abs(min(v["createTime"] for v in vs) - dau[p]) > 86400: continue   # bai som nhat khong khop lan dang dau → khong chac la bai dau
            n = kho.setdefault(str(p), {"dau_ts": dau[p], "video": {}})
            for v in vs:
                if v.get("isDelete"): continue
                n["video"][v["awemeId"]] = [v["createTime"], v.get("shadow") == "yes", v.get("play") or 0]
    json.dump(kho, open(KHO, "w", encoding="utf-8"), ensure_ascii=False)

    # ---- tinh toan ----
    thu = collections.OrderedDict((k, [0, 0]) for k in ["0–1 giờ", "1–12 giờ", "12–24 giờ", "24–36 giờ", "36–48 giờ", "> 48 giờ"])
    theo_ngay = collections.defaultdict(list)   # ngay bat dau (VN) -> [(pid, het_co_sau_gio, het_co_luc_ts)]
    for pid, n in kho.items():
        vs = sorted(n["video"].values())
        if not vs: continue
        t1 = vs[0][0]
        for ct, y, _ in vs:
            h = (ct - t1) / 3600
            k = "0–1 giờ" if h < 1 else "1–12 giờ" if h < 12 else "12–24 giờ" if h < 24 else "24–36 giờ" if h < 36 else "36–48 giờ" if h < 48 else "> 48 giờ"
            thu[k][0] += 1; thu[k][1] += y
        if vs[0][1]:   # bai dau bi co → tim luc sach dau tien sau co cuoi cung
            co_cuoi = max((ct for ct, y, _ in vs if y), default=None)
            sach = [ct for ct, y, _ in vs if not y and ct > co_cuoi]
            if sach:
                theo_ngay[dt.datetime.fromtimestamp(t1, VN).strftime("%d/%m")].append((int(pid), (sach[0] - t1) / 3600, sach[0]))
    w = [f"# Theo dõi bài đầu của nick mới — {dt.datetime.now():%d/%m %H:%M}", "",
         f"Nick theo dõi: {len(kho)} (bài đăng đầu tiên trong 30 ngày qua, còn thấy bài đầu).", "",
         "## Tỷ lệ video bị cờ shadow theo giờ kể từ bài đầu của chính nick", "", "| Giờ kể từ bài đầu | Video | Bị cờ |", "|---|---:|---:|"]
    for k, (n, y) in thu.items(): w.append(f"| {k} | {n} | {f'{100 * y / n:.0f}%' if n else '—'} |")
    w += ["", "## Nick có bài đầu bị cờ: bao giờ có video sạch đầu tiên (sau cờ cuối)?", "",
          "| Ngày bắt đầu | Nick | Sạch sau (giờ) trung vị | Khoảng | Mốc sạch tuyệt đối (giờ VN) |", "|---|---:|---:|---|---|"]
    ket_luan = []
    for ng in sorted(theo_ngay, key=lambda s: s[3:] + s[:2]):
        L = theo_ngay[ng]; hs = [h for _, h, _ in L]; ts = [t for _, _, t in L]
        w.append(f"| {ng} | {len(L)} | {statistics.median(hs):.0f} | {min(hs):.0f}–{max(hs):.0f} | "
                 f"{dt.datetime.fromtimestamp(min(ts), VN):%d/%m %H:%M} → {dt.datetime.fromtimestamp(max(ts), VN):%d/%m %H:%M} |")
        if len(L) >= 8: ket_luan.append((ng, statistics.median(hs), min(ts), max(ts), len(L)))
    w.append("")
    if len(ket_luan) >= 2:
        tv = [k[1] for k in ket_luan]; lech_gio = max(tv) - min(tv)
        mocs = [statistics.median([k[2], k[3]]) for k in ket_luan]; lech_moc = (max(mocs) - min(mocs)) / 3600
        if lech_gio <= 6 and lech_moc > 12: w.append(f"**KẾT LUẬN SƠ BỘ: (A) KHỞI ĐỘNG** — các lô bắt đầu khác ngày đều hết cờ sau ~{statistics.median(tv):.0f} giờ kể từ bài đầu (lệch ≤{lech_gio:.0f}h), còn mốc ngày giờ thì lệch {lech_moc:.0f}h.")
        elif lech_moc <= 6 and lech_gio > 12: w.append(f"**KẾT LUẬN SƠ BỘ: (B) SỰ KIỆN CHUNG** — các lô hết cờ cùng 1 mốc ngày giờ (lệch {lech_moc:.0f}h) dù thời gian từ bài đầu lệch {lech_gio:.0f}h.")
        else: w.append(f"Chưa kết luận: lệch theo giờ-kể-từ-bài-đầu {lech_gio:.0f}h, lệch theo mốc tuyệt đối {lech_moc:.0f}h (cần lệch nhỏ ở 1 kiểu và >12h ở kiểu kia).")
    else:
        w.append("Chưa đủ để kết luận: cần ≥2 lô bắt đầu khác ngày, mỗi lô ≥8 nick có bài đầu bị cờ rồi hết (hiện " + str(len(ket_luan)) + " lô).")
    open(BC, "w", encoding="utf-8").write("\n".join(w) + "\n")
    print("\n".join(w))


if __name__ == "__main__":
    main()
