param([string]$Port = 'COM3', [string]$DataRoot = '', [switch]$PythonOnly)
$ErrorActionPreference = 'Stop'
Push-Location (Join-Path $PSScriptRoot '..')
try {
    $testArgs = @('-m','scripts.test_gui_system')
    if (-not $PythonOnly) { $testArgs += @('--hardware','--port',$Port) }
    if ($DataRoot) { $testArgs += @('--data-root',$DataRoot,'--require-recordings') }
    & py @testArgs
    $code = $LASTEXITCODE
} finally { Pop-Location }
exit $code
