$ErrorActionPreference = "Stop"
$env:UV_CACHE_DIR = ".uv-cache"

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    uv venv --python 3.14 .venv
}

uv pip install -r requirements.txt
.\.venv\Scripts\python.exe run_local.py
