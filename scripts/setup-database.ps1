<#
.SYNOPSIS
    Idempotent PostgreSQL provisioning script for DataPilot AI (Windows).

.DESCRIPTION
    - Detects local PostgreSQL installation (defaulting to C:\Program Files\PostgreSQL\18).
    - Verifies PostgreSQL is running on 127.0.0.1:5432.
    - Prompts interactively for the PostgreSQL administrator (postgres) password.
    - Creates least-privilege user `datapilot_user` (with a local random password if new)
      and databases `datapilot_ai` and `datapilot_ai_test` if they do not exist.
    - Safely updates `backend/.env` with URL-encoded `DATABASE_URL` and `TEST_DATABASE_URL`
      without printing or logging credentials.
    - Compatible with Windows PowerShell 5.1 and PowerShell 7+.
#>

[CmdletBinding()]
param(
    [string]$PgHost = "127.0.0.1",
    [int]$PgPort = 5432,
    [string]$AdminUser = "postgres",
    [string]$AppUser = "datapilot_user",
    [string]$DevDatabase = "datapilot_ai",
    [string]$TestDatabase = "datapilot_ai_test"
)

$ErrorActionPreference = "Stop"

function Find-PostgresBin {
    $preferred = "C:\Program Files\PostgreSQL\18\bin"
    if (Test-Path -LiteralPath (Join-Path $preferred "psql.exe")) {
        return $preferred
    }
    $pgRoot = "C:\Program Files\PostgreSQL"
    if (Test-Path -LiteralPath $pgRoot) {
        $dirs = Get-ChildItem -Path $pgRoot -Directory | Sort-Object Name -Descending
        foreach ($d in $dirs) {
            $bin = Join-Path $d.FullName "bin"
            if (Test-Path -LiteralPath (Join-Path $bin "psql.exe")) {
                return $bin
            }
        }
    }
    $cmd = Get-Command psql.exe -ErrorAction SilentlyContinue
    if ($cmd) {
        return Split-Path $cmd.Source -Parent
    }
    throw "PostgreSQL installation not found. Install PostgreSQL 16+ or add psql.exe to PATH."
}

function New-RandomPassword {
    param([int]$Length = 24)
    $chars = "abcdefghijkmnopqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789!@#%^&*-_"
    $bytes = New-Object byte[] $Length
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try {
        $rng.GetBytes($bytes)
    } finally {
        $rng.Dispose()
    }
    $result = -join ($bytes | ForEach-Object { $chars[$_ % $chars.Length] })
    return $result
}

function Convert-SecureStringToPlain {
    param([System.Security.SecureString]$Secure)
    if ($null -eq $Secure) {
        return ""
    }
    $bstr = [System.Runtime.InteropServices.Marshal]::SecureStringToBSTR($Secure)
    try {
        $plain = [System.Runtime.InteropServices.Marshal]::PtrToStringAuto($bstr)
        if ($null -eq $plain) {
            return ""
        }
        return $plain
    } finally {
        [System.Runtime.InteropServices.Marshal]::ZeroFreeBSTR($bstr)
    }
}

function ConvertTo-TrimmedOutput {
    param([object]$RawOutput)
    if ($null -eq $RawOutput) {
        return ""
    }
    $lines = @($RawOutput | Where-Object { $null -ne $_ } | ForEach-Object { $_.ToString().Trim() } | Where-Object { $_ -ne "" })
    if ($lines.Count -eq 0) {
        return ""
    }
    return ($lines -join "`n").Trim()
}

function Invoke-PsqlScalar {
    param(
        [string]$PsqlPath,
        [string]$Database,
        [string]$Sql,
        [string]$OperationName
    )
    $global:LASTEXITCODE = 0
    $raw = & $PsqlPath -X -h $PgHost -p $PgPort -U $AdminUser -d $Database -v ON_ERROR_STOP=1 -tAc $Sql
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        throw "PostgreSQL operation failed: '$OperationName' (psql exit code: $exitCode)."
    }
    return ConvertTo-TrimmedOutput -RawOutput $raw
}

function Invoke-PsqlCommand {
    param(
        [string]$PsqlPath,
        [string]$Database,
        [string]$Sql,
        [string]$OperationName
    )
    $global:LASTEXITCODE = 0
    & $PsqlPath -X -h $PgHost -p $PgPort -U $AdminUser -d $Database -v ON_ERROR_STOP=1 -c $Sql | Out-Null
    $exitCode = $LASTEXITCODE
    if ($exitCode -ne 0) {
        throw "PostgreSQL command failed: '$OperationName' (psql exit code: $exitCode)."
    }
}

function Update-EnvFile {
    param(
        [string]$EnvPath,
        [string]$ExamplePath,
        [string]$DatabaseUrl,
        [string]$TestDatabaseUrl
    )
    if (-not (Test-Path -LiteralPath $EnvPath)) {
        if (Test-Path -LiteralPath $ExamplePath) {
            Copy-Item -LiteralPath $ExamplePath -Destination $EnvPath
        } else {
            New-Item -ItemType File -Path $EnvPath | Out-Null
        }
    }

    $rawLines = @(Get-Content -LiteralPath $EnvPath)
    $hasDb = $false
    $hasTestDb = $false
    $updated = @()

    foreach ($line in $rawLines) {
        if ($null -eq $line) {
            continue
        }
        if ($line -match '^DATABASE_URL=') {
            $hasDb = $true
            $updated += "DATABASE_URL=$DatabaseUrl"
        } elseif ($line -match '^TEST_DATABASE_URL=') {
            $hasTestDb = $true
            $updated += "TEST_DATABASE_URL=$TestDatabaseUrl"
        } else {
            $updated += $line
        }
    }

    if (-not $hasDb) {
        $updated += "DATABASE_URL=$DatabaseUrl"
    }
    if (-not $hasTestDb) {
        $updated += "TEST_DATABASE_URL=$TestDatabaseUrl"
    }

    Set-Content -LiteralPath $EnvPath -Value $updated -Encoding UTF8
}

