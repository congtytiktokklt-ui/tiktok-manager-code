"""NICK MOI: nhan file nick → gan vao profile trong da nuoi → dang nhap → kiem DB → gan kenh + BAT lich (trong ngay).
Windows task chay 08:00 va 20:00 (22/12 nguoi dung: 2 lan/ngay, truoc moi gio); --viec-nhe = dang bu + bat lich toi han, moi gio. Nguoi dung 29/11: "giai quyet nhanh trong ngay", "tu bat" lich khi du dieu kien.

    py -X utf8 -u scripts/nick_moi.py            # THU: chi in se lam gi (file moi, profile trong, nick can thu lai)
    py -X utf8 -u scripts/nick_moi.py --that     # lam that

HOP THU: Downloads\\Acc tik tok\\*.txt — moi dong 1 nick, cot cach nhau "|": user|mat khau|email|mat khau email|... (nhu file shop ban).
  File da nhan → chuyen sang Downloads\\Acc tik tok\\da_nhan\\. Nick trung (da co trong data/lo_*.json) → bo qua, ghi bao cao.
  11/12: hoi ca may khac qua SSH; acc da o may khac → KHONG nhan, de rieng o trung_may_khac\\. Khong bao gio ghi de file.
GAN: profile trong da nuoi (cung dinh nghia kho cua buoi_sang.py), xoay vong theo acc Nord. Thieu profile → nick cho lan sau.
DANG NHAP: chay.py --phase 12, moi acc Nord 1 luong (1 profile mo/acc), --dong-sau --thu-lai-proxy 6 (19/12: 2 vong qua it — 1 server loi thoang qua la ca luong bo do toi sang). XAC NHAN bang DB
  (co @ + cookie + sec_uid), khong tin chu "Xong" trong log.
THU LAI (data/nick_moi/trang_thai.json): "Outlook chua co thu ma" → --phase 2 sau 6 gio; Microsoft chan (qua nhieu lan sai,
  Password sign-in isn't available, 429) → --phase 12 sau 6 gio; toi da 2 lan. "Maximum number of attempts", banned, 2FA la
  → KHONG thu lai, bao nguoi dung.
GAN KENH: gan_kenh_moi.py <pid dang nhap OK> --that (chi kenh Claude da duyet). 05/12: mac dinh (cau_hinh.json) luu TAT,
  hen bat sau 2 ngay, 1 bai/ngay; hen_bat_lich.py (cuoi moi luot) toi han thi bat. Thieu kenh → thu lai lan chay sau.
Bo qua ca luot neu dang co viec mo profile hang loat khac (buoi_sang, nuoi, soi Studio, doi ho so...).
Bao cao: data/nick_moi/bao_cao_<ddmm>.md (Claude doc luc 21:30).
"""
import glob, hashlib, json, os, random, re, shutil, subprocess, sys, time
import datetime as dt
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
import db_app
import buoi_sang as bs
import so_an_toan

HOP_THU = os.path.join(os.path.expanduser("~"), "Downloads", "Acc tik tok")   # người dùng chọn 29/11
OUT = os.path.join(DA, "data", "nick_moi"); os.makedirs(OUT, exist_ok=True)
TT = os.path.join(OUT, "trang_thai.json")
NHO_MAY_KHAC = os.path.join(OUT, "acc_may_khac.json")   # ma bam ten dang nhap cua may khac (khong co mat khau)
KHOA = os.path.join(OUT, "dang_chay.lock")
DDMM = dt.datetime.now().strftime("%d%m")
BAO_CAO = os.path.join(OUT, f"bao_cao_{DDMM}.md")
CHO_THU_LAI_GIO, TOI_DA_LAN = 6, 2
KHONG_THU = ("Maximum number of attempts", "banned", "2FA", "email lạ", "suspended",
             "thiếu mail khôi phục")   # 19/12: Microsoft gui ma ve mail shop ma file khong co → thu lai vo ich, xin shop
MS_CHAN = ("quá nhiều lần sai", "Password sign-in isn't available", "429", "too many")
now = lambda: dt.datetime.now().strftime("%H:%M")


def doc(tep, md):
    try: return json.load(open(tep, encoding="utf-8"))
    except (OSError, ValueError): return md


