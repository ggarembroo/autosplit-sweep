# KRUKO sweep3 — firmed-up token generation curve (-n 256 -r 3), key split points.
$ErrorActionPreference = 'Continue'
$model = 'C:\kruko\gguf-backup\Qwen2.5-0.5B-Instruct-Q4_K_M.gguf'
$dir = 'C:\kruko\autosplit-sweep'
Set-Location C:\kruko\prism-win

$points = @(
  @{ name = 's3_fast'; rpc = '127.0.0.1:50052'; ts = $null },
  @{ name = 's3_90_10'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '90/10' },
  @{ name = 's3_80_20'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '80/20' },
  @{ name = 's3_70_30'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '70/30' },
  @{ name = 's3_60_40'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '60/40' },
  @{ name = 's3_50_50'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '50/50' },
  @{ name = 's3_30_70'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '30/70' },
  @{ name = 's3_slow'; rpc = '127.0.0.1:50053'; ts = $null }
)

foreach ($pt in $points) {
  $benchArgs = @('-m', $model, '--rpc', $pt.rpc, '-ngl', '99', '-p', '16', '-n', '256', '-r', '3', '-t', '4', '-o', 'csv')
  if ($pt.ts) { $benchArgs += @('-ts', $pt.ts) }
  $csv = Join-Path $dir ("run_" + $pt.name + ".csv")
  $err = Join-Path $dir ("run_" + $pt.name + ".err")
  $t0 = Get-Date
  & .\llama-bench.exe @benchArgs 1> $csv 2> $err
  $dt = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
  Write-Host ("done " + $pt.name + "  (" + $dt + " s)")
}
Write-Host 'sweep3 complete'
