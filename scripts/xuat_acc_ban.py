"""Lấy acc để BÁN theo @username: tìm acc → tắt lịch → chuyển folder bán → ghi da_ban.json → xuất 1 file giao khách.
Chạy được ở mọi máy. Tiktok Manager phải đang mở.

    python -X utf8 scripts/xuat_acc_ban.py @nick1 @nick2            # THỬ: chỉ tìm acc, in @ + profile ID + email để XÁC NHẬN
    python -X utf8 scripts/xuat_acc_ban.py @nick1 @nick2 --that     # làm thật

Làm thật, mỗi nick: sao lưu cấu hình lịch → schedule_save enabled=false (giữ nguyên mọi trường) → đọc lại xác nhận đã tắt →
chuyển sang folder có tên chứa "BÁN" (chưa có thì tạo folder tên folder_da_ban trong data/cau_hinh.json) → thêm id vào
data/da_ban.json (sao lưu trước). Rồi gộp MỌI nick của lần này vào MỘT file Desktop\\da_ban\\acc_<nick1>_<nick2>.txt:
    dòng 1 = tieu_de_ban; mỗi acc 1 dòng, đúng các trường truong_ban (data/cau_hinh.json, chốt ở màn hỏi đáp), cách nhau |.
Ghi xong đọc lại file, so từng trường với nguồn, đếm dấu * (Telegram nuốt cặp *...* → khách nhập sai mật khẩu).

Nguồn mật khẩu: các file acc đã dùng để đăng nhập (data/lo_*.json, data/chay_lai_*.json, data/dang_nhap_lai_*.json:
profile_id, ten_dang_nhap, mat_khau, email, mat_khau_outlook[, email_khoi_phuc]); email khôi phục lấy từ log Phase 1
(nhat_ky/*/profile-*.log), không có thì lấy trường email_khoi_phuc trong file acc.
Thiếu trường nào (trong số trường cần giao) thì DỪNG, không xuất dòng thiếu.
"""
import glob, json, os, re, shutil, sys, unicodedata
import datetime as dt

sys.stdout.reconfigure(encoding="utf-8", line_buffering=True)
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
sys.path.insert(0, S)
from db_app import ket_noi
from cau_hinh import doc as doc_cau_hinh

KHOA = ['youtubeUrl', 'caption', 'hashtags', 'contentType', 'videoSource', 'folderPath', 'folderRenderMode', 'useAiContent',
        'aiTargetLang', 'postOrder', 'minViews', 'maxViews', 'splitEnabled', 'splitMode', 'splitPartCount', 'splitOverMinutes',
        'splitPartMinutes', 'forceMinDuration', 'splitRandomOne', 'renderStyle', 'timeSlots']
CH = doc_cau_hinh()
TRUONG = CH["truong_ban"]            # vd ["username", "mat_khau_tiktok", "email", "mat_khau_email", "email_khoi_phuc"]
TIEU_DE = CH["tieu_de_ban"]
if len(TIEU_DE.split("|")) != len(TRUONG): raise SystemExit("data/cau_hinh.json: tieu_de_ban và truong_ban lệch số cột.")
that = "--that" in sys.argv
nick = [a.lstrip("@").strip().lower() for a in sys.argv[1:] if not a.startswith("--")]
if not nick: raise SystemExit(__doc__)

c = ket_noi()
uid = {}
for p, ta in c.execute("select id, tiktok_account from profiles where deleted_at is null"):
    try: u = (json.loads(ta or "{}").get("user") or {}).get("uniqueId")
    except ValueError: u = None
    if u: uid.setdefault(u.lower(), []).append(p)
ten_folder = dict(c.execute("select id, name from folders"))
folder_cua = dict(c.execute("select id, folder_id from profiles"))
f_ban = [i for i, n in ten_folder.items() if "BÁN" in unicodedata.normalize("NFC", n or "").upper()]

# acc theo profile_id: file mới hơn đè file cũ
acc = {}
tep = glob.glob(os.path.join(DA, "data", "lo_*.json")) + glob.glob(os.path.join(DA, "data", "chay_lai_*.json")) + \
      glob.glob(os.path.join(DA, "data", "dang_nhap_lai_*.json"))
for f in sorted(tep, key=os.path.getmtime):
    try: ds = json.load(open(f, encoding="utf-8"))
    except (ValueError, OSError): continue
    for x in (ds.values() if isinstance(ds, dict) else ds if isinstance(ds, list) else []):   # 03/12: file lo kieu dict
        if isinstance(x, dict) and x.get("profile_id") and x.get("email"):
            acc[int(x["profile_id"])] = dict(x, _tep=os.path.basename(f))
# email khôi phục Phase 1 đã thêm: ghi trong log đăng nhập (nhat_ky/*/profile-*.log)
khoi_phuc = {}
mau = re.compile(r"Profile (\d+) · (\S+@\S+) · email khôi phục (\S+@\S+)")
for f in glob.glob(os.path.join(DA, "nhat_ky", "*", "profile-*.log")):
    for d in open(f, encoding="utf-8", errors="ignore"):
        m = mau.search(d)
        if m: khoi_phuc[m[2].lower()] = m[3]