def ghi_bc(dong):
    with open(BAO_CAO, "a", encoding="utf-8") as f: f.write("\n".join(dong) + "\n")
    print("\n".join(dong))


def da_co_nick():
    """Ten dang nhap da co trong cac file lo (chu thuong) — de khong nhap trung."""
    return {str(x.get("ten_dang_nhap", "")).lower() for f in glob.glob(os.path.join(DA, "data", "lo_*.json"))
            for d in [doc(f, [])] for x in (d.values() if isinstance(d, dict) else d) if isinstance(x, dict)}   # lo dang dict {"1": {...}} cung doc


def duong_moi(tep):
    """Duong dan chua co tep nao: them _2, _3... — KHONG BAO GIO ghi de (11/12: 2 file giong 30 ky tu dau ghi de danh sach con_lai)."""
    goc, duoi = os.path.splitext(tep)
    i = 2
    while os.path.exists(tep): tep = f"{goc}_{i}{duoi}"; i += 1
    return tep


def dong_nick(n):
    # 19/12: ghi lai NGUYEN dong goc cua shop (giu token cot 5-7, mail khoi phuc cot 8). Ban cu viet lai 7 cot → mat token + mail khoi phuc.
    if n.get("_dong"): return n["_dong"] + "\n"
    return f"{n['ten_dang_nhap']}|{n['mat_khau']}|{n['email']}|{n['mat_khau_outlook']}|||{n.get('email_khoi_phuc', '')}\n"


def bo_dong_goc(n):
    """Nick ghi vao lo_*.json: bo dong goc (_dong) — cac truong can dung da tach rieng."""
    return {k: v for k, v in n.items() if k != "_dong"}


def bam(ten):
    return hashlib.sha256(ten.strip().lstrip("@").lower().encode()).hexdigest()[:20]


# Chay O MAY KIA qua SSH (gui ca doan, khong can may kia co ban code moi). Chi tra ve ma BAM cua ten dang nhap.
#   gan = acc da gan vao profile (lo_*.json co profile_id) hoac dang dang nhap trong app; cho = con nam trong hop thu.
HOI_ACC = r"""
import glob,json,os,sys,hashlib
sys.path.insert(0,'scripts')
import db_app
b=lambda t:hashlib.sha256(t.strip().lstrip('@').lower().encode()).hexdigest()[:20]
gan,cho=set(),set()
for f in glob.glob('data/lo_*.json'):
    try: d=json.load(open(f,encoding='utf-8'))
    except Exception: continue
    for x in (d.values() if isinstance(d,dict) else d):
        if isinstance(x,dict) and str(x.get('profile_id','')).isdigit() and x.get('ten_dang_nhap'): gan.add(b(str(x['ten_dang_nhap'])))
for (a,) in db_app.ket_noi().execute('select tiktok_account from profiles where deleted_at is null'):
    try: gan.add(b(json.loads(a)['user']['uniqueId']))
    except Exception: pass
for f in glob.glob(os.path.join(os.path.expanduser('~'),'Downloads','Acc tik tok','*.txt')):
    for d in open(f,encoding='utf-8-sig',errors='replace'):
        if '|' in d: cho.add(b(d.split('|')[0]))
print('ACC_JSON'+json.dumps({'gan':sorted(gan),'cho':sorted(cho)}))
"""


def acc_may_khac():
    """→ ({ma bam: ma may}, [canh bao]). Moi may khac trong cum: hoi qua SSH; khong hoi duoc thi dung danh sach 'gan' lan truoc."""
    import base64, zlib
    import cum, may_kia
    co, canh_bao = {}, []
    nho = doc(NHO_MAY_KHAC, {})
    goi = base64.b64encode(zlib.compress(HOI_ACC.encode(), 9)).decode()
    lenh = f"py -X utf8 -c 'import base64,zlib;exec(zlib.decompress(base64.b64decode(''{goi}'')))'"
    toi = doc(os.path.join(DA, "data", "may.json"), {}).get("ma_may")
    for ma in sorted({m.get("ma") for m in cum.ds_may(ca_may_nay=True)} - {toi, None}):
        try:
            _, ra = may_kia.chay(ma, lenh, 90)
            kq = json.loads(next(d for d in ra.splitlines() if d.startswith("ACC_JSON"))[8:])
            nho[ma] = sorted(set(nho.get(ma, [])) | set(kq["gan"]))
            for h in kq["cho"]: co[h] = ma
        except (Exception, SystemExit) as e:
            canh_bao.append(f"- ⚠ Không hỏi được {ma} ({type(e).__name__}) → chỉ dùng danh sách lưu lần trước ({len(nho.get(ma, []))} acc)")
        for h in nho.get(ma, []): co[h] = ma
    json.dump(nho, open(NHO_MAY_KHAC, "w", encoding="utf-8"))
    return co, canh_bao


