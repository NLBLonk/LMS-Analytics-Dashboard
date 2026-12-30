$ErrorActionPreference = 'Stop'
$file = Join-Path $PSScriptRoot '.env'
$original = [IO.File]::ReadAllText($file)
if ($original -match '(?m)^\s*(?:export\s+)?DB_SETUP_(?:USER|PASSWORD)\s*=') {
    throw 'Da co bien DB_SETUP trong .env. Kiem tra lai truoc khi nhap.'
}
$user = Read-Host 'Tai khoan quan tri MariaDB (Enter de dung root)'
if ([string]::IsNullOrWhiteSpace($user)) { $user = 'root' }
$password = Read-Host 'Mat khau MariaDB (an khi go)' -AsSecureString
if ($password.Length -eq 0) { throw 'Chua nhap mat khau.' }
function ConvertTo-EnvLiteral([string]$value) {
    return "'" + $value.Replace('\','\\').Replace("'","\'") + "'"
}
$credential = [PSCredential]::new($user,$password)
try {
    $line1 = 'DB_SETUP_USER=' + (ConvertTo-EnvLiteral $user)
    $line2 = 'DB_SETUP_PASSWORD=' + (ConvertTo-EnvLiteral $credential.GetNetworkCredential().Password)
    $newline = if ($original.EndsWith([char]10)) { '' } else { "`r`n" }
    [IO.File]::AppendAllText($file, $newline + $line1 + "`r`n" + $line2 + "`r`n", [Text.UTF8Encoding]::new($false))
    Write-Host 'Da luu hai dong tam vao .env.'
} finally {
    $password.Dispose()
    Remove-Variable credential,line2 -ErrorAction SilentlyContinue
}
