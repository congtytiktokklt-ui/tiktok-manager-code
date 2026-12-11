# pakflow_lib.ps1
# Ham dung chung cho PakFlow Desktop Studio: doc cay tro nang (MSAA),
# tim nut, nhap chu, doc credit tren thanh tren cung.
# Khong dung cookie/credit vault; chi doc/Dieu khien giao dien nhu nguoi dung.
#
# Dung: . "$PSScriptRoot\pakflow_lib.ps1"

Add-Type @"
using System;
using System.Text;
using System.Runtime.InteropServices;
public class PakFlowLibWin {
    public delegate bool EnumProc(IntPtr h, IntPtr l);
    [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr parent, EnumProc cb, IntPtr l);
    [DllImport("user32.dll", CharSet = CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder sb, int n);
}
"@
Add-Type @"
using System;
using System.Runtime.InteropServices;
public class PakFlowLibMsaa {
    [DllImport("oleacc.dll")]
    public static extern int AccessibleObjectFromWindow(IntPtr hwnd, uint dwId, ref Guid riid, [MarshalAs(UnmanagedType.Interface)] out object ppvObject);
}
"@

function Get-PakFlowMainWindow {
    $p = Get-Process PakFlow -ErrorAction SilentlyContinue |
        Where-Object { $_.MainWindowHandle -ne 0 } |
        Select-Object -First 1
    if (-not $p) { return [IntPtr]::Zero }
    return $p.MainWindowHandle
}

function Get-RenderWidgets([IntPtr]$top) {
    $ds = New-Object System.Collections.ArrayList
    $cb = [PakFlowLibWin+EnumProc]{
        param($h, $l)
        $sb = New-Object System.Text.StringBuilder 256
        [PakFlowLibWin]::GetClassName($h, $sb, 256) | Out-Null
        if ($sb.ToString() -eq "Chrome_RenderWidgetHostHWND") { $null = $ds.Add($h) }
        return $true
    }
    [PakFlowLibWin]::EnumChildWindows($top, $cb, [IntPtr]::Zero) | Out-Null
    return ,$ds
}

function Get-AccFromHandle([IntPtr]$hwnd) {
    if ($hwnd -eq [IntPtr]::Zero) { return $null }
    $iid = [Guid]"618736E0-3C3D-11CF-810C-00AA00389B71"
    $obj = $null
    $id = [uint32]4294967292
    [PakFlowLibMsaa]::AccessibleObjectFromWindow($hwnd, $id, [ref]$iid, [ref]$obj) | Out-Null
    return $obj
}

function Get-AccTheoTen($root, $mau) {
    foreach ($h in (Get-RenderWidgets (Get-PakFlowMainWindow))) {
        $r = Get-AccFromHandle $h
        if (-not $r) { continue }
        $ten = ""
        try { $ten = [string]$r.accName(0) } catch {}
        if ($ten -match $mau) { return $r }
    }
    return $null
}

function Get-FlowRoot {
    return (Get-AccTheoTen $null "^Google Flow")
}

function Get-TopBarRoot {
    return (Get-AccTheoTen $null "^PakFlow")
}

function Get-AccAll($node, $list, $depth) {
    if (-not $node -or $depth -gt 20) { return }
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
    if (-not $node) { return $null }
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
    if (-not $node) { return ,$ketQua }
    try {
        if ($node.accRole(0) -eq $role) {
            $ten = [string]$node.accName(0)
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
            $ten = [string]$n.accName(0)
            if ($ten) { $null = $names.Add($ten) }
        } catch {}
    }
    return ,$names
}

function Invoke-Acc($el) {
    try {
        $el.accDoDefaultAction(0)
        return $true
    } catch {
        return $false
    }
}

function Set-AccValue($el, $text) {
    try {
        $el.accValue(0) = $text
        return $true
    } catch {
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
        $root = Get-FlowRoot
        if ($root) {
            $el = Find-Acc $root $name $role
            if ($el) { return $el }
        }
        Start-Sleep -Seconds 1
    }
    return $null
}

function Convert-CreditText($text) {
    if (-not $text) { return $null }
    $so = [regex]::Match($text, "([\d][\d\.,]*)").Groups[1].Value
    if (-not $so) { return $null }
    $so = $so.Replace(",", "").Replace(".", "")
    $n = 0
    if ([int]::TryParse($so, [ref]$n)) { return $n }
    return $null
}

function Get-PakFlowStatus {
    $top = Get-TopBarRoot
    if (-not $top) {
        return [pscustomobject]@{
            Ok = $false; Credit = $null; CreditRaw = ""; Days = ""; Plan = ""; Proxy = ""; Server = ""; DangDongBo = $false
        }
    }
    $names = Get-AccNames $top
    $creditRaw = ""
    $days = ""
    $plan = ""
    $proxy = ""
    $server = ""
    $dangDongBo = $false

    foreach ($n in $names) {
        if ($n -match "^([\d][\d\.,]*)\s*Cr$") { $creditRaw = $n; continue }
        if ($n -match "^\d+\s*d$") { $days = $n; continue }
        if ($n -in @("ULTRA", "PRO", "MAX", "FREE")) { $plan = $n; continue }
        if ($n -match "^Proxy:") { $proxy = $n; continue }
        if ($n -match "Syncing|Injecting|Server") { $server = $n; if ($n -match "Syncing|Injecting") { $dangDongBo = $true }; continue }
    }

    return [pscustomobject]@{
        Ok = $true
        Credit = (Convert-CreditText $creditRaw)
        CreditRaw = $creditRaw
        Days = $days
        Plan = $plan
        Proxy = $proxy
        Server = $server
        DangDongBo = $dangDongBo
    }
}
