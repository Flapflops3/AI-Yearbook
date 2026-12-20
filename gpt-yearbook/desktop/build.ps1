param(
    [Parameter(Mandatory=$true)][string]$Html,
    [Parameter(Mandatory=$true)][string]$Out,
    [string]$Cache = (Join-Path ([IO.Path]::GetTempPath()) 'gpt-yearbook-sdk'),
    [switch]$Test
)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$version = '1.0.3179.45'
$digest = '70BD381C5D67F97A6A80294001CDE125AB5B24B6D36098AD901D8E15EFD752D0'
$compiler = Join-Path $env:WINDIR 'Microsoft.NET\Framework64\v4.0.30319\csc.exe'
if (!(Test-Path -LiteralPath $compiler)) { throw 'Windows x64 with .NET Framework 4.6.2+ is required' }
$inputFile = (Get-Item -LiteralPath $Html -ErrorAction Stop).FullName
$dest = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Out)
if ([IO.Path]::GetExtension($dest) -ne '.exe' -or $inputFile -eq $dest) { throw 'Specify a separate .exe output' }
$base = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Cache)
[void][IO.Directory]::CreateDirectory($base)
$package = "microsoft.web.webview2.$version.nupkg"
$sdk = Join-Path $base $package
if (!(Test-Path -LiteralPath $sdk)) {
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $tmp = Join-Path $base (([Guid]::NewGuid()).ToString('N') + '.download')
    try {
        $url = "https://api.nuget.org/v3-flatcontainer/microsoft.web.webview2/$version/$package"
        Invoke-WebRequest -UseBasicParsing -Uri $url -OutFile $tmp -TimeoutSec 150
        if ((Get-FileHash -Algorithm SHA256 -LiteralPath $tmp).Hash -ne $digest) { throw 'WebView2 SDK checksum mismatch' }
        [IO.File]::Move($tmp, $sdk)
    } finally {
        if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp }
    }
}
if ((Get-FileHash -Algorithm SHA256 -LiteralPath $sdk).Hash -ne $digest) {
    throw "Check the WebView2 SDK cache file, checksum mismatch at $sdk"
}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$stage = Join-Path $base ([Guid]::NewGuid().ToString('N'))
[void][IO.Directory]::CreateDirectory($stage)
$modules = @(
    'lib/net462/Microsoft.Web.WebView2.Core.dll',
    'lib/net462/Microsoft.Web.WebView2.WinForms.dll',
    'runtimes/win-x64/native/WebView2Loader.dll'
)
try {
    $zip = [IO.Compression.ZipFile]::OpenRead($sdk)
    try {
        foreach ($name in $modules) {
            $entry = $zip.GetEntry($name)
            [IO.Compression.ZipFileExtensions]::ExtractToFile($entry, (Join-Path $stage $entry.Name))
        }
    } finally { $zip.Dispose() }
    [IO.File]::Copy($inputFile, (Join-Path $stage 'Report.html'))
    $flags = @('/nologo', '/target:winexe', '/platform:x64', '/optimize+', '/codepage:65001',
        '/reference:System.Windows.Forms.dll', '/reference:System.Drawing.dll',
        '/reference:Microsoft.Web.WebView2.Core.dll', '/reference:Microsoft.Web.WebView2.WinForms.dll',
        '/resource:Microsoft.Web.WebView2.Core.dll,Core.dll',
        '/resource:Microsoft.Web.WebView2.WinForms.dll,Forms.dll',
        '/resource:WebView2Loader.dll,Loader.dll', '/resource:Report.html,Report.html',
        '/resource:WebView2-NOTICES.txt,Notices.txt', '/out:Yearbook.exe', "$PSScriptRoot\Yearbook.cs")
    [IO.File]::Copy("$PSScriptRoot\WebView2-NOTICES.txt", (Join-Path $stage 'WebView2-NOTICES.txt'))
    Push-Location -LiteralPath $stage
    try {
        & $compiler @flags
        if ($LASTEXITCODE -ne 0) { throw 'Yearbook compilation failed' }
    } finally { Pop-Location }
    $binary = Join-Path $stage 'Yearbook.exe'
    if ($Test) {
        $app = Start-Process -FilePath $binary -ArgumentList '--smoke' -WindowStyle Hidden -PassThru -WorkingDirectory $base
        if (!$app.WaitForExit(40000)) {
            $app.Kill()
            throw 'WebView2 did not initialize within 40 seconds'
        }
        if ($app.ExitCode -ne 0) { throw "Offscreen rendering check failed, exit code $($app.ExitCode)" }
        Write-Output 'PASS: borderless floating window, offline report, WebView2 message bridge, fullscreen and restore'
    }
    [void][IO.Directory]::CreateDirectory([IO.Path]::GetDirectoryName($dest))
    [IO.File]::Copy($binary, $dest, $true)
    Write-Output $dest
} finally {
    foreach ($item in @('Report.html','Yearbook.exe','WebView2-NOTICES.txt','Microsoft.Web.WebView2.Core.dll','Microsoft.Web.WebView2.WinForms.dll','WebView2Loader.dll')) {
        $tmp = Join-Path $stage $item
        if (Test-Path -LiteralPath $tmp) { Remove-Item -LiteralPath $tmp }
    }
    [IO.Directory]::Delete($stage, $false)
}
