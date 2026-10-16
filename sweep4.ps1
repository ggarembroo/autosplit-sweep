# KRUKO sweep4 — canonical single-session pass on fresh servers (tg+pp), drift-controlled.
$ErrorActionPreference = 'Continue'
$model = 'C:\kruko\gguf-backup\Qwen2.5-0.5B-Instruct-Q4_K_M.gguf'
$dir = 'C:\kruko\autosplit-sweep'
Set-Location C:\kruko\prism-win

$fast = Start-Process -FilePath 'C:\kruko\prism-win\ggml-rpc-server.exe' -ArgumentList '-H','127.0.0.1','-p','50052','-t','12' -WorkingDirectory 'C:\kruko\prism-win' -PassThru -WindowStyle Hidden -RedirectStandardOutput "$dir\fast-out.log" -RedirectStandardError "$dir\fast-err.log"
$slow = Start-Process -FilePath 'C:\kruko\prism-win\ggml-rpc-server.exe' -ArgumentList '-H','127.0.0.1','-p','50053','-t','1' -WorkingDirectory 'C:\kruko\prism-win' -PassThru -WindowStyle Hidden -RedirectStandardOutput "$dir\slow-out.log" -RedirectStandardError "$dir\slow-err.log"
Start-Sleep -Seconds 3

$points = @(
  @{ name = 's4_fast_a'; rpc = '127.0.0.1:50052'; ts = $null },
  @{ name = 's4_slow_a'; rpc = '127.0.0.1:50053'; ts = $null },
  @{ name = 's4_90_10'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '90/10' },
  @{ name = 's4_80_20'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '80/20' },
  @{ name = 's4_70_30'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '70/30' },
  @{ name = 's4_60_40'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '60/40' },
  @{ name = 's4_50_50'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '50/50' },
  @{ name = 's4_30_70'; rpc = '127.0.0.1:50052,127.0.0.1:50053'; ts = '30/70' },
  @{ name = 's4_slow_b'; rpc = '127.0.0.1:50053'; ts = $null },
  @{ name = 's4_fast_b'; rpc = '127.0.0.1:50052'; ts = $null }
)

foreach ($pt in $points) {
  $benchArgs = @('-m', $model, '--rpc', $pt.rpc, '-ngl', '99', '-p', '256', '-n', '256', '-r', '3', '-t', '4', '-o', 'csv')
  if ($pt.ts) { $benchArgs += @('-ts', $pt.ts) }
  $csv = Join-Path $dir ("run_" + $pt.name + ".csv")
  $err = Join-Path $dir ("run_" + $pt.name + ".err")
  $t0 = Get-Date
  & .\llama-bench.exe @benchArgs 1> $csv 2> $err
  $dt = [math]::Round(((Get-Date) - $t0).TotalSeconds, 1)
  Write-Host ("done " + $pt.name + "  (" + $dt + " s)")
}
Stop-Process -Id $fast.Id,$slow.Id -Force -ErrorAction SilentlyContinue
Write-Host 'sweep4 complete, servers stopped'
