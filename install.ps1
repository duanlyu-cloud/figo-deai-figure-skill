param(
    [string]$Target = (Join-Path $HOME ".agents\skills"),
    [string]$SkillName = "my-journal-figure-skill"
)

$ErrorActionPreference = "Stop"
$Source = Join-Path $PSScriptRoot "skills\my-journal-figure-skill"
$Dest = Join-Path $Target $SkillName

if (-not (Test-Path $Source)) {
    throw "Skill source directory not found: $Source"
}

New-Item -ItemType Directory -Force -Path $Target | Out-Null
if (Test-Path $Dest) {
    Remove-Item -Recurse -Force $Dest
}
Copy-Item -Recurse -Force $Source $Dest
Get-ChildItem -Path $Dest -Directory -Recurse -Filter "__pycache__" | Remove-Item -Recurse -Force

Write-Host "Installed '$SkillName' -> $Dest" -ForegroundColor Green
Write-Host "Quick check: uv run `"$Dest\scripts\figure_cli.py`" detect-env --output env.json"
