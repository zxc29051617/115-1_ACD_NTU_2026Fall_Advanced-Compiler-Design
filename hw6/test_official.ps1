param(
    [switch]$Benchmark,
    [ValidateSet('all', 'standalone', 'o2')]
    [string]$Pipeline = 'all',
    [int]$Trials = 21,
    [string]$Image = 'ghcr.io/ntu-advanced-compiler/acd-hw6:2026',
    [string]$LlvmConfig = 'llvm-config',
    [string]$BuildDir = 'build-official'
)
# Uses the OFFICIAL HW6 v2 course Docker image (not the local ./Dockerfile),
# per spec v2 section 2.4.1. Run once WITHOUT -Benchmark first to check the
# environment and confirm $LlvmConfig is the right binary name for this image;
# screenshot that output for the report. Then re-run with -Benchmark.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

docker pull $Image
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

$mountArgs = @('--mount', "type=bind,source=$PSScriptRoot,target=/home/student/hw", '-w', '/home/student/hw')

Write-Host ""
Write-Host "=== Environment check (SCREENSHOT this block for the report, spec v2 2.4.1) ==="
Write-Host ""
docker run --rm @mountArgs $Image bash -lc 'hw6-env 2>/dev/null || echo "(no hw6-env command in this image)"; echo ---; clang --version; echo ---; (llvm-config --version 2>/dev/null) || echo "plain llvm-config not found - check versioned name e.g. llvm-config-22 and pass -LlvmConfig"; echo ---; ls /opt/hw6/hello 2>/dev/null || true'

$buildCmd = "LLVM_CONFIG=$LlvmConfig BUILD_DIR=$BuildDir bash run.sh"
if ($Benchmark) { $buildCmd += " --benchmark --trials $Trials --pipeline $Pipeline" }

Write-Host ""
Write-Host "=== Build + correctness tests$(if ($Benchmark) { ' + benchmark' }) ==="
Write-Host ""
docker run --rm @mountArgs $Image bash -lc $buildCmd
exit $LASTEXITCODE
