$ErrorActionPreference = "Stop"

uv sync --group dev
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run pyinstaller `
    --noconfirm `
    --clean `
    --onefile `
    --name RomForge `
    --add-data "$PSScriptRoot\web;web" `
    --distpath dist `
    --specpath build `
    --workpath build `
    main.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