def doc_file_nick(tep):
    ra, loi = [], 0
    for d in open(tep, encoding="utf-8-sig", errors="replace").read().splitlines():   # -sig: bo BOM cua Notepad
        c = [x.strip() for x in d.strip().split("|")]
        if len(c) < 4 or not c[0] or not c[1] or "@" not in c[2]: loi += d.strip() != ""; continue
        n = {"ten_dang_nhap": c[0], "mat_khau": c[1], "email": c[2], "mat_khau_outlook": c[3], "_dong": d.strip()}
        # 06/12: mail khoi phuc shop cai san (fviainboxes) — PHAI giu, thieu thi Phase 1 doc ma o smvmail nham hop (50 nick 467-516 hong)
        # 19/12: file shop co 7 HOAC 8 cot (user|mk|mail|mk_mail|refresh_token|client_id|cookie|mail_khoi_phuc). Ban cu chi nhan
        #   dung 7 cot → lo ukkkkkkk 359/389 nick mat mail khoi phuc, Microsoft gui ma ve fviainboxes, 0/168 vao. Nay: lay o email CUOI tu cot 5.
        kp = next((x for x in reversed(c[4:]) if re.fullmatch(r"[^@\s]+@[^@\s]+\.[A-Za-z]{2,}", x)), "")
        if kp and kp.lower() != c[2].lower(): n["email_khoi_phuc"] = kp
        # Token doc hop thu Outlook (IMAP/OAuth, nhu dongvanfb): refresh_token "M.C..." + client_id dang GUID
        if len(c) > 5 and c[4].startswith("M.") and re.fullmatch(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}", c[5]):
            n["refresh_token"], n["client_id"] = c[4], c[5]
        # 20/12: cot cookie TikTok cua shop (co "sessionid=") → chay.py dang nhap bang cookie truoc (nhanh nhat, khong can ma)
        ck = next((x for x in c[4:] if "sessionid=" in x), "")
        if ck: n["cookie_tiktok"] = ck
        ra.append(n)
    return ra, loi


def nord_cua(pids):
    c = db_app.ket_noi()
    return {p: (c.execute("select proxy_username from profiles where id=?", (p,)).fetchone() or [""])[0] for p in pids}


def kho_san_sang():
    kho, *_ = bs.kho_va_nord()
    da_nuoi = set(doc(bs.DA_NUOI, []))
    # 22/12 thi nghiem tach server: profile rong dang giu cho (het ngay so → tu tha) khong nhan nick moi
    tn = doc(os.path.join(DA, "data", "thi_nghiem_tach_server_2212.json"), {})
    giu_cho = set(tn.get("giu_cho_rong") or []) if tn.get("trang_thai") == "dang_chay" and str(tn.get("so_ket_qua") or "") >= f"{dt.date.today()}" else set()
    pids = [p for p in kho if p in da_nuoi and p not in giu_cho]
    nd = nord_cua(pids); nhom = {}
    for p in pids: nhom.setdefault(nd[p], []).append(p)
    xoay = []   # xoay vong theo acc Nord de dang nhap song song deu
    while any(nhom.values()):
        for k in list(nhom):
            if nhom[k]: xoay.append(nhom[k].pop(0))
    return xoay


