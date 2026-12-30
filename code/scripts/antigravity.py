"""ANTIGRAVITY = tro ly nghien cuu YouTube bang Gemini (tai khoan Google cua nguoi dung, chi co o M2) — KHONG ton luot Claude.
14/12 nguoi dung: "dung antigravity de nghien cuu chu de, danh gia noi dung, tim chu de lon tot o ytb, tim short hay, lay kenh ve lam".
Goi `agy -p` (Antigravity CLI, dang nhap chung app Antigravity). Antigravity chi DE XUAT; kenh van qua BO LOC CU
(tim_link_yt.danh_gia: >=30 Shorts, trung vi >=5k view, chua co TikTok, khong Nam A... roi kho_kenh.kho(): tre em, ban quyen...).

    py -X utf8 scripts/antigravity.py han                                  # han muc con lai
    py -X utf8 scripts/antigravity.py kenh [--chu-de "x"] [--so 15] [--that]   # tim kenh Shorts hay cho chu de thieu kenh
    py -X utf8 scripts/antigravity.py chu-de [--toi-da 2] [--that]        # tim chu de LON moi → thu_chu_de.json (tim_kenh)
    py -X utf8 scripts/antigravity.py soat [--so 40] [--that]             # cham noi dung kenh trong kho: xau → 'bo', sai nhan → sua
    py -X utf8 scripts/antigravity.py dem [--that]                        # viec dem: soat + chu-de (thu 2) + kenh
    py -X utf8 scripts/antigravity.py cham "<chu de>" @h1 @h2 [--that]   # cham kenh cu the (khong goi Antigravity)
Chay THU mac dinh (chi in, khong ghi); --that moi ghi. Han muc Gemini tuan < 25% → khong goi nua.
Log: data/antigravity/log.jsonl (moi lan goi), ket qua tung lan: data/antigravity/<viec>_<ddmm_hhmm>.json
"""
import datetime as dt, json, os, re, shutil, subprocess, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
if sys.stdout and hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)

def _tim_agy():
    p_path = shutil.which("agy")
    if p_path and os.path.isfile(p_path): return p_path
    # 16/12: agy cai tu trong app Claude (MSIX) bi ao hoa vao Packages\Claude_*\LocalCache → task dem khong thay, 2 dem bo qua
    lad = os.environ.get("LOCALAPPDATA", "")
    ung_vien = [os.path.join(lad, "agy", "bin", "agy.exe")]
    try:
        for g in os.listdir(os.path.join(lad, "Packages")):
            if g.lower().startswith("claude_"):
                ung_vien.append(os.path.join(lad, "Packages", g, "LocalCache", "Local", "agy", "bin", "agy.exe"))
    except OSError: pass
    for f in ung_vien:
        if os.path.isfile(f): return f
    return ung_vien[0]


AGY = _tim_agy()
MODEL = "gemini-4-hydrogen-medium"
OUT = os.path.join(DA, "data", "antigravity")
LAM = os.path.join(OUT, "lam_viec")          # thu muc trong cho agy chay (khong dung vao code du an)
LOG = os.path.join(OUT, "log.jsonl")
DA_SOAT = os.path.join(OUT, "da_soat.json")
CHU_DE_MOI = os.path.join(OUT, "chu_de_moi.json")   # de xuat chu de moi — kho chung mang sang may chu (cum.TRI_THUC)
HAN_TOI_THIEU = 0.25
PHIEN = "antigravity"
# 14/12: agy tu doi chay Bash de kiem kenh → bi chan → tra loi rong. Dan chi dung tim web / doc trang; kenh da co code kiem lai.
CAM_LENH = ("TOOLS: use ONLY web search and reading web pages. Do NOT run shell/terminal commands, do NOT write files, do NOT ask questions "
            "— our own script will re-check every channel, so just give your best answer as the final message. ")
LUAT_CHUNG = (CAM_LENH + "Audience: United States / English speakers (TikTok US). HARD NO: kids content or cartoons made for children, "
              "copyrighted characters / movies / TV shows / anime clips / sports league footage / music videos, real gun violence, "
              "sexual or gore content, politics, gambling, alcohol, South Asian (India/Pakistan/Bangladesh) channels, "
              "channels in non-English languages unless the videos need no words.")


