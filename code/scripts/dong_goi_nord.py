"""Dong goi GOI NORD MAY KHAC (10/12/2026) → Desktop\\goi_nord_may_khac_<ddMM_HHmm>.zip.

Goi gom:
- code/scripts: nord_chung, trao_doi_may, chia_acc_nord, cum, web_bang, tao_lo_3acc,
  doi_server_chan_ip, rai_proxy_fr, rai_proxy_dn
- code/tai_lieu/nord: REA + ap dung dien thoai + module mau
- skill: SKILL.md, references/00_cai_dat.md, references/06_nord.md
- CAI_DAT.bat + cai_dat_nord.ps1 + HUONG_DAN.md

May kia: giai nen → bam CAI_DAT.bat (sao luu tep cu, copy, khoi dong lai web 8686).
Dung: py -X utf8 scripts/dong_goi_nord.py
"""
from __future__ import annotations

import datetime as dt
import os
import shutil
import sys

S = os.path.dirname(os.path.abspath(__file__)); DA = os.path.dirname(S)
sys.stdout.reconfigure(encoding="utf-8")

TEN_GOI = "goi_nord_may_khac"
CODE = [
    "scripts/nord_chung.py",
    "scripts/trao_doi_may.py",
    "scripts/chia_acc_nord.py",
    "scripts/kiem_trung_nord.py",
    "scripts/cum.py",
    "scripts/web_bang.py",
    "scripts/tao_lo_3acc.py",
    "scripts/doi_server_chan_ip.py",
    "scripts/rai_proxy_fr.py",
    "scripts/rai_proxy_dn.py",
    "tai_lieu/nord/00_REA_nord_tiktok_manager.md",
    "tai_lieu/nord/01_ap_dung_phone_tiktok.md",
    "tai_lieu/nord/nord_pool_mau.py",
]
SKILL = ["SKILL.md", "references/00_cai_dat.md", "references/06_nord.md"]

PS1 = r'''param(
  [string]$ThuMuc = "C:\code\du-an-tool-profile v2",
  [string]$Skill = (Join-Path $env:USERPROFILE ".claude\skills\tiktok-manager-van-hanh"),
  [switch]$TuDongKhoiDongLaiWeb,
  [switch]$KhongHoi
)
$ErrorActionPreference = "Stop"
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}
$goc = Split-Path -Parent $MyInvocation.MyCommand.Path
$luc = Get-Date -Format "ddMM_HHmm"
$saoLuu = Join-Path ([Environment]::GetFolderPath("Desktop")) "sao_luu_nord_$luc"
New-Item -ItemType Directory -Force -Path $saoLuu | Out-Null
$script:sai = @()
$script:so = 0

function Cai-Tep([string]$nguon, [string]$dich) {
  if (!(Test-Path -LiteralPath $nguon)) { Write-Host "[THIEU] $nguon" -ForegroundColor Yellow; return }
  $thuMucDich = Split-Path -Parent $dich
  New-Item -ItemType Directory -Force -Path $thuMucDich | Out-Null
  if (Test-Path -LiteralPath $dich) {
    $ten = ($dich -replace '[:\\/]', '_')
    Copy-Item -LiteralPath $dich -Destination (Join-Path $saoLuu $ten) -Force
  }
  $h1 = (Get-FileHash -LiteralPath $nguon -Algorithm SHA256).Hash
  Copy-Item -LiteralPath $nguon -Destination $dich -Force
  $h2 = (Get-FileHash -LiteralPath $dich -Algorithm SHA256).Hash
  if ($h1 -ne $h2) { $script:sai += $dich; Write-Host "[SAI ] $dich" -ForegroundColor Red }
  else { $script:so++; Write-Host "[OK  ] $dich" -ForegroundColor Green }
}

Write-Host "=== GOI NORD MAY KHAC — cai vao $ThuMuc ===" -ForegroundColor Cyan
if (!(Test-Path -LiteralPath (Join-Path $ThuMuc "scripts"))) {
  throw "Khong thay thu muc du an: $ThuMuc (chay lai voi -ThuMuc 'duong dan')"
}
foreach ($rel in @(
  "scripts\nord_chung.py", "scripts\trao_doi_may.py", "scripts\chia_acc_nord.py",
  "scripts\cum.py", "scripts\web_bang.py", "scripts\tao_lo_3acc.py",
  "scripts\doi_server_chan_ip.py", "scripts\rai_proxy_fr.py", "scripts\rai_proxy_dn.py",
  "tai_lieu\nord\00_REA_nord_tiktok_manager.md", "tai_lieu\nord\01_ap_dung_phone_tiktok.md",
  "tai_lieu\nord\nord_pool_mau.py"
)) {
  Cai-Tep (Join-Path $goc "code\$rel") (Join-Path $ThuMuc $rel)
}
foreach ($rel in @("SKILL.md", "references\00_cai_dat.md", "references\06_nord.md")) {
  Cai-Tep (Join-Path $goc "skill\$rel") (Join-Path $Skill $rel)
}
Write-Host ""
Write-Host "Da cai $script:so tep. Sao luu tep cu: $saoLuu" -ForegroundColor Cyan
if ($script:sai.Count) { Write-Host "Tep loi hash: $($script:sai -join ', ')" -ForegroundColor Red; exit 1 }

$py = "py"
if (!(Get-Command py -ErrorAction SilentlyContinue)) { $py = "python" }
$chay = $false
if ($TuDongKhoiDongLaiWeb) { $chay = $true }
elseif (!$KhongHoi) {
  $tl = Read-Host "Khoi dong lai web 8686 ngay bay gio? (Y/N)"
  if ($tl -match '^[Yy]') { $chay = $true }
}
if ($chay) {
  Push-Location $ThuMuc
  try { & $py -X utf8 -c "import sys; sys.path.insert(0,'scripts'); import cum; print(cum.khoi_dong_lai_web())" }
  finally { Pop-Location }
}
Write-Host ""
Write-Host "VIEC TIEP (mo Tiktok Manager truoc):" -ForegroundColor Cyan
Write-Host "  1. py -X utf8 scripts/trao_doi_may.py       # cap nhat server cac may khac"
Write-Host "  2. py -X utf8 scripts/mcp.py nord_accounts  # xem pool Nord"
Write-Host "  3. py -X utf8 scripts/chia_acc_nord.py      # chay THU chia Nord"
Write-Host "Xem them: references/06_nord.md trong skill."
'''

