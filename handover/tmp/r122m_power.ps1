# r122m_power.ps1 — run 122 (main session, read-only): power and time events of this session (sleep, resume, wake, boot)
# since 09:30 today, to explain why the Docker backend went down at 10:45:06. The last user input is read by
# r122m_idle.ps1. Usage: powershell -File r122m_power.ps1
$since = (Get-Date).Date.AddHours(9.5)
"now: " + (Get-Date -Format "yyyy-MM-dd HH:mm:ss") + " | events since " + $since.ToString("yyyy-MM-dd HH:mm:ss")
$providers = "Microsoft-Windows-Kernel-Power", "Microsoft-Windows-Power-Troubleshooter", "Microsoft-Windows-Kernel-General", "Microsoft-Windows-Kernel-Boot", "EventLog", "Microsoft-Windows-Kernel-Processor-Power"
foreach ($p in $providers) {
  try {
    $ev = Get-WinEvent -FilterHashtable @{LogName = "System"; ProviderName = $p; StartTime = $since } -ErrorAction Stop |
      Where-Object { $_.Id -in 1, 12, 13, 42, 107, 109, 506, 507, 566, 105, 6005, 6006, 6008, 27, 109 } | Sort-Object TimeCreated
    "{0}: {1} event(s)" -f $p, @($ev).Count
    foreach ($e in $ev) {
      $msg = ($e.Message -replace "\s+", " ")
      if ($msg.Length -gt 260) { $msg = $msg.Substring(0, 260) }
      "  {0:yyyy-MM-dd HH:mm:ss} id {1} {2}" -f $e.TimeCreated, $e.Id, $msg
    }
  } catch { "{0}: {1}" -f $p, $_.Exception.Message }
}
"uptime: " + ((Get-Date) - (Get-CimInstance Win32_OperatingSystem).LastBootUpTime).ToString("d\.hh\:mm\:ss") + " | boot " + (Get-CimInstance Win32_OperatingSystem).LastBootUpTime.ToString("yyyy-MM-dd HH:mm:ss")
