# pakflow_auto.ps1
# Tu dong tao video Google Flow qua app PakFlow Desktop Studio.
# - Doc danh sach prompt tu file text (moi dong 1 prompt, co the "ID|prompt").
# - Bam New project / nhap prompt / chon Video + Veo + 9:16 + 8s / Generate.
# - Cho render, tai 720p ve Downloads\PakFlow, chuyen sang data\video_flow.
# - Chi dieu khien giao dien app. KHONG dung cookie, credit, thanh toan.
#
# CAN: app PakFlow dang mo bang scripts\pakflow_mo_de_auto.ps1 (co tro nang).
#
# Chay thu (khong tao video):
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\pakflow_auto.ps1
# Chay that:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\pakflow_auto.ps1 -That
# Chay that 1 prompt dau:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\pakflow_auto.ps1 -That -Count 1
#
# Luu y: Google Flow/PakFlow co the coi day la automation va khoa tai khoan.
# Chi nen dung acc phu, theo doi credit truoc khi chay so luong lon.

param(
    [string]$PromptFile = "data/pakflow/prompts.txt",
    [string]$OutDir = "data/video_flow",
    [string]$DownloadDir = "$env:USERPROFILE\Downloads\PakFlow",
    [string]$Model = "Veo 3.1 - Lite",
    [int]$Count = 0,
    [int]$MaxRetry = 4,
    [int]$TimeoutMin = 6,
    [int]$DelaySec = 5,
    [switch]$That,
    [switch]$TaoDuAnMoi
)

$ErrorActionPreference = "Stop"
$rootDir = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $rootDir

# ---------- Thu muc / log ----------
$logDir = Join-Path $rootDir "nhat_ky"
$dataDir = Join-Path $rootDir "data\pakflow"
$null = New-Item -ItemType Directory -Force -Path $logDir, $dataDir
$outFull = Join-Path $rootDir $OutDir
$null = New-Item -ItemType Directory -Force -Path $outFull
$null = New-Item -ItemType Directory -Force -Path $DownloadDir
$logFile = Join-Path $logDir ("pakflow_auto_" + (Get-Date -Format "yyyyMMdd_HHmmss") + ".log")
$resultFile = Join-Path $dataDir "ket_qua.jsonl"
$lockFile = Join-Path $dataDir "auto.lock"

function Write-Log($msg) {
    $line = "[{0}] {1}" -f (Get-Date -Format "HH:mm:ss"), $msg
    Write-Host $line
    Add-Content -LiteralPath $logFile -Value $line -Encoding UTF8
}

function Write-KetQua($obj) {
    $json = $obj | ConvertTo-Json -Compress
    Add-Content -LiteralPath $resultFile -Value $json -Encoding UTF8
}

# ---------- Khoa 1 tien trinh ----------
if (Test-Path -LiteralPath $lockFile) {
    $oldPid = (Get-Content -LiteralPath $lockFile -Raw).Trim()
    if ($oldPid -match "^\d+$" -and (Get-Process -Id ([int]$oldPid) -ErrorAction SilentlyContinue)) {
        throw "Dang co tien trinh pakflow_auto chay (PID $oldPid). Khong chay trung."
    }
}
Set-Content -LiteralPath $lockFile -Value $PID -Encoding ASCII

# ---------- MSAA / cua so ----------
Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class PakFlowWinAuto {
    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr parent, EnumProc cb, IntPtr l);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder sb, int n);
}
"@
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class PakFlowMsaaAuto {
    [DllImport("oleacc.dll")]
    public static extern int AccessibleObjectFromWindow(IntPtr hwnd, uint dwId, ref Guid riid, [MarshalAs(UnmanagedType.Interface)] out object ppvObject);
}
"@

function Get-PakFlowWindow {
    $p = Get-Process PakFlow -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne 0 } |
        Select-Object -First 1
    if (-not $p) { return [IntPtr]::Zero }
    return $p.MainWindowHandle
}

function Get-RenderWidget($top) {
    $script:rw = [IntPtr]::Zero
    $cb = [PakFlowWinAuto+EnumProc]{
        param($h, $l)
        $sb = New-Object System.Text.StringBuilder 256
        [PakFlowWinAuto]::GetClassName($h, $sb, 256) | Out-Null
        if ($sb.ToString() -eq "Chrome_RenderWidgetHostHWND") { $script:rw = $h }
        return $true
    }
    [PakFlowWinAuto]::EnumChildWindows($top, $cb, [IntPtr]::Zero) | Out-Null
    return $script:rw
}