def bay_gio(): return dt.datetime.now()


def doc_json(f, mac):
    try: return json.load(open(f, encoding="utf-8"))
    except (OSError, ValueError): return mac


def ghi_json(f, d):
    import ghi_ben
    ghi_ben.ghi_json(f, d)


# ---------- goi Antigravity ----------
def han():
    """→ phan con lai han muc TUAN cua nhom Gemini (0..1), None neu khong doc duoc / chua dang nhap."""
    if not os.path.exists(AGY):
        return None
    try:
        r = subprocess.run([AGY, "usage", "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=30)
        tho = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()
        if "please sign in" in tho.lower() or "sign in" in tho.lower() and not tho.startswith("{"):
            print("  [han] agy chua dang nhap (chay 'agy' de dang nhap lai)")
            return None
        if r.returncode != 0 or not (r.stdout or "").strip().startswith("{"):
            print("  [han] agy khong tra JSON:", tho[:120])
            return None
        for g in json.loads(r.stdout)["command"]["data"]["groups"]:
            if g["name"].lower().startswith("gemini"):
                for b in g["buckets"]:
                    if b.get("window") == "weekly": return b.get("remaining_fraction")
    except Exception as loi:
        print("  [han] khong doc duoc:", str(loi)[:120])
    return None


def trang_thai_agy(ep_moi: bool = False) -> dict:
    """Trang thai agy CLI tren may nay (nho dem 30 phut de web khong cham)."""
    tep_nho = os.path.join(OUT, "trang_thai_agy.json")
    co_bin = os.path.exists(AGY)
    if not co_bin:
        return {"co_bin": False, "path": AGY, "da_dang_nhap": False, "han_con": None}
    nho = doc_json(tep_nho, {}) or {}
    if not ep_moi and time.time() - float(nho.get("ts") or 0) < 1800:
        return {k: nho.get(k) for k in ("co_bin", "path", "da_dang_nhap", "han_con", "han_5h", "loi")}
    con = con5 = None
    loi = ""
    da_dn = False
    try:
        r = subprocess.run([AGY, "usage", "--json"], capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=20)
        tho = ((r.stdout or "") + "\n" + (r.stderr or "")).strip()
        if "please sign in" in tho.lower():
            loi = "agy chua dang nhap"
        elif r.returncode == 0 and (r.stdout or "").strip().startswith("{"):
            da_dn = True
            for g in json.loads(r.stdout)["command"]["data"]["groups"]:
                if g["name"].lower().startswith("gemini"):
                    for b in g["buckets"]:
                        if b.get("window") == "weekly": con = b.get("remaining_fraction")
                        if b.get("window") == "5h": con5 = b.get("remaining_fraction")
        else:
            loi = tho[:120] or f"rc={r.returncode}"
    except Exception as e:
        loi = str(e)[:120]
    # 22/12: goi qua SSH thi agy KHONG doc duoc dang nhap (M2 bao "chua dang nhap" oan, ghi de ban dung → may bo qua Gemini Pro 30 phut)
    if not da_dn and os.environ.get("SSH_CONNECTION"):
        if nho: return {k: nho.get(k) for k in ("co_bin", "path", "da_dang_nhap", "han_con", "loi")}
        return {"co_bin": True, "path": AGY, "da_dang_nhap": False, "han_con": None, "loi": "khong kiem duoc qua SSH"}
    kq = {"co_bin": True, "path": AGY, "da_dang_nhap": da_dn, "han_con": con, "han_5h": con5, "loi": loi, "ts": time.time()}
    os.makedirs(OUT, exist_ok=True)
    ghi_json(tep_nho, kq)
    return {k: kq.get(k) for k in ("co_bin", "path", "da_dang_nhap", "han_con", "han_5h", "loi")}


def hoi_tu_xa(viec: str, prompt: str, may: str = "M2", gio: int = 300):
    """Uỷ thác agy CLI sang may khac (vd M1 -> M2) qua may_kia.py dung base64 tranh vo dau nhay."""
    import base64
    import may_kia
    b64 = base64.b64encode(prompt.encode("utf-8")).decode("ascii")
    lenh = f'py -X utf8 scripts/antigravity.py hoi-b64 {viec} {b64} {int(gio)}'
    try:
        _, out = may_kia.chay(may, lenh, cho=int(gio) + 40)
    except Exception as loi:
        return None, f"Khong goi duoc {may}: {type(loi).__name__}: {str(loi)[:120]}"
    for dong in reversed((out or "").splitlines()):
        if dong.startswith("AGY_JSON:"):
            try:
                j = json.loads(dong[9:])
                return j.get("kq"), j.get("tho") or j.get("loi") or ""
            except ValueError:
                pass
    return None, (out or "M2 khong tra AGY_JSON")[-300:]


def tach_json(s):
    """Lay khoi JSON dau tien trong cau tra loi (co the boc ```json)."""
    m = re.search(r"```(?:json)?\s*(.*?)```", s or "", re.S)
    s = m.group(1) if m else (s or "")
    for mo, dong in (("{", "}"), ("[", "]")):
        a, b = s.find(mo), s.rfind(dong)
        if a >= 0 and b > a:
            try: return json.loads(s[a:b + 1])
            except ValueError: pass
    return None


def hoi(viec, prompt, gio=900):
    """Goi agy -p (chay trong thu muc trong data/antigravity/lam_viec) → (dict|list|None, cau tra loi tho)."""
    if not os.path.exists(AGY): sys.exit(f"Chua cai Antigravity CLI: {AGY}")
    con = han()
    if con is not None and con < HAN_TOI_THIEU: sys.exit(f"Han muc Gemini tuan con {con:.0%} < {HAN_TOI_THIEU:.0%} → dung, de danh.")
    os.makedirs(LAM, exist_ok=True)
    t0 = time.time()
    # 14/12: stream-json — ban "json" doi khi tra response rong du agent da viet cau tra loi → gom text_delta cua buoc agent_response cuoi
    lenh = [AGY, "-p", prompt, "--model", MODEL, "--output-format", "stream-json", "--print-timeout", f"{gio}s"]
    d, buoc = {}, {}
    try:
        r = subprocess.run(lenh, cwd=LAM, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=gio + 120)
        for l in r.stdout.splitlines():
            try: e = json.loads(l)
            except ValueError: continue
            if e.get("event") == "result": d = e.get("result") or {}
            su = e.get("step_update") or {}
            if su.get("step_type") == "agent_response":
                buoc[su.get("step_index")] = buoc.get(su.get("step_index"), "") + (su.get("text_delta") or "")
        open(os.path.join(OUT, "tho_cuoi.jsonl"), "w", encoding="utf-8").write(r.stdout[-200000:])   # de soi khi loi
    except subprocess.TimeoutExpired as loi:
        d, r = {"status": "LOI", "error": str(loi)}, None
    tl = d.get("response") or ""
    if not tl.strip() and buoc: tl = buoc[max(buoc)]
    kq = d.get("structured_output") or tach_json(tl)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(json.dumps({"luc": bay_gio().isoformat(timespec="seconds"), "viec": viec, "giay": round(time.time() - t0),
                            "status": d.get("status"), "loi": d.get("error") or (r.stderr[-300:] if r is not None and r.returncode else None),
                            "token": (d.get("usage") or {}).get("total_tokens"), "co_json": kq is not None, "han_truoc": con}, ensure_ascii=False) + "\n")
    if d.get("status") != "SUCCESS": print(f"  Antigravity loi: {d.get('error') or (r.stderr[-300:] if r is not None else '')}")
    return kq, tl


def luu(viec, d):
    f = os.path.join(OUT, f"{viec}_{bay_gio():%d%m_%H%M}.json")
    ghi_json(f, d); return f


def giu_file(viec, ds):
    import khoa_viec
    if not khoa_viec.giu(PHIEN, viec, file=ds, gio=1): sys.exit("Phien khac dang giu file nay → de lan sau.")


def tha_file():
    import khoa_viec
    khoa_viec.tha(PHIEN)


# ---------- chu de ----------
def ds_chu_de():
    """{chu_de: {"tu_khoa": [...], "trang_thai": ..., "trong_so": ..., "ly_do": ...}} — tat ca chu de du an dang biet."""
    import tim_99_link as m
    ts = (doc_json(os.path.join(DA, "data", "danh_gia_chu_de.json"), {}) or {}).get("trong_so") or {}
    thu = (doc_json(os.path.join(DA, "data", "thu_chu_de.json"), {}) or {}).get("chu_de") or {}
    ra = {}
    for cd, ks in m.CHU_DE.items():
        ra[cd] = {"tu_khoa": ks, "trong_so": ts.get(cd), "trang_thai": (thu.get(cd) or {}).get("trang_thai"), "ly_do": (thu.get(cd) or {}).get("ly_do")}
    return ra


def chu_de(toi_da=2, that=False):
    cds = ds_chu_de()
    tot = sorted(((cd, v["trong_so"]) for cd, v in cds.items() if v["trong_so"]), key=lambda x: -x[1])
    prompt = (
        "You are a TikTok growth researcher. Use web search and YouTube to find BIG content topics (broad themes, not tiny niches) "
        "whose YouTube Shorts get very high views in the last 60 days and that US TikTok viewers follow accounts for. "
        "We repost Shorts from YouTube channels onto new TikTok accounts to grow followers fast.\n"
        f"Topics we already have (do NOT repeat or re-word these): {', '.join(cds)}.\n"
        f"What works best for us so far (topic: weight, higher=more followers): {', '.join(f'{a}: {b}' for a, b in tot[:8])}.\n"
        f"{LUAT_CHUNG}\n"
        "Propose 5 NEW big topics. For each give: ten (short Vietnamese name WITHOUT accents, format 'chu de - mo ta ngan', e.g. 'xe - may moc'), "
        "tu_khoa (12 English YouTube search keywords to find Shorts channels of this topic), ly_do (1 sentence, numbers if you saw them), "
        "vi_du_kenh (3-5 real YouTube channel @handles posting mostly Shorts in this topic, verified active), "
        "diem (1-10: how well clips reposted from MANY different channels of this topic grow a NEW faceless TikTok account — "
        "high for visual / satisfying / no-words-needed content, LOW for talking-head, personal-brand, advice or expert content "
        "where viewers follow the person). "
        "Answer ONLY JSON: {\"chu_de\": [{\"ten\": \"\", \"tu_khoa\": [], \"ly_do\": \"\", \"vi_du_kenh\": [], \"diem\": 0}]}")
    kq, tho = hoi("chu_de", prompt)
    ds = (kq or {}).get("chu_de") if isinstance(kq, dict) else None
    if not ds: print("Khong doc duoc ket qua:", tho[:500]); return []
    co = {c.lower() for c in cds}
    # 14/12: chu de kieu nguoi noi truoc camera (luat su, bac si, tai chinh) reup kem → chi lay diem >= 7, cao truoc
    moi = [x for x in ds if x.get("ten") and x["ten"].lower() not in co and len(x.get("tu_khoa") or []) >= 5]
    moi.sort(key=lambda x: -float(x.get("diem") or 0))
    f = luu("chu_de", {"luc": bay_gio().isoformat(timespec="seconds"), "de_xuat": ds})
    print(f"Antigravity de xuat {len(ds)} chu de ({len(moi)} moi) — {f}")
    for x in moi: print(f"  • [{x.get('diem')}] {x['ten']}: {x.get('ly_do')} | vd {', '.join(x.get('vi_du_kenh') or [])}")
    chon = [x for x in moi if float(x.get("diem") or 0) >= 7][:toi_da]
    if not that:
        print(f"(THU) --that se de xuat {len(chon)} chu de (tim_kenh) → may chu viec chu de nhan vao"); return chon
    # 14/12: thu_chu_de/tu_khoa la tri thuc CO CHU (cum.CHU_TRI_THUC, may phu trach nghien_cuu_chu_de — hien M1) → may khac
    # sua truc tiep se bi de. Antigravity ghi DE XUAT vao chu_de_moi.json (kho chung mang di), may chu nhan vao (nhan_chu_de_moi).
    dx = doc_json(CHU_DE_MOI, {}) or {}
    hom = str(bay_gio().date())
    for x in chon:
        dx.setdefault("chu_de", {})[x["ten"]] = {"ngay": hom, "tu_khoa": [k.lower() for k in x["tu_khoa"]], "ly_do": x.get("ly_do"),
                                                 "diem": x.get("diem"), "vi_du_kenh": x.get("vi_du_kenh") or []}
    ghi_json(CHU_DE_MOI, dx)
    print(f"Da de xuat {len(chon)} chu de: {', '.join(x['ten'] for x in chon)}")
    n = nhan_chu_de_moi(True)
    print(f"  May nay la may chu viec chu de → da them {n} vao thu_chu_de.json" if n else
          "  May chu viec chu de se nhan vao o lan dong bo kho chung toi (≤30 phut)")
    return chon


def nhan_chu_de_moi(that=True):
    """May PHU TRACH nghien_cuu_chu_de: them chu de Antigravity de xuat (chu_de_moi.json) chua co vao thu_chu_de.json (tim_kenh)
    + tu_khoa_tim_kenh.json. Goi tu kho_chung.py moi lan dong bo. Chi THEM chu de chua co, khong sua chu de dang co → so chu de them."""
    import cum
    dx = (doc_json(CHU_DE_MOI, {}) or {}).get("chu_de") or {}
    if not dx or not cum.phu_trach("nghien_cuu_chu_de"): return 0
    f_thu, f_tk = os.path.join(DA, "data", "thu_chu_de.json"), os.path.join(DA, "data", "tu_khoa_tim_kenh.json")
    thu = doc_json(f_thu, {}) or {}
    moi = {t: x for t, x in dx.items() if t not in (thu.get("chu_de") or {})}
    if not moi or not that: return len(moi) if not that else 0
    import khoa_viec
    if not khoa_viec.giu(PHIEN, "nhan chu de antigravity", file=["data/thu_chu_de.json", "data/tu_khoa_tim_kenh.json"], gio=1): return 0
    try:
        thu, tk = doc_json(f_thu, {}) or {}, doc_json(f_tk, {}) or {}
        for t, x in moi.items():
            thu.setdefault("chu_de", {})[t] = {"trang_thai": "tim_kenh", "bat_dau": x.get("ngay"), "so_nick_muc": 6, "nguon": "antigravity",
                                               "ly_do": f"{x.get('ngay')} Antigravity (diem {x.get('diem')}): {x.get('ly_do')}",
                                               "vi_du_kenh": x.get("vi_du_kenh") or []}
            thu.setdefault("lich_su", []).append({"ngay": str(bay_gio().date()), "chu_de": t, "tu": "-", "toi": "tim_kenh", "so_lieu": "Antigravity de xuat"})
            tk[t] = list(dict.fromkeys((tk.get(t) or []) + (x.get("tu_khoa") or [])))
        # tu khoa TRUOC: hong giua chung thi chu de chua bi danh dau da nhan → lan sau tu lam lai (30/12: 2 chu de khong co tu khoa)
        ghi_json(f_tk, tk); ghi_json(f_thu, thu)
    finally:
        khoa_viec.tha(PHIEN)
    return len(moi)


# ---------- kenh ----------
_dg_cid = None


def cid_da_cham():
    global _dg_cid
    if _dg_cid is None:
        import tim_link_yt as t
        _dg_cid = set()
        try:
            for l in open(t.DANH_GIA, encoding="utf-8"):
                m = re.search(r'"cid": "(UC[\w-]{22})"', l)
                if m: _dg_cid.add(m.group(1))
        except OSError: pass
    return _dg_cid


def tra_cid(handle):
    """@handle → dict(cid, handle, ten, sub) qua yt-dlp (doc 1 Short), None neu khong co."""
    import yt_dlp, tim_link_yt as t
    h = handle.strip()
    h = h if h.startswith("@") else "@" + h.split("/@")[-1].split("/")[0].lstrip("@")
    t.cho_yt()
    try:
        with yt_dlp.YoutubeDL({"extract_flat": True, "playlistend": 1, "quiet": True, "no_warnings": True, "ignoreconfig": True, "logger": t._Im()}) as y:
            d = y.extract_info(f"https://www.youtube.com/{h}/shorts", download=False)
    except Exception:
        return None
    cid = d.get("channel_id")
    if not cid or not str(cid).startswith("UC"): return None
    return {"cid": cid, "handle": d.get("uploader_id") or h, "ten": d.get("channel") or d.get("title"), "sub": d.get("channel_follower_count")}


def danh_gia_handle(handles, cd, that=False, ly_do=None):
    """Cham tung kenh bang tim_link_yt.danh_gia (bo loc chuan), --that ghi vao data/tim_link_99/danh_gia.jsonl (kho_kenh tu lay)."""
    import tim_99_link as m
    t = m.t
    if cd not in m.CHU_DE:   # 14/12: chu de vua them trong luot nay (tim_99_link da nap tu khoa tu truoc) → nap lai
        ks = ((doc_json(os.path.join(DA, "data", "tu_khoa_tim_kenh.json"), {}) or {}).get(cd)
              or (((doc_json(CHU_DE_MOI, {}) or {}).get("chu_de") or {}).get(cd) or {}).get("tu_khoa") or [])
        if ks: m.CHU_DE[cd] = list(ks); m.TEN_CHU_DE.update({k: cd for k in ks})
    key = (m.CHU_DE.get(cd) or [None])[0]
    if not key: print(f"  ! chu de '{cd}' chua co tu khoa → kenh se bi xep 'khac'; bo qua"); return []
    tranh = t.bo_tranh(); ra = []
    for h in dict.fromkeys(handles):
        c = tra_cid(h)
        if not c: print(f"  {h}: khong tim thay kenh"); continue
        if c["cid"] in cid_da_cham(): print(f"  {h}: da cham truoc day → bo qua"); continue
        try:
            kq = t.danh_gia(dict(c, key=key, nguon="antigravity", ly_do_ag=(ly_do or {}).get(h)), tranh)
        except Exception as loi:
            print(f"  {h}: loi doc ({loi}) → lan sau"); continue
        kq["nguon"] = "antigravity"
        ra.append(kq)
        print(f"  {'DAT ' if kq.get('dat') else 'loai'} {h} | sub {c.get('sub')} | trung vi {kq.get('trung_vi_chung')} | {kq.get('bo') or kq.get('khong_loi') or ''}")
        if that:
            open(t.DANH_GIA, "a", encoding="utf-8").write(json.dumps(kq, ensure_ascii=False) + "\n")
            cid_da_cham().add(c["cid"])
    # 14/12: kenh DAT >= 100k sub phai kiem TikTok tich xanh (kho_kenh.kho() chi nhan ket_luan 'giu') — buoc nay von chi chay
    # trong luong tim kenh cua may phu trach → kenh Antigravity tim o may nay se ket mai neu khong kiem o day
    import chuoi_89
    lon = [k for k in ra if k.get("dat") and (k.get("sub") or 0) >= chuoi_89.SUB_TICH_XANH]
    if that and lon:
        try:
            for cid, kl in chuoi_89.tich_xanh(lon).items(): print(f"  tich xanh {next(k.get('handle') for k in lon if k['cid'] == cid)}: {kl}")
        except Exception as loi: print(f"  [!] kiem tich xanh loi: {loi} → lan sau")
    return ra


def chu_de_can_kenh(n=3):
    import kho_kenh
    thieu = kho_kenh.thieu_theo_chu_de()
    thu = (doc_json(os.path.join(DA, "data", "thu_chu_de.json"), {}) or {}).get("chu_de") or {}
    uu = lambda cd: (0 if (thu.get(cd) or {}).get("trang_thai") == "tim_kenh" else 1, thieu[cd])
    return sorted(thieu, key=uu)[:n]


def kenh(cds=None, so=15, that=False):
    cds = cds or chu_de_can_kenh()
    if not cds: print("Khong chu de nao thieu kenh."); return
    tat = ds_chu_de(); tong = {"dat": 0, "cham": 0}; luu_ra = []
    for cd in cds:
        v = tat.get(cd) or {}
        prompt = (
            "Use web search and YouTube to find REAL YouTube channels for this content topic: "
            f"'{cd}' (English search keywords: {', '.join((v.get('tu_khoa') or [])[:12])}). "
            f"Notes from our team: {v.get('ly_do') or '-'}.\n"
            "Requirements for each channel: posts mostly YouTube Shorts (at least 30 Shorts), most Shorts get 5,000+ views, "
            "uploaded in the last 60 days, original creator content that US TikTok viewers would follow, "
            "and preferably the creator does NOT already have a TikTok account with the same videos.\n"
            f"{LUAT_CHUNG}\n"
            f"Find {so} channels, diverse sub-niches inside the topic, mid-size channels are fine (10k-2M subscribers). "
            "Verify each @handle exists. Answer ONLY JSON: {\"kenh\": [{\"handle\": \"@...\", \"ngach\": \"sub-niche\", \"ly_do\": \"why it is good\"}]}")
        print(f"\n== {cd}: hoi Antigravity {so} kenh...")
        kq, tho = hoi("kenh", prompt)
        ds = (kq or {}).get("kenh") if isinstance(kq, dict) else (kq if isinstance(kq, list) else None)
        if not ds: print("  Khong doc duoc ket qua:", tho[:300]); continue
        hs = [x.get("handle") for x in ds if x.get("handle")]
        print(f"  Antigravity tra {len(hs)} kenh → cham bang bo loc chuan" + ("" if that else " (THU, khong ghi)"))
        r = danh_gia_handle(hs, cd, that=that, ly_do={x.get("handle"): x.get("ly_do") for x in ds})
        tong["cham"] += len(r); tong["dat"] += sum(1 for k in r if k.get("dat"))
        luu_ra.append({"chu_de": cd, "de_xuat": ds, "dat": [k.get("handle") for k in r if k.get("dat")]})
    f = luu("kenh", {"luc": bay_gio().isoformat(timespec="seconds"), "ket_qua": luu_ra, "that": that})
    print(f"\nXONG: cham {tong['cham']} kenh moi, DAT {tong['dat']} ({f})")


# ---------- soat noi dung ----------
def soat(so=40, that=False):
    import cau_hinh_ai
    if cau_hinh_ai.lay_khoa().get("gemini_api_key"):
        import gemini_youtube as gy
        return gy.soat_kho(so=so, that=that)
    import kho_kenh
    da = doc_json(DA_SOAT, {})
    ds = [k for k in kho_kenh.cho_duyet(10 ** 6) if k["cid"] not in da][:so]
    if not ds: print("Khong kenh nao can soat."); return
    cds = list(ds_chu_de())
    dong = [f"{k['cid']} | {k.get('handle')} | {k.get('ten')} | {k.get('quoc_gia')} | label: {k['chu_de']} | titles: "
            + " || ".join((k.get("mau") or [])[:5])[:280] for k in ds]
    prompt = (
        "Review these YouTube Shorts channels that we may repost to US TikTok. Do NOT search unless needed; judge from the data. "
        f"{LUAT_CHUNG}\nAlso reject: low-effort spam (same clip repeated, only hashtags), clips stolen from TV/news/celebrities, "
        "channels whose titles show the content is not understandable for English viewers.\n"
        f"Valid topic labels: {', '.join(cds)}.\n"
        "Return ONLY JSON: {\"bo\": {\"<cid>\": \"short reason\"}, \"sua_chu_de\": {\"<cid>\": \"correct label from the list\"}}. "
        "Only list CLEAR problems; channels not listed are OK.\n\n" + "\n".join(dong))
    kq, tho = hoi("soat", prompt)
    if not isinstance(kq, dict): print("Khong doc duoc ket qua:", tho[:500]); return
    co = {k["cid"]: k for k in ds}
    bo = {c: l for c, l in (kq.get("bo") or {}).items() if c in co}
    sua = {c: l for c, l in (kq.get("sua_chu_de") or {}).items() if c in co and l in cds and l != co[c]["chu_de"] and c not in bo}
    f = luu("soat", {"luc": bay_gio().isoformat(timespec="seconds"), "so": len(ds), "bo": bo, "sua_chu_de": sua, "that": that})
    print(f"Soat {len(ds)} kenh: bo {len(bo)}, sua nhan {len(sua)} ({f})")
    for c, l in bo.items(): print(f"  BO {co[c].get('handle')} ({co[c]['chu_de']}): {l}")
    for c, l in sua.items(): print(f"  SUA {co[c].get('handle')}: {co[c]['chu_de']} → {l}")
    if not that: print("(THU) --that moi ghi"); return
    f_duyet, f_nhan = os.path.join(DA, "data", "kho_kenh_duyet.json"), os.path.join(DA, "data", "kho_kenh_nhan_sua.json")
    giu_file("soat kenh antigravity", ["data/kho_kenh_duyet.json", "data/kho_kenh_nhan_sua.json"])
    try:
        d = kho_kenh.doc_duyet()
        d["bo"].update({c: f"Antigravity {bay_gio():%d/%m}: {l}" for c, l in bo.items()})
        d["ok"] = [c for c in d["ok"] if c not in bo]
        ghi_json(f_duyet, d)
        ns = doc_json(f_nhan, {}) or {}
        for c, l in sua.items():
            ns.setdefault("sua", {})[c] = {"chu_de": l, "cu": co[c]["chu_de"], "handle": co[c].get("handle"), "nguon": "antigravity"}
        ghi_json(f_nhan, ns)
    finally:
        tha_file()
    da.update({k["cid"]: str(bay_gio().date()) for k in ds}); ghi_json(DA_SOAT, da)
    print("Da ghi.")


def dem(that=False):
    """Viec dem (task Windows): uu tien gemini_youtube (xem video that + bung no + tich xanh), fallback agy CLI."""
    import cau_hinh_ai
    if cau_hinh_ai.lay_khoa().get("gemini_api_key"):
        import gemini_youtube as gy
        return gy.dem(that)
    if not os.path.exists(AGY): print(f"[{bay_gio():%d/%m %H:%M}] May nay chua co Antigravity CLI va gemini_api_key → bo qua"); return
    print(f"[{bay_gio():%d/%m %H:%M}] ANTIGRAVITY dem ({'THAT' if that else 'THU'}) — han con {han()}")
    soat(40, that)
    if bay_gio().weekday() == 0: chu_de(2, that)
    kenh(None, 15, that)


if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    a = sys.argv[1:]; that = "--that" in a
    def lay(ten, mac):
        return a[a.index(ten) + 1] if ten in a and a.index(ten) + 1 < len(a) else mac
    if not a or a[0] == "han":
        con = han(); print(f"Han muc Gemini tuan con: {con:.0%}" if con is not None else "Khong doc duoc han muc")
    elif a[0] == "kenh": kenh([lay("--chu-de", None)] if "--chu-de" in a else None, int(lay("--so", 15)), that)
    elif a[0] == "chu-de": chu_de(int(lay("--toi-da", 2)), that)
    elif a[0] == "soat": soat(int(lay("--so", 40)), that)
    elif a[0] == "dem": dem(that)
    elif a[0] == "trang-thai":
        print(json.dumps(trang_thai_agy(ep_moi="--ep" in a), ensure_ascii=False, indent=2))
    elif a[0] == "hoi-b64" and len(a) >= 3:
        import base64
        viec_h = a[1]
        p_txt = base64.b64decode(a[2]).decode("utf-8", "replace")
        g_to = int(a[3]) if len(a) > 3 and a[3].isdigit() else 300
        if not os.path.exists(AGY):
            print("AGY_JSON:" + json.dumps({"kq": None, "loi": f"Khong co agy tren may nay ({AGY})"}, ensure_ascii=False))
            sys.exit(0)
        st_a = trang_thai_agy(ep_moi=True)
        if not st_a.get("da_dang_nhap"):
            print("AGY_JSON:" + json.dumps({"kq": None, "loi": st_a.get("loi") or "agy chua dang nhap"}, ensure_ascii=False))
            sys.exit(0)
        kq_h, tl_h = hoi(viec_h, p_txt, gio=g_to)
        print("AGY_JSON:" + json.dumps({"kq": kq_h, "tho": (tl_h or "")[:6000]}, ensure_ascii=False))
    elif a[0] == "cham" and len(a) >= 3:   # cham <chu_de> @h1 @h2 ... [--that] — cham kenh cu the bang bo loc chuan, khong goi Antigravity
        danh_gia_handle([x for x in a[2:] if x.startswith("@")], a[1], that=that)
    else: sys.exit(__doc__)
