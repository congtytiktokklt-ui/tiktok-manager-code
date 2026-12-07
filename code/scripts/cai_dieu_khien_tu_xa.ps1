# CAI DIEU KHIEN TU XA GIUA CAC MAY TRONG CUM (06/12/2026) — chay 1 lan tren MOI may muon bi dieu khien.
#
# Lam 3 viec, CHI mo cho mang Tailscale (100.64.0.0/10) + mang nha (LocalSubnet), khong mo ra Internet:
#   1. SSH (OpenSSH Server, cong 22): may kia mo app Claude → phien moi → chon may nay qua SSH
#      → Claude chay TREN may nay ma khong can dang nhap Claude o may nay.
#   2. Remote Desktop (cong 3389): nhin + bam man hinh may nay tu may kia: mstsc /v:<IP Tailscale may nay>
#   3. Web bang dieu khien 8686 cho Tailscale (truoc chi mo LocalSubnet → may kia khong vao duoc web may nay).
#
# Cach chay: bam chuot phai PowerShell → "Run as administrator", roi:
#   powershell -ExecutionPolicy Bypass -File "C:\code\du-an-tool-profile v2\scripts\cai_dieu_khien_tu_xa.ps1"
# Chay lai nhieu lan khong sao (da co thi bo qua).
# Go bo: Stop-Service sshd; Set-Service sshd -StartupType Disabled;
#        Set-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server' fDenyTSConnections 1

$ErrorActionPreference = 'Continue'
$cho_phep = @('100.64.0.0/10', 'LocalSubnet')

$la_admin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $la_admin) { Write-Host 'CAN CHAY BANG QUYEN ADMIN: chuot phai PowerShell -> Run as administrator, roi chay lai.' -ForegroundColor Red; exit 1 }

# ---- 1. SSH ----
Write-Host '1/3 SSH...'
$cap = Get-WindowsCapability -Online -Name 'OpenSSH.Server*' | Select-Object -First 1
if ($cap.State -ne 'Installed') {
    Write-Host '   cai OpenSSH Server (1-3 phut)...'
    Add-WindowsCapability -Online -Name $cap.Name | Out-Null
}
Set-Service sshd -StartupType Automatic
Start-Service sshd
# shell mac dinh khi SSH vao = PowerShell (Claude + script du an quen dung)
New-ItemProperty -Path 'HKLM:\SOFTWARE\OpenSSH' -Name DefaultShell -Value 'C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe' -PropertyType String -Force | Out-Null
if (Get-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -ErrorAction SilentlyContinue) {
    Set-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -RemoteAddress $cho_phep -Enabled True
} else {
    New-NetFirewallRule -Name 'OpenSSH-Server-In-TCP' -DisplayName 'OpenSSH Server (Tailscale)' -Direction Inbound -Protocol TCP -LocalPort 22 -RemoteAddress $cho_phep -Action Allow | Out-Null
}
Write-Host ('   sshd: ' + (Get-Service sshd).Status)

# ---- 2. Remote Desktop ----
Write-Host '2/3 Remote Desktop...'
Set-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name fDenyTSConnections -Value 0
Set-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server\WinStations\RDP-Tcp' -Name UserAuthentication -Value 1   # bat buoc dang nhap Windows truoc (NLA)
$rdp = Get-NetFirewallRule | Where-Object { $_.Name -like 'RemoteDesktop-UserMode-In*' }
if ($rdp) { $rdp | Set-NetFirewallRule -RemoteAddress $cho_phep -Enabled True }
else { New-NetFirewallRule -DisplayName 'Remote Desktop (Tailscale)' -Direction Inbound -Protocol TCP -LocalPort 3389 -RemoteAddress $cho_phep -Action Allow | Out-Null }
Write-Host '   da bat (chi Tailscale + mang nha)'

# ---- 3. Web 8686 ----
Write-Host '3/3 Web 8686...'
if (-not (Get-NetFirewallRule -DisplayName 'TiktokManager web 8686 Tailscale' -ErrorAction SilentlyContinue)) {
    New-NetFirewallRule -DisplayName 'TiktokManager web 8686 Tailscale' -Direction Inbound -Protocol TCP -LocalPort 8686 -RemoteAddress $cho_phep -Action Allow | Out-Null
}
Write-Host '   da mo cho Tailscale'

$ip = (& 'C:\Program Files\Tailscale\tailscale.exe' ip -4 2>$null | Select-Object -First 1)
Write-Host ''
Write-Host ('XONG. May nay: IP Tailscale = ' + $ip + ' , ten dang nhap Windows = ' + $env:USERNAME) -ForegroundColor Green
Write-Host ' - Tu may kia, them ket noi SSH trong app Claude: may chu = IP tren, nguoi dung = ten tren (mat khau = mat khau Windows may nay).'
Write-Host (' - Nhin man hinh: tren may kia go  mstsc /v:' + $ip)
