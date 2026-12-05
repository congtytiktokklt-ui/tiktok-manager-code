"""DONG GOI MAY MOI cho cum (02/12/2026) — chay o MAY CHINH, ra 1 thu muc + 1 file zip tren Desktop de chep sang may moi.

    py -X utf8 scripts/dong_goi_cum.py            # tao Desktop\\goi_cum_may_moi\\ + Desktop\\goi_cum_may_moi.zip

Trong goi (KHONG co mat khau, khong co nick/acc cua may nay):
  CAI_DAT.bat + cai_dat_may_moi.ps1   bo cai may trang (Python, Node, Git, thu vien, skill, bo code)
  tiktok-manager-van-hanh/            skill quy trinh
  bo_code/du-an-tool-profile v2/      code + tri thuc chung (kenh da cham/duyet, trong so chu de) + cau hinh + so sach trong
  tac_vu_ai/                          prompt cac nhan vien AI lap lai + tac_vu_ai.json (gio chay, may nao chay)
  BAT_DAU_O_DAY.md                    huong dan cho nguoi dung + cho Claude o may moi
Khong mang: data/lo_*.json, Desktop\\da_ban, profiles.db, thu muc profile trinh duyet, may.json, cum.json, .mcp.json.
"""
import json, os, re, shutil, sys, time
S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S); sys.path.insert(0, S)
sys.stdout.reconfigure(encoding="utf-8")
import cum

NHA = os.path.expanduser("~")


