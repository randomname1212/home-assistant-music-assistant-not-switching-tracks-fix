[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ServerRoot
)

$ErrorActionPreference = "Stop"
$patch = Join-Path $PSScriptRoot "..\patches\spotify_stream_slot_handover.patch"
$ServerRoot = (Resolve-Path $ServerRoot).Path

$gitCommand = Get-Command git -ErrorAction SilentlyContinue
$git = if ($gitCommand) { $gitCommand.Source } else { "C:\Program Files\Git\cmd\git.exe" }
if (-not (Test-Path $git)) {
    throw "git not found. Install Git or add git.exe to PATH."
}

if (-not (Test-Path (Join-Path $ServerRoot "music_assistant"))) {
    throw "ServerRoot does not look like a Music Assistant server checkout: $ServerRoot"
}

Write-Host "Checking patch against $ServerRoot ..."
& $git -C $ServerRoot apply --check $patch
if ($LASTEXITCODE -ne 0) {
    throw "Patch does not apply cleanly. Target must be Music Assistant server 2.10.14."
}

Write-Host "Applying patch ..."
& $git -C $ServerRoot apply $patch
if ($LASTEXITCODE -ne 0) {
    throw "git apply failed."
}

Write-Host "Applied: $patch"
