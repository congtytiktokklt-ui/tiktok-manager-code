"""DONG GOI MAY MOI cho cum (02/12/2026) — chay o BAT KY may nao trong cum (06/12: cac may ngang hang),
ra 1 thu muc + 1 file zip tren Desktop de chep sang may moi.

    py -X utf8 scripts/dong_goi_cum.py            # tao Desktop\\goi_cum_may_moi\\ + Desktop\\goi_cum_may_moi.zip

Trong goi (KHONG co mat khau, khong co nick/acc cua may nay):
  CAI_DAT.bat + cai_dat_may_moi.ps1   bo cai may trang (Python, Node, Git, thu vien, skill, bo code)
  tiktok-manager-van-hanh/            skill quy trinh
  bo_code/du-an-tool-profile v2/      code + tri thuc chung (kenh da cham/duyet, trong so chu de) + cau hinh + so sach trong
  bo_code/.../tac_vu_ai/              prompt CHUNG cac nhan vien AI lap lai + tac_vu_ai.json (gio chay, 'ca' / 'mot')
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
# Nhan vien AI: 06/12 nam trong code chung tac_vu_ai/ (kho_chung.py giu cho moi may giong nhau) → chep theo code.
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
    ma = cum.may_nay()["ma_may"]
    chep("tasks/lessons.md", f"tasks/lessons_{ma}.md")   # bai hoc may dong goi (cac may khac tu ve qua kho chung)
    for f in os.listdir(os.path.join(DA, "tasks")):
        if re.fullmatch(r"lessons_M\d+\.md", f): chep("tasks/" + f)
    for rel, v in TRONG.items(): ghi(rel, v)
    ngay = time.strftime("%d/%m/%Y")
    ghi("tasks/lessons.md", "# Bài học (máy này)\n\nBài học mới của máy này ghi ở đây — mỗi sáng tự sang các máy khác. "
                            "Bài học các máy khác: `tasks/lessons_<mã>.md` (tự cập nhật mỗi sáng) — đọc cả.\n")
    ghi("tasks/todo.md", f"# Kế hoạch & nhật ký việc\n\nClaude ghi vào đây mỗi việc đã làm (ngày, lệnh, kết quả, việc để lại).\n\n"
                         f"## Hồ sơ máy (cài từ gói cụm {ngay}, gói từ {ma})\n- Máy trong cụm, các máy NGANG HÀNG (xem data/may.json, data/cum.json). Được sửa code; "
                         f"mỗi sáng `scripts/kho_chung.py` gộp code + skill + bài học + tri thức + lời dặn nhân viên AI với các máy khác.\n"
                         f"- Cấu hình ban đầu chép từ {ma} (data/cau_hinh.json) — làm lại MÀN HỎI ĐÁP phần riêng máy: folder, profile đọc, tài khoản Nord, hộp thư nick.\n")
    for d in ("data/sao_luu", "data/sheet_tt_us", "data/cum", "nhat_ky", "logs"): ghi(d + "/_giu_cho.txt", "giu thu muc\n")
    # 4. huong dan (nhan vien AI da nam trong bo_code/.../tac_vu_ai/)
    ds_dc = [f"{x['ma']} `{x['dia_chi']}`" for x in cum.ds_may(ca_may_nay=True)]
    shutil.copy2(os.path.join(DA, "tai_lieu", "cum", "BAT_DAU_O_DAY.md"), RA)
    with open(os.path.join(RA, "BAT_DAU_O_DAY.md"), "a", encoding="utf-8") as f:
        f.write(f"\n---\nGói tạo {time.strftime('%H:%M %d/%m/%Y')} từ {ma} · code {cum.phien_ban_code()} · các máy đang có: {', '.join(ds_dc) or '?'} "
                f"(dùng địa chỉ máy nào cũng được cho `--noi`)\n")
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
