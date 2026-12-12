$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
if (-not (Get-Command python -ErrorAction SilentlyContinue)) { throw "Python 3 is required." }
if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw "Virtual environment creation failed." }
}
$py = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
& $py -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Dependency installation failed. Check your internet connection." }
& $py -c "from backend.parsers.treesitter_parser import grammar; [grammar(x) for x in ('java','c','cpp','javascript')]"
if ($LASTEXITCODE -ne 0) { throw "Language parser startup check failed." }
& $py -m unittest discover -s tests -v
if ($LASTEXITCODE -ne 0) { throw "Startup regression tests failed. See the errors above." }

try { $null = Invoke-RestMethod -Uri "http://127.0.0.1:5000/" -TimeoutSec 2; throw "PORT_BUSY" } catch { if ($_.Exception.Message -eq "PORT_BUSY") { throw "Port 5000 is already in use. Stop the previous JOVAC app first." } }
$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollama) { throw "Install Ollama and make sure ollama is available on PATH." }
try { $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 3 } catch {
    Start-Process -FilePath $ollama.Source -ArgumentList "serve" -WindowStyle Minimized
    Start-Sleep -Seconds 4
    $tags = Invoke-RestMethod -Uri "http://127.0.0.1:11434/api/tags" -TimeoutSec 5
}
if ("qwen2.5-coder:3b" -notin @($tags.models | ForEach-Object {$_.name})) {
    & $ollama.Source pull qwen2.5-coder:3b
    if ($LASTEXITCODE -ne 0) { throw "Model download failed." }
}
$env:MODEL_NAME = "qwen2.5-coder:3b"
$env:OLLAMA_BASE_URL = "http://127.0.0.1:11434"
Start-Job -ScriptBlock {
    for ($i=0;$i -lt 30;$i++) {
        try {
            $null = Invoke-WebRequest -UseBasicParsing -Uri "http://127.0.0.1:5000/" -TimeoutSec 1
            Start-Process "http://127.0.0.1:5000/"
            break
        } catch { Start-Sleep -Seconds 1 }
    }
} | Out-Null
& $py run.py