def desktop_that():
    """Desktop THAT cua Windows (may nay Desktop nam trong OneDrive, khong phai ~/Desktop — 02/12 gói bị ghi nhầm chỗ)."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Explorer\User Shell Folders") as k:
            d = os.path.expandvars(winreg.QueryValueEx(k, "Desktop")[0])
        if os.path.isdir(d): return d
    except OSError: pass
    return os.path.join(NHA, "Desktop")


DICH = os.path.join(desktop_that(), "goi_cum_may_moi")   # noi nguoi dung thay
RA = os.path.join(os.environ.get("TEMP", NHA), "goi_cum_build", "goi_cum_may_moi")   # dung o TEMP roi moi chep ra (OneDrive hay khoa thu muc dang dong bo)
BO_CAI = os.path.join(NHA, "Downloads", "setup")
TASK_AI = os.path.join(NHA, ".claude", "scheduled-tasks")
# Nhan vien AI lap lai mang sang: id → (cron, may nao chay). "ca" = moi may (bao cao may do), "chinh" = chi tru so.
AI = {
    "bao-cao-buoi-sang": ("40 7 * * *", "ca"),
    "danh-gia-cuoi-ngay": ("30 21 * * *", "ca"),
    "nghien-cuu-chu-de": ("0 20 * * 2,5", "chinh"),
    "bao-cao-tuan": ("0 20 * * 0", "chinh"),
    "bao-cao-thang": ("0 10 1 * *", "ca"),
    "cap-nhat-dieu-khoan-tiktok": ("0 9 1 * *", "chinh"),
}
# Tep rieng may: mang ban TRONG (cung cau truc) de script khong vap
TRONG = {
    "data/kenh_youtube.json": {"ghi_chu": "Phan cong kenh YouTube cho profile MAY NAY (gan_kenh_moi.py ghi).", "phan_cong": [], "du_phong": [], "kenh_da_dung": []},
    "data/da_ban.json": {}, "data/xoa_tay.json": {}, "data/at_thay_the.json": {},
}
CHEP_NGUYEN = ["data/cau_hinh.json", "data/cong_ty/cau_hinh.json", "data/web.json", "data/mau.json"]


def chep(rel_nguon, rel_dich=None):
    n = os.path.join(DA, rel_nguon); d = os.path.join(RA, "bo_code", "du-an-tool-profile v2", rel_dich or rel_nguon)
    if not os.path.exists(n): print("  thiếu (bỏ qua):", rel_nguon); return
    os.makedirs(os.path.dirname(d), exist_ok=True); shutil.copy2(n, d)


def ghi(rel, noi_dung):
    d = os.path.join(RA, "bo_code", "du-an-tool-profile v2", rel); os.makedirs(os.path.dirname(d), exist_ok=True)
    with open(d, "w", encoding="utf-8") as f: f.write(noi_dung if isinstance(noi_dung, str) else json.dumps(noi_dung, ensure_ascii=False, indent=1))


def an_duong_dan(s: str) -> str:
    return s.replace(NHA, "%USERPROFILE%").replace(NHA.replace("\\", "/"), "%USERPROFILE%")


def main():
    for lan in range(6):   # Desktop nam trong OneDrive: dang dong bo thi khoa thu muc vai giay → thu lai
        try:
            if os.path.exists(RA): shutil.rmtree(RA)
            break
        except PermissionError:
            time.sleep(3)
    else:
        print(f"DỪNG: không xoá được thư mục dựng tạm {RA}."); return 1
    os.makedirs(RA)
    # 1. bo cai
    for t in ("CAI_DAT.bat", "cai_dat_may_moi.ps1"):
        if os.path.exists(os.path.join(BO_CAI, t)): shutil.copy2(os.path.join(BO_CAI, t), RA)
        else: print("  thiếu bộ cài:", t)
    # 2. skill
    shutil.copytree(cum.SKILL, os.path.join(RA, "tiktok-manager-van-hanh"))
    # 3. code + tri thuc + cau hinh + so trong
    for rel in cum._tep_code(): chep(rel)
    for rel in cum.TRI_THUC + cum.GOP + CHEP_NGUYEN: chep(rel)
    chep("tasks/lessons.md", "tasks/lessons_may_chinh.md")
    for rel, v in TRONG.items(): ghi(rel, v)
    ngay = time.strftime("%d/%m/%Y")
    ghi("tasks/lessons.md", f"# Bài học (máy này)\n\nBài học chung của máy chính: `tasks/lessons_may_chinh.md` (tự cập nhật mỗi sáng). Bài học mới của máy này ghi ở đây.\n")
    ghi("tasks/todo.md", f"# Kế hoạch & nhật ký việc\n\nClaude ghi vào đây mỗi việc đã làm (ngày, lệnh, kết quả, việc để lại).\n\n"
                         f"## Hồ sơ máy (cài từ gói cụm {ngay})\n- Máy PHỤ trong cụm (xem data/may.json, data/cum.json). Máy chính giữ code gốc: KHÔNG sửa code ở máy này (sáng nào cũng bị ghi đè).\n"
                         f"- Cấu hình ban đầu chép từ máy chính (data/cau_hinh.json) — làm lại MÀN HỎI ĐÁP phần riêng máy: folder, profile đọc, tài khoản Nord, hộp thư nick.\n")
    for d in ("data/sao_luu", "data/sheet_tt_us", "data/cum", "nhat_ky", "logs"): ghi(d + "/_giu_cho.txt", "giu thu muc\n")
    # 4. nhan vien AI
    os.makedirs(os.path.join(RA, "tac_vu_ai"))
    ds_ai = []
    for tid, (cron, may) in AI.items():
        f = os.path.join(TASK_AI, tid, "SKILL.md")
        if not os.path.exists(f): print("  thiếu task AI:", tid); continue
        nd = an_duong_dan(open(f, encoding="utf-8").read())
        m = re.search(r"^description:\s*(.*)$", nd, re.M)
        than = re.sub(r"^---.*?---\s*", "", nd, flags=re.S)
        open(os.path.join(RA, "tac_vu_ai", tid + ".md"), "w", encoding="utf-8").write(than)
        ds_ai.append({"taskId": tid, "cron": cron, "may": may, "description": m.group(1).strip() if m else tid, "prompt_file": f"tac_vu_ai/{tid}.md"})
    json.dump({"ghi_chu": "Claude o may moi tao cac task nay bang cong cu scheduled-tasks (create_scheduled_task). 'may': 'ca' = tao o moi may, 'chinh' = chi may chinh.",
               "ds": ds_ai}, open(os.path.join(RA, "tac_vu_ai", "tac_vu_ai.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    # 5. huong dan
    mc = cum.may_chinh() or {"dia_chi": "?"}
    shutil.copy2(os.path.join(DA, "tai_lieu", "cum", "BAT_DAU_O_DAY.md"), RA)
    with open(os.path.join(RA, "BAT_DAU_O_DAY.md"), "a", encoding="utf-8") as f:
        f.write(f"\n---\nGói tạo {time.strftime('%H:%M %d/%m/%Y')} từ {cum.may_nay()['ma_may']} · code {cum.phien_ban_code()} · máy chính: `{mc['dia_chi']}`\n")
    # 6. kiem: khong lot tep mat khau
    lo = [os.path.join(r, t) for r, _, ts in os.walk(RA) for t in ts if re.match(r"(lo_.*\.json|.*da_ban.*\.txt|\.mcp\.json|may\.json|cum\.json)$", t)]
    if lo: print("DỪNG: lọt tệp nhạy cảm:", lo); shutil.rmtree(RA); return 1
    zip_ra = shutil.make_archive(DICH, "zip", os.path.dirname(RA), os.path.basename(RA))
    shutil.copytree(RA, DICH, dirs_exist_ok=True)   # ghi de tung tep, khong xoa ca thu muc (OneDrive)
    so = sum(len(ts) for _, _, ts in os.walk(RA))
    print(f"XONG: {DICH} ({so} tệp) + {zip_ra} ({os.path.getsize(zip_ra) / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
