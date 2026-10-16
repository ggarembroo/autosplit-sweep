# KRUKO autosplit sweep v2 — compact, drift-controlled.
# fast 127.0.0.1:50052 (12t), slow 127.0.0.1:50053 (1t). -p 256 -n 64 -r 2.
# fast-only and slow-only are run first AND last to quantify thermal drift.
$ErrorActionPreference = 'Continue'
$model = 'C:\kruko\gguf-backup\Qwen2.5-0.5B-Instruct-Q4_K_M.gguf'
$dir = 'C:\kruko\autosplit-sweep'
Set-Location C:\kruko\prism-win

$points = @(
  @{ name = 'r2_fast_a'; rpc = '127.0.0.1:50052'; ts = $null },
  @{ name = 'r2_slow_a'; rpc = '127.0.0.1:50053'; ts = $null },
  @{ name = 'r2_90_10';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '90/10' },
  @{ name = 'r2_85_15';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '85/15' },
  @{ name = 'r2_80_20';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '80/20' },
  @{ name = 'r2_75_25';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '75/25' },
  @{ name = 'r2_70_30';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '70/30' },
  @{ name = 'r2_65_35';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '65/35' },
  @{ name = 'r2_60_40';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '60/40' },
  @{ name = 'r2_50_50';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '50/50' },
  @{ name = 'r2_40_60';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '40/60' },
  @{ name = 'r2_30_70';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '30/70' },
  @{ name = 'r2_20_80';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '20/80' },
  @{ name = 'r2_10_90';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '10/90' },
  @{ name = 'r2_slow_b'; rpc = '127.0.0.1:50053'; ts = $null },
  @{ name = 'r2_fast_b'; rpc = '127.0.0.1:50052'; ts = $null }
)

foreach ($pt in $points) {
  $benchArgs = @('-m', $model, '--rpc', $pt.rpc, '-ngl', '99', '-p', '256', '-n', '64', '-r', '2', '-t', '4', '-o', 'csv')
  if ($pt.ts) { $benchArgs += @('-ts', $pt.ts) }
  $csv = Join-Path $dir ("run_" + $pt.name + ".csv")
  $err = Join-Path $dir ("run_" + $pt.name + ".err")
  $t0 = Get-Date
  & .\llama-bench.exe @benchArgs 1> $csv 2> $err
  $dt = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
  Write-Host ("done " + $pt.name + "  (" + $dt + " s)")
}
Write-Host 'sweep2 complete'
