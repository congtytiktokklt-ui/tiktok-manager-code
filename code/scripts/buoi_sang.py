"""VIEC BUOI SANG (Windows task 04:30 goi; 23/12 doi tu 07:00 de 7h40 nguoi dung xem web da co so moi).

    py -X utf8 -u scripts/buoi_sang.py            # THU: chi dem kho + suc chua Nord, in ke hoach (khong quet, khong tao)
    py -X utf8 -u scripts/buoi_sang.py --that     # lam that ca luot

Lam lan luot:
  1. quet_hang_ngay.py (follower + video hut + tinh hinh dang bai) — chi mo "profile doc"
  2. Dem KHO = profile trong san sang gan nick: folder chinh, chua co nick/cookie, khong phai profile doc,
     khong nam trong file lo nick nao (data/lo_*.json), khong trong data/buoi_sang/loai_tru.json
  3. Suc chua Nord: moi acc toi da TOI_DA_MOI_ACC (250). Con cho < so can tao, hoac acc nao >= 90% → canh bao trong bao cao
  4. Ghi bao cao data/buoi_sang/bao_cao_<ddmm>.md (phan 1): nhac MUA nick = so profile se san sang hom nay
  5. Tao (MUC_KHO - kho) profile moi bang tao_lo_3acc.py (tu ne acc Nord day, nhip ~1 profile/70 giay)
  6. Nuoi moi profile trong kho chua nuoi bang nuoi_profile.py (4 luong theo Nord, ~12 phut/profile)
  7. Ghi bao cao phan 2 (ket qua tao + nuoi)
Khoa: data/buoi_sang/dang_chay.lock (co pid). Viec mo profile khac (chay.py dang nhap, soi Studio...) dang chay → bo qua 5–6, ghi vao bao cao.
"""
import glob, json, os, re, subprocess, sys, time
import datetime as dt

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
import db_app
from cau_hinh import doc as doc_cau_hinh

MUC_KHO = 50            # nguoi dung chot 29/11: moi ngay co san ~50 profile trong da nuoi
TOI_DA_MOI_ACC = 250    # nguoi dung chot 29/11
BS = os.path.join(DA, "data", "buoi_sang"); os.makedirs(BS, exist_ok=True)
DDMM = dt.datetime.now().strftime("%d%m")
BAO_CAO = os.path.join(BS, f"bao_cao_{DDMM}.md")
DA_NUOI = os.path.join(BS, "da_nuoi.json")
# 29/11: KHO chi gom profile do CHINH buoi_sang tao (so dang ky) — khong dem nham profile phien/nguoi khac vua tao cho lo rieng
SO_KHO = os.path.join(BS, "kho_dang_ky.json")
KHOA = os.path.join(BS, "dang_chay.lock")
VIEC_MO_PROFILE = ("lam_moi_app", "chay.py", "nuoi_profile.py", "soi_studio", "quet_vi_pham", "xoa_sau_soi", "doi_hang_loat", "tao_lo_3acc", "nick_moi.py", "an_video_cu")
now = lambda: dt.datetime.now().strftime("%H:%M")


def doc_json(tep, mac_dinh):
    try: return json.load(open(tep, encoding="utf-8"))
    except (OSError, ValueError): return mac_dinh


def ghi_bao_cao(dong, moi=False):
    with open(BAO_CAO, "w" if moi else "a", encoding="utf-8") as f: f.write("\n".join(dong) + "\n")


