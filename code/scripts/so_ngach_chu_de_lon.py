"""SO KET QUA thi nghiem CHU DE LON -> NGACH NHO (07/12/2026). CHI DOC.
Nen: scripts/phan_ngach_noi_dung.py (phan ngach theo tieu de that) + chu_de_lon.phan_loai (dung chung voi luc chon kenh).

    py -X utf8 scripts/so_ngach_chu_de_lon.py            # so nick da du 7 ngay dang (data/thi_nghiem_chu_de_lon_0712.json)
    py -X utf8 scripts/so_ngach_chu_de_lon.py --ngay 5   # doi so ngay toi thieu (xem som, KHONG ket luan)

Cach tinh (luat_bao_cao muc 5: trung vi, khong TB; so trong cung lo; >= 3 nick moi ngach):
  - Moi nick: tinh tu NGAY DANG BAI DAU (khong phai ngay gan kenh — nick hen bat 2 ngay), cua so `so_ngay_do` ngay (7).
      view = TRUNG VI luot xem cac bai trong cua so da >= 24 gio tuoi (kho_video.jsonl)
      fl   = +follower/ngay trong cua so (quet follower data/sheet_tt_us/quet_*.jsonl)
  - Chuan hoa TRONG CUNG LO (lo = ngay gan kenh): chi_so = gia tri nick / trung vi ca lo thi nghiem cung ngay gan
    (lo nao < 4 nick thi gop voi lo ke ben trong 3 ngay). => khu nhieu do ngay/thuat toan TikTok thay doi.
  - Ngach that = phan_loai(tieu de video DA DANG) — lech ke hoach thi dung ngach that va ghi ra.
  - Bo nick: dang tieu de KHONG tieng Anh (kenh doi ngon ngu), chua du ngay, chua co quet follower.
  - Ngach (>= 3 nick): THANG neu trung vi chi_so fl VA view > trung vi chu de me (>= 1.0); THUA neu ca 2 < chu de me.
Ra: data/nghien_cuu/so_ngach_chu_de_lon_<ddmm>.md / .json
"""
import collections, datetime as dt, glob, json, os, statistics as st, sys
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8")
import chu_de_lon, thi_nghiem_chu_de_lon as tn

DD = dt.datetime.now().strftime("%d%m")
med = lambda v: st.median(v) if v else None


def quet_fl():
    """pid -> [(luc, fl)] tu moi lan quet follower (giong fl_don_bay.quet)."""
    ra = collections.defaultdict(list)
    for f in glob.glob(os.path.join(DA, "data/sheet_tt_us/quet_*.jsonl")):
        for l in open(f, encoding="utf-8"):
            try: r = json.loads(l)
            except ValueError: continue
            if r.get("code") == 0 and r.get("fl") is not None and r.get("luc"):
                luc = dt.datetime.fromisoformat(r["luc"].replace("Z", "+00:00")).replace(tzinfo=None) + dt.timedelta(hours=7)
                ra[r["pid"]].append((luc, r["fl"]))
    import nick_buff
    return nick_buff.bo({p: sorted(v) for p, v in ra.items()})   # 26/12: follow mua khong tinh


def video(pids):
    ra = collections.defaultdict(list)
    for l in open(os.path.join(DA, "data/kho_video/kho_video.jsonl"), encoding="utf-8"):
        try: r = json.loads(l)
        except ValueError: continue
        if r.get("pid") in pids: ra[r["pid"]].append(r)
    return ra


