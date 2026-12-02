[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$ServerRoot,
    [string]$Python = "python"
)

$ErrorActionPreference = "Stop"
$repo = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$ServerRoot = (Resolve-Path $ServerRoot).Path
$stubs = Join-Path $repo "tests\stubs"

$env:PYTHONPATH = "$stubs;$ServerRoot"

$tests = @(
    (Join-Path $ServerRoot "tests\controllers\player_queues\test_stream_slot_handover.py"),
    (Join-Path $ServerRoot "tests\controllers\streams\test_stream_capacity.py"),
    (Join-Path $ServerRoot "tests\controllers\streams\test_stream_capacity_provider_match.py"),
    (Join-Path $ServerRoot "tests\controllers\streams\test_audio_buffer.py"),
    (Join-Path $ServerRoot "tests\controllers\streams\test_buffer_session_stamp.py"),
    (Join-Path $ServerRoot "tests\controllers\streams\test_normalization_limiter.py"),
    (Join-Path $ServerRoot "tests\controllers\streams\test_normalization_override.py"),
    (Join-Path $ServerRoot "tests\controllers\player_queues\test_atomic_replace.py")
)

& $Python -m pytest @tests -q
exit $LASTEXITCODE
