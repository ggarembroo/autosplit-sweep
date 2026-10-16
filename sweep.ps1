# KRUKO autosplit sweep — heterogeneous RPC nodes on loopback.
# fast node 127.0.0.1:50052 (12 threads), slow node 127.0.0.1:50053 (1 thread)
# model Qwen2.5-0.5B Q4_K_M. llama-bench from C:\kruko\prism-win (llama.cpp b10743 build)
# Each run: full CSV stdout -> run_<name>.csv, native logs -> run_<name>.err
$ErrorActionPreference = 'Continue'
$model = 'C:\kruko\gguf-backup\Qwen2.5-0.5B-Instruct-Q4_K_M.gguf'
$dir = 'C:\kruko\autosplit-sweep'
Set-Location C:\kruko\prism-win

$points = @(
  @{ name = 'fast-only'; rpc = '127.0.0.1:50052'; ts = $null;  ub = $null; p = 512 },
  @{ name = 'slow-only'; rpc = '127.0.0.1:50053'; ts = $null;  ub = $null; p = 512 },
  @{ name = '90_10';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '90/10'; ub = $null; p = 512 },
  @{ name = '85_15';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '85/15'; ub = $null; p = 512 },
  @{ name = '80_20';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '80/20'; ub = $null; p = 512 },
  @{ name = '75_25';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '75/25'; ub = $null; p = 512 },
  @{ name = '70_30';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '70/30'; ub = $null; p = 512 },
  @{ name = '65_35';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '65/35'; ub = $null; p = 512 },
  @{ name = '60_40';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '60/40'; ub = $null; p = 512 },
  @{ name = '50_50';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '50/50'; ub = $null; p = 512 },
  @{ name = '40_60';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '40/60'; ub = $null; p = 512 },
  @{ name = '30_70';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '30/70'; ub = $null; p = 512 },
  @{ name = '20_80';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '20/80'; ub = $null; p = 512 },
  @{ name = '10_90';     rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '10/90'; ub = $null; p = 512 },
  @{ name = 'probe_80_20_ub64_p512';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '80/20'; ub = 64; p = 512 },
  @{ name = 'probe_80_20_ub64_p2048'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '80/20'; ub = 64; p = 2048 },
  @{ name = 'probe_50_50_ub64_p512';  rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '50/50'; ub = 64; p = 512 }
)

foreach ($pt in $points) {
  $benchArgs = @('-m', $model, '--rpc', $pt.rpc, '-ngl', '99', '-p', "$($pt.p)", '-n', '128', '-r', '3', '-t', '4', '-o', 'csv')
  if ($pt.ts) { $benchArgs += @('-ts', $pt.ts) }
  if ($pt.ub) { $benchArgs += @('-ub', "$($pt.ub)") }
  $csv = Join-Path $dir ("run_" + $pt.name + ".csv")
  $err = Join-Path $dir ("run_" + $pt.name + ".err")
  $t0 = Get-Date
  & .\llama-bench.exe @benchArgs 1> $csv 2> $err
  $dt = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
  Write-Host ("done " + $pt.name + "  (" + $dt + " s)")
}
Write-Host 'sweep complete'