def do_nick(x, V, Q, so_ngay):
    """-> dict ket qua 1 nick, hoac {'bo': ly do}."""
    vs = sorted((r for r in V.get(x["pid"], []) if (r.get("ngay") or "") >= x["ngay_gan"]), key=lambda r: r.get("tao") or "")
    if not vs: return {"bo": "chưa đăng bài"}
    dau = dt.datetime.fromisoformat(vs[0]["tao"][:16])
    het = dau + dt.timedelta(days=so_ngay)
    if dt.datetime.now() < het: return {"bo": f"chưa đủ {so_ngay} ngày (bài đầu {dau:%d/%m})"}
    trong = [r for r in vs if dt.datetime.fromisoformat(r["tao"][:16]) < het]
    tieu_de = [r.get("yt_title") for r in trong if r.get("yt_title")]
    if tieu_de and not chu_de_lon.tieng_anh(tieu_de)[0]: return {"bo": "tiêu đề đăng KHÔNG tiếng Anh (kênh đổi ngôn ngữ)"}
    lon, nho, khop = chu_de_lon.phan_loai(tieu_de)
    view = [r.get("play") or 0 for r in trong if (r.get("tuoi_video_h") or 0) >= 24]
    q = [p for p in Q.get(x["pid"], []) if p[0] <= het + dt.timedelta(hours=12)]
    if not q: return {"bo": "chưa có lượt quét follower"}
    truoc = [p for p in q if p[0] <= dau]
    fl0 = truoc[-1][1] if truoc else 0          # nick moi: chua quet truoc bai dau -> coi nhu 0 fl
    fl1 = q[-1]
    ngay = max((fl1[0] - dau).total_seconds() / 86400, 1)
    return {"so_bai": len(trong), "view_tv": med(view), "fl_ngay": round((fl1[1] - fl0) / ngay, 2), "fl_cuoi": fl1[1],
            "lon_that": lon, "ngach_that": nho, "khop": khop, "bai_dau": f"{dau:%Y-%m-%d}"}


def gop_lo(ds):
    """lo = ngay_gan; lo < 4 nick gop vao lo gan nhat trong 3 ngay."""
    ngay = sorted({x["ngay_gan"] for x in ds}); dem = collections.Counter(x["ngay_gan"] for x in ds); map_ = {}
    for n in ngay:
        if dem[n] >= 4 or len(ngay) == 1: map_[n] = n; continue
        gan = min((m for m in ngay if m != n), key=lambda m: abs((dt.date.fromisoformat(m) - dt.date.fromisoformat(n)).days))
        map_[n] = gan if abs((dt.date.fromisoformat(gan) - dt.date.fromisoformat(n)).days) <= 3 else n
    return map_


