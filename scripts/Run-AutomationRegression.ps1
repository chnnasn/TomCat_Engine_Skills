param(
    [Parameter(Mandatory)]
    [string]$EngineRoot,
    [switch]$SkipBuild,
    [string]$Python = "",
    [string]$Scenario = ""
)
$ErrorActionPreference = "Stop"
$skillsRoot = Split-Path -Parent $PSScriptRoot
$repositoryRoot = (Resolve-Path -LiteralPath $EngineRoot).Path
if (-not (Test-Path -LiteralPath (Join-Path $repositoryRoot "Samples/PhysicsPlayground/Project.tcproj"))) {
    throw "EngineRoot must point to a TomCat Engine checkout with PhysicsPlayground."
}
if (-not $Python) { $Python = Join-Path $skillsRoot ".venv\Scripts\python.exe" }
if (-not (Test-Path -LiteralPath $Python)) {
    throw "Create .venv in the Skills repository and install .[mcp] first."
}
& $Python -c "import tomcat_skills, mcp"
if ($LASTEXITCODE -ne 0) { throw "The selected Python must have tomcat-engine-skills[mcp] installed." }
if (-not $SkipBuild) {
    Push-Location $repositoryRoot
    try {
        & vendor/premake/bin/premake5.exe --file=Editor/premake5.lua vs2022
        if ($LASTEXITCODE -ne 0) { throw "Premake failed" }
        $vswhere = Join-Path ${env:ProgramFiles(x86)} "Microsoft Visual Studio\Installer\vswhere.exe"
        $msbuild = & $vswhere -latest -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | Select-Object -First 1
        & $msbuild Editor/Editor.sln -p:Configuration=Release -p:Platform=x64 -m -nologo -verbosity:minimal
        if ($LASTEXITCODE -ne 0) { throw "Editor build failed" }
    } finally { Pop-Location }
}
$testRoot = Join-Path ([System.IO.Path]::GetTempPath()) ("TomCat-Automation-" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Path $testRoot | Out-Null
Copy-Item -LiteralPath (Join-Path $repositoryRoot "Samples\PhysicsPlayground\Assets") -Destination $testRoot -Recurse
Copy-Item -LiteralPath (Join-Path $repositoryRoot "Samples\PhysicsPlayground\ProjectSettings") -Destination $testRoot -Recurse
Copy-Item -LiteralPath (Join-Path $repositoryRoot "Samples\PhysicsPlayground\Project.tcproj") -Destination $testRoot
$previousPort = $env:TOMCAT_AUTOMATION_PORT
$previousToken = $env:TOMCAT_AUTOMATION_TOKEN
$previousProject = $env:TOMCAT_PROJECT
$previousWorkspace = $env:TOMCAT_AUTOMATION_WORKSPACE
$previousEncoding = $env:PYTHONIOENCODING
$editorProcess = $null
try {
    $listener = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, 0)
    $listener.Start()
    $env:TOMCAT_AUTOMATION_PORT = [string]$listener.LocalEndpoint.Port
    $listener.Stop()
    $env:TOMCAT_AUTOMATION_TOKEN = [guid]::NewGuid().ToString("N")
    $env:TOMCAT_PROJECT = Join-Path $testRoot "Project.tcproj"
    $env:TOMCAT_AUTOMATION_WORKSPACE = $testRoot
    $env:PYTHONIOENCODING = 'utf-8'
    $editor = Join-Path $repositoryRoot "Editor\bin\Release-windows-x86_64\TomCatInut\TomCatInut.exe"
    $editorProcess = Start-Process -FilePath $editor -ArgumentList ('"' + $env:TOMCAT_PROJECT + '"') `
        -WorkingDirectory (Split-Path -Parent $editor) -WindowStyle Hidden -PassThru `
        -RedirectStandardOutput (Join-Path $testRoot "editor.stdout.log") -RedirectStandardError (Join-Path $testRoot "editor.stderr.log")
    if (-not $Scenario) { $Scenario = Join-Path $skillsRoot "tests\smoke_live.py" }
    if ([IO.Path]::GetExtension($Scenario) -eq '.json') {
        @'
import sys, time
from tomcat_skills.client import Client
client = Client(timeout=2)
deadline = time.monotonic() + 60
while True:
    result = client.call('editor_get_status')
    if result.get('ok'):
        break
    if result['error']['code'] not in ('OUTCOME_UNKNOWN', 'PROJECT_MISMATCH') or time.monotonic() >= deadline:
        sys.exit('Editor did not become ready; inspect editor.stdout.log and editor.stderr.log')
    time.sleep(.25)
'@ | & $Python -
        if ($LASTEXITCODE -ne 0) { throw "Editor startup failed. Logs: $testRoot" }
        & $Python -m tomcat_skills.scenario $Scenario --report (Join-Path $testRoot 'scenario-report.json')
    } else {
        & $Python $Scenario
    }
    if ($LASTEXITCODE -ne 0) { throw "Automation regression failed. Logs: $testRoot" }
    Write-Host "Automation regression passed. Isolated project and logs: $testRoot"
} finally {
    $env:TOMCAT_AUTOMATION_PORT = $previousPort
    $env:TOMCAT_AUTOMATION_TOKEN = $previousToken
    $env:TOMCAT_PROJECT = $previousProject
    $env:TOMCAT_AUTOMATION_WORKSPACE = $previousWorkspace
    $env:PYTHONIOENCODING = $previousEncoding
    if ($editorProcess) {
        try {
            if (-not $editorProcess.HasExited) { Stop-Process -InputObject $editorProcess }
            if (-not $editorProcess.WaitForExit(10000)) { throw "Editor did not exit within 10 seconds." }
        } finally { $editorProcess.Dispose() }
    }
}
