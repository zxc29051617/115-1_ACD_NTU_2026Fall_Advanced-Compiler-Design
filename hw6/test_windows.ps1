param(
    [switch]$Benchmark,
    [ValidateSet('all', 'standalone', 'o2')]
    [string]$Pipeline = 'all'
)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

docker build -t acd-hw6-merit .
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$runArgs = @('run', '--rm', '--mount', "type=bind,source=$PSScriptRoot,target=/work", 'acd-hw6-merit', 'bash', 'run.sh')
if ($Benchmark) { $runArgs += @('--benchmark', '--pipeline', $Pipeline) }
docker @runArgs
exit $LASTEXITCODE
