[CmdletBinding()]
param(
    [string]$ModelPython,
    [string]$Foundation,
    [string]$Adapter,
    [string]$CorpusRoot
)

$ErrorActionPreference = 'Stop'
$repo = $PSScriptRoot
$assets = Join-Path $env:LOCALAPPDATA 'Packages\OpenAI.Codex_2p2nqsd0c76g0\LocalCache\Local\TacticsCopilot\edd768e\TacticsCopilot_Hadi_Model_Assets'
if (-not $ModelPython) {
    $ModelPython = Join-Path (Split-Path -Parent $repo) 'TacticsCopilot-Hadi-previous\.local_corpus\qwen-v6-py313\Scripts\python.exe'
}
if (-not $Foundation) { $Foundation = Join-Path $assets 'foundation' }
if (-not $Adapter) { $Adapter = Join-Path $assets 'adapter' }
if (-not $CorpusRoot) { $CorpusRoot = Join-Path $repo '.local_corpus\prototype-literature' }

$python = Join-Path $repo '.venv\Scripts\python.exe'
$runtime = Join-Path $repo '.local_corpus\rag-restoration-20261107\runtime'
foreach ($file in @($python, $ModelPython, (Join-Path $Foundation 'config.json'),
                    (Join-Path $Adapter 'adapter_config.json'),
                    (Join-Path $CorpusRoot 'relocation-verified.json'))) {
    if (-not (Test-Path -LiteralPath $file -PathType Leaf)) {
        throw "Required local asset missing: $file. See docs/LOCAL_SETUP_AND_PARTNER_GUIDE.md and docs/RAG_LOCAL_SETUP.md."
    }
}

if (-not ('TacticsCopilot.WindowsJob' -as [type])) {
    Add-Type -Path (Join-Path $repo 'scripts\WindowsJob.cs')
}

# Native CreateProcess receives absolute file-system paths. Windows paths cannot
# contain double quotes. Strip trailing separators before quoting directories.
$paths = @((Join-Path $repo 'scripts\start_verified_web.py'),
           $ModelPython, $Foundation, $Adapter, $CorpusRoot, $runtime)
$quoted = foreach ($path in $paths) {
    $absolute = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($path)
    '"' + $absolute.TrimEnd('\') + '"'
}
$command = '-B -u ' + ($quoted -join ' ')
$previousPythonPath = $env:PYTHONPATH
$job = $null
try {
    $env:PYTHONPATH = (Join-Path $repo 'src') + ';' + (Join-Path $repo 'tests')
    Write-Host 'Checking local RAG and loading Qwen3-VL with the v6 LoRA adapter. Press Ctrl+C to stop.'
    $job = [TacticsCopilot.WindowsJob]::new()
    $job.Start($python, $command, $repo)
    while (-not $job.HasExited()) {
        Start-Sleep -Milliseconds 200
    }
    $code = $job.ExitCode()
    if ($code -ne 0 -and $code -ne [uint32]3221225786) {
        throw "TacticsCopilot exited with code $code. See the startup output and local runtime logs."
    }
}
finally {
    if ($null -ne $job) { $job.Dispose() }
    $env:PYTHONPATH = $previousPythonPath
}