BAT = r'''@echo off
chcp 65001 >nul
setlocal
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0cai_dat_nord.ps1" %*
echo.
pause
'''

HUONG_DAN = """# GÓI NORD MÁY KHÁC (10/12/2026)

Gói này để **máy khác hiểu và tự chia Nord** trên Tiktok Manager của chính máy đó, kèm chống trùng server Nord giữa các máy.

## Cài (1 lần)

1. Giải nén gói ra một thư mục bất kỳ (ví dụ Desktop).
2. Bấm đúp **`CAI_DAT.bat`**.
3. Gói sẽ:
   - sao lưu tệp cũ vào `Desktop\\sao_luu_nord_<ngày_giờ>`;
   - chép code + tài liệu + skill vào đúng chỗ;
   - hỏi có khởi động lại web 8686 không (chọn **Y** để máy khác đọc được server đã dùng).
4. Mở **Tiktok Manager** của máy này.

Nếu dự án không nằm ở `C:\\code\\du-an-tool-profile v2`, chạy trong PowerShell:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\\cai_dat_nord.ps1 -ThuMuc "D:\\duong\\dan\\khac"
```

## Sau khi cài — 3 lệnh

```powershell
py -X utf8 scripts/trao_doi_may.py          # lấy server Nord các máy khác đã dùng
py -X utf8 scripts/kiem_trung_nord.py       # xem profile nào đang dùng server trùng
py -X utf8 scripts/mcp.py nord_accounts     # xem pool + số profile mỗi acc
py -X utf8 scripts/chia_acc_nord.py         # chạy THỬ chia Nord
```

- `trao_doi_may.py` phải báo **“Không trùng server với máy khác.”**
- `kiem_trung_nord.py` in số profile trùng + folder; `--chi-tiet` in danh sách; `--id-chua-dang-nhap` / `--id-da-dang-nhap` in danh sách ID để đổi server.
- `chia_acc_nord.py` chạy thử in danh sách sẽ đổi. Ưng ý (và người dùng đồng ý nếu >20 profile) mới chạy `--that`.

## Cơ chế chia Nord (5 điều)

1. Mỗi profile 1 server Nord riêng, `https:89`; không dùng chung server.
2. Chia đều = `id profile % số acc Nord`; **giữ nguyên server**, chỉ đổi user/pass.
3. Trần tự đặt **250 profile/acc**; Nord thật cho **10 thiết bị/acc**.
4. Mỗi acc Nord chỉ thuộc **1 máy**; không dùng chung acc giữa các máy.
5. Gặp **407 / Proxy die** → nghỉ 15 phút cả máy, không dò proxy hàng loạt.

## Chống trùng server giữa các máy

- Mỗi máy có API `/api/nord-server` (chỉ hostname, không mật khẩu).
- `trao_doi_may.py` hỏi các máy trong `data/cum.json`, ghi `data/server_may_khac.json`.
- `tao_lo_3acc.py` tự cập nhật trước khi tạo profile (tối đa 10 phút/lần); `doi_server_chan_ip.py`, `rai_proxy_fr.py`, `rai_proxy_dn.py` cũng đọc file này.
- Máy tắt/không mạng → giữ bản nhớ lần cuối.

## An toàn

- Không dùng nút **“Chia lại”** trong app thay script (app không né folder BÁN / nick đang mở / gần giờ đăng, không có trần 250).
- Đổi mật khẩu Nord trong app xong phải chạy `chia_acc_nord.py --that` để cập nhật profile cũ (app có lỗi `nord:update`).
- Không chuyển acc Nord / profile giữa các máy để “chia đều”: rất dễ 407 cả acc.
- Tệp `data/lo_*.json`, `Desktop\\da_ban\\*.txt` có mật khẩu — không gửi kèm.

## Tệp trong gói

- `code/scripts`: `nord_chung.py`, `trao_doi_may.py`, `chia_acc_nord.py`, `kiem_trung_nord.py`, `cum.py`, `web_bang.py`, `tao_lo_3acc.py`, `doi_server_chan_ip.py`, `rai_proxy_fr.py`, `rai_proxy_dn.py`
- `code/tai_lieu/nord`: REA đầy đủ + áp dụng điện thoại + module mẫu
- `skill`: `SKILL.md`, `references/00_cai_dat.md`, `references/06_nord.md`
- `CAI_DAT.bat`, `cai_dat_nord.ps1`, `HUONG_DAN.md`
"""


