<#
Publish the complete FBCM_62 source release from this unzipped project folder.
A clean clone is used so obsolete files from older GitHub revisions do not leak
into the publication. Requires Git for Windows and existing GitHub authentication.
The default uploads a review branch; -PublishToMain also fast-forwards main.
Never force pushes. Does NOT push the separate Edge AI IP repository.
#>
param([switch]$PublishToMain)
$ErrorActionPreference = 'Stop'
$repo = 'https://github.com/msamie-elec/FPGA-Bearing-Condition-Monitoring.git'
$branch = 'release/fbcm62-2026-12-02'
$src = Split-Path -Parent $MyInvocation.MyCommand.Path
$workspace = Join-Path $env:TEMP ('fbcm62-publish-' + [guid]::NewGuid().ToString('N').Substring(0,8))
$checkout = Join-Path $workspace 'repo'

function GitChecked([string[]]$Arguments) {
    & git @Arguments
    if ($LASTEXITCODE -ne 0) { throw "Git command failed (exit $LASTEXITCODE): git $($Arguments -join ' ')" }
}

if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw 'Git for Windows is required (https://git-scm.com/downloads/win).' }
if (-not (Test-Path (Join-Path $src 'bearing/web_monitor.py'))) { throw 'Run from the extracted source release root.' }
if (-not (Test-Path (Join-Path $src 'build/bearing/topology_search/bearing_model.json'))) { throw 'Bundled model fixture is missing; release incomplete.' }
Write-Host 'Running source-integrity and Python unit checks ...'
Push-Location $src
try {
    & py scripts/check_ip.py
    if ($LASTEXITCODE -ne 0) { throw 'IP integrity check failed; no publish.' }
    & py -m pytest -q
    if ($LASTEXITCODE -ne 0) { throw 'Python regression failed; no publish.' }
} finally { Pop-Location }

New-Item -ItemType Directory -Path $workspace -Force | Out-Null
try {
    GitChecked -Arguments @('clone', '--branch', 'main', '--single-branch', $repo, $checkout)
    Push-Location $checkout
    try {
        GitChecked -Arguments @('switch', '-c', $branch)
        # Remove the old checkout's working files but preserve .git and its complete history.
        Get-ChildItem -Force -LiteralPath $checkout | Where-Object { $_.Name -ne '.git' } | Remove-Item -Recurse -Force
        Get-ChildItem -Force -LiteralPath $src | Where-Object {
          $_.Name -notin @('build','.git','__pycache__','.pytest_cache','.Xil','data','engineering_reports','.venv','venv')
        } | ForEach-Object { Copy-Item -LiteralPath $_.FullName -Destination $checkout -Recurse -Force }
        # Copy only the data instructions, never user recordings.
        New-Item -ItemType Directory -Path (Join-Path $checkout 'data') -Force | Out-Null
        Copy-Item -LiteralPath (Join-Path $src 'data/README.md') -Destination (Join-Path $checkout 'data/README.md')
        $model = Join-Path $checkout 'build/bearing/topology_search'
        New-Item -ItemType Directory -Path $model -Force | Out-Null
        Copy-Item -LiteralPath (Join-Path $src 'build/bearing/topology_search/bearing_model.json') -Destination (Join-Path $model 'bearing_model.json')
        GitChecked -Arguments @('add', '-A')
        Write-Host 'Reviewing staged release changes:'
        GitChecked -Arguments @('diff', '--cached', '--stat')
        # A number of upstream-generated SVGs and preserved IP sources contain legacy
        # whitespace/CRLF; keep exact IP bytes instead of treating this as a gate.
        $pending = & git status --porcelain
        if (-not $pending) { Write-Host 'No changes to publish.'; return }
        GitChecked -Arguments @('commit', '-m', 'Release FBCM_62 bearing condition monitoring workstation, AXI RTL, verification and documentation')
        GitChecked -Arguments @('push', '-u', 'origin', $branch)
        Write-Host "Review branch published: https://github.com/msamie-elec/FPGA-Bearing-Condition-Monitoring/tree/$branch"
        if ($PublishToMain) {
            GitChecked -Arguments @('switch', 'main')
            GitChecked -Arguments @('merge', '--ff-only', $branch)
            GitChecked -Arguments @('push', 'origin', 'main')
            Write-Host 'main updated: https://github.com/msamie-elec/FPGA-Bearing-Condition-Monitoring'
        } else {
            Write-Host 'Main left unchanged. Review branch and open PR on GitHub before merging.'
        }
    } finally { Pop-Location }
} finally {
    # Keep the working clone only if publishing fails, for inspection.
    Write-Host "Publication clone: $checkout"
}