def nhan_file(that, tt):
    """Doc file moi trong hop thu → gan vao profile trong → ghi data/lo_<ten>_<ddmm>.json. → (so nick gan, bao cao)."""
    os.makedirs(HOP_THU, exist_ok=True)
    teps = sorted(glob.glob(os.path.join(HOP_THU, "*.txt")))
    if not teps: return []
    trong, co = kho_san_sang(), da_co_nick()
    may_khac, bc = acc_may_khac()
    for tep in teps:
        nick, loi = doc_file_nick(tep)
        moi, o_may_khac, trung = [], [], 0
        for n in nick:
            u = n["ten_dang_nhap"].lower()
            if u in co: trung += 1; continue
            co.add(u)   # 11/12: cung 1 acc nam trong 2 file cua 1 luot -> chi gan 1 lan
            if bam(u) in may_khac: o_may_khac.append(n)
            else: moi.append(n)
        gan = list(zip(trong, moi)); trong = trong[len(gan):]
        thieu = moi[len(gan):]
        ten = re.sub(r"[^a-zA-Z0-9]+", "_", os.path.splitext(os.path.basename(tep))[0]).strip("_")[:30] or "nick"
        bc.append(f"- File `{os.path.basename(tep)}`: {len(nick)} nick hợp lệ, {loi} dòng lỗi, {trung} trùng → gán {len(gan)} vào profile"
                  + (f", **thiếu {len(thieu)} profile trống** (chờ lượt tạo/nuôi sau)" if thieu else ""))
        if o_may_khac:
            ds_may = ", ".join(sorted({may_khac[bam(n["ten_dang_nhap"])] for n in o_may_khac}))
            bc.append(f"  - ⚠ **{len(o_may_khac)} acc đang ở máy khác ({ds_may}) → KHÔNG nhận**, để riêng ở `trung_may_khac`")
        if not that: continue
        if o_may_khac:
            os.makedirs(os.path.join(HOP_THU, "trung_may_khac"), exist_ok=True)
            with open(duong_moi(os.path.join(HOP_THU, "trung_may_khac", f"{dt.datetime.now():%d%m_%H%M}_{os.path.basename(tep)}")), "w", encoding="utf-8") as f:
                f.writelines(map(dong_nick, o_may_khac))
        if gan:
            lo = os.path.join(DA, "data", f"lo_{ten}_{DDMM}.json")
            if os.path.exists(lo): lo = duong_moi(lo.replace(".json", f"_{dt.datetime.now():%H%M}.json"))
            json.dump([{"profile_id": p, **bo_dong_goc(n)} for p, n in gan], open(lo, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
            shutil.copy2(lo, os.path.join(DA, "data", "sao_luu", os.path.basename(lo)))
            for p, n in gan:
                tt[str(p)] = {"lo": os.path.relpath(lo, DA), "nhan_luc": dt.datetime.now().isoformat(timespec="minutes"),
                              "trang_thai": "cho_dang_nhap", "lan": 0, "phase": 12}
            so_an_toan.ghi(TT, tt)   # 26/12: ghi so TRUOC khi doi tep; dut giua chung thi nick van con trong so
        os.makedirs(os.path.join(HOP_THU, "da_nhan"), exist_ok=True)
        shutil.move(tep, duong_moi(os.path.join(HOP_THU, "da_nhan", f"{dt.datetime.now():%d%m_%H%M}_{os.path.basename(tep)}")))
        if thieu:   # nick chua co cho → tra lai hop thu de lan sau gan tiep
            with open(duong_moi(os.path.join(HOP_THU, f"{ten}_con_lai_{dt.datetime.now():%d%m_%H%M}.txt")), "w", encoding="utf-8") as f:
                f.writelines(map(dong_nick, thieu))
    return bc


def can_dang_nhap(tt):
    ra = []
    for p, x in tt.items():
        if x["trang_thai"] == "cho_dang_nhap": ra.append(int(p))
        elif x["trang_thai"] == "cho_thu_lai" and x["lan"] < TOI_DA_LAN + 1 and \
                dt.datetime.now() >= dt.datetime.fromisoformat(x["thu_lai_luc"]): ra.append(int(p))
    # 04/12: profile DA co acc khac dang nhap (vd Claude dang nhap lo tay vao cung profile) -> KHONG thu lai de khong de acc.
    c = db_app.ket_noi(); bo = []
    for p in ra:
        r = c.execute("select coalesce(tiktok_account,''), coalesce(cookie,'') from profiles where id=?", (p,)).fetchone()
        try: u = (json.loads(r[0] or "{}").get("user") or {}).get("uniqueId") if r else None
        except ValueError: u = None
        if u and r[1] and tt[str(p)].get("lan", 0) > 0:   # lan 0 = vua gan, chua thu lan nao -> cookie cu khong phai cua lo khac
            tt[str(p)]["trang_thai"] = "can_nguoi_xem"
            tt[str(p)]["loi"] = f"profile đã có acc khác đăng nhập (@{u}) → không thử lại | " + str(tt[str(p)].get("loi", ""))[:150]
            bo.append(p)
    if bo: print(f"Bỏ thử lại {bo}: profile đã có acc khác đăng nhập")
    return [p for p in ra if p not in bo]


def dang_nhap(pids, tt, thu_muc):
    """LUONG = ACC NORD (19/12 nguoi dung: "6 luong theo so acc nord"). Moi acc Nord 1 luong; trong luong chay LAN LUOT
    tung phase (phase 2 truoc, phase 12 sau). Truoc chia (Nord, phase) → 9 tien trinh cho 6 acc, 3 cai ngoi cho dieu phoi.
    → {pid: chu loi} cua nick loi."""
    import threading
    nd = nord_cua(pids); nhom = {}
    for p in pids: nhom.setdefault(nd[p], {}).setdefault(tt[str(p)]["phase"], []).append(p)
    os.makedirs(thu_muc, exist_ok=True)

    def mot_luong(i, theo_phase):
        for phase in sorted(theo_phase):
            dong = []
            for p in theo_phase[phase]:
                lo = doc(os.path.join(DA, tt[str(p)]["lo"]), [])
                dong += [x for x in (lo.values() if isinstance(lo, dict) else lo) if int(x["profile_id"]) == p]
            tep = os.path.join(thu_muc, f"luong{i}_phase{phase}.json")
            json.dump(dong, open(tep, "w", encoding="utf-8"), ensure_ascii=False)
            with open(os.path.join(thu_muc, f"luong{i}_phase{phase}.log"), "w", encoding="utf-8") as log:
                subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(DA, "chay.py"), tep, "--phase", str(phase),
                                "--cung-luc", "1", "--dong-sau", "--thu-lai-proxy", "6"], cwd=DA, stdout=log, stderr=subprocess.STDOUT)

    luong = []
    for i, (nord, theo_phase) in enumerate(nhom.items(), 1):
        t = threading.Thread(target=mot_luong, args=(i, theo_phase)); t.start(); luong.append(t)
        print(f"{now()} luồng {i} (1 acc Nord): " + ", ".join(f"{len(v)} nick phase {k}" for k, v in sorted(theo_phase.items())))
        time.sleep(10)
    for t in luong: t.join()
    loi = {}
    for f in glob.glob(os.path.join(thu_muc, "*.log")):
        for d in open(f, encoding="utf-8", errors="replace"):
            m = re.match(r"Profile (\d+) (?:lỗi: )?(.*)", d.strip())
            if m and int(m.group(1)) in pids: loi[int(m.group(1))] = m.group(2)[:200]
    return loi


