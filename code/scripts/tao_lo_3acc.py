"""BẢN MẪU. Tạo <tien_to_ten_profile><tu>..<den> (data/cau_hinh.json) vào folder FOLDER_ID, Nord US, chia đều acc Nord theo id:
Chrome: từ 06/12 mọi profile tạo mới = 158 (CHROME_MOI; người dùng chốt sau khi so 158 thắng 150). Trước đó 150 / chia đôi 150-158.
Mỗi acc Nord tối đa TOI_DA_MOI_ACC profile (người dùng chốt 250, 29/11): acc đầy thì bỏ qua; mọi acc đầy → DỪNG, mã thoát 3.
bảng ACC_THEO_DU: số dư (id % số acc) → id trong bảng nord_accounts.
Mỗi profile 1 server riêng: app chọn trúng server đã dùng thì proxy_set sang server trống cùng thành phố, cùng acc.
Thành phố: xoay vòng, thành phố đang ít profile đứng trước. Ổ chứa thư mục profile < 3 GB thì dừng
(từ 20/10 thư mục profile là junction sang ổ E).
Acc đích đang bị Nord từ chối (bài đăng gần nhất qua acc đó là 407, hoặc vừa tạo lỗi "aborted") → tạm tạo bằng acc
còn sống, ghi "acc_dich"; tạo xong chạy --doi-ve-acc-dich để proxy_set về acc đích (chỉ ghi DB, giữ server).
Nhịp: mỗi acc nhận 1 server mới tối đa mỗi NGHI_MOT_ACC giây (3 acc sống → cách 90 s, 2 acc → 135 s).
Dùng: python -X utf8 tao_lo_3acc.py 351 500 [--thu]   (kết quả: ket_qua_tao_351.jsonl)
      python -X utf8 tao_lo_3acc.py 351 500 --doi-ve-acc-dich [--that]
"""
import sys, json, time, datetime as dt, os, sqlite3, shutil
from collections import Counter
sys.stdout.reconfigure(encoding="utf-8", line_buffering=True); sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from mcp import call
DB = __import__("db_app").DB.replace(chr(92), "/")
DU_AN = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
THU_MUC_PROFILE = os.path.expandvars(r"%APPDATA%\tiktokmanager\profiles")   # junction → E:\TiktokManagerData\profiles
NGHI_MOT_ACC, CHO_LOI, LOAD_MAX, O_TOI_THIEU = 270, 900, 50, 3 * 2**30
# id % (số acc) → id acc Nord. 02/12: tự đọc bảng nord_accounts của app (máy nào cũng chạy được; máy chính = {0:1,1:2,2:3,3:4} như cũ)
ACC_THEO_DU = {i: a for i, (a,) in enumerate(__import__("db_app").ket_noi().execute("select id from nord_accounts order by id"))}
TOI_DA_MOI_ACC = 250   # người dùng chốt 29/11: mỗi acc Nord tối đa 250 profile
CHROME = "150"         # 29/11 người dùng: "158 chưa chứng minh thì 150 ổn định hơn". 150: 188 nick đăng nhập, 507 bài OK/7 lỗi;
                       # 158: 1 nick đăng nhập, 0 bài. Chỉ đổi khi nhóm 158 (US202–US269, id 203–270, 68 profile) chạy ổn ≥ 7 ngày, so số liệu.
# 01/12 A/B CHROME SẠCH (người dùng: "test chrome 150 với 158"): profile id >= 398 → (id // 4) % 2 == 1 dùng 158, còn lại 150.
# Độc lập với nhóm nuôi (id chẵn/lẻ, ab_nuoi.py) và acc Nord (id % 4) → so được cả 2 thí nghiệm cùng lúc. So bằng chrome_version trong DB.
AB_CHROME_TU_ID = 398


# 05/12 nguoi dung: "do chi so thay 158 len co ve tot hon ... cu chia test di" (cung dot id 150-300: 158 fl TV 6 / +7,8 fl/ngay,
#   150: 2 / +3,1). Roi: "dung xoay 7 ban lam gi ca, dung 2 ban thoi 150 voi 158" -> MOI nick moi (TEST lan ngach manh) chia
#   150/158 xen ke theo chuc id (id//10): trong 1 chuc chan/le (nuoi A/B) deu nhau, khong dinh acc Nord (id%4).
CHROME_AB = ["150", "158"]


