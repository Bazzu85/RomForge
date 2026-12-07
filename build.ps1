$ErrorActionPreference = "Stop"

uv sync --group dev
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run pyinstaller `
    --noconfirm `
    --clean `
    --onefile `
    --windowed `
    --name RomForge `
    --collect-all webview `
    --add-data "$PSScriptRoot\web;web" `
    --add-data "$PSScriptRoot\assets\romforge.ico;assets" `
    --icon "$PSScriptRoot\assets\romforge.ico" `
    --distpath dist `
    --specpath build `
    --workpath build `
    main.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