def dang_nhap_tu_tu(pids, tt, toi_da):
    """Thu 1 nick ngau nhien truoc; Nord con tu choi → dung (gio sau thu 1 nick khac), vao duoc thi chay tiep ca dot."""
    goc = os.path.join(OUT, dt.datetime.now().strftime("%d%m_%H%M"))
    chon = random.sample(pids, min(toi_da, len(pids)))
    loi = dang_nhap(chon[:1], tt, goc + "_thu")
    if "Proxy die" in loi.get(chon[0], "") or len(chon) == 1: return chon[:1], loi, goc
    loi.update(dang_nhap(chon[1:], tt, goc))
    return chon, loi, goc


def xac_nhan(pids):
    c = db_app.ket_noi()
    return {p for p in pids if all(c.execute("select coalesce(tiktok_account,''), coalesce(cookie,''), coalesce(sec_uid,'') "
                                             "from profiles where id=?", (p,)).fetchone() or ["", "", ""])}


def nhan_ket_qua(tt, kq):
    """Cap nhat trang thai nick theo ket_qua.json cua 1 luot gan kenh. -> cac pid da co ket qua."""
    xong = set()
    def dat(p, **k):
        if str(p) in tt: tt[str(p)].update(k); xong.add(int(p))
    for p in kq.get("bat", []): dat(p, trang_thai="xong_bat_lich")
    for p in kq.get("hen_bat", []): dat(p, trang_thai="xong_bat_lich", hen_bat=True)   # 05/12: lich luu TAT, hen_bat_lich.py bat sau N ngay
    for p, ly in kq.get("de_tat", {}).items(): dat(p, trang_thai="gan_kenh_canh_bao", loi=str(ly)[:200])
    for p, ly in kq.get("bo", {}).items():
        if ly == "đã có kênh": dat(p, trang_thai="xong_bat_lich")
    return xong


