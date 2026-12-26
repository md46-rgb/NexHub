# NexHub setup for Windows PowerShell. Installs only the hub itself. No administrator rights needed.
#   irm https://raw.githubusercontent.com/md46-rgb/NexHub/main/setup.ps1 | iex
& {
    Set-StrictMode -Version 2
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    $url = $env:NEXHUB_URL
    if (-not $url) { $url = 'https://raw.githubusercontent.com/md46-rgb/NexHub/main' }
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12

    # "python" can be a Microsoft Store shortcut that does nothing, so ask each one for its real path.
    $python = $null
    foreach ($try in @(@('py', '-3'), @('python'), @('python3'))) {
        if (-not (Get-Command $try[0] -ErrorAction SilentlyContinue)) { continue }
        $extra = @($try | Select-Object -Skip 1)
        try {
            $found = & $try[0] @extra -c 'import sys; print(sys.executable if sys.version_info >= (3, 8) else str())'
        } catch { continue }
        if ($LASTEXITCODE -eq 0 -and $found) { $python = "$found".Trim(); break }
    }
    if (-not $python) { throw 'Python 3.8 or newer is needed. Install it with: winget install Python.Python.3.13  Then open a new PowerShell window and try again.' }

    $root = Join-Path $env:USERPROFILE '.nexhub'
    $app = Join-Path $root 'app'
    $bin = Join-Path $root 'bin'
    New-Item -ItemType Directory -Force -Path $app, $bin | Out-Null
    foreach ($file in 'nexhub.py', 'apps.json') {
        Invoke-WebRequest -UseBasicParsing -Uri "$url/$file" -OutFile (Join-Path $app "$file.new")
        Move-Item -Force (Join-Path $app "$file.new") (Join-Path $app $file)
    }
    Set-Content -Path (Join-Path $bin 'nexhub.cmd') -Encoding Default -Value "@`"$python`" `"%USERPROFILE%\.nexhub\app\nexhub.py`" %*"

    $key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
    try {
        $raw = [string]$key.GetValue('Path', '', 'DoNotExpandEnvironmentNames')
        $entries = @($raw -split ';' | Where-Object { $_ })
        if (@($entries | ForEach-Object { [Environment]::ExpandEnvironmentVariables($_).TrimEnd('\') }) -notcontains $bin) {
            $key.SetValue('Path', (($entries + $bin) -join ';'), 'ExpandString')
            [Environment]::SetEnvironmentVariable('NEXHUB_SETUP', '1', 'User')
            [Environment]::SetEnvironmentVariable('NEXHUB_SETUP', $null, 'User')
        }
    } finally { $key.Close() }
    if (($env:Path -split ';') -notcontains $bin) { $env:Path = "$env:Path;$bin" }

    & (Join-Path $bin 'nexhub.cmd') --version
    if ($LASTEXITCODE -ne 0) { throw 'NexHub was installed but does not run.' }
    Write-Host 'NexHub is installed. No other app was downloaded.'
    Write-Host 'Next, choose your apps: nexhub setup'
}