function Get-AccRoot {
    $top = Get-PakFlowWindow
    if ($top -eq [IntPtr]::Zero) { return $null }
    $rw = Get-RenderWidget $top
    if ($rw -eq [IntPtr]::Zero) { return $null }
    $iid = [Guid]"618736E0-3C3D-11CF-810C-00AA00389B71"
    $obj = $null
    $id = [uint32]4294967292
    [PakFlowMsaaAuto]::AccessibleObjectFromWindow($rw, $id, [ref]$iid, [ref]$obj) | Out-Null
    return $obj
}

function Get-AccAll($node, $list, $depth) {
    if ($depth -gt 20) { return }
    $null = $list.Add($node)
    $count = 0
    try { $count = $node.accChildCount } catch { return }
    for ($i = 1; $i -le $count; $i++) {
        try {
            $child = $node.accChild($i)
            if ($child) { Get-AccAll $child $list ($depth + 1) }
        } catch {}
    }
}

function Find-Acc($node, $name, $role) {
    try {
        if ($node.accName(0) -eq $name) {
            if (-not $role -or $node.accRole(0) -eq $role) { return $node }
        }
    } catch {}
    $count = 0
    try { $count = $node.accChildCount } catch { return $null }
    for ($i = 1; $i -le $count; $i++) {
        try {
            $child = $node.accChild($i)
            if ($child) {
                $found = Find-Acc $child $name $role
                if ($found) { return $found }
            }
        } catch {}
    }
    return $null
}

function Find-AccTheoRole($node, $role, $chuaChuoi) {
    $ketQua = New-Object System.Collections.ArrayList
    try {
        if ($node.accRole(0) -eq $role) {
            $ten = $node.accName(0)
            if (-not $chuaChuoi -or $ten -like "*$chuaChuoi*") { $null = $ketQua.Add($node) }
        }
    } catch {}
    $count = 0
    try { $count = $node.accChildCount } catch { return ,$ketQua }
    for ($i = 1; $i -le $count; $i++) {
        try {
            $child = $node.accChild($i)
            if ($child) {
                $con = Find-AccTheoRole $child $role $chuaChuoi
                foreach ($x in $con) { $null = $ketQua.Add($x) }
            }
        } catch {}
    }
    return ,$ketQua
}

function Get-AccNames($root) {
    $list = New-Object System.Collections.ArrayList
    Get-AccAll $root $list 0
    $names = New-Object System.Collections.ArrayList
    foreach ($n in $list) {
        try {
            $ten = $n.accName(0)
            if ($ten) { $null = $names.Add([string]$ten) }
        } catch {}
    }
    return ,$names
}

function Get-AccRoleNames($root) {
    $list = New-Object System.Collections.ArrayList
    Get-AccAll $root $list 0
    $names = New-Object System.Collections.ArrayList
    foreach ($n in $list) {
        try {
            $ten = $n.accName(0)
            if ($ten) { $null = $names.Add(("{0}|{1}" -f $n.accRole(0), $ten)) }
        } catch {}
    }
    return ,$names
}

function Invoke-Acc($el) {
    try {
        $el.accDoDefaultAction(0)
        return $true
    } catch {
        Write-Log "  Loi bam: $($_.Exception.Message)"
        return $false
    }
}

function Set-AccValue($el, $text) {
    try {
        $el.accValue(0) = $text
        return $true
    } catch {
        Write-Log "  Loi nhap chu: $($_.Exception.Message)"
        return $false
    }
}

function Get-AccRect($el) {
    $l = 0; $t = 0; $w = 0; $h = 0
    try { $el.accLocation([ref]$l, [ref]$t, [ref]$w, [ref]$h, 0) | Out-Null } catch {}
    return [pscustomobject]@{ Left = $l; Top = $t; Width = $w; Height = $h }
}

