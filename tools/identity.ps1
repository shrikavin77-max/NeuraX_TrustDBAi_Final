# Optional Windows current-user DPAPI protection. Run in a private PowerShell session.
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Security
$folder = Join-Path $env:LOCALAPPDATA NeuraX
New-Item -ItemType Directory -Path $folder -Force | Out-Null
$file = Join-Path $folder 'signer.dpapi'
$scope = [System.Security.Cryptography.DataProtectionScope]::CurrentUser
if (-not (Test-Path -LiteralPath $file)) {
    $bytes = New-Object byte[] 32
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
        $encrypted = [System.Security.Cryptography.ProtectedData]::Protect($bytes, $null, $scope)
        $stream = [System.IO.File]::Open($file, 'CreateNew', 'Write', 'None')
        try { $stream.Write($encrypted, 0, $encrypted.Length) } finally { $stream.Dispose() }
    } finally { $rng.Dispose(); [Array]::Clear($bytes, 0, $bytes.Length) }
}
$key = [System.Security.Cryptography.ProtectedData]::Unprotect([System.IO.File]::ReadAllBytes($file), $null, $scope)
try { $env:NEURAX_RECEIPT_KEY = [Convert]::ToBase64String($key) }
finally { [Array]::Clear($key, 0, $key.Length) }