function Assert-SafeIdentifier {
    param(
        [string]$Value,
        [string]$Name
    )
    if ($Value -notmatch '^[a-zA-Z_][a-zA-Z0-9_]*$') {
        throw "Invalid PostgreSQL identifier for '$Name'."
    }
}

# Validate identifiers before building SQL strings
Assert-SafeIdentifier -Value $AdminUser -Name "AdminUser"
Assert-SafeIdentifier -Value $AppUser -Name "AppUser"
Assert-SafeIdentifier -Value $DevDatabase -Name "DevDatabase"
Assert-SafeIdentifier -Value $TestDatabase -Name "TestDatabase"

$repoRoot = Split-Path $PSScriptRoot -Parent
$backendDir = Join-Path $repoRoot "backend"
$envFile = Join-Path $backendDir ".env"
$envExample = Join-Path $backendDir ".env.example"

$pgBin = Find-PostgresBin
$psql = Join-Path $pgBin "psql.exe"
$pgIsReady = Join-Path $pgBin "pg_isready.exe"

Write-Host "Using PostgreSQL tools at: $pgBin"
& $pgIsReady -h $PgHost -p $PgPort
if ($LASTEXITCODE -ne 0) {
    throw "PostgreSQL is not accepting connections on ${PgHost}:${PgPort}."
}

$secureAdminPass = Read-Host "Enter PostgreSQL password for user '$AdminUser'" -AsSecureString
$env:PGPASSWORD = Convert-SecureStringToPlain -Secure $secureAdminPass
$currentOperation = "initialization"

try {
    # 1. Verify admin credentials without printing sensitive data
    $currentOperation = "authenticate admin user '$AdminUser'"
    $ping = Invoke-PsqlScalar -PsqlPath $psql -Database "postgres" -Sql "SELECT 1;" -OperationName $currentOperation
    if ($ping -ne "1") {
        throw "Unexpected response while verifying connection for PostgreSQL user '$AdminUser'."
    }
    Write-Host "Connected to PostgreSQL as '$AdminUser'."

    # 2. Check if application role already exists (0 rows -> empty string, never null)
    $currentOperation = "check role '$AppUser'"
    $userExists = Invoke-PsqlScalar -PsqlPath $psql -Database "postgres" -Sql "SELECT 1 FROM pg_roles WHERE rolname = '$AppUser';" -OperationName $currentOperation
    $createdNewUser = $false
    $appPass = $null

    if ($userExists -ne "1") {
        $currentOperation = "create role '$AppUser'"
        $appPass = New-RandomPassword
        $escapedPass = $appPass.Replace("'", "''")
        $createRoleSql = "CREATE ROLE $AppUser WITH LOGIN PASSWORD '$escapedPass' NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT;"
        Invoke-PsqlCommand -PsqlPath $psql -Database "postgres" -Sql $createRoleSql -OperationName $currentOperation
        $createdNewUser = $true
        Write-Host "Created PostgreSQL role '$AppUser'."
    } else {
        Write-Host "PostgreSQL role '$AppUser' already exists (password preserved)."
    }

    # 3. Create development and test databases if missing
    foreach ($db in @($DevDatabase, $TestDatabase)) {
        $currentOperation = "check database '$db'"
        $dbExists = Invoke-PsqlScalar -PsqlPath $psql -Database "postgres" -Sql "SELECT 1 FROM pg_database WHERE datname = '$db';" -OperationName $currentOperation
        if ($dbExists -ne "1") {
            $currentOperation = "create database '$db'"
            Invoke-PsqlCommand -PsqlPath $psql -Database "postgres" -Sql "CREATE DATABASE $db OWNER $AppUser;" -OperationName $currentOperation
            Write-Host "Created database '$db' owned by '$AppUser'."
        } else {
            Write-Host "Database '$db' already exists."
        }

        $currentOperation = "grant schema public privileges on '$db' to '$AppUser'"
        Invoke-PsqlCommand -PsqlPath $psql -Database $db -Sql "GRANT ALL PRIVILEGES ON SCHEMA public TO $AppUser;" -OperationName $currentOperation
    }

    # 4. Update backend/.env only when a new application role was created
    if ($createdNewUser -and $appPass) {
        $currentOperation = "update backend/.env"
        $encodedPass = [System.Uri]::EscapeDataString($appPass)
        $devUrl = "postgresql+psycopg://${AppUser}:${encodedPass}@${PgHost}:${PgPort}/${DevDatabase}"
        $testUrl = "postgresql+psycopg://${AppUser}:${encodedPass}@${PgHost}:${PgPort}/${TestDatabase}"
        Update-EnvFile -EnvPath $envFile -ExamplePath $envExample -DatabaseUrl $devUrl -TestDatabaseUrl $testUrl
        Write-Host "Updated backend/.env with DATABASE_URL and TEST_DATABASE_URL."
    } else {
        Write-Host "Existing role preserved. Ensure backend/.env contains valid credentials for '$AppUser'."
    }

    Write-Host "PostgreSQL provisioning complete."
} catch {
    $lineNum = $_.InvocationInfo.ScriptLineNumber
    $safeMsg = $_.Exception.Message
    Write-Error "Provisioning failed during '$currentOperation' (line $lineNum): $safeMsg" -ErrorAction Continue
    exit 1
} finally {
    $appPass = $null
    $escapedPass = $null
    $encodedPass = $null
    $devUrl = $null
    $testUrl = $null
    $env:PGPASSWORD = $null
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
}