function Wait-Acc($name, $role, $timeoutSec) {
    $hetHan = (Get-Date).AddSeconds($timeoutSec)
    while ((Get-Date) -lt $hetHan) {
        $root = Get-AccRoot
        if ($root) {
            $el = Find-Acc $root $name $role
            if ($el) { return $el }
        }
        Start-Sleep -Seconds 1
    }
    return $null
}

function Wait-AccGone($name, $timeoutSec) {
    $hetHan = (Get-Date).AddSeconds($timeoutSec)
    while ((Get-Date) -lt $hetHan) {
        $root = Get-AccRoot
        if ($root -and -not (Find-Acc $root $name)) { return $true }
        Start-Sleep -Seconds 1
    }
    return $false
}

# ---------- Trang thai app ----------
function Test-TroNang {
    $root = Get-AccRoot
    if (-not $root) { return $false }
    $n = 0
    try { $n = $root.accChildCount } catch {}
    return ($n -gt 0)
}

function Get-SoThumbnail {
    $root = Get-AccRoot
    if (-not $root) { return 0 }
    $ds = Find-AccTheoRole $root 40 "Generated video thumbnail"
    return $ds.Count
}

function Get-MediaCards {
    $root = Get-AccRoot
    if (-not $root) { return ,(New-Object System.Collections.ArrayList) }
    $all = New-Object System.Collections.ArrayList
    Get-AccAll $root $all 0
    $cards = New-Object System.Collections.ArrayList
    foreach ($n in $all) {
        try {
            if ($n.accRole(0) -ne 20) { continue }
            $ten = $n.accName(0)
            if (-not $ten) { continue }
            $thumb = Find-Acc $n "Generated video thumbnail" 40
            if (-not $thumb) { continue }
            $rect = Get-AccRect $n
            $null = $cards.Add([pscustomobject]@{
                Element = $n
                Name = $ten
                Left = $rect.Left
                Top = $rect.Top
            })
        } catch {}
    }
    return ,$cards
}

function Get-NewestCard {
    $cards = Get-MediaCards
    if ($cards.Count -eq 0) { return $null }
    return ($cards | Sort-Object Top, Left | Select-Object -First 1)
}

# ---------- Dieu huong ----------
function Back-ToProject {
    $root = Get-AccRoot
    if (-not $root) { return $false }
    $back = Find-Acc $root "Back button to go to previous page" 43
    if ($back) {
        $null = Invoke-Acc $back
        $ok = Wait-Acc "What do you want to create?" 42 20
        return [bool]$ok
    }
    if (Find-Acc $root "What do you want to create?" 42) { return $true }
    return $false
}

function New-Project {
    $root = Get-AccRoot
    if (-not $root) { return $false }
    $nut = Find-Acc $root "New project" 43
    if (-not $nut) {
        $home = Find-Acc $root "Home" 43
        if ($home) {
            $null = Invoke-Acc $home
            Start-Sleep -Seconds 2
            $root = Get-AccRoot
            if ($root) { $nut = Find-Acc $root "New project" 43 }
        }
    }
    if (-not $nut) { return $false }
    $null = Invoke-Acc $nut
    $ok = Wait-Acc "What do you want to create?" 42 30
    return [bool]$ok
}

function Ensure-ProjectPage {
    for ($lan = 1; $lan -le 4; $lan++) {
        $root = Get-AccRoot
        if (-not $root) { return $false }
        if (Find-Acc $root "What do you want to create?" 42) { return $true }
        $back = Find-Acc $root "Back button to go to previous page" 43
        if ($back) {
            $null = Invoke-Acc $back
            Start-Sleep -Seconds 2
            continue
        }
        $nut = Find-Acc $root "New project" 43
        if ($nut) {
            $null = Invoke-Acc $nut
            Start-Sleep -Seconds 3
            continue
        }
        Start-Sleep -Seconds 2
    }
    return $false
}

# ---------- Cai dat video ----------
function Ensure-SettingsPanel {
    $root = Get-AccRoot
    if ($root -and (Find-Acc $root "Select model family" 57)) { return $true }
    if ($root) {
        $st = Find-Acc $root "Settings trigger" 43
        if ($st) {
            $null = Invoke-Acc $st
            Start-Sleep -Milliseconds 900
        }
    }
    $root = Get-AccRoot
    return [bool]($root -and (Find-Acc $root "Select model family" 57))
}

