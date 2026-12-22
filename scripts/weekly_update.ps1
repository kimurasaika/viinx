# Weekly VIINX fancam/photo update (run by Windows Task Scheduler, Fri 22:00).
# Runs Claude Code headless with the project skill viinx-fancam-update, restricted tool permissions
# (dontAsk = anything not allowed is refused), low CPU priority, then shows a Windows notification.
# Never commits or deploys. Log: _research\fancam_work\logs\weekly_<date>.log

$ErrorActionPreference = 'Continue'
$root = 'E:\projects\viinx'
$logDir = Join-Path $root '_research\fancam_work\logs'
New-Item -ItemType Directory -Force $logDir | Out-Null
$stamp = Get-Date -Format 'yyyyMMdd_HHmm'
$log = Join-Path $logDir "weekly_$stamp.log"
$summary = Join-Path $logDir 'last_summary.txt'
Set-Location $root

# children inherit the priority class -> keep games smooth
(Get-Process -Id $PID).PriorityClass = 'BelowNormal'

$freeGB = [math]::Round((Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory / 1MB, 1)
# neo must already be listening BEFORE claude starts, otherwise its MCP server fails to connect for the whole run
# (12-14 run: neo was closed, claude could not launch it -> X photo steps skipped). So the wrapper launches it.
$neoExe = Join-Path $env:LOCALAPPDATA 'BrowserClaw\Application\chrome.exe'
$neoLnk = Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs\BrowserOS neo.lnk'
function Test-Neo { (Test-NetConnection 127.0.0.1 -Port 9010 -WarningAction SilentlyContinue -InformationLevel Quiet) }
$neoLaunched = $false
$neoUp = Test-Neo
if (-not $neoUp -and $freeGB -ge 5) {
  if (Test-Path $neoLnk) { Start-Process $neoLnk } else { Start-Process $neoExe }
  $neoLaunched = $true
  for ($i = 0; $i -lt 45 -and -not $neoUp; $i++) { Start-Sleep 2; $neoUp = Test-Neo }
  if ($neoUp) { Start-Sleep 5 }  # let the MCP endpoint settle
}

$photoRule = if ($freeGB -lt 5) { "Free RAM is only $freeGB GB: SKIP step 2 (X photos, needs neo) and step 5 this run." }
             elseif (-not $neoUp) { "neo could not be started (port 9010 not listening): SKIP step 2 and step 5 this run and say so in the summary." }
             else { "Free RAM is $freeGB GB and neo is already running: step 2 (X photos via neo) is allowed. Do not close neo; the wrapper does that." }

$prompt = @"
Weekly automated run (no human is present). Use the skill viinx-fancam-update and run it end to end up to and
including step 6's page generation (fancam_finalize.py / photo_finalize.py) and step 7's build_data.py.
Do NOT wait for Master's audit; leave the audit pages ready. $photoRule
Never git commit, push, deploy, or touch Vercel. Never delete files. If a step fails, note it and continue with the rest.
At the very end write a summary in Thai (max 6 lines: new events, new clips matched, new photos matched,
items waiting for audit, anything that failed) to _research/fancam_work/logs/last_summary.txt.
"@

$allowed = @(
  'Skill', 'Agent', 'Read', 'Write', 'Edit', 'Glob', 'Grep',
  'Bash(python *)', 'Bash(python3 *)', 'Bash(npx astro *)', 'Bash(ls *)', 'Bash(mv *)', 'Bash(cp *)', 'Bash(mkdir *)',
  'Bash(cat *)', 'Bash(head *)', 'Bash(tail *)', 'Bash(wc *)', 'Bash(grep *)', 'Bash(sort *)', 'Bash(split *)',
  'PowerShell(Start-Process *)', 'PowerShell(Get-Process *)', 'PowerShell(Test-NetConnection *)',
  'mcp__browseros-neo'
)
$denied = @('Bash(git *)', 'Bash(vercel *)', 'Bash(rm *)', 'PowerShell(Remove-Item *)', 'mcp__plugin_vercel_vercel')

"[$(Get-Date)] start, free RAM $freeGB GB, neo up=$neoUp launched=$neoLaunched" | Out-File $log -Encoding utf8
# "opus" is an alias: always the newest Opus this Claude Code version knows (sub-agents use the sonnet/opus aliases too)
"[$(Get-Date)] claude $(& claude --version), model alias opus" | Out-File $log -Append -Encoding utf8
& claude -p $prompt --model opus --permission-mode dontAsk --allowedTools $allowed --disallowedTools $denied --output-format text *>> $log
"[$(Get-Date)] exit $LASTEXITCODE" | Out-File $log -Append -Encoding utf8

# close neo again only if this script opened it (it uses ~3.7 GB RAM; Master may be gaming)
if ($neoLaunched) {
  Get-Process chrome -ErrorAction SilentlyContinue | Where-Object { $_.Path -eq $neoExe } | Stop-Process -Force -ErrorAction SilentlyContinue
  "[$(Get-Date)] neo closed" | Out-File $log -Append -Encoding utf8
}

# Windows notification
$text = if (Test-Path $summary) { (Get-Content $summary -Encoding utf8 -Raw).Trim() } else { "ไม่มีสรุป ดู log: $log" }
try {
  [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] | Out-Null
  [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] | Out-Null
  $esc = [Security.SecurityElement]::Escape($text)
  $xml = New-Object Windows.Data.Xml.Dom.XmlDocument
  $xml.LoadXml("<toast><visual><binding template='ToastGeneric'><text>VIINX อัปเดตประจำสัปดาห์เสร็จแล้ว</text><text>$esc</text></binding></visual></toast>")
  $appId = '{1AC14E77-02E7-4E5D-B744-2EB1AE5198B7}\WindowsPowerShell\v1.0\powershell.exe'
  [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier($appId).Show([Windows.UI.Notifications.ToastNotification]::new($xml))
} catch { "toast failed: $_" | Out-File $log -Append -Encoding utf8 }
