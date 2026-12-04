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
        if ($Mode -eq 'Smoke') {
            $env:APPDATA = (New-Item -ItemType Directory -Force build/test-profile).FullName
        }
        $project = (Resolve-Path godot).Path
        & $Godot --headless --path $project --editor --import
        if ($LASTEXITCODE) { throw 'Godot import failed' }
        $smoke = & $Godot --headless --path $project --quit-after 120 -- --smoke-test
        $smoke
        if ($LASTEXITCODE -or -not ($smoke -contains 'Godot bootstrap scene and attribution OK')) {
            throw 'Godot smoke failed'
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