function Configure-Settings {
    # Mo bang cai dat
    if (-not (Ensure-SettingsPanel)) {
        Write-Log "  CANH BAO: khong mo duoc bang cai dat."
        return $false
    }

    # Chon tab Video
    $root = Get-AccRoot
    $video = Find-Acc $root "Video" 45
    if ($video) {
        $null = Invoke-Acc $video
        Start-Sleep -Milliseconds 900
    }

    # Chon model family
    if (Ensure-SettingsPanel) {
        $root = Get-AccRoot
        $sel = Find-Acc $root "Select model family" 57
        if ($sel) {
            $null = Invoke-Acc $sel
            Start-Sleep -Milliseconds 900
            $root = Get-AccRoot
            $m = Find-Acc $root $Model 12
            if (-not $m) {
                $tatCa = Find-AccTheoRole $root 12 "Veo"
                if ($tatCa.Count -gt 0) { $m = $tatCa[0] }
            }
            if ($m) {
                $null = Invoke-Acc $m
                Start-Sleep -Milliseconds 900
            } else {
                Write-Log "  CANH BAO: khong thay model '$Model', giu model dang chon."
            }
        }
    }

    # Do dai 8s (lam truoc ty le, vi chon ty le co the dong bang)
    if (Ensure-SettingsPanel) {
        $root = Get-AccRoot
        $dur = Find-Acc $root "8s" 45
        if ($dur) {
            $null = Invoke-Acc $dur
            Start-Sleep -Milliseconds 700
        }
    }

    # Ty le doc 9:16
    if (Ensure-SettingsPanel) {
        $root = Get-AccRoot
        $ar = Find-Acc $root "9:16" 45
        if ($ar) {
            $null = Invoke-Acc $ar
            Start-Sleep -Milliseconds 800
        }
    }

    # Dong bang cai dat neu con mo
    $root = Get-AccRoot
    if ($root -and (Find-Acc $root "Select model family" 57)) {
        $st = Find-Acc $root "Settings trigger" 43
        if ($st) {
            $null = Invoke-Acc $st
            Start-Sleep -Milliseconds 900
        }
    }

    # Kiem tra lai nhan cai dat
    $root = Get-AccRoot
    if ($root) {
        $st = Find-Acc $root "Settings trigger" 43
        if ($st) {
            $nhan = ""
            try { $nhan = $st.accName(1) } catch {}
            Write-Log "  Cai dat: $nhan"
        }
    }
    return $true
}

# ---------- Tao video ----------
function Start-Generation {
    $root = Get-AccRoot
    if (-not $root) { return $false }
    $nut = Find-Acc $root "Start generation" 43
    if (-not $nut) { return $false }
    return (Invoke-Acc $nut)
}

function Get-LoiGanNhat($failedEl) {
    $card = $failedEl
    if ($card) {
        for ($i = 0; $i -lt 10; $i++) {
            try {
                $p = $card.accParent
                if (-not $p) { break }
                $card = $p
                if ($card.accRole(0) -eq 20) { break }
            } catch { break }
        }
    } else {
        $card = Get-AccRoot
    }
    if (-not $card) { return "" }

    $ds = Find-AccTheoRole $card 41 ""
    $ungVien = New-Object System.Collections.ArrayList
    foreach ($n in $ds) {
        try {
            $ten = $n.accName(0)
            if ($ten.Length -ge 12 -and
                $ten -notmatch "^(Failed|Generating will use|Google Flow can make|Current time|Total duration|Start creating|Google Flow -)" -and
                $ten -notmatch "^\d+$") {
                $null = $ungVien.Add($ten)
            }
        } catch {}
    }
    if ($ungVien.Count -eq 0) { return "" }

    $loi = $ungVien | Where-Object {
        $_ -match "experiencing|try again|credit|insufficient|not available|policy|violat|blocked|limit|wrong|error|unable"
    } | Select-Object -First 1
    if ($loi) { return $loi }
    return ($ungVien | Sort-Object Length -Descending | Select-Object -First 1)
}

