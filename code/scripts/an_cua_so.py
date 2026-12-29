"""Doi cac task Windows cua du an dang mo cua so den (cmd.exe) sang chay an qua chay_an.py. Giu nguyen gio, lenh, cai dat.
    py -X utf8 scripts/an_cua_so.py [--that]           # --that: lam that
Chay lai nhieu lan duoc. Ban cu cua tung task (XML): data/sao_luu/task_truoc_khi_an/"""
import os, sys
import cum, vao_cum as v
if hasattr(sys.stdout, "reconfigure"): sys.stdout.reconfigure(encoding="utf-8")
LENH = r"""
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$that = __THAT__; $luu = '__LUU__'
foreach ($t in Get-ScheduledTask -TaskPath '\' | Where-Object { @($_.Actions).Count -eq 1 -and $_.Actions[0].Execute -match '(^|\\)cmd(\.exe)?$' }) {
  $a = $t.Actions[0]
  if ($a.Arguments -notlike '/c *' -or "$($a.Arguments) $($a.WorkingDirectory)" -notlike '*du-an-tool-profile v2*') { "BO QUA | $($t.TaskName)"; continue }
  if (-not $that) { "SE DOI | $($t.TaskName)"; continue }
  try {
    New-Item -ItemType Directory -Force $luu | Out-Null
    $tep = Join-Path $luu (($t.TaskName -replace '[\\/:*?"<>|]', '_') + '.xml')
    if (-not (Test-Path -LiteralPath $tep)) { Export-ScheduledTask -TaskName $t.TaskName | Out-File -LiteralPath $tep -Encoding utf8 }
    $h = @{ Execute = '__PYW__'; Argument = '-X utf8 "__CHAY__" ' + $a.Arguments; WorkingDirectory = '__DA__' }
    Set-ScheduledTask -TaskName $t.TaskName -Action (New-ScheduledTaskAction @h) -ErrorAction Stop | Out-Null
    "DA DOI | $($t.TaskName)"
  } catch { "LOI | $($t.TaskName) | $($_.Exception.Message)" }
}
"""


def main() -> int:
    if cum.la_ban_nhap(): print("Bản nháp không được đổi task Windows."); return 1
    that = "--that" in sys.argv
    r = v.ps(LENH.replace("__THAT__", "$true" if that else "$false").replace("__LUU__", os.path.join(v.DA, "data", "sao_luu", "task_truoc_khi_an"))
             .replace("__PYW__", v.tim_py()[1]).replace("__CHAY__", v.CHAY_AN).replace("__DA__", v.DA))
    print(r.stdout.strip() or "Không còn task nào mở cửa sổ đen.")
    if r.stderr.strip(): print("LOI", r.stderr.strip()[:500])
    return int("LOI |" in r.stdout or bool(r.stderr.strip()))


if __name__ == "__main__": sys.exit(main())