def main() -> int:
    import tempfile

    goc_tam = os.path.join(tempfile.gettempdir(), TEN_GOI)
    if os.path.isdir(goc_tam): shutil.rmtree(goc_tam)
    os.makedirs(os.path.join(goc_tam, "code"), exist_ok=True)
    os.makedirs(os.path.join(goc_tam, "skill"), exist_ok=True)

    thieu = []
    for rel in CODE:
        nguon = os.path.join(DA, rel)
        if not os.path.isfile(nguon): thieu.append(rel); continue
        dich = os.path.join(goc_tam, "code", rel)
        os.makedirs(os.path.dirname(dich), exist_ok=True)
        shutil.copy2(nguon, dich)
    for rel in SKILL:
        nguon = os.path.join(os.path.expanduser("~"), ".claude", "skills", "tiktok-manager-van-hanh", rel)
        if not os.path.isfile(nguon): thieu.append("skill/" + rel); continue
        dich = os.path.join(goc_tam, "skill", rel)
        os.makedirs(os.path.dirname(dich), exist_ok=True)
        shutil.copy2(nguon, dich)
    if thieu:
        print("THIEU TEP, khong dong goi:", ", ".join(thieu)); return 1

    with open(os.path.join(goc_tam, "cai_dat_nord.ps1"), "w", encoding="utf-8-sig", newline="\r\n") as f: f.write(PS1)
    with open(os.path.join(goc_tam, "CAI_DAT.bat"), "w", encoding="utf-8", newline="\r\n") as f: f.write(BAT)
    with open(os.path.join(goc_tam, "HUONG_DAN.md"), "w", encoding="utf-8", newline="\r\n") as f: f.write(HUONG_DAN)

    ten = f"{TEN_GOI}_{dt.datetime.now():%d%m_%H%M}"
    desk = os.path.join(os.path.expanduser("~"), "Desktop")
    os.makedirs(desk, exist_ok=True)
    ra = shutil.make_archive(os.path.join(desk, ten), "zip", root_dir=os.path.dirname(goc_tam), base_dir=TEN_GOI)
    print(f"Đã đóng gói: {ra} ({os.path.getsize(ra) / 1024:.0f} KB)")
    print(f"  {len(CODE)} tệp code + {len(SKILL)} tệp skill + CAI_DAT.bat + cai_dat_nord.ps1 + HUONG_DAN.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