def chay_gan_kenh(*tham_so):
    """Chay gan_kenh_moi.py -> cac ket_qua.json VUA ghi trong luot nay (20/12: truoc day doc nham ket qua luot cu)."""
    t0 = time.time()
    subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, "gan_kenh_moi.py"), *tham_so, "--that"], cwd=DA)
    return [doc(f, {}) for f in sorted((f for f in glob.glob(os.path.join(DA, "data", "gan_kenh", "*", "ket_qua.json"))
                                        if os.path.getmtime(f) >= t0 - 5), key=os.path.getmtime)]


def gan_kenh(tt):
    """Gan kenh + hen bat lich cho moi nick 'dang_nhap_ok' (gan_kenh_moi.py --that), cap nhat trang thai vao TT."""
    # 26/12: nick vuong lan truoc (YouTube chan luc thu tai...) → thu lai, dat thi hen bat (truoc day nam im mai, 54 nick)
    try:
        import nick_nam_im
        kq = nick_nam_im.cuu(True)
        for p in kq["hen"]:
            if str(p) in tt: tt[str(p)].update(trang_thai="xong_bat_lich", hen_bat=True)
        if kq["hen"]: so_an_toan.ghi(TT, tt); ghi_bc([f"## {now()} Cứu nick nằm im: hẹn bật {len(kq['hen'])} nick {kq['hen']}"])
    except Exception as e: print("nick_nam_im lỗi:", repr(e)[:300])
    # 22/12: luot truoc bi cat giua chung (task het 5 gio / mat dien) → lam NOT truoc, neu khong nick co kenh ma khong ai hen bat lich
    for kq in chay_gan_kenh("--tiep-do-dang"):
        n = nhan_ket_qua(tt, kq)
        so_an_toan.ghi(TT, tt)
        ghi_bc([f"## {now()} Làm nốt lượt gắn kênh bị cắt: {len(n)} nick, HẸN bật {len(kq.get('hen_bat', []))}, để TẮT (cảnh báo) {len(kq.get('de_tat', {}))}"])
    can_kenh = [int(p) for p, x in tt.items() if x["trang_thai"] == "dang_nhap_ok"]
    if not can_kenh: return
    kqs = chay_gan_kenh(",".join(map(str, can_kenh)))
    if not kqs:
        ghi_bc([f"## {now()} Gắn kênh {len(can_kenh)} nick: **LỖI — gan_kenh_moi không ra kết quả** (giữ 'dang_nhap_ok', lượt sau gắn lại)"]); return
    kq = kqs[-1]; nhan_ket_qua(tt, kq)
    so_an_toan.ghi(TT, tt)
    ghi_bc([f"## {now()} Gắn kênh {len(can_kenh)} nick: BẬT lịch {len(kq.get('bat', []))}, HẸN bật sau {bs.doc_cau_hinh().get('nick_moi_cho_ngay', 0)} ngày {len(kq.get('hen_bat', []))}, để TẮT (cảnh báo) {len(kq.get('de_tat', {}))}"
            + (f", **thiếu kênh đã duyệt {len(kq.get('thieu_kenh', []))}** (chờ Claude duyệt kênh tối nay)" if kq.get("thieu_kenh") else "")
            + (f", **kẹt giờ xếp lịch {len(kq.get('ket_gio', []))}**" if kq.get("ket_gio") else "")])


