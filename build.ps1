$ErrorActionPreference = "Stop"

uv sync --group dev
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
uv run pyinstaller `
    --noconfirm `
    --clean `
    --onefile `
    --name RomForge `
    --add-data "web;web" `
    --distpath dist `
    --workpath build `
    main.py
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
