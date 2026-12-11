# pakflow_mo_de_auto.ps1
# Mo lai PakFlow Desktop Studio kem co tro nang (--force-renderer-accessibility)
# de script pakflow_auto.ps1 doc/Dieu khien duoc nut bam bang MSAA.
# Khong dung vao cookie, credit hay du lieu cua app.
#
# Cach chay:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\pakflow_mo_de_auto.ps1
#
# Luu y: dong app ~5 giay. Dang nhap / credit / project giu nguyen.

param(
    [string]$ExePath = "$env:LOCALAPPDATA\Programs\pakflow-desktop\PakFlow.exe",
    [int]$ChoGiay = 30
)

$ErrorActionPreference = "Stop"

function Write-Buoc($msg) {
    Write-Host ("[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $msg)
}

if (-not (Test-Path -LiteralPath $ExePath)) {
    throw "Khong thay PakFlow.exe: $ExePath"
}

# --- Dong app cu (uu tien dong mem, qua 6 giay thi buoc phai dung) ---
$cu = Get-Process PakFlow -ErrorAction SilentlyContinue
if ($cu) {
    Write-Buoc "Dang dong PakFlow ($($cu.Count) tien trinh)..."
    $coCuaSo = $cu | Where-Object { $_.MainWindowHandle -ne 0 } | Select-Object -First 1
    if ($coCuaSo) { $null = $coCuaSo.CloseMainWindow() }
    Start-Sleep -Seconds 5
    $con = Get-Process PakFlow -ErrorAction SilentlyContinue
    if ($con) {
        Write-Buoc "App chua tat han, dung Stop-Process..."
        $con | Stop-Process -Force
        Start-Sleep -Seconds 3
    }
}

# --- Mo lai kem co tro nang ---
Write-Buoc "Mo lai PakFlow kem co tro nang..."
Start-Process -FilePath $ExePath `
    -ArgumentList "--force-renderer-accessibility" `
    -WorkingDirectory (Split-Path -Parent $ExePath)

# --- Cho cua so chinh ---
$hetHan = (Get-Date).AddSeconds($ChoGiay)
$main = $null
while ((Get-Date) -lt $hetHan) {
    Start-Sleep -Seconds 1
    $p = Get-Process PakFlow -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne 0 } |
        Select-Object -First 1
    if ($p) { $main = $p; break }
}

if (-not $main) {
    throw "Mo app qua $ChoGiay giay nhung khong thay cua so chinh."
}

# --- Kiem tra cay tro nang (MSAA) ---
Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class PakFlowWinMo {
    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr parent, EnumProc cb, IntPtr l);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder sb, int n);
}
"@
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class PakFlowMsaaMo {
    [DllImport("oleacc.dll")]
    public static extern int AccessibleObjectFromWindow(IntPtr hwnd, uint dwId, ref Guid riid, [MarshalAs(UnmanagedType.Interface)] out object ppvObject);
}
"@

function Get-RenderWidget($top) {
    $script:rw = [IntPtr]::Zero
    $cb = [PakFlowWinMo+EnumProc]{
        param($h, $l)
        $sb = New-Object System.Text.StringBuilder 256
        [PakFlowWinMo]::GetClassName($h, $sb, 256) | Out-Null
        if ($sb.ToString() -eq "Chrome_RenderWidgetHostHWND") { $script:rw = $h }
        return $true
    }
    [PakFlowWinMo]::EnumChildWindows($top, $cb, [IntPtr]::Zero) | Out-Null
    return $script:rw
}

function Get-AccRoot($top) {
    $rw = Get-RenderWidget $top
    if ($rw -eq [IntPtr]::Zero) { return $null }
    $iid = [Guid]"618736E0-3C3D-11CF-810C-00AA00389B71"
    $obj = $null
    $id = [uint32]4294967292
    [PakFlowMsaaMo]::AccessibleObjectFromWindow($rw, $id, [ref]$iid, [ref]$obj) | Out-Null
    return $obj
}

$root = Get-AccRoot $main.MainWindowHandle
$soCon = 0
if ($root) {
    try { $soCon = $root.accChildCount } catch {}
}

if ($soCon -le 0) {
    Write-Buoc "CANH BAO: cay tro nang rong (app co the chua nhan co)."
    Write-Buoc "Thu dong/mo lai bang dung lenh nay mot lan nua."
    exit 2
}

Write-Buoc "OK. PakFlow da mo kem tro nang (MSAA $soCon phan tu)."
Write-Buoc "Tiep theo: powershell -NoProfile -ExecutionPolicy Bypass -File scripts\pakflow_auto.ps1 -That"
