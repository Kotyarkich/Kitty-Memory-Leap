param(
    [ValidateSet('Smoke','Pygame','Godot')]
    [string]$Mode = 'Smoke',
    [string]$Python = 'python',
    [string]$Godot = 'godot',
    [string]$InnoCompiler = 'ISCC.exe'
)
$ErrorActionPreference = 'Stop'
$originalAppData = $env:APPDATA
Push-Location (Split-Path -Parent $PSScriptRoot)
try {
    if ($Mode -in @('Smoke','Pygame')) {
        Push-Location pygame-legacy
        try {
            & $Python -m unittest discover -s tests
            if ($LASTEXITCODE) { throw 'Pygame tests failed' }
            if ($Mode -eq 'Pygame') {
                ./Build-Standalone.ps1 -Python $Python -InnoCompiler $InnoCompiler
            }
        } finally {
            Pop-Location
        }
    }
    if ($Mode -in @('Smoke','Godot')) {
        $profile = Join-Path (Get-Location) ('build/test-profile-' + [guid]::NewGuid().ToString('N'))
        $env:APPDATA = (New-Item -ItemType Directory -Force $profile).FullName
        foreach ($level in Get-ChildItem shared/levels/*.json) {
            $inProject = Join-Path godot/data $level.Name
            if ((Get-FileHash $level.FullName).Hash -ne (Get-FileHash $inProject).Hash) {
                throw "Sync shared/levels/$($level.Name) with $inProject"
            }
        }
        $project = (Resolve-Path godot).Path
        & $Godot --headless --path $project --editor --import
        if ($LASTEXITCODE) { throw 'Godot import failed' }
        $smoke = & $Godot --headless --path $project --quit-after 120 -- --smoke-test
        $smoke
        if ($LASTEXITCODE -or -not ($smoke -contains 'Godot bootstrap scene and attribution OK')) {
            throw 'Godot smoke failed'
        }
        $slice = & $Godot --headless --path $project --fixed-fps 60 --quit-after 25000 -- --slice-test
        $slice
        if ($LASTEXITCODE -or -not ($slice -contains 'Godot 2.5D slice smoke OK')) {
            throw '2.5D gameplay smoke failed'
        }
        if ($Mode -eq 'Godot') {
            $target = New-Item -ItemType Directory -Force build/godot
            & $Godot --headless --path $project --export-release 'Windows Desktop' (Join-Path $target.FullName 'KittyMemoryLeap.exe')
            if ($LASTEXITCODE) { throw 'Godot export failed' }
        }
    }
} finally {
    $env:APPDATA = $originalAppData
    Pop-Location
}