def chay(*args):
    print(f"\n{now()} >>>", " ".join(os.path.basename(a) for a in args), flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", "-u", *args], cwd=DA).returncode


def viec_khac_dang_chay():
    """Tien trinh python khac dang mo profile hang loat (luat: moi luc chi 1 luot mo hang loat)."""
    r = subprocess.run(["powershell", "-NoProfile", "-Command",
                        "Get-CimInstance Win32_Process -Filter \"Name like 'py%'\" | % { \"$($_.ProcessId)`t$($_.CommandLine)\" }"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace").stdout
    ra = []
    for d in r.splitlines():
        pid, _, cmd = d.partition("\t")
        if pid.strip() == str(os.getpid()) or "buoi_sang.py" in cmd: continue
        if any(v in cmd for v in VIEC_MO_PROFILE): ra.append(cmd.strip()[:120])
    return ra


def soi_va_xoa_nick_hut():
    """Soi Studio nick HUT dang bat lich + TU XOA video bi go (status 141). Nguoi dung cho phep 29/11 (cau_hinh tu_xoa_video_bi_go)."""
    vp = os.path.join(DA, "data", "vi_pham_studio")
    doc_ds = lambda f: set(re.findall(r"\d+", open(f, encoding="utf-8").read())) if os.path.exists(f) else set()
    hut = doc_ds(os.path.join(vp, f"ds_hut_quet_{DDMM}.txt"))
    hom_qua = (dt.datetime.now() - dt.timedelta(days=1)).strftime("%d%m")
    bop_moi = doc_ds(os.path.join(vp, f"ds_co_bop_{DDMM}.txt")) - doc_ds(os.path.join(vp, f"ds_co_bop_{hom_qua}.txt"))  # chi nick MOI bi gan co
    pids = sorted(hut | bop_moi, key=int)
    ds = os.path.join(vp, f"ds_soi_sang_{DDMM}.txt")
    open(ds, "w", encoding="utf-8").write(",".join(pids))
    if not pids: ghi_bao_cao(["## 1b. Soi Studio nick hụt / mới bị gắn cờ", "- Không có nick nào → không cần soi", ""]); return
    ghi_bao_cao([f"- Soi: {len(hut)} nick hụt + {len(bop_moi - hut)} nick mới bị gắn cờ bóp"])
    moc = dt.datetime.now().strftime("%Y-%m-%dT%H:%M")
    lenh = [os.path.join(S, "soi_studio_ca_lo.py"), ds, "--moc", moc]
    if doc_cau_hinh().get("tu_xoa_video_bi_go"): lenh += ["--xoa-moi", "60"]
    ma = chay(*lenh)
    kq = {}
    for f in sorted(glob.glob(os.path.join(DA, "data", "vi_pham_studio", "studio_*.jsonl")))[-2:]:
        for d in open(f, encoding="utf-8"):
            x = json.loads(d)
            if x.get("luc", "") >= moc: kq[x["pid"]] = x
    go = {p: [b for b in x.get("an", []) if b.get("status") == 141] for p, x in kq.items()}
    khoa = [p for p, x in kq.items() if "suspended" in str(x.get("status_msg", ""))]
    ghi_bao_cao(["## 1b. Soi Studio nick hụt" + (" + tự xoá video bị gõ" if "--xoa-moi" in lenh else ""),
                 f"- Mốc soi {moc}, {len(pids)} nick cần soi, đọc được {len(kq)} (còn lại = CHƯA KIỂM), mã thoát {ma}",
                 f"- Nick có video bị gõ (141): {sum(1 for v in go.values() if v)} nick / {sum(len(v) for v in go.values())} video",
                 *( [f"- ⚠ Nick BỊ TẠM KHOÁ: {khoa} — cần bạn quyết tắt lịch"] if khoa else []),
                 f"- Chi tiết: data/vi_pham_studio/studio_<ngày>.jsonl (từ mốc {moc}); xoá ghi ở data/xoa_tay.json", ""])


def sua_loi_nhe():
    """Lich dang BAT ma hang cho < 9 video: dua video loi ve cho (reset-errored), van thieu thi nap lai tu kenh."""
    from mcp import may
    c = db_app.ket_noi()
    ds = c.execute("""select s.profile_id, coalesce(sum(v.status='pending'),0), coalesce(sum(v.status='error'),0)
                      from profile_schedules s left join channel_videos v on v.profile_id=s.profile_id and v.auto=0
                      where s.enabled=1 and coalesce(s.folder_path,'') not like '%beta_dai%nick%'
                      group by 1 having coalesce(sum(v.status='pending'),0) < 9""").fetchall()
    # 28/12: bo nick beta (beta_dai.py tu ghep bai, chi giu ~6 bai cho) — nap lai kenh lam nguon nhay ve YouTube, dang khuc cat cua video dai
    # 01/12: nap qua nap_dung (dung cach nap short + tra lai cau hinh — import tran lam lat content_type / ra 0 short).
    # Nick 'both' ma hang cho TOAN SHORT = dang giai doan "uu tien short" (uu_tien_short.py) → chi nap them khi con <= 2.
    import nap_dung
    from chan_reset_video import video_chan
    loai = dict(c.execute("select profile_id, content_type from profile_schedules where enabled=1"))
    dong = []
    for pid, cho, loi in ds:
        try:
            chan = video_chan(c, pid) if loi else set()
            if chan:
                dong.append(f"- #{pid}: bỏ qua khôi phục hàng loạt vì có {len(chan)} video không dùng được")
            elif loi:
                may.json_tool("schedule_videos", {"profile": pid, "action": "reset-errored"})
            hc = nap_dung.hang_cho(pid); con = sum(hc.values())
            giai_doan_short = loai.get(pid) == "both" and con > 0 and not hc.get("video")
            if giai_doan_short and con > 2:
                dong.append(f"- #{pid}: còn {con} short chờ (ưu tiên short) — chưa nạp video dài"); continue
            if con < 9:
                kq = nap_dung.nap(pid, "short" if loai.get(pid) == "short" else "both")
                if not kq["cau_hinh_ok"]: dong.append(f"- #{pid}: ⚠ cấu hình lịch sau khi nạp KHÔNG khớp {kq['db']}")
            sau = db_app.ket_noi().execute("select count(*) from channel_videos where profile_id=? and auto=0 and status='pending'", (pid,)).fetchone()[0]
            dong.append(f"- #{pid}: {cho} → {sau} video chờ" + (" ⚠ kênh hết video, cần đổi kênh" if sau < 9 else ""))
        except Exception as e: dong.append(f"- #{pid}: lỗi {e!r}"[:200])
    ghi_bao_cao(["## 1c. Tự sửa hàng chờ video", *(dong or ["- Không nick nào thiếu video"]), ""])


def gan_kenh_ban_giao():
    """Nick phien/nguoi khac DANG NHAP XONG va ban giao qua data/dn_ok_*.json (danh sach profile id) ma chua co kenh
    → gan_kenh_moi.py --that (kenh da duyet + xep gio + BAT; nguoi dung cho tu bat 29/11). gan_kenh_moi tu bo nick
    chua dang nhap (chua co @/cookie), da co kenh, khong o folder chinh, acc da ban."""
    ids = set()
    for f in glob.glob(os.path.join(DA, "data", "dn_ok_*.json")):
        d = doc_json(f, [])
        if isinstance(d, dict): d = d.get("ok") or d.get("ids") or []
        ids |= {int(x if not isinstance(x, dict) else x.get("profile_id", x.get("id", 0))) for x in d if str(x).strip()}
    c = db_app.ket_noi()
    co_kenh = {r[0] for r in c.execute("select profile_id from profile_schedules where coalesce(youtube_url,'') != ''")}
    da_login = {r[0] for r in c.execute("select id from profiles where deleted_at is null and coalesce(sec_uid,'') != '' and coalesce(cookie,'') != ''")}
    can = sorted(p for p in ids if p and p not in co_kenh and p in da_login)
    if not can: ghi_bao_cao(["## 1d. Gắn kênh nick bàn giao (data/dn_ok_*.json)", "- Không có nick mới đăng nhập cần gắn kênh", ""]); return
    chay(os.path.join(S, "gan_kenh_moi.py"), ",".join(map(str, can)), "--that")
    kq_teps = sorted(glob.glob(os.path.join(DA, "data", "gan_kenh", "*", "ket_qua.json")), key=os.path.getmtime)
    kq = doc_json(kq_teps[-1], {}) if kq_teps else {}
    ghi_bao_cao(["## 1d. Gắn kênh nick bàn giao (data/dn_ok_*.json)",
                 f"- {len(can)} nick cần gắn → BẬT lịch {len(kq.get('bat', []))}, để TẮT (cảnh báo) {len(kq.get('de_tat', {}))}"
                 + (f", thiếu kênh đã duyệt {len(kq.get('thieu_kenh', []))}" if kq.get("thieu_kenh") else ""), ""])


def kho_va_nord():
    c = db_app.ket_noi()
    cfg = doc_cau_hinh()
    folder = c.execute("select id from folders where name=?", (cfg["folder_chinh"],)).fetchone()
    doc = {int(x) for x in re.findall(r"\d+", open(os.path.join(DA, "data", "sheet_tt_us", "profile_doc.txt")).read())}
    def _dong_lo(f):   # lo_*.json co may ghi dang list, co may dang dict {"1": {...}} → lay cac phan tu dict
        d = doc_json(f, [])
        return [x for x in (d.values() if isinstance(d, dict) else d) if isinstance(x, dict)]
    da_gan = {int(x["profile_id"]) for f in glob.glob(os.path.join(DA, "data", "lo_*.json"))
              for x in _dong_lo(f) if str(x.get("profile_id", "")).isdigit()}
    loai = set(doc_json(os.path.join(BS, "loai_tru.json"), []))
    trong = [r[0] for r in c.execute("""select id from profiles where deleted_at is null and folder_id=?
              and coalesce(tiktok_account,'')='' and coalesce(cookie,'')='' and coalesce(sec_uid,'')='' order by id""",
                                       (folder[0] if folder else -1,))]
    dang_ky = set(doc_json(SO_KHO, []))
    kho = [p for p in trong if p in dang_ky and p not in doc and p not in da_gan and p not in loai]
    nord = c.execute("""select n.id, n.label, count(p.id) from nord_accounts n left join profiles p
                        on p.proxy_username = n.username and p.deleted_at is null group by n.id order by n.id""").fetchall()
    ten_max = max([int(m.group(1)) for (t,) in c.execute("select name from profiles")
                   if (m := re.fullmatch(re.escape(cfg["tien_to_ten_profile"]) + r"(\d+)", t or ""))] or [0])
    return kho, nord, ten_max, cfg["tien_to_ten_profile"]


def main():
    that = "--that" in sys.argv
    if that:
        if os.path.exists(KHOA):   # khoa cu do luot truoc bi tat ngang thi bo qua
            cu = open(KHOA).read().strip()
            song = cu.isdigit() and cu in subprocess.run(["tasklist", "/FI", f"PID eq {cu}"], capture_output=True, text=True, errors="replace").stdout
            if song: print("Dang co mot luot buoi_sang khac, pid", cu, "→ thoat"); sys.exit(1)
        open(KHOA, "w").write(str(os.getpid()))
    try:
        dau = [f"# Buổi sáng {dt.datetime.now():%d/%m/%Y} — bắt đầu {now()}", ""]
        if that:   # luat: moi luc 1 luot mo profile hang loat. Dang nhap qua dem / soi CN / nuoi... chua xong → cho, toi da 4 gio.
            # (tao_lo_3acc khong mo trinh duyet nen khong can cho)
            for lan in range(49):   # 01/12: chi con cho LAM MOI APP (tat/mo app); tranh trinh duyet do tool_profile/dieu_phoi.py lo
                ban = [x for x in viec_khac_dang_chay() if "lam_moi_app" in x]
                if not ban: break
                if lan == 48:
                    ghi_bao_cao(dau + [f"## BỎ QUA CẢ LƯỢT ({now()}): chờ 4 giờ vẫn có việc mở profile khác chạy: {ban}",
                                       "BAO_CAO_PHAN_1_XONG", "BAO_CAO_XONG"], moi=True); return
                print(f"{now()} đang có việc mở profile khác ({ban[0][:60]}...) → chờ 5 phút"); time.sleep(300)
        if that:
            ghi_bao_cao(dau + ["## 1. Quét hằng ngày", f"- Bắt đầu {now()}"], moi=True)
            ma = chay(os.path.join(S, "quet_hang_ngay.py"))
            if ma and ma != 3:   # 3 = quet du, chi loi buoc dem hut / tinh hinh dang bai (khong can quet lai). "CHUA DU" (TikTok chan tam 3 loi lien) → luat: cho 15 phut roi chay lai dung lenh (tu doc tiep nick con thieu)
                ghi_bao_cao([f"- {now()} quét báo CHƯA ĐỦ → chờ 15 phút chạy lại 1 lần"]); time.sleep(900)
                ma = chay(os.path.join(S, "quet_hang_ngay.py"))
            tsv = os.path.join(DA, "data", "sheet_tt_us", f"video_an_quet_{DDMM}.tsv")
            ttdb = sorted(glob.glob(os.path.join(DA, "data", f"tinh_hinh_dang_bai_{DDMM}_*.md")))
            ghi_bao_cao([f"- Xong {now()}, mã thoát {ma}" + (" (quét ĐỦ, nhưng bước đếm video hụt / tình hình đăng bài LỖI, xem log)" if ma == 3 else " (CHƯA ĐỦ — TikTok chặn tạm, cần chạy lại sau 15 phút)" if ma else ""),
                         f"- Kết quả quét: data/sheet_tt_us/quet_{DDMM}.jsonl; nick hụt: {os.path.relpath(tsv, DA) if os.path.exists(tsv) else 'chưa có'}",
                         f"- Tình hình đăng bài: {os.path.relpath(ttdb[-1], DA) if ttdb else 'chưa có'}", ""])
            ma_lx = chay(os.path.join(S, "do_luot_xem.py"))   # luot xem + co bi bop (API, khong mo trinh duyet)
            if ma_lx: time.sleep(900); ma_lx = chay(os.path.join(S, "do_luot_xem.py"))   # loi proxy → cho 15 phut, doc tiep
            chay(os.path.join(S, "cong_ty.py"))   # 23/12: tinh lai so tren web ngay, khong doi luot :50
            dlx = doc_json(os.path.join(DA, "data", "luot_xem", f"diem_{DDMM}.json"), {})
            ghi_bao_cao(["## 1a. Lượt xem + cờ bị bóp (check_post)", f"- Mã thoát {ma_lx}" + (" (DỪNG vì lỗi proxy, đo chưa đủ)" if ma_lx else ""),
                         f"- Nick có video bị gắn cờ (không lên FYP / penalty): {len(dlx.get('nick_co_bop', []))}; không đọc được cờ (CHƯA RÕ, không phải sạch): {dlx.get('nick_mat_co', '?')}; không đọc được nick: {len(dlx.get('khong_doc_duoc', []))}",
                         f"- Chi tiết + điểm chủ đề: data/luot_xem/diem_{DDMM}.json", ""])
            chay(os.path.join(S, "nick_rieng_tu.py"), "--bao")   # 22/12: do nick de Private account (0 view vi nguoi la khong xem duoc) → Can quyet
            if not ma_lx:   # 03/12 nguoi dung: nick chet (0 view tu bai dau, doi kenh van chet) → tu tat lich ngay
                ma_nc = chay(os.path.join(S, "nick_chet.py"), "--that")
                ghi_bao_cao(["## 1a2. Nick chết → tự tắt lịch", f"- Mã thoát {ma_nc}; chi tiết data/nick_chet/bao_cao_{DDMM}.md", ""])
                chay(os.path.join(S, "theo_doi_thoat_shadow.py"))   # 17/12: do lai nick shadowban 7 ngay/lan, thoat → Can quyet
                chay(os.path.join(S, "theo_doi_bai_dau.py"))   # 06/12: theo doi co shadow cua nick moi theo gio ke tu bai dau (data/bai_dau/bao_cao.md)
                chay(os.path.join(S, "ngach_tot_kem.py"))   # 06/12: loc ngach tot/kem theo chu de moi sang (data/ngach_tot_kem_<ddmm>.md)
                chay(os.path.join(S, "hashtag_do.py")); chay(os.path.join(S, "fl_don_bay.py")); chay(os.path.join(S, "lap_nick_bao_ve.py")); chay(os.path.join(S, "bung_no.py")); chay(os.path.join(S, "phan_ngach_noi_dung.py"))   # 14/12 bat nick/video no + phan ngach tieu de that (ngach_noi_dung_<ddmm>.md)   # 07/12 nick ngon cam doi kenh; 06/12 muc tieu cao nhat = tang FL: +fl/nick/ngay theo don bay (data/nghien_cuu/fl_don_bay_<ddmm>.md)
                chay(os.path.join(S, "soi_khan_gia_studio.py"), "--so", "10"); chay(os.path.join(S, "gio_theo_khan_gia.py"), "--that")   # 07/12 nguoi dung: gio dang theo gio follower hoat dong (Studio), 10 nick/sang, moi nick doc lai sau 6 ngay
            soi_va_xoa_nick_hut()
            sua_loi_nhe()
            gan_kenh_ban_giao()

        kho, nord, ten_max, tien_to = kho_va_nord()
        da_nuoi = set(doc_json(DA_NUOI, []))
        con_cho = {nhan: TOI_DA_MOI_ACC - so for _, nhan, so in nord}
        tong_cho = sum(max(0, v) for v in con_cho.values())
        can_tao = max(0, MUC_KHO - len(kho))
        se_tao = min(can_tao, tong_cho)
        canh_bao = []
        if se_tao < can_tao: canh_bao.append(f"⚠ Acc Nord chỉ còn chỗ cho {tong_cho} profile, cần {can_tao} → THIẾU {can_tao - se_tao}: cần mua thêm acc Nord.")
        for _, nhan, so in nord:
            if so >= TOI_DA_MOI_ACC: canh_bao.append(f"⚠ {nhan} đã ĐẦY ({so}/{TOI_DA_MOI_ACC}).")
            elif so >= TOI_DA_MOI_ACC * 0.9: canh_bao.append(f"⚠ {nhan} sắp đầy ({so}/{TOI_DA_MOI_ACC}).")
        if tong_cho - se_tao < MUC_KHO: canh_bao.append(f"⚠ Sau hôm nay còn chỗ cho {tong_cho - se_tao} profile (< {MUC_KHO}, tức chưa đủ 1 ngày nữa) → nên mua thêm acc Nord.")
        khac = viec_khac_dang_chay()
        phan2 = ["## 2. Kho profile trống + acc Nord",
                 f"- Kho hiện có: {len(kho)} profile trống sẵn sàng gắn nick" + (f" (id {', '.join(map(str, kho))})" if kho else ""),
                 f"- Mục tiêu kho: {MUC_KHO} → hôm nay tạo mới: {se_tao}" + (f" ({tien_to}{ten_max + 1}–{tien_to}{ten_max + se_tao})" if se_tao else ""),
                 "- Acc Nord (đang dùng / tối đa): " + ", ".join(f"{nhan} {so}/{TOI_DA_MOI_ACC}" for _, nhan, so in nord) + f" — còn chỗ {tong_cho}",
                 *canh_bao, "",
                 "## 3. NHẮC MUA NICK",
                 f"- Hôm nay nên mua **{len(kho) + se_tao} nick TikTok** (= số profile sẽ sẵn sàng gắn nick ngay sau khi tạo, ~1 giờ).", ""]
        if khac: phan2 += [f"- KHÔNG tạo/nuôi: đang có việc mở profile khác chạy: {khac}", ""]
        log_lm = os.path.join(DA, "data", "lam_moi_app", "log.txt")   # ket qua tat/mo app luc 06:40
        if os.path.exists(log_lm):
            cuoi = [d for d in open(log_lm, encoding="utf-8").read().splitlines() if d.strip()][-1:]
            phan2 += ["## Làm mới app (06:40)", f"- {cuoi[0] if cuoi else 'chưa có'}", ""]
        print("\n".join(phan2))
        if not that: print("(THỬ — không quét, không tạo, không nuôi)"); return
        ghi_bao_cao(phan2 + ["BAO_CAO_PHAN_1_XONG", ""])
        if khac: return

        moi = []
        if se_tao:
            ma = chay(os.path.join(S, "tao_lo_3acc.py"), str(ten_max + 1), str(ten_max + se_tao))
            kq = os.path.join(DA, f"ket_qua_tao_{ten_max + 1}.jsonl")
            moi = [json.loads(x)["id"] for x in open(kq, encoding="utf-8")] if os.path.exists(kq) else []
            json.dump(sorted(set(doc_json(SO_KHO, [])) | set(moi)), open(SO_KHO, "w", encoding="utf-8"))   # dang ky vao kho
            ghi_bao_cao(["## 4. Tạo profile", f"- Xong {now()}: tạo được {len(moi)}/{se_tao}, mã thoát {ma}"
                         + (" (DỪNG: mọi acc Nord đầy)" if ma == 3 else " (có lỗi, xem log)" if ma else ""), ""])
        kho2, _, _, _ = kho_va_nord()
        chua = [p for p in kho2 if p not in da_nuoi]
        # A/B test nuoi (30/11): nhom A nuoi, nhom B khong nuoi. Loi gi -> nuoi het nhu cu.
        # 11/12 nguoi dung duyet BO NUOI (A/B 09/12: khong nuoi ngang/nhinh hon) → cau_hinh "nuoi_profile_moi": false
        # = moi profile moi san sang gan nick ngay sau khi tao (khong chiem may 3 tieng nuoi).
        if not doc_cau_hinh().get("nuoi_profile_moi", True):
            can_nuoi, nhomB = [], chua
        else:
            try:
                import ab_nuoi
                can_nuoi, nhomB = ab_nuoi.chia(chua)
            except Exception as e:
                print("ab_nuoi loi, nuoi het nhu cu:", repr(e)[:150]); can_nuoi, nhomB = chua, []
        if nhomB:   # nhom B: khong nuoi, danh dau san sang luon (van dang nhap binh thuong)
            da_nuoi = da_nuoi | set(nhomB)
            json.dump(sorted(da_nuoi), open(DA_NUOI, "w", encoding="utf-8"))
            ghi_bao_cao(["## 5b. Không nuôi" + ("" if doc_cau_hinh().get("nuoi_profile_moi", True) else " (đã bỏ nuôi từ 11/12)"), f"- {len(nhomB)} profile bỏ qua nuôi (đăng nhập thẳng): {sorted(nhomB)}", ""])
        ok = []
        if can_nuoi:
            tep = os.path.join(BS, f"nuoi_{DDMM}.json")
            chay(os.path.join(S, "nuoi_profile.py"), ",".join(map(str, can_nuoi)), "--that", "--ghi", tep)
            kq = doc_json(tep, {})
            ok = [int(k) for k, v in kq.items() if v == "OK"]
            json.dump(sorted(da_nuoi | set(ok)), open(DA_NUOI, "w", encoding="utf-8"))
            loi = {k: v for k, v in kq.items() if v != "OK"}
            ghi_bao_cao(["## 5. Nuôi profile (nhóm A)", f"- Xong {now()}: nuôi OK {len(ok)}/{len(can_nuoi)}" + (f"; lỗi/chặn: {loi}" if loi else ""), ""])
        ghi_bao_cao([f"## Kết thúc {now()} — kho sẵn sàng: {len([p for p in kho2 if p in da_nuoi or p in ok])} profile", "BAO_CAO_XONG"])
    finally:
        if that and os.path.exists(KHOA): os.remove(KHOA)


if __name__ == "__main__":
    main()
