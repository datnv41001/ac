# r122m_idle.ps1 — run 122 (main session): read-only diagnostic. For how long has this machine had no keyboard or mouse
# input (the idle time of the interactive session), how much memory is free of how much, and which processes are largest.
# Prints numbers and process names only.
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class Idle {
    [StructLayout(LayoutKind.Sequential)] public struct LASTINPUTINFO { public uint cbSize; public uint dwTime; }
    [DllImport("user32.dll")] public static extern bool GetLastInputInfo(ref LASTINPUTINFO plii);
    public static uint IdleMilliseconds() {
        LASTINPUTINFO info = new LASTINPUTINFO();
        info.cbSize = (uint)Marshal.SizeOf(info);
        GetLastInputInfo(ref info);
        return unchecked((uint)Environment.TickCount - info.dwTime);
    }
}
"@
$idle = [Idle]::IdleMilliseconds()
"now: " + (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
"idle seconds (no keyboard or mouse input since): " + [int]($idle / 1000)
$os = Get-CimInstance Win32_OperatingSystem
"memory: free " + [math]::Round($os.FreePhysicalMemory / 1MB, 1) + " GB of " + [math]::Round($os.TotalVisibleMemorySize / 1MB, 1) + " GB"
"explorer started: " + (Get-Process explorer -ErrorAction SilentlyContinue | Select-Object -First 1 -ExpandProperty StartTime)
"largest processes by memory:"
Get-Process | Sort-Object WorkingSet64 -Descending | Select-Object -First 12 | ForEach-Object { "  " + $_.ProcessName + " " + [math]::Round($_.WorkingSet64 / 1GB, 2) + " GB (started " + $_.StartTime.ToString('MM-dd HH:mm') + ")" }
"top processes by CPU time since start:"
Get-Process | Sort-Object CPU -Descending | Select-Object -First 6 | ForEach-Object { "  " + $_.ProcessName + " " + [int]$_.CPU + " s" }
