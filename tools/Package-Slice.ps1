param(
    [Parameter(Mandatory)][string]$Godot,
    [Parameter(Mandatory)][string]$ResourceEditor,
    [Parameter(Mandatory)][string]$InnoCompiler,
    [string]$OutputDirectory = 'build/release-2.5d'
)
$ErrorActionPreference = 'Stop'
$Godot = (Resolve-Path $Godot).Path
$ResourceEditor = (Resolve-Path $ResourceEditor).Path
$InnoCompiler = (Resolve-Path $InnoCompiler).Path
$previousPath = $env:Path
$previousAppData = $env:APPDATA
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    $version = [regex]::Match((Get-Content -Raw godot/project.godot), 'config/version="([\d.]+)"').Groups[1].Value
    if (!$version) { throw 'Missing Godot version' }
    $env:Path = (Split-Path $ResourceEditor) + [IO.Path]::PathSeparator + $env:Path
    $profile = Join-Path (Get-Location) 'build/package-profile'
    $env:APPDATA = (New-Item -ItemType Directory -Force $profile).FullName
    $staging = (New-Item -ItemType Directory -Force build/godot).FullName
    $output = (New-Item -ItemType Directory -Force $OutputDirectory).FullName
    foreach ($license in @('Godot-LICENSE.txt','Godot-COPYRIGHT.txt')) {
        if (!(Test-Path (Join-Path $staging $license))) { throw "Missing Godot notice $license" }
    }
    Copy-Item docs/LICENSE.txt (Join-Path $staging 'Kitty-LICENSE.txt')
    foreach ($document in @('README.txt','CREDITS.txt')) {
        (Get-Content -Raw -Encoding utf8 (Join-Path 'pygame-legacy' $document)).Replace('Kitty: Memory Leap', 'A Letter Dated Tomorrow') |
            Set-Content -NoNewline -Encoding utf8 (Join-Path $staging $document)
    }
    & $Godot --headless --path godot --editor --import
    if ($LASTEXITCODE) { throw 'Godot asset import failed' }
    $game = Join-Path $staging 'KittyMemoryLeap.exe'
    & $Godot --headless --path godot --export-release 'Windows Desktop' $game
    if ($LASTEXITCODE) { throw 'Godot export failed' }
    $info = (Get-Item $game).VersionInfo
    if ($info.CompanyName -ne 'KotyarkichDev' -or $info.FileVersion -ne "$version.0") {
        throw 'Expected Windows publisher and version metadata were not applied'
    }
    $bridge = Join-Path $staging 'KittyDiscordPresence.exe'
    $compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
    & $compiler /nologo /target:winexe /optimize+ /reference:System.Web.Extensions.dll "/out:$bridge" "$PSScriptRoot\DiscordPresenceBridge.cs"
    if ($LASTEXITCODE) { throw 'Discord bridge compilation failed' }
    & $InnoCompiler /Qp /DSliceBuild "/DGameVersion=$version" "/DStandaloneDir=$staging" "/O$output" installer/KittyMemoryLeap.iss
    if ($LASTEXITCODE) { throw 'Inno Setup build failed' }
    $archive = Join-Path $output 'KittyMemoryLeap2.5D-Windows.zip'
    Compress-Archive -Path "$staging\*" -DestinationPath $archive -CompressionLevel Optimal -Force
    Get-ChildItem $output -File | Where-Object Extension -In '.exe','.zip' | Sort-Object Name | ForEach-Object {
        "{0}  {1}" -f (Get-FileHash $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant(), $_.Name
    } | Set-Content (Join-Path $output 'SHA256SUMS.txt') -Encoding ascii
} finally {
    $env:Path = $previousPath
    $env:APPDATA = $previousAppData
    Pop-Location
}