function Wait-Generation($thumbBefore, $timeoutMin, $maxRetry) {
    $hetHan = (Get-Date).AddMinutes($timeoutMin)
    $retry = 0
    $lan = 0
    while ((Get-Date) -lt $hetHan) {
        $lan++
        Start-Sleep -Seconds 8
        $root = Get-AccRoot
        if (-not $root) { continue }

        $thumbNow = Get-SoThumbnail
        $failed = Find-Acc $root "Failed" 41
        $retryNut = Find-Acc $root "Retry" 43
        $names = Get-AccNames $root
        $pct = $names | Where-Object { $_ -match "^\d+%$" } | Select-Object -First 1

        if ($failed -and $retryNut) {
            $loi = Get-LoiGanNhat $failed
            Write-Log ("  Lan {0}: FAILED - {1}" -f $lan, $loi)
            if ($loi -match "credit|insufficient|not enough") {
                return [pscustomobject]@{ Status = "credit"; Loi = $loi }
            }
            if ($retry -lt $maxRetry) {
                $retry++
                Write-Log ("  -> bam Retry lan {0}/{1}" -f $retry, $maxRetry)
                $null = Invoke-Acc $retryNut
                Start-Sleep -Seconds 5
                continue
            }
            return [pscustomobject]@{ Status = "failed"; Loi = $loi }
        }

        if ($thumbNow -gt $thumbBefore -and -not $pct) {
            Write-Log ("  Lan {0}: da co video moi (thumbnail {1} -> {2})" -f $lan, $thumbBefore, $thumbNow)
            return [pscustomobject]@{ Status = "ok"; Loi = "" }
        }

        $trangThai = if ($pct) { $pct } else { "dang cho..." }
        Write-Log ("  Lan {0}: {1}" -f $lan, $trangThai)
    }
    return [pscustomobject]@{ Status = "timeout"; Loi = "Qua $timeoutMin phut" }
}

# ---------- Tai video ----------
function Select-NewestCard {
    $card = Get-NewestCard
    if (-not $card) { return $null }
    # Bam tieu de de hien nut hover (More options) va tooltip
    $nut = Find-Acc $card.Element $card.Name 57
    if (-not $nut) { $nut = Find-Acc $card.Element $card.Name }
    if ($nut) {
        $null = Invoke-Acc $nut
        Start-Sleep -Milliseconds 900
    }
    Write-Log "  Chon card moi nhat: $($card.Name)"
    return $card
}

function Get-DanhSachMp4 {
    $ds = New-Object System.Collections.ArrayList
    if (Test-Path -LiteralPath $DownloadDir) {
        Get-ChildItem -LiteralPath $DownloadDir -File -ErrorAction SilentlyContinue |
            Where-Object { $_.Extension -match "^\.(mp4|webm)$" } |
            ForEach-Object { $null = $ds.Add($_.FullName) }
    }
    return ,$ds
}

function Wait-FileMoi($truoc, $timeoutSec) {
    $hetHan = (Get-Date).AddSeconds($timeoutSec)
    $ungVien = $null
    $lan = 0
    while ((Get-Date) -lt $hetHan) {
        Start-Sleep -Seconds 2
        $lan++
        $now = Get-DanhSachMp4
        foreach ($f in $now) {
            if ($truoc -notcontains $f) {
                $ungVien = $f
                break
            }
        }
        if ($ungVien) {
            $s1 = (Get-Item -LiteralPath $ungVien).Length
            Start-Sleep -Seconds 2
            $s2 = (Get-Item -LiteralPath $ungVien).Length
            if ($s1 -eq $s2 -and $s2 -gt 0) {
                return $ungVien
            }
        }
    }
    return $null
}