# 1. Tìm + kiểm
dong, loi = [], []
for n in nick:
    ps = uid.get(n, [])
    if len(ps) != 1: loi.append(f"@{n}: {'không thấy trong app' if not ps else f'nhiều profile {ps}'}"); continue
    p = ps[0]; a = acc.get(p)
    if p in f_ban or folder_cua.get(p) in f_ban: loi.append(f"@{n} #{p}: ĐÃ Ở FOLDER BÁN (bán rồi?)"); continue
    if not a: loi.append(f"@{n} #{p}: không thấy acc trong data/lo_*.json"); continue
    nguon = {"username": f"@{n}", "mat_khau_tiktok": a.get("mat_khau", ""), "email": a["email"],
             "mat_khau_email": a.get("mat_khau_outlook", ""), "email_khoi_phuc": khoi_phuc.get(a["email"].lower(), "") or a.get("email_khoi_phuc", "")}
    la = [k for k in TRUONG if k not in nguon]
    if la: raise SystemExit(f"data/cau_hinh.json: truong_ban có khoá lạ {la}; hợp lệ: {list(nguon)}")
    truong = [nguon[k] for k in TRUONG]
    thieu = [TIEU_DE.split("|")[i] for i, v in enumerate(truong) if not v]
    if thieu: loi.append(f"@{n} #{p}: thiếu {thieu}"); continue
    if any("|" in v or "\n" in v for v in truong): loi.append(f"@{n} #{p}: có ký tự | hoặc xuống dòng trong trường"); continue
    dong.append((p, truong))
    print(f"@{n} | profile #{p} ({folder_cua.get(p)}: {ten_folder.get(folder_cua.get(p))}) | email {a["email"]} | nguồn {a['_tep']}")
if loi:
    print("\nDỪNG — chưa đổi gì:"); [print("  -", x) for x in loi]; raise SystemExit(1)
if not that:
    print("\nTHỬ xong. Xác nhận đúng @ + profile ID + email với người dùng rồi chạy lại kèm --that."); raise SystemExit(0)

# 2. Tắt lịch + chuyển folder + da_ban.json
from mcp import may
dang_mo = set(may.json_tool("browser_running", {}).get("running") or [])
if dang_mo & {p for p, _ in dong}: raise SystemExit(f"DỪNG: profile đang mở trình duyệt {sorted(dang_mo & {p for p, _ in dong})} — đóng rồi chạy lại.")
gio = dt.datetime.now().strftime("%d%m_%H%M")
os.makedirs(os.path.join(DA, "data", "sao_luu"), exist_ok=True)
for p, _ in dong:
    t = may.json_tool("schedule_get", {"profile": p})
    json.dump(t, open(os.path.join(DA, "data", "sao_luu", f"lich_{p}_truoc_ban_{gio}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    cfg = t.get("config") or {}
    if cfg.get("enabled"):
        may.json_tool("schedule_save", {"profile": p, "enabled": False, **{k: cfg[k] for k in KHOA if k in cfg}})
    g = (may.json_tool("schedule_get", {"profile": p}).get("config") or {})
    if g.get("enabled"): raise SystemExit(f"DỪNG: #{p} lịch VẪN BẬT sau khi tắt — kiểm tay.")
    print(f"#{p}: lịch đã TẮT")
if not f_ban:
    ten_moi = CH["folder_da_ban"]
    if "BÁN" not in unicodedata.normalize("NFC", ten_moi).upper(): raise SystemExit("folder_da_ban trong data/cau_hinh.json phải có chữ 'BÁN'.")
    r = may.json_tool("folders_create", {"name": ten_moi}); print(f"Tạo folder {ten_moi}:", r)
    c = ket_noi(); f_ban = [i for i, n in c.execute("select id, name from folders") if "BÁN" in unicodedata.normalize("NFC", n or "").upper()]
print(may.json_tool("profiles_move_folder", {"profiles": [p for p, _ in dong], "folderId": f_ban[0]}))
fdb = os.path.join(DA, "data", "da_ban.json")
db = json.load(open(fdb, encoding="utf-8")) if os.path.exists(fdb) else {}
if os.path.exists(fdb): shutil.copy2(fdb, fdb + f".bak-{gio}")
for p, _ in dong: db[str(p)] = dt.date.today().isoformat()
json.dump(db, open(fdb, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
c = ket_noi()
fo2 = dict(c.execute("select id, folder_id from profiles")); en2 = dict(c.execute("select profile_id, enabled from profile_schedules"))
for p, _ in dong: print(f"XÁC NHẬN DB #{p}: folder {fo2.get(p)} ({'BÁN' if fo2.get(p) in f_ban else 'CHƯA chuyển!'}), lịch {'BẬT!' if en2.get(p) else 'tắt'}")

# 3. Xuất file + đọc lại kiểm
thu_muc = os.path.join(os.path.expanduser("~"), "Desktop", "da_ban"); os.makedirs(thu_muc, exist_ok=True)
ra = os.path.join(thu_muc, "acc_" + "_".join(nick) + ".txt")
open(ra, "w", encoding="utf-8", newline="\n").write(TIEU_DE + "\n" + "".join("|".join(t) + "\n" for _, t in dong))
doc_lai = open(ra, encoding="utf-8").read().splitlines()
assert doc_lai[0] == TIEU_DE and [d.split("|") for d in doc_lai[1:]] == [t for _, t in dong], "File đọc lại KHÔNG khớp nguồn!"
noi_dung = "\n".join(doc_lai)
sao = noi_dung.count("*")
print(f"\nĐã ghi: {ra}  ({len(dong)} acc, đọc lại khớp nguồn từng trường)\n")
print(noi_dung)
print(f"\nSố dấu * trong file: {sao}" + ("  → DÁN VÀO TELEGRAM PHẢI BỌC TRONG BACKTICK HOẶC GỬI FILE (Telegram nuốt cặp *)" if sao >= 2 else ""))
print("Dấu đặc biệt khác: " + ", ".join(f"{k} x{noi_dung.count(k)}" for k in "!#$_~`" if noi_dung.count(k)))