def khoa_song() -> bool:
    try: cu = open(KHOA).read().strip()
    except OSError: return False
    return cu.isdigit() and cu in subprocess.run(["tasklist", "/FI", f"PID eq {cu}"], capture_output=True, text=True, errors="replace").stdout


def viec_nhe() -> int:
    """22/12: tach khoi luot nhap nick (chi con 2 lan/ngay, moi luot co the vai tieng) → bai loi van duoc bu, lich toi han van bat dung gio."""
    if any("lam_moi_app" in x for x in bs.viec_khac_dang_chay()): print("Bỏ qua: đang làm mới app"); return 0
    ma = 0
    if khoa_song(): print("Lượt nhập nick đang chạy → nó tự bật lịch đến hạn ở cuối; ở đây chỉ đăng bù")
    else:
        for tep in ("hen_bat_lich.py", "bat_lo_ngay.py"):
            ma |= subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, tep), "--that"], cwd=DA).returncode
    return ma | subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, "dang_bu.py"), "--that"], cwd=DA).returncode


def main():
    that = "--that" in sys.argv
    if "--viec-nhe" in sys.argv:
        if not that: print("THỬ — sẽ bật lịch đến hạn + đăng bù; thêm --that"); return
        sys.exit(viec_nhe())
    tt = so_an_toan.doc(TT, {})
    if "--chi-gan-kenh" in sys.argv:   # 20/12: chi gan kenh cho nick 'dang_nhap_ok' (vd luot truoc gan_kenh_moi vo)
        print("Cần gắn kênh:", [p for p, x in tt.items() if x["trang_thai"] == "dang_nhap_ok"])
        if not that: return
        if os.path.exists(KHOA):
            cu = open(KHOA).read().strip()
            if cu.isdigit() and cu in subprocess.run(["tasklist", "/FI", f"PID eq {cu}"], capture_output=True, text=True, errors="replace").stdout:
                print("Lượt nick_moi khác đang chạy → thoát"); return
        open(KHOA, "w").write(str(os.getpid()))
        try: gan_kenh(tt)
        finally:
            if os.path.exists(KHOA): os.remove(KHOA)
        return
    # 01/12: bo khoa toan may (truoc day bo luot khi nuoi/an video/buoi sang dang chay — 12 lan). Chi con cho LAM MOI APP;
    # chay 2 ban nick_moi da co KHOA rieng (ben duoi); tranh chap trinh duyet do tool_profile/dieu_phoi.py lo.
    khac = [x for x in bs.viec_khac_dang_chay() if "lam_moi_app" in x]
    if khac:
        print("Bỏ qua lượt này: đang có việc mở profile khác:", khac)
        if not that: print("THỬ — sẽ nhận file:", glob.glob(os.path.join(HOP_THU, "*.txt")), "| cần đăng nhập:", can_dang_nhap(tt))
        return
    if not that:
        print("THỬ — file trong hộp thư:", [os.path.basename(x) for x in glob.glob(os.path.join(HOP_THU, "*.txt"))])
        print("Profile trống đã nuôi sẵn sàng:", len(kho_san_sang()), "| cần đăng nhập/thử lại:", can_dang_nhap(tt))
        print("\n".join(nhan_file(False, tt))); return
    if os.path.exists(KHOA):
        cu = open(KHOA).read().strip()
        if cu.isdigit() and cu in subprocess.run(["tasklist", "/FI", f"PID eq {cu}"], capture_output=True, text=True, errors="replace").stdout:
            print("Lượt nick_moi khác đang chạy → thoát"); return
    open(KHOA, "w").write(str(os.getpid())); tin_xong = None
    try:
        bc = nhan_file(True, tt); so_an_toan.ghi(TT, tt)
        if bc: ghi_bc([f"## {now()} Nhận nick", *bc])
        pids = can_dang_nhap(tt)
        # 16/12 (nguoi dung dong y): Nord tu choi proxy → data/nick_moi/han_che.json {"tu": gio bat dau lai, "toi_da": so nick/dot}
        hc = doc(os.path.join(OUT, "han_che.json"), {})
        if pids and hc:
            if dt.datetime.now() < dt.datetime.fromisoformat(hc.get("tu", "2000-01-01T00:00")):
                print(f"Tam dung dang nhap den {hc['tu']}"); pids = []
            else:
                pids, loi, thu_muc = dang_nhap_tu_tu(pids, tt, hc.get("toi_da", 10))
        if pids:
            if not hc: loi = dang_nhap(pids, tt, os.path.join(OUT, dt.datetime.now().strftime("%d%m_%H%M")))
            ok = xac_nhan(pids); dong = [f"## {now()} Đăng nhập {len(pids)} nick: vào được {len(ok)} (xác nhận bằng DB)"]
            for p in pids:
                x = tt[str(p)]; x["lan"] += 1
                if p in ok: x["trang_thai"] = "dang_nhap_ok"; x["dang_nhap_luc"] = dt.datetime.now().isoformat(timespec="minutes"); continue
                chu = loi.get(p, "không rõ (xem log)"); x["loi"] = chu
                if "Proxy die" in chu: x["lan"] -= 1   # 16/12: Nord tu choi proxy, khong phai loi nick → khong tinh vao so lan thu
                if any(k.lower() in chu.lower() for k in KHONG_THU) or x["lan"] > TOI_DA_LAN:
                    x["trang_thai"] = "can_nguoi_xem"; dong.append(f"- #{p}: **DỪNG, cần bạn xem** — {chu}")
                else:
                    x["trang_thai"] = "cho_thu_lai"; x["phase"] = 2 if "Outlook" in chu else 12
                    # 19/12: "bo qua vi profile khac bao proxy chet" = CHUA thu nick nay → luot sau (1 gio), khong doi 6 gio
                    gio = 1 if "bỏ qua vì profile khác" in chu else CHO_THU_LAI_GIO
                    x["thu_lai_luc"] = (dt.datetime.now() + dt.timedelta(hours=gio)).isoformat(timespec="minutes")
                    dong.append(f"- #{p}: lỗi «{chu}» → thử lại phase {x['phase']} lúc {x['thu_lai_luc'][11:16]}")
            so_an_toan.ghi(TT, tt); ghi_bc(dong)
            tin_xong = (len(pids), len(ok), sum(tt[str(p)]["trang_thai"] == "can_nguoi_xem" for p in pids))
        gan_kenh(tt)
        # 04/12: lich da hen "chua dang voi" (gan_kenh_moi --hen-bat-ngay) -> toi han thi bat (scripts/hen_bat_lich.py)
        subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, "hen_bat_lich.py"), "--that"], cwd=DA)
        # 10/12: lo nguoi dung cho bat luon 2 bai/ngay (cau_hinh.json "lo_bat_ngay")
        subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, "bat_lo_ngay.py"), "--that"], cwd=DA)
        # dang bu bai loi: tu 22/12 la task rieng 'dang bu bai loi' (--viec-nhe), khong cho luot nhap nick nua
        # 09/12 nguoi dung: "nhieu cai khong co ghi chu, toi chang nam duoc tinh hinh" -> moi luot cham lai suc khoe (chi doc)
        # + cap nhat o GHI CHU profile (chi ghi nick doi tinh hinh; giu ghi tay sau '‖'). Loi o day khong lam hong luot.
        try:
            subprocess.run([sys.executable, "-X", "utf8", "-u", os.path.join(S, "ghi_chu_tu_dong.py"), "--that"], cwd=DA,
                           stdout=open(os.path.join(OUT, "ghi_chu_tu_dong.log"), "a", encoding="utf-8"), stderr=subprocess.STDOUT, timeout=900)
        except Exception as e:
            print("ghi_chu_tu_dong lỗi:", e)
        if tin_xong:   # 24/12 nguoi dung duyet: nhap lo nick xong thi bao dien thoai (dem khuya de sang)
            import cum, loi_bao, thong_bao
            thong_bao.tin(*loi_bao.dang_nhap_xong(cum.may_nay()["ma_may"], *tin_xong))
    finally:
        if os.path.exists(KHOA): os.remove(KHOA)


if __name__ == "__main__":
    main()
