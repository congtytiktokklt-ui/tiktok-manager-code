# -*- coding: utf-8 -*-
"""VIDEO TU LAM CUA NICK BETA (01/01/2027): nguoi dung phai nhan chat hoi "phan 1 dau nhi", "gui link video goc", "dang kenh nao", "bao nhieu nick chua co video".
Gop cho web (Nghien cuu → Lam video): video dung xong chua dang (xem duoc ngay), bai da len / hen gio kem luot xem, nick tat lich chua co video.
CHI DOC, 0 luot AI. Nut Dang / Bo / Huy nam o duyet_video.py.
Nguon: data/tam/<dot>/<nick>[a-z]/xem_<nick>[a-z].mp4 (ban nhe cua day chuyen cat dung), data/xem_video (gui_video.py), data/m2_lich (so hen dang), data/canh_beta/bai.json.

    py -X utf8 scripts/video_tu_lam.py      # in ra
"""
import datetime as dt, glob, hashlib, json, os, re, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
if S not in sys.path: sys.path.insert(0, S)
TAM, LICH, KHO, CANH = (os.path.join(DA, "data", x) for x in ("tam", "m2_lich", "xem_video", "canh_beta"))
TEN = re.compile(r"(\d+)([a-z]?)"); NGAY = 86400
GIU = 14        # video dung qua 14 ngay ma khong dang thi thoi hien
GIO = (23, 0, 1, 2, 3, 4, 5)   # gio VN dang video tu lam, moi gio 1 bai (ban ngay o My); task "dang video da duyet" chay phut 05 cac gio nay
TRE = 3 * 3600  # m2_lich/dang.py bo bai tre qua 3 gio
_nho = {}