def chay(so_ngay):
    d = tn.doc()
    pids = {x["pid"] for x in d["nick"]}
    V, Q = video(pids), quet_fl()
    ok, bo, lech = [], collections.Counter(), []
    for x in d["nick"]:
        r = do_nick(x, V, Q, so_ngay)
        if "bo" in r: bo[r["bo"].split(" (")[0]] += 1; continue
        y = {**x, **r}
        if r["lon_that"] != "?" and (r["lon_that"], r["ngach_that"]) != (x["lon"], x["ngach"]):
            lech.append(f"#{x['pid']} {x['lon']}/{x['ngach']} → thật {r['lon_that']}/{r['ngach_that']}")
            y["lon"], y["ngach"] = r["lon_that"], r["ngach_that"]
        ok.append(y)
    lo = gop_lo(ok) if ok else {}
    tv_lo = collections.defaultdict(lambda: {"view": [], "fl": []})
    for y in ok:
        y["lo"] = lo[y["ngay_gan"]]
        if y["view_tv"] is not None: tv_lo[y["lo"]]["view"].append(y["view_tv"])
        tv_lo[y["lo"]]["fl"].append(y["fl_ngay"])
    for y in ok:   # chi so tuong doi trong lo (1.0 = bang trung vi lo)
        mv, mf = med(tv_lo[y["lo"]]["view"]), med(tv_lo[y["lo"]]["fl"])
        y["cs_view"] = round(y["view_tv"] / mv, 2) if (mv and y["view_tv"] is not None) else None
        y["cs_fl"] = round(y["fl_ngay"] / mf, 2) if mf and mf > 0 else (None if not mf else 0)
    g_lon, g_nho = collections.defaultdict(list), collections.defaultdict(list)
    for y in ok: g_lon[y["lon"]].append(y); g_nho[(y["lon"], y["ngach"])].append(y)
    m = lambda v, k: med([y[k] for y in v if y.get(k) is not None])
    out = [f"# Thí nghiệm CHỦ ĐỀ LỚN → NGÁCH NHỎ — so ngày {DD[:2]}/{DD[2:]} ({so_ngay} ngày từ bài đầu)", "",
           f"Đã gán {len(d['nick'])} nick | đủ điều kiện so {len(ok)} | bỏ: " + (", ".join(f"{k} {v}" for k, v in bo.items()) or "0"),
           "Chỉ số = so với TRUNG VỊ cả lô cùng ngày gán (1.0 = bằng lô). Trung vị, không trung bình. Tương quan, chưa nhân quả.", ""]
    out += ["## Chủ đề lớn", "| Chủ đề | Nick | View TV | +fl/ngày TV | Chỉ số view | Chỉ số fl |", "|---|---:|---:|---:|---:|---:|"]
    kq_lon = {}
    for lon, v in sorted(g_lon.items(), key=lambda t: -(m(t[1], "cs_fl") or 0)):
        kq_lon[lon] = {"n": len(v), "cs_view": m(v, "cs_view"), "cs_fl": m(v, "cs_fl")}
        out.append(f"| {chu_de_lon.TEN_VN.get(lon, lon)} | {len(v)} | {m(v, 'view_tv') or 0:.0f} | {m(v, 'fl_ngay') or 0:.1f} | "
                   f"{m(v, 'cs_view') or 0:.2f} | {m(v, 'cs_fl') or 0:.2f} |")
    out += ["", "## Ngách nhỏ (≥3 nick mới kết luận)", "| Chủ đề | Ngách | Nick | View TV | +fl/ngày TV | Chỉ số fl / view | So chủ đề mẹ | Kết luận |",
            "|---|---|---:|---:|---:|---:|---|---|"]
    kq_nho = []
    for (lon, nho), v in sorted(g_nho.items(), key=lambda t: -(m(t[1], "cs_fl") or 0)):
        cf, cv = m(v, "cs_fl"), m(v, "cs_view"); mf, mv = kq_lon[lon]["cs_fl"], kq_lon[lon]["cs_view"]
        if len(v) < 3: kl = "ít nick — chưa kết luận"
        elif cf is not None and cv is not None and mf is not None and mv is not None and cf > mf and cv > mv and cf >= 1.0: kl = "THẮNG → tìm thêm kênh ngách này"
        elif cf is not None and cv is not None and mf is not None and mv is not None and cf < mf and cv < mv: kl = "THUA → bỏ"
        else: kl = "hoà / lẫn"
        kq_nho.append({"lon": lon, "ngach": nho, "n": len(v), "cs_fl": cf, "cs_view": cv, "ket_luan": kl, "pid": [y["pid"] for y in v]})
        out.append(f"| {chu_de_lon.TEN_VN.get(lon, lon)} | {nho} | {len(v)} | {m(v, 'view_tv') or 0:.0f} | {m(v, 'fl_ngay') or 0:.1f} | "
                   f"{cf or 0:.2f} / {cv or 0:.2f} | mẹ {mf or 0:.2f} / {mv or 0:.2f} | {kl} |")
    if lech: out += ["", f"## Ngách thật khác kế hoạch ({len(lech)} nick — đã tính theo ngách thật)", ", ".join(lech[:40])]
    out += ["", "## Tự kiểm", "- Nick có tiêu đề không tiếng Anh đã bị bỏ, liệt kê ở dòng 'bỏ'.",
            "- Ngách thắng thường do 1–2 nick sao: xem cột Nick + mở file json (pid từng ngách) trước khi nhân rộng."]
    os.makedirs(os.path.join(DA, "data/nghien_cuu"), exist_ok=True)
    open(os.path.join(DA, f"data/nghien_cuu/so_ngach_chu_de_lon_{DD}.md"), "w", encoding="utf-8").write("\n".join(out) + "\n")
    json.dump({"tao": dt.datetime.now().isoformat(timespec="seconds"), "so_ngay": so_ngay, "nick": ok, "bo": bo, "lon": kq_lon, "ngach": kq_nho},
              open(os.path.join(DA, f"data/nghien_cuu/so_ngach_chu_de_lon_{DD}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1, default=str)
    print("\n".join(out))


if __name__ == "__main__":
    a = sys.argv[1:]
    chay(int(a[a.index("--ngay") + 1]) if "--ngay" in a else int(tn.doc().get("so_ngay_do", 7)))
