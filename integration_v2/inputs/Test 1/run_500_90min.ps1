# From any PowerShell directory, run this Test 1 scenario using its local inputs.
$integrationDir = (Resolve-Path (Join-Path $PSScriptRoot '../..')).Path
$pythonExe = Join-Path $integrationDir '.venv/Scripts/python.exe'
$runner = Join-Path $integrationDir 'run_dynamic.py'
$runArgs = @(
    '--landscape', (Join-Path $PSScriptRoot 'landscape_native_grid.tif'),
    '--ignition', (Join-Path $PSScriptRoot 'ignition_500.shp'),
    '--output-dir', (Join-Path $integrationDir 'outputs/test1_500_90min'),
    '--tankers', '2', '--scoopers', '3', '--airfield', '28', '70',
    '--water-cell', '28', '116', '--horizon', '6', '--commit', '3',
    '--step-minutes', '1', '--total-steps', '90', '--time-limit', '60',
    '--fuel-endurance-minutes', '30', '--wind-speed', '10',
    '--wind-speed-std', '0', '--wind-from', '225', '--wind-dir-std', '0'
)
& $pythonExe $runner @runArgs @args
# The dynamic runner returns 3 when fire remains at the simulation time limit.
exit $LASTEXITCODE