# 06/12 15:05 NGUOI DUNG CHOT "Chuyen 100% 158": ket qua so 06/12 cung lo ngay (158: view TV 622 / 0view 1% / bop 2,2%
#   vs 150: 246 / 6,1% / 7%) -> MOI profile tao moi tu nay dung 158, bo chia doi. Nick cu GIU NGUYEN ban dang chay.
#   Muon quay lai chia doi: CHROME_MOI = None.
CHROME_MOI = "158"


def chrome_cho(id_du_kien):
    i = int(id_du_kien)
    if CHROME_MOI: return CHROME_MOI
    if i < AB_CHROME_TU_ID: return CHROME
    return CHROME_AB[(i // 10) % len(CHROME_AB)]
from cau_hinh import doc as _doc_cau_hinh
TIEN_TO = _doc_cau_hinh()["tien_to_ten_profile"]
FOLDER_ID = __import__("db_app").ket_noi().execute("select id from folders where name=?", (_doc_cau_hinh()["folder_chinh"],)).fetchone()[0]   # 02/12: theo tên folder chính (máy chính = 2 "Acc đang nuôi")
now = lambda: dt.datetime.now().strftime("%H:%M:%S")
out = None   # ket_qua_tao_<tu>.jsonl, mở trong main
VI_TRI_CUOI = [0]   # chỉ số thành phố vừa dùng — lỗi thì lần sau bỏ qua thành phố này
LOI_ACC = {}        # id acc Nord → lúc profiles_create bằng acc đó lỗi "aborted"

def J(r):
    chu = r["result"]["content"][0]["text"]
    try: return json.loads(chu)
    except ValueError: return {"success": False, "error": chu}   # app trả lỗi dạng chữ

def db(sql, *a):
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True); r = c.execute(sql, a).fetchall(); c.close(); return r

def da_dung():
    """Server đã có profile dùng: ở máy này + ở máy khác (data/server_may_khac.json, do trao_doi_may.py nhập ghi)
    + 16/12: server thuộc phần máy khác (luật chia chẵn/lẻ trong nord_chung) — 2 máy tạo cùng lúc cũng không trùng."""
    import nord_chung
    try:   # 16/12: hỏi lại máy khác tối đa 1 phút/lần (trước: 1 lần đầu lô → lô dài vài giờ dùng danh sách cũ)
        import trao_doi_may; trao_doi_may.cap_nhat(im_lang=True, toi_thieu_giay=60)
    except Exception: pass
    return {r[0] for r in db("select proxy_host from profiles where proxy_host<>''")} | nord_chung.host_may_khac()

def server_trong(city, dung):
    sv = J(call("nord_servers", {"country": "US", "city": city, "limit": 30})).get("servers") or []
    return [s for s in sorted(sv, key=lambda s: s["load"]) if s["hostname"] not in dung and s["load"] <= LOAD_MAX]

def thu_tu_thanh_pho():
    ban_do = json.load(open(os.path.join(DU_AN, "data", "nord_thanh_pho_us.json"), encoding="utf-8"))
    cua = {s["hostname"]: city for city, ds in ban_do.items() for s in ds}
    dem = Counter(cua.get(h) for h, in db("select proxy_host from profiles where deleted_at is null"))
    dung = da_dung()   # bỏ thành phố đã hết server trống, đỡ gọi nord_servers vô ích mỗi profile
    con = [c for c in ban_do if any(s["hostname"] not in dung for s in ban_do[c])]
    return sorted(con, key=lambda c: (dem[c], c)), dem

def nhan(acc): return db("select label from nord_accounts where id=?", acc)[0][0]

def acc_bi_chan(acc):
    """Chỉ đọc DB, không tốn phiên Nord: tạo bằng acc này lỗi "aborted" trong 30 phút qua, hoặc lượt đăng bài
    gần nhất (trong 60 phút) có kết quả rõ — OK hay 407 — của profile dùng acc này là 407."""
    if time.time() - LOI_ACC.get(acc, 0) < 1800: return True
    moc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=60)).strftime("%Y-%m-%dT%H:%M:%S")
    r = db("""select h.result from post_history h join profiles p on p.id = h.profile_id
              join nord_accounts n on n.username = p.proxy_username
              where n.id = ? and h.posted_at >= ? and (h.result = 'success' or h.error like '%407%')
              order by h.posted_at desc limit 1""", acc, moc)
    return bool(r) and r[0][0] != "success"