function Download-Newest {
    $card = Select-NewestCard
    if (-not $card) { return $null }

    $root = Get-AccRoot
    if (-not $root) { return $null }

    # Neu menu card dang mo san thi da co muc Download
    $dl = Find-Acc $root "Download" 12
    if (-not $dl) {
        $cardNow = Get-NewestCard
        if (-not $cardNow) {
            Write-Log "  Khong thay card moi nhat"
            return $null
        }
        $more = Find-Acc $cardNow.Element "More options" 57
        if (-not $more) {
            # Thu bam tieu de lan nua de hien nut
            $titleBtn = Find-Acc $cardNow.Element $cardNow.Name 57
            if ($titleBtn) {
                $null = Invoke-Acc $titleBtn
                Start-Sleep -Milliseconds 900
                $cardNow = Get-NewestCard
                if ($cardNow) { $more = Find-Acc $cardNow.Element "More options" 57 }
            }
        }
        if (-not $more) {
            Write-Log "  Khong thay nut More options cua card"
            return $null
        }
        Write-Log "  Mo menu card..."
        $null = Invoke-Acc $more
        Start-Sleep -Milliseconds 900
        $root = Get-AccRoot
        $dl = Find-Acc $root "Download" 12
        if (-not $dl) {
            Write-Log "  Khong thay muc Download trong menu card"
            return $null
        }
    }

    $truoc = Get-DanhSachMp4
    Write-Log "  Bam Download..."
    $null = Invoke-Acc $dl
    Start-Sleep -Milliseconds 900

    $root = Get-AccRoot
    $q = Find-Acc $root "720p Original size" 12
    if (-not $q) {
        Write-Log "  Khong thay muc 720p Original size"
        return $null
    }
    Write-Log "  Bam 720p Original size..."
    $null = Invoke-Acc $q

    return (Wait-FileMoi $truoc 120)
}

function Get-Slug($text) {
    $s = $text.ToLowerInvariant()
    $s = [regex]::Replace($s, "[^a-z0-9]+", "_").Trim("_")
    if ($s.Length -gt 60) { $s = $s.Substring(0, 60).Trim("_") }
    if (-not $s) { $s = "video" }
    return $s
}

function Move-Download($file, $id, $title) {
    $slug = Get-Slug $title
    $dest = Join-Path $outFull ("{0}_{1}.mp4" -f $id, $slug)
    $i = 2
    while (Test-Path -LiteralPath $dest) {
        $dest = Join-Path $outFull ("{0}_{1}_{2}.mp4" -f $id, $slug, $i)
        $i++
    }
    Move-Item -LiteralPath $file -Destination $dest -Force
    return $dest
}

# ---------- Doc prompt ----------
function Read-Prompts($path) {
    if (-not (Test-Path -LiteralPath $path)) {
        throw "Khong thay file prompt: $path"
    }
    $items = New-Object System.Collections.ArrayList
    $i = 0
    foreach ($line in Get-Content -LiteralPath $path -Encoding UTF8) {
        $line = $line.Trim()
        if (-not $line -or $line.StartsWith("#")) { continue }
        $i++
        if ($line -match "^([^|]+)\|(.+)$") {
            $id = $matches[1].Trim()
            $prompt = $matches[2].Trim()
        } else {
            $id = "{0:D3}" -f $i
            $prompt = $line
        }
        if ($prompt) {
            $null = $items.Add([pscustomobject]@{ Id = $id; Prompt = $prompt })
        }
    }
    return $items
}

# ---------- Kiem tra app ----------
function Test-SanSang {
    if (-not (Get-Process PakFlow -ErrorAction SilentlyContinue)) {
        throw "PakFlow chua mo. Chay scripts\pakflow_mo_de_auto.ps1 truoc."
    }
    if (-not (Test-TroNang)) {
        throw "PakFlow chua bat tro nang. Dong app roi chay scripts\pakflow_mo_de_auto.ps1."
    }
    $root = Get-AccRoot
    if (-not $root) { throw "Khong doc duoc cua so PakFlow." }
    $names = Get-AccNames $root
    if ($names -contains "New project" -or $names -contains "What do you want to create?" -or
        $names -contains "Back button to go to previous page" -or $names -contains "Download media") {
        return $true
    }
    if ($names -contains "Sign in" -or $names -contains "Sign Out") {
        throw "App co ve dang xuat. Mo app va dang nhap lai."
    }
    throw "Khong thay giao dien Google Flow. Bam tab 'Google Flow' trong PakFlow roi chay lai."
}

