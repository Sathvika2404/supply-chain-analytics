<#
Runs every KPI reconciliation check (checks.json) as a DAX query against the model that
Power BI Desktop is hosting, and writes results.csv next to this script.

Usage (Windows PowerShell 5.1, with SupplyChainOps.pbip open and refreshed):
    powershell -ExecutionPolicy Bypass -File powerbi\reconciliation\run_checks.ps1 [-Port 12345]

Power BI Desktop runs a local Analysis Services engine (msmdsrv.exe) on a random port.
Without -Port the script tries each running engine and uses the one that has the model.
The ADOMD.NET client is loaded from the Power BI Desktop installation; nothing is downloaded.
#>
param([int]$Port = 0)

function Invoke-DaxScalar($conn, [string]$dax) {
    # This ADOMD build doesn't support ExecuteScalar, so read the first cell.
    $cmd = $conn.CreateCommand(); $cmd.CommandText = $dax
    $r = $cmd.ExecuteReader()
    try { if ($r.Read()) { return $r.GetValue(0) } else { return $null } } finally { $r.Close() }
}
$ErrorActionPreference = "Stop"
$here = Split-Path -Parent $MyInvocation.MyCommand.Path

$pkg = Get-AppxPackage -Name Microsoft.MicrosoftPowerBIDesktop -ErrorAction SilentlyContinue
if ($pkg) {
    $bin = Join-Path $pkg.InstallLocation "bin"; $version = "$($pkg.Version)"
} else {
    $bin = "C:\Program Files\Microsoft Power BI Desktop\bin"
    $version = (Get-Item "$bin\PBIDesktop.exe").VersionInfo.ProductVersion
}
$tmp = Join-Path $env:TEMP "pbi-adomd"
New-Item -ItemType Directory -Force $tmp | Out-Null
Copy-Item (Join-Path $bin "Microsoft.PowerBI.AdomdClient.dll") $tmp -Force
[void][Reflection.Assembly]::LoadFrom((Join-Path $tmp "Microsoft.PowerBI.AdomdClient.dll"))

function Get-EnginePorts {
    if ($Port -gt 0) { return @($Port) }
    $ids = @((Get-Process msmdsrv -ErrorAction SilentlyContinue).Id)
    $ports = @()
    foreach ($line in (netstat -ano | Select-String "LISTENING")) {
        $parts = ($line.ToString().Trim() -split "\s+")
        if (($ids -contains [int]$parts[-1]) -and ($parts[1] -like "127.0.0.1:*")) {
            $ports += [int]($parts[1].Split(":")[1])
        }
    }
    return $ports | Select-Object -Unique
}

$checks = Get-Content (Join-Path $here "checks.json") -Raw -Encoding UTF8 | ConvertFrom-Json
$conn = $null
foreach ($p in Get-EnginePorts) {
    $c = New-Object Microsoft.AnalysisServices.AdomdClient.AdomdConnection("Data Source=localhost:$p")
    try {
        $c.Open()
        [void](Invoke-DaxScalar $c 'EVALUATE ROW("n", COUNTROWS(fact_purchase_lines))')
        $conn = $c; Write-Host "Connected to the model on port $p"; break
    } catch { $c.Dispose() }
}
if (-not $conn) { throw "No running Power BI Desktop model with a fact_purchase_lines table was found." }

$runAt = Get-Date -Format "yyyy-MM-dd HH:mm"
$inv = [Globalization.CultureInfo]::InvariantCulture
$rows = foreach ($k in $checks) {
    try { $v = Invoke-DaxScalar $conn $k.dax; $err = "" } catch { $v = $null; $err = $_.Exception.Message }
    if ($null -eq $v -or $v -is [DBNull]) { $val = "" } else { $val = ([double]$v).ToString("R", $inv) }
    [pscustomobject]@{ id = $k.id; measure = $k.measure; value = $val; error = $err; run_at = $runAt; pbi_version = $version }
}
$conn.Close()
$out = Join-Path $here "results.csv"
$rows | Export-Csv -Path $out -NoTypeInformation -Encoding UTF8
$rows | Format-Table id, measure, value, error -AutoSize | Out-String -Width 200 | Write-Host
Write-Host "Wrote $out"