def so_profile_acc(acc):
    """Số profile (chưa xoá) đang dùng acc Nord này — đếm theo proxy_username trong DB."""
    return db("""select count(*) from profiles p join nord_accounts n on n.username = p.proxy_username
                 where n.id = ? and p.deleted_at is null""", acc)[0][0]

def acc_day(acc): return so_profile_acc(acc) >= TOI_DA_MOI_ACC

def chon_acc(pid):
    """→ (acc dùng, acc đích, số acc còn sống). Acc đích bị chặn thì xen kẽ các acc còn sống.
    Acc đã đủ TOI_DA_MOI_ACC profile không nhận thêm; mọi acc đầy → DỪNG (mã 3)."""
    con_cho = [a for a in sorted(set(ACC_THEO_DU.values())) if not acc_day(a)]
    if not con_cho:
        print(f"{now()} DỪNG: mọi acc Nord đã đủ {TOI_DA_MOI_ACC} profile — cần mua thêm acc Nord"); sys.exit(3)
    dich = ACC_THEO_DU[pid % len(ACC_THEO_DU)]
    if dich not in con_cho: dich = con_cho[pid % len(con_cho)]
    song = [a for a in con_cho if not acc_bi_chan(a)]
    if dich in song or not song: return (dich if song else None), dich, len(song)
    return song[(pid // len(ACC_THEO_DU)) % len(song)], dich, len(song)

CHUNG_SERVER = "--chung-server" in sys.argv   # 18/12 nguoi dung "Dong y chung server": het server trong → 2 profile/server
TEP_CAP = os.path.join(DU_AN, "data", "chung_server_cap.jsonl")

def server_ghep(u_moi):
    """18/12: het server trong → server thuong may nay dang dung cho DUNG 1 profile (luat chung_server_nord.py 16/12):
    khong DIP / khong phan may khac / khong dien thoai; ban ghep co bai OK 24h (server con song), khac acc Nord, khong da ban,
    khong thuoc 10% nick nhieu view. Uu tien ban ghep tat lich roi it view. → (host, id ban ghep) hoac (None, None)."""
    import nord_chung, glob
    cam = nord_chung.host_may_khac()
    ds = db("""select p.id, p.proxy_host, p.proxy_username, coalesce(s.enabled,0), coalesce(f.name,'') from profiles p
               left join profile_schedules s on s.profile_id=p.id left join folders f on f.id=p.folder_id
               where p.deleted_at is null and p.proxy_host like 'us%.proxy.nordvpn.com'""")
    dem = Counter(r[1] for r in ds)
    try: da_ban = set(map(int, json.load(open(os.path.join(DU_AN, "data", "da_ban.json"), encoding="utf-8")) or []))
    except (OSError, ValueError): da_ban = set()
    moc = (dt.datetime.utcnow() - dt.timedelta(hours=24)).isoformat()
    ok24 = {r[0] for r in db("select distinct profile_id from post_history where result='success' and posted_at>=?", moc)}
    view = {}
    for t in sorted(glob.glob(os.path.join(DU_AN, "data", "luot_xem", "[0-9]*.jsonl")), key=os.path.getmtime)[-3:]:
        for d in open(t, encoding="utf-8"):
            try: x = json.loads(d)
            except ValueError: continue
            if x.get("ok"): view[x["pid"]] = sum((v.get("play") or 0) for v in x.get("video") or [])
    vs = sorted(view.values()); top = vs[-max(1, len(vs) // 10)] if vs else 10 ** 12
    ban = [(bat, view.get(pid, 0), pid, h) for pid, h, u, bat, fol in ds
           # luat chia chan/le (CamDung) chi de 2 may khong boc trung server MOI; server may nay DA dung thi ghep duoc
           if dem[h] == 1 and not set.__contains__(cam, h) and not nord_chung.la_dip(h) and pid in ok24 and u != u_moi and pid not in da_ban
           and "BÁN" not in fol.upper() and view.get(pid, 0) < top]
    if not ban: return None, None
    _, _, pid, h = min(ban)
    return h, pid

def dang_ky_kho(ids):
    """18/12: profile tao TAY (khong qua buoi_sang) khong co trong kho_dang_ky.json → nick_moi.py khong bao gio gan nick
    (M2 28 profile #753-#799 nam trong tu 13-15/12). Tao xong la dang ky kho; bo nuoi (cau_hinh nuoi_profile_moi=false)
    thi danh dau da_nuoi luon. Tra ve so id moi them."""
    ids = {int(i) for i in ids}
    if not ids: return 0
    bs_dir = os.path.join(DU_AN, "data", "buoi_sang")
    def _them(ten):
        tep = os.path.join(bs_dir, ten)
        try: cu = set(json.load(open(tep, encoding="utf-8")))
        except (OSError, ValueError): cu = set()
        if ids - cu: json.dump(sorted(cu | ids), open(tep, "w", encoding="utf-8"))
        return len(ids - cu)
    n = _them("kho_dang_ky.json")
    if not _doc_cau_hinh().get("nuoi_profile_moi", True): _them("da_nuoi.json")
    return n

def tao_mot(n, thanh_pho, vi_tri):
    ten = f"{TIEN_TO}{n}"
    co = db("select id, length(coalesce(profile_json, '')) from profiles where name=? and deleted_at is null", ten)
    if co:   # app có thể đã tạo bản ghi nhưng sinh vân tay lỗi (timeout) → vân tay "{}", profile không mở được
        canh_bao = " — CẢNH BÁO: vân tay trống, bỏ vào thùng rác rồi tạo lại" if co[0][1] < 10 else ""
        h = (db("select proxy_host from profiles where id=?", co[0][0]) or [("",)])[0][0] or ""
        if h and (h in __import__("nord_chung").host_may_khac() or db("select count(*) from profiles where proxy_host=? and deleted_at is null", h)[0][0] > 1):
            canh_bao += f" — CẢNH BÁO: proxy {h.split('.')[0]} TRÙNG máy khác/nick khác, cần đổi server"   # 16/12: trước bỏ qua im lặng
        print(f"{now()} {ten}: đã có (id={co[0][0]}), bỏ qua{canh_bao}"); return vi_tri, 0
    if shutil.disk_usage(THU_MUC_PROFILE).free < O_TOI_THIEU:
        print(f"{now()} DỪNG: ổ chứa thư mục profile còn dưới 3 GB"); sys.exit(2)
    id_du_kien = db("select seq from sqlite_sequence where name='profiles'")[0][0] + 1
    acc, dich, so_song = chon_acc(id_du_kien)
    if acc is None:
        print(f"{now()} {ten}: cả 3 acc Nord đang bị từ chối → chờ {CHO_LOI // 60} phút"); time.sleep(CHO_LOI)
        return vi_tri, 0
    dung = da_dung(); trong = []
    city = thanh_pho[vi_tri % len(thanh_pho)] if thanh_pho else "Ashburn"   # 18/12: het thanh pho trong (che do chung server)
    for _ in range(len(thanh_pho)):                      # tìm thành phố còn server trống
        city = thanh_pho[vi_tri % len(thanh_pho)]; VI_TRI_CUOI[0] = vi_tri; vi_tri += 1
        trong = server_trong(city, dung)
        if trong: break
    d = J(call("profiles_create", {"name": ten, "folderId": FOLDER_ID, "chromeVersion": chrome_cho(id_du_kien),
                                    "nordVpn": {"country": "US", "city": city, "accountId": acc}}, timeout=900))   # 15/12: app M2 tai nang → tao >300s bi coi la loi roi cho 15 phut (21 profile/3 gio)
    if not d.get("success"):
        if "aborted" in str(d.get("error")): LOI_ACC[acc] = time.time()
        raise RuntimeError(f"[{nhan(acc)}] " + json.dumps(d, ensure_ascii=False)[:300])
    pid, host = d["id"], d["nord"]["server"]["hostname"]
    if pid != id_du_kien: print(f"  ! id thực {pid} khác dự kiến {id_du_kien} → acc theo id dự kiến")
    ghi_chu = ""
    if host in dung:                                      # trùng server có sẵn → đổi sang server trống cùng thành phố
        moi = next((s["hostname"] for s in trong if s["hostname"] != host), None)
        if not moi:   # 15/12: thanh pho het server trong → StopIteration (loi rong), profile da tao nhung proxy trung; tim o thanh pho khac
            # nord_servers chi tra 30 server/thanh pho → lay thang tu danh sach day du data/nord_thanh_pho_us.json
            ban2 = json.load(open(os.path.join(DU_AN, "data", "nord_thanh_pho_us.json"), encoding="utf-8"))
            for c2 in thanh_pho:
                for sv2 in sorted(ban2.get(c2, []), key=lambda x: x.get("load", 0)):
                    # 18/12: bo socks-us* (khong phai proxy https:89 → hong, xem chung_server_nord.py); chi lay usNNNN
                    if sv2["hostname"].startswith("us") and sv2["hostname"] not in dung and sv2["hostname"] != host and sv2.get("load", 0) <= LOAD_MAX:
                        moi, city = sv2["hostname"], c2; break
                if moi: break
        u, p = db("select proxy_username, proxy_password from profiles where id=?", pid)[0]
        ghep = None
        if not moi and CHUNG_SERVER:
            moi, ghep = server_ghep(u)
            if not moi: print(f"{now()} DỪNG: hết server trống và hết server ghép được (profile {pid} đã tạo, proxy trùng {host} — đổi tay)"); sys.exit(4)
            city = "chung"
        if not moi: raise RuntimeError(f"het server trong o moi thanh pho (profile {pid} da tao, proxy trung {host})")
        r = J(call("proxy_set", {"items": [{"profile": pid, "proxy": f"https://{moi}:89:{u}:{p}"}]}))
        if not r.get("ok"): raise RuntimeError(f"proxy_set lỗi {r}")
        ghi_chu, host = f" (app chọn {host.split('.')[0]} đã có người dùng → đổi sang {moi.split('.')[0]})", moi
        if ghep:
            ghi_chu += f" CHUNG server với #{ghep}"
            with open(TEP_CAP, "a", encoding="utf-8") as f:
                f.write(json.dumps({"luc": dt.datetime.now().isoformat(timespec="seconds"), "profile": pid, "ghep_voi": ghep, "host": moi}) + "\n")
    na, u = db("select nord_account_id, proxy_username from profiles where id=?", pid)[0]
    acc_that = {r[0]: r[1] for r in db("select username, label from nord_accounts")}.get(u)
    tam = "" if acc == dich else f" (tạm thay {nhan(dich)} đang bị chặn)"
    print(f"{now()} {ten}: OK id={pid} {host.split('.')[0]} {city} | {acc_that}{tam}{ghi_chu}")
    out.write(json.dumps({"ten": ten, "id": pid, "host": host, "city": city, "acc": acc_that, "acc_dich": nhan(dich),
                          "nord_account_id": na}, ensure_ascii=False) + "\n"); out.flush()
    dang_ky_kho([pid])
    return vi_tri, so_song

def doi_ve_acc_dich(tep, that):
    """proxy_set profile tạo tạm bằng acc khác về acc đích (giữ server). Acc đích còn bị chặn thì để lại."""
    tk = {r[0]: r[1:] for r in db("select label, username, password from nord_accounts")}
    id_acc = {r[1]: r[0] for r in db("select id, label from nord_accounts")}
    can = [x for x in map(json.loads, open(tep, encoding="utf-8")) if x.get("acc_dich", x["acc"]) != x["acc"]]
    lam, cho = [], []
    for x in can:
        host, u = db("select proxy_host, proxy_username from profiles where id=? and deleted_at is null", x["id"])[0]
        if u == tk[x["acc_dich"]][0]: continue                      # đã về acc đích
        (cho if acc_bi_chan(id_acc[x["acc_dich"]]) else lam).append((x["id"], host, x["acc_dich"]))
    print(f"Cần đổi về acc đích: {len(lam)}; acc đích còn bị chặn, để sau: {len(cho)} {[i for i, _, _ in cho]}")
    for pid, host, a in lam: print(f"  {pid} {host.split('.')[0]} → {a}")
    if not that or not lam: return
    for k in range(0, len(lam), 10):
        items = [{"profile": pid, "proxy": f"https://{host}:89:{tk[a][0]}:{tk[a][1]}"} for pid, host, a in lam[k:k + 10]]
        r = J(call("proxy_set", {"items": items}))
        if not r.get("ok"): print("proxy_set lỗi", r); sys.exit(1)
    sai = [pid for pid, host, a in lam if db("select proxy_type, proxy_host, proxy_port, proxy_username from profiles where id=?", pid)[0]
           != ("https", host, 89, tk[a][0])]
    print(f"Đã đổi {len(lam)}, đọc lại DB sai: {sai or 0}")

if __name__ == "__main__":
    so = [a for a in sys.argv[1:] if not a.startswith("--")]
    tu, den = int(so[0]), int(so[1]); vi_tri = int(so[2]) if len(so) > 2 else 0
    if "--dang-ky-kho" in sys.argv:   # 18/12: dang ky kho cho profile lo da tao (ket_qua_tao_<tu>.jsonl), chua dang nhap
        tep = os.path.join(DU_AN, f"ket_qua_tao_{tu}.jsonl")
        ids = [x["id"] for x in map(json.loads, open(tep, encoding="utf-8")) if tu <= int(str(x["ten"])[len(TIEN_TO):] or 0) <= den]
        trong = {r[0] for r in db("select id from profiles where deleted_at is null and coalesce(tiktok_account,'')='' and coalesce(cookie,'')=''")}
        print(f"Đăng ký kho: {dang_ky_kho([i for i in ids if i in trong])} id mới / {len(ids)} trong lô"); sys.exit(0)
    if "--doi-ve-acc-dich" in sys.argv:
        doi_ve_acc_dich(f"ket_qua_tao_{tu}.jsonl", "--that" in sys.argv); sys.exit(0)
    try:   # 10/12: cap nhat server cac may khac da dung truoc khi chon server (toi da 10 phut/lan)
        import trao_doi_may
        trao_doi_may.cap_nhat(im_lang=True, toi_thieu_giay=600)
    except Exception as loi:
        print(f"{now()} [nord] khong cap nhat server may khac ({type(loi).__name__}) — dung ban cu")
    thanh_pho, dem = thu_tu_thanh_pho()
    print(f"{now()} Thành phố còn server trống, ít profile trước ({len(thanh_pho)}):", ", ".join(f"{c} {dem[c]}" for c in thanh_pho))
    print(f"{now()} Acc Nord đang bị từ chối:", [nhan(a) for a in sorted(set(ACC_THEO_DU.values())) if acc_bi_chan(a)] or "không")
    if "--thu" in sys.argv: sys.exit(0)
    out = open(f"ket_qua_tao_{tu}.jsonl", "a", encoding="utf-8")
    loi_lien, n = 0, tu
    while n <= den:
        try:
            ten = f"{TIEN_TO}{n}"
            vi_tri, so_song = tao_mot(n, thanh_pho, vi_tri); loi_lien = 0
            if not so_song and not db("select id from profiles where name=? and deleted_at is null", ten): continue  # đã chờ acc, thử lại
            n += 1
            if so_song and n <= den: time.sleep(NGHI_MOT_ACC / so_song)
        except Exception as e:
            loi_lien += 1; vi_tri = VI_TRI_CUOI[0] + 1   # thử lại ở thành phố kế tiếp, không quay lại server vừa lỗi
            print(f"{now()} {TIEN_TO}{n}: LỖI ({loi_lien}/3) {type(e).__name__} {str(e)[:300]}")
            if loi_lien >= 3: print(f"{now()} DỪNG"); sys.exit(1)
            time.sleep(CHO_LOI)
    print(f"{now()} XONG {tu}..{den} vi_tri={vi_tri}")
