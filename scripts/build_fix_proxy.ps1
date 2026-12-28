$ErrorActionPreference = 'Stop'

$projectRoot = Resolve-Path (Join-Path $PSScriptRoot '..')
$sourceDir = Join-Path $projectRoot 'fix_source'
$outputDir = Join-Path $projectRoot 'fix_package'
$systemDbgHelp = Join-Path $env:WINDIR 'System32\dbghelp.dll'
$proxySource = Join-Path $sourceDir 'proxy.cpp'
$forwardHeader = Join-Path $sourceDir 'forwards.h'
$outputDll = Join-Path $outputDir 'dbghelp.dll'

if (-not (Test-Path $systemDbgHelp)) { throw "System dbghelp.dll not found: $systemDbgHelp" }
if (-not (Get-Command cl.exe -ErrorAction SilentlyContinue)) { throw 'MSVC cl.exe was not found. Run this script from an x64 Visual Studio developer environment.' }
if (-not (Get-Command dumpbin.exe -ErrorAction SilentlyContinue)) { throw 'dumpbin.exe was not found. Install the Visual Studio C++ build tools.' }

$dump = & dumpbin.exe /nologo /exports $systemDbgHelp
if ($LASTEXITCODE -ne 0) { throw 'dumpbin failed while reading the system dbghelp exports.' }
$exports = New-Object System.Collections.Generic.List[string]
$exports.Add('#pragma comment(linker, "/export:SymEnumSymbols=proxy_SymEnumSymbols")')
foreach ($line in $dump) {
    if ($line -match '^\s*\d+\s+[0-9A-Fa-f]+\s+[0-9A-Fa-f]+\s+([A-Za-z_][A-Za-z0-9_]*)\s*$') {
        $name = $Matches[1]
        if ($name -ne 'SymEnumSymbols') {
            $exports.Add("#pragma comment(linker, `"/export:$name=dbghelp_wine.$name`")")
        }
    }
}
if ($exports.Count -lt 20) { throw "Only $($exports.Count) exports were generated; refusing to build an incomplete proxy." }
Set-Content -Path $forwardHeader -Value $exports -Encoding ASCII
New-Item -ItemType Directory -Force -Path $outputDir | Out-Null

Push-Location $sourceDir
try {
    & cl.exe /nologo /LD /O2 /EHsc /std:c++17 /D_CRT_SECURE_NO_WARNINGS proxy.cpp /link "/OUT:$outputDll" /MACHINE:X64
    if ($LASTEXITCODE -ne 0) { throw "MSVC failed to build the dbghelp proxy (exit $LASTEXITCODE)." }
} finally {
    Pop-Location
}

if (-not (Test-Path $outputDll)) { throw 'The proxy build completed without producing fix_package/dbghelp.dll.' }
Write-Host "Built x64 compatibility proxy: $outputDll"