def _doc(p, md):
    try:
        with open(p, encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return md


def _so_dang():
    """[video hen dang] | None = co so ma doc khong duoc: khong biet bai nao da dang, dung doan."""
    p = os.path.join(LICH, "hang_cho.json")
    if not os.path.exists(p): return []
    ds = (_doc(p, None) or {}).get("ds"); return ds if isinstance(ds, list) else None


def _nho_tep(loai, p, ham):
    """Nho theo tep + gio sua: do dai va phim goc khong doi thi khong doc lai."""
    k = (loai, p)
    try: m = os.path.getmtime(p)
    except OSError: return None
    if _nho.get(k, (0,))[0] != m:
        try: _nho[k] = (m, ham(p))
        except Exception: return None
    return _nho[k][1]


def _dai_mp4(p):
    """Giay ghi trong dau tep mp4 (hop moov > mvhd). Goi ffprobe 13 tep mat ~1 giay, lan mo dau cua muc Lam video bi cham."""
    with open(p, "rb") as f:
        het = os.path.getsize(p); vt = 0
        while vt + 8 <= het:
            f.seek(vt); d = f.read(16); n, loai = int.from_bytes(d[:4], "big"), d[4:8]; dau = 8
            if n == 1: n, dau = int.from_bytes(d[8:16], "big"), 16
            if loai == b"moov": vt += dau; continue   # vao trong hop
            if loai == b"mvhd":
                f.seek(vt + dau); d = f.read(32); x = 20 if d[0] else 12; k = 8 if d[0] else 4
                return round(int.from_bytes(d[x + 4:x + 4 + k], "big") / int.from_bytes(d[x:x + 4], "big")) or None
            if n < dau: return None
            vt += n
    return None


def _giay(p): return _nho_tep("giay", p, _dai_mp4)


def _goc(thu_muc):
    """Phim goc {ten, link}. Link AI ghi trong ket_qua.md cua CHINH ban do thang (110c lam tu phim khac 110). 133a, 133b (cac phan) dung chung phim cua 133."""
    def ghi(p):
        with open(p, encoding="utf-8-sig") as f: m = re.search(r"(?:youtube\.com/watch\?v=|youtu\.be/)([\w-]{11})(?![\w-])(.*)", f.read())
        if not m: return None
        t = re.search(r'["“]([^"”]{4,})["”]', m.group(2)); return {"ten": t.group(1)[:90] if t else "Mở phim gốc trên YouTube", "link": "https://www.youtube.com/watch?v=" + m.group(1)}
    def do(p):
        with open(p, encoding="utf-8") as f: d = json.load(f)
        u = str(d.get("webpage_url") or ""); return {"ten": str(d.get("title") or "")[:90], "link": u} if u.startswith("https://") else None
    cha, ten = os.path.split(thu_muc); so = TEN.fullmatch(ten).group(1)
    rieng, tai = _nho_tep("goc_ghi", os.path.join(thu_muc, "ket_qua.md"), ghi), _nho_tep("goc", os.path.join(thu_muc, "goc.info.json"), do)
    if rieng: return tai if tai and rieng["link"][-11:] in tai["link"] else rieng
    for t in (ten, so) if os.path.isdir(os.path.join(cha, so + "a")) else (ten,):
        x = _nho_tep("goc", os.path.join(cha, t, "goc.info.json"), do)
        if x: return x
    return None


def loi_dang(thu_muc) -> dict | None:
    """{title, caption, hashtags} AI dung video da viet trong ket_qua.md. Thieu mot thu → None, khong tu bia."""
    def do(p):
        with open(p, encoding="utf-8-sig") as f: ds = [re.sub(r"[*`]", "", x).strip(" -\t\r\n") for x in f]
        lay = lambda m: next((y[1].strip(" \"“”") for x in ds if (y := re.match(rf"(?:{m})\s*:\s*(.+)", x, re.I))), "")
        the = [y for x in ds if (y := re.sub(r"^(?:\d+ )?hashtags?\s*:\s*", "", x, flags=re.I)) and re.fullmatch(r"(?:#\w+[\s,]*){2,}", y)]
        d = {"title": lay("tên bài|tiêu đề|tên"), "caption": lay("mô tả|caption"), "hashtags": " ".join(re.findall(r"#\w+", the[-1])) if the else ""}
        return d if all(d.values()) else None
    return _nho_tep("loi", os.path.join(thu_muc, "ket_qua.md"), do)


def gio_toi(nick: int, so: list, nay: float, cach=20 * 3600) -> dt.datetime:
    """Gio trong ke tiep: chua bai nao hen, cach bai khac cua chinh nick it nhat 20 gio, con it nhat 20 phut."""
    ban, rieng = set(), []
    for x in so:
        try: t = dt.datetime.strptime(x["luc"], "%Y-%m-%d %H:%M")
        except (KeyError, ValueError, TypeError): continue
        ban.add(t.replace(minute=0))
        if x.get("nick") == nick: rieng.append(t)
    g = dt.datetime.fromtimestamp(nay + 1200).replace(minute=0, second=0, microsecond=0) + dt.timedelta(hours=1)
    while g.hour not in GIO or g in ban or any(abs((g - t).total_seconds()) < cach for t in rieng): g += dt.timedelta(hours=1)
    return g


def _ban_cu(ds: dict) -> dict:
    """Danh dau tai cho. Co ban 'a' thi a, b, c la cac PHAN (133a 133b 133c); khong co 'a' thi chu cai sau la BAN LAM LAI thay ban truoc (110 → 110b → 110c)."""
    nhom = {}
    for x in ds.values(): nhom.setdefault((os.path.dirname(os.path.dirname(x["tep"])), x["nick"]), []).append(x)
    for xs in nhom.values():
        phan, moi = any(x["phan"] == 1 for x in xs), max(x["phan"] for x in xs)
        phim = {x["phan"]: _ma_phim(os.path.dirname(x["tep"])) for x in xs} if phan else {}   # 02/01: 133e cat tu phim KHAC 133a → chuyen rieng, khong phai "Phan 5"
        rieng = {i: m for i, m in phim.items() if i and m and phim.get(1) and m != phim[1]}
        for x in xs:
            i = x["phan"]
            if i in rieng: x["cu"], x["phan"] = any(j > i and m == rieng[i] for j, m in rieng.items()), 0   # cung phim ma dung sau = ban lam lai
            else: x["cu"] = not i if phan else i < moi; x["phan"] = i if phan else 0
    return ds


def ban_nhap() -> dict:
    """{ma: {tep, nick, phan, luc, cu}} moi video dung xong de xem, ke ca da dang (duong dan cu van mo duoc). ma = 12 ky tu nhu gui_video. cu = da co ban moi hon."""
    ra = {}
    for p in glob.glob(os.path.join(TAM, "*", "[0-9]*", "xem_[0-9]*.mp4")):
        d = os.path.dirname(p); m = TEN.fullmatch(os.path.basename(d))
        if not m or os.path.basename(p) != f"xem_{m.group(0)}.mp4": continue
        try: luc = os.path.getmtime(p)
        except OSError: continue
        if time.time() - luc < 30: continue   # dang ghi do
        ma = hashlib.md5(os.path.relpath(p, TAM).replace("\\", "/").encode()).hexdigest()[:12]
        ra[ma] = {"tep": p, "nick": int(m.group(1)), "phan": ord(m.group(2)) - 96 if m.group(2) else 0, "luc": luc}
    return _ban_cu(ra)


def _da_gui():
    """Video AI gui rieng bang gui_video.py, ten co #so nick."""
    for p in glob.glob(os.path.join(KHO, "*.json")):
        ma, d = os.path.basename(p)[:-5], _doc(p, None); tep = p[:-5] + ".mp4"; n = re.search(r"#(\d+)", str((d or {}).get("ten") or ""))
        if n and os.path.exists(tep): yield ma, {"tep": tep, "nick": int(n.group(1)), "phan": 0, "luc": os.path.getmtime(tep), "ten": d["ten"], "goc_tep": str(d.get("goc") or "")}


def _duong(p): return os.path.normcase(os.path.abspath(os.path.join(DA, str(p or ""))))


def _con_lai(so: list, buff, nay: float, cu=False) -> list:
    """[(ma, video)] con cho nguoi dung. cu=True: ban cu + ban da bo. Cua nick beta chua nam trong so hen dang. So ghi tep trong CUNG thu muc = video do da duoc hen / da len."""
    tep = {_duong(v.get("tep")) for v in so}; thu = {os.path.dirname(t) for t in tep}
    ds = [(m, x) for m, x in ban_nhap().items() if _duong(os.path.dirname(x["tep"])) not in thu] + [(m, x) for m, x in _da_gui() if _duong(x["goc_tep"]) not in tep]
    bo = _doc(os.path.join(LICH, "bo.json"), {})   # {ma: luc dung cua ban bi bo}: dung lai thi hien lai
    for m, x in ds: x["bo"] = bo.get(m) == int(x["luc"])
    return [(m, x) for m, x in ds if x["nick"] in buff and nay - x["luc"] < GIU * NGAY and bool(x.get("cu") or x["bo"]) == cu]


def _ma_phim(thu_muc) -> str | None:
    """Ma YouTube 11 ky tu cua phim goc, None neu khong biet."""
    if not TEN.fullmatch(os.path.basename(thu_muc)): return None
    return ((_goc(thu_muc) or {}).get("link") or "")[-11:] or None


def phim_da_dung() -> dict:
    """{ma phim: {nick}} cua MOI video tu lam, ke ca chua dang: dung chon lai (05_ket_qua_video_tu_lam.md)."""
    ra = {}
    for p in glob.glob(os.path.join(TAM, "*", "[0-9]*")):
        m = _ma_phim(p) if os.path.isdir(p) else None
        if m: ra.setdefault(m, set()).add(int(TEN.fullmatch(os.path.basename(p)).group(1)))
    return ra


def _trung_phim(x, so, ds) -> bool:
    """01/01: 133d va 504b cung cat tu 1 phim. Nick KHAC da hen / da len, hoac dang cho ma dung xong truoc → ban nay khong duoc dang. Cung nick thi la cac phan."""
    m = _ma_phim(os.path.dirname(x["tep"]))
    if not m: return False
    khac = [_duong(v.get("tep")) for v in so] + [y["tep"] for _, y in ds if y["luc"] < x["luc"]]
    return any(_ma_phim(t) == m and int(TEN.fullmatch(os.path.basename(t)).group(1)) != x["nick"] for t in {os.path.dirname(t) for t in khac})


def _vuong(x, loi, cam) -> str | None:
    """Vi sao chua dang duoc: trung (phim goc da dung cho nick khac, xem _trung_phim) | cam (TikTok cam nick) | loi (thieu ten bai, mo ta) | tep (thieu ban du net) | khac (ban du net khong phai ban da xem). None = dang duoc."""
    if x["nick"] in cam: return "cam"
    if not loi: return "loi"
    ra = os.path.join(os.path.dirname(x["tep"]), "ra.mp4")
    try: lech = os.path.getmtime(ra) - x["luc"]
    except OSError: return "tep"
    a, b = _giay(ra), _giay(x["tep"])
    return None if lech < 600 and a and b and abs(a - b) <= 1 else "khac"   # chep tu may kia sang thi gio hai tep lech vai phut


def chua_dang(so: list, buff, nay: float, cu=False) -> list:
    ds, moi = _con_lai(so, buff, nay, cu), {}
    cam = {x.get("pid") for x in _doc(os.path.join(CANH, "moi_nhat.json"), {}).get("nick") or [] if any(y[0] == "chan" for y in x.get("y") or [])}
    def gan(nick):   # bai gan nhat cua nick trong 20 gio qua, de web nhac truoc khi dang ngay
        L = []
        for y in so:
            try: L.append(dt.datetime.strptime(y["luc"], "%Y-%m-%d %H:%M").timestamp() if y.get("nick") == nick else 0)
            except (KeyError, ValueError, TypeError): pass
        return max((t for t in L if nay - t < 20 * 3600), default=None)
    def duyet(x):
        loi = loi_dang(os.path.dirname(x["tep"])); kt = "trung" if _trung_phim(x, so, [y for y in ds if not y[1].get("bo")]) else _vuong(x, loi, cam)
        return {"loi": loi, "kt": kt, "gio": None if kt else gio_toi(x["nick"], so, nay).timestamp(), "gan": gan(x["nick"])}
    for _, x in ds: moi[x["nick"]] = max(moi.get(x["nick"], 0), x["luc"])
    ds.sort(key=lambda a: (-moi[a[1]["nick"]], a[1]["nick"], a[1]["phan"] or 99, -a[1]["luc"]))   # nick vua dung len truoc, trong nick thi phan 1, 2, 3
    return [{"ma": m, **{k: x[k] for k in ("nick", "phan", "luc")}, "ten": x.get("ten"), "giay": _giay(x["tep"]), "goc": None if x.get("ten") else _goc(os.path.dirname(x["tep"])),
             "tep": os.path.relpath(x["tep"], DA).replace("\\", "/"), **({"bo": x["bo"]} if cu else duyet(x))} for m, x in ds]


def trang_thai(v: dict, dau, bai: dict, nay: float, giay=None) -> dict:
    """tt: hen | cho (chua duyet) | lo (qua gio) | hong | chua_thay | len | mat. dau = da_gui/<ma>.json, None neu chua gui."""
    try: luc = dt.datetime.strptime(v["luc"], "%Y-%m-%d %H:%M").timestamp()
    except (KeyError, ValueError, TypeError): luc = None
    if dau is None: return {"tt": "lo" if luc and nay - luc > TRE else "hen" if v.get("duyet") else "cho", "luc": luc}
    ma, chu = dau.get("ma_bai"), str(v.get("caption") or "")[:40]
    if not ma and len(chu) >= 20: ma = next((i for i, b in bai.items() if str(b.get("ten") or "").startswith(chu) and (not luc or b["luc"] > luc - NGAY)), None)   # len tre qua 15 phut
    if not ma and giay:   # 01/01 #29: TikTok lam mat mo ta, chi con #bushcraft → nhan bang do dai + len trong 3 gio sau luc gui. Hai bai cung khop thi khong doan
        try: gui = dt.datetime.fromisoformat(dau["luc_gui"]).timestamp()
        except (KeyError, ValueError, TypeError): gui = None
        hop = [i for i, b in bai.items() if gui and -60 <= b["luc"] - gui <= 3 * 3600 and abs((b.get("giay") or 0) - giay) <= 1]
        ma = hop[0] if len(hop) == 1 else None
    b = bai.get(str(ma)) or {}
    return {"tt": "mat" if b.get("mat") else "len" if ma else "hong" if dau.get("loi") else "chua_thay", "luc": b.get("luc") or luc, "bai": ma, "xem": b.get("view"), "trung": bool(b.get("trung")), "giay": b.get("giay")}


def _at() -> dict:
    """{pid: @ TikTok} de mo dung link bai. App khoa DB thi thoi link, van hien ten bai."""
    try: import web_nay; return web_nay._nick()
    except Exception: return {}


def da_hen(so: list, nay: float) -> list:
    bai = _doc(os.path.join(CANH, "bai.json"), {}); at, ra = _at() if so else {}, []
    for v in so:
        ma = str(v.get("ma") or "")
        dau = os.path.join(LICH, "da_gui", ma + ".json")
        ra.append({"ma": ma, "nick": v.get("nick"), "at": at.get(v.get("nick")) or "", "ten": str(v.get("title") or ma)[:120], **trang_thai(v, _doc(dau, {}) if os.path.exists(dau) else None, bai.get(str(v.get("nick"))) or {}, nay, _giay(_duong(v["tep"])) if v.get("tep") else None)})
    return sorted(ra, key=lambda x: -(x["luc"] or 0))


def so_chua_dang() -> int | None:
    """Cho dong Nick beta o Hom nay: chi dem video con cho nguoi dung, khong mo tep video."""
    import nick_buff
    so = _so_dang(); return None if so is None else len(_con_lai(so, nick_buff.ds(), time.time()))


def ket_qua_gon() -> dict | None:
    """Cho trang Hom nay: {n bai da cham, hon muc thuong}."""
    import ket_qua_tu_lam as kq
    so = _so_dang(); t = kq.them_kq(da_hen(so, time.time())) if so else {}
    return {"n": t["n"], "hon": t["hon"]} if t.get("n") else None


def cho_web() -> dict | None:
    """None = may nay khong co nick beta."""
    import canh_beta, nick_buff
    buff, nay = nick_buff.ds(), time.time()
    if not buff: return None
    so = _so_dang()
    if so is None: return {"loi": True}
    cho, hen = chua_dang(so, buff, nay), da_hen(so, nay)
    import ket_qua_tu_lam as kq; tong = kq.them_kq(hen)   # 01/01: bai da len so voi muc thuong cua nick
    co = {x["nick"] for x in cho} | {x["nick"] for x in hen if x["tt"] in ("hen", "cho")}
    try: thieu = [x["pid"] for x in canh_beta.dai_nay() if x["kieu"] == "tat" and x["pid"] not in co]
    except Exception: thieu = None   # app khoa DB: van hien phan con lai
    return {"cho": cho, "cu": chua_dang(so, buff, nay, True), "hen": hen, "kq": tong, "thieu": thieu, "soi": _doc(os.path.join(CANH, "moi_nhat.json"), {}).get("luc")}


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8"); d = cho_web() or {}
    for x in d.get("cho") or []: print("chua dang", x["nick"], x["phan"], x["giay"], x["tep"], (x["goc"] or {}).get("link"))
    for x in d.get("hen") or []: print(x["tt"], x["nick"], x.get("xem"), x["ten"][:60])
    print("tat lich, chua co video:", d.get("thieu"))
