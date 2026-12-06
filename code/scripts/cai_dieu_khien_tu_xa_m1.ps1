# Chay bang PowerShell QUYEN ADMIN. Bat SSH Server + Remote Desktop (chi Tailscale/mang nha).
$ErrorActionPreference = 'Stop'
Write-Host '1/2 SSH...'
$cap = Get-WindowsCapability -Online -Name 'OpenSSH.Server*'
if ($cap.State -ne 'Installed') { Write-Host '   cai OpenSSH Server (1-3 phut)...'; Add-WindowsCapability -Online -Name $cap.Name | Out-Null }
Set-Service sshd -StartupType Automatic
Start-Service sshd
Write-Host ('   sshd: ' + (Get-Service sshd).Status)
if (-not (Get-NetFirewallRule -Name 'sshd-tailscale' -ErrorAction SilentlyContinue)) {
  New-NetFirewallRule -Name 'sshd-tailscale' -DisplayName 'SSH (Tailscale)' -Direction Inbound -Protocol TCP -LocalPort 22 -Action Allow -RemoteAddress 100.64.0.0/10 | Out-Null
}
Write-Host '2/2 Remote Desktop...'
Set-ItemProperty 'HKLM:\System\CurrentControlSet\Control\Terminal Server' -Name fDenyTSConnections -Value 0
Enable-NetFirewallRule -DisplayGroup 'Remote Desktop' -ErrorAction SilentlyContinue
$ip = (& tailscale ip -4) | Select-Object -First 1
Write-Host ''
Write-Host "XONG. May nay: IP Tailscale = $ip , ten dang nhap Windows = $env:USERNAME"