# ---------- Main ----------
try {
    $prompts = @(Read-Prompts (Join-Path $rootDir $PromptFile))
    if ($prompts.Count -eq 0) { throw "File prompt rong." }
    if ($Count -gt 0) { $prompts = @($prompts | Select-Object -First $Count) }

    Write-Log "=== PAKFLOW AUTO ==="
    Write-Log "Prompt: $(Join-Path $rootDir $PromptFile) ($($prompts.Count) dong)"
    Write-Log "Xuat: $outFull"
    Write-Log "Tai ve: $DownloadDir"
    Write-Log "Model: $Model | 9:16 | 8s | 720p"
    Write-Log "Che do: $(if ($That) { 'CHAY THAT' } else { 'CHAY THU (them -That de tao video)' })"

    if (-not $That) {
        foreach ($p in $prompts) {
            Write-Log ("  {0}: {1}" -f $p.Id, $p.Prompt)
        }
        Write-Log "Chay thu xong. Khong bam gi trong app."
        return
    }

    $null = Test-SanSang
    Write-Log "App san sang."

    if (-not (Ensure-ProjectPage)) {
        Write-Log "  Chua vao duoc trang project, thu New project..."
        if (-not (New-Project)) { throw "Khong tao duoc project moi." }
    }

    $stt = 0
    foreach ($p in $prompts) {
        $stt++
        $batDau = Get-Date
        Write-Log ""
        Write-Log ("=== [{0}/{1}] {2}: {3}" -f $stt, $prompts.Count, $p.Id, $p.Prompt)

        try {
            if (-not (Ensure-ProjectPage)) { throw "Khong ve duoc trang project." }
            if ($TaoDuAnMoi -and $stt -gt 1) {
                if (-not (New-Project)) { throw "Khong tao duoc project moi." }
            }

            # Cai dat truoc, roi moi nhap prompt
            $null = Configure-Settings

            $root = Get-AccRoot
            $box = Find-Acc $root "What do you want to create?" 42
            if (-not $box) { throw "Khong thay o nhap prompt." }

            $clear = Find-Acc $root "Clear prompt" 43
            if ($clear) {
                $null = Invoke-Acc $clear
                Start-Sleep -Milliseconds 300
            }
            if (-not (Set-AccValue $box $p.Prompt)) { throw "Khong nhap duoc prompt." }
            Start-Sleep -Milliseconds 800

            $root = Get-AccRoot
            $box2 = Find-Acc $root "What do you want to create?" 42
            if ($box2) {
                $hienTai = ""
                try { $hienTai = $box2.accValue(0) } catch {}
                if ($hienTai -ne $p.Prompt) {
                    Write-Log "  Prompt bi lech, nhap lai..."
                    $null = Set-AccValue $box2 $p.Prompt
                    Start-Sleep -Milliseconds 500
                }
            }

            $thumbBefore = Get-SoThumbnail
            Write-Log "  Thumbnail truoc: $thumbBefore"
            if (-not (Start-Generation)) { throw "Khong bam duoc Start generation." }

            $gen = Wait-Generation $thumbBefore $TimeoutMin $MaxRetry
            if ($gen.Status -ne "ok") {
                throw ("Tao video that bai ({0}): {1}" -f $gen.Status, $gen.Loi)
            }

            $card = Select-NewestCard
            if (-not $card) { throw "Khong tim thay card video moi." }
            $title = $card.Name

            $file = Download-Newest
            if (-not $file) { throw "Khong thay file video tai ve." }

            $dest = Move-Download $file $p.Id $title
            $giay = [math]::Round(((Get-Date) - $batDau).TotalSeconds, 1)
            Write-Log "  XONG: $dest ($giay giay)"
            Write-KetQua ([ordered]@{
                id = $p.Id
                prompt = $p.Prompt
                file = $dest
                title = $title
                thoi_gian = (Get-Date -Format "yyyy-MM-dd HH:mm:ss")
                giay = $giay
                trang_thai = "ok"
                loi = ""
            })

            $null = Back-ToProject
        } catch {
            $loi = $_.Exception.Message
            Write-Log "  LOI: $loi"
            Write-KetQua ([ordered]@{
                id = $p.Id
                prompt = $p.Prompt
                file = ""
                title = ""
                thoi_gian = (Get-Date -Format "yyyy-MM-dd HH:mm:ss")
                giay = [math]::Round(((Get-Date) - $batDau).TotalSeconds, 1)
                trang_thai = "loi"
                loi = $loi
            })
            $null = Back-ToProject
        }

        Start-Sleep -Seconds $DelaySec
    }

    Write-Log ""
    Write-Log "=== HET ==="
    Write-Log "Ket qua: $resultFile"
    Write-Log "Log: $logFile"
}
finally {
    Remove-Item -LiteralPath $lockFile -Force -ErrorAction SilentlyContinue
}
