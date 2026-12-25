$ErrorActionPreference = 'Stop'
$bundled = Join-Path $HOME '.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe'
$entry = Join-Path $PSScriptRoot 'install.py'
if (Test-Path -LiteralPath $bundled) {
    & $bundled -B -X utf8 $entry @args
} elseif (Get-Command py -ErrorAction SilentlyContinue) {
    & py -3.12 -B -X utf8 $entry @args
} else {
    & python -B -X utf8 $entry @args
}
exit $LASTEXITCODE
