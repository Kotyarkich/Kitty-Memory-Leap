param(
    [string]$Python = 'python',
    [string]$InnoCompiler = 'ISCC.exe'
)

$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    $version = & $Python -c "from catboshi.config import VERSION; print(VERSION)"
    if ($LASTEXITCODE -or $version -notmatch '^\d+\.\d+\.\d+$') { throw 'Could not read game version' }
    $output = "build-$version/nuitka"
    $env:NUITKA_CACHE_DIR = Join-Path $env:TEMP 'KittyML-Nuitka'
    $branding = @(
        '--company-name=KotyarkichDev', '--product-name=Kitty: Memory Leap',
        '--file-description=Kitty: Memory Leap by KotyarkichDev', '--copyright=© 2026 KotyarkichDev',
        '--trademarks=KotyarkichDev', "--file-version=$version.0", "--product-version=$version.0"
    )
    & $Python -m nuitka --standalone --windows-console-mode=disable --windows-icon-from-ico=assets/icon.ico `
        --include-data-dir=assets=assets --include-data-files=LICENSE.txt=LICENSE.txt `
        --include-data-files=README.txt=README.txt --include-data-files=CREDITS.txt=CREDITS.txt `
        --assume-yes-for-downloads --output-filename=KittyMemoryLeap.exe "--output-dir=$output" --mingw64 @branding main.py
    if ($LASTEXITCODE) { throw 'Nuitka build failed' }
    $dist = (Resolve-Path "$output/main.dist").Path
    & $InnoCompiler /Qp "/DGameVersion=$version" "/DStandaloneDir=$dist" ../installer/KittyMemoryLeap.iss
    if ($LASTEXITCODE) { throw 'Inno Setup build failed' }
    $archive = Join-Path (Split-Path -Parent $PSScriptRoot) "release-$version/KittyMemoryLeapGame.zip"
    $zip = @'
from pathlib import Path
from sys import argv
from zipfile import ZIP_DEFLATED, ZipFile

root = Path(argv[1])
with ZipFile(argv[2], "w", ZIP_DEFLATED, compresslevel=6) as archive:
    for path in sorted(root.rglob("*")):
        if path.is_file():
            archive.write(path, path.relative_to(root).as_posix())
'@
    $zip | & $Python - $dist $archive
    if ($LASTEXITCODE) { throw 'Game archive build failed' }

} finally {
    Pop-Location
}



