# RomForge

RomForge is a local desktop application with an embedded web interface for safely organizing ROM collections. Its local Python backend serves the interface inside a native window; it does not open an external browser. ROM files remain on the computer. Every macro action has a dry-run preview, and existing files are skipped unless a different conflict policy is explicitly selected.

## Requirements

- Windows 10/11
- Python 3.10 or later
- [uv](https://docs.astral.sh/uv/)
- Microsoft Edge WebView2 Runtime

## Start the application

```powershell
uv sync
uv run python main.py
```

The RomForge desktop window opens with the interface embedded. Select or browse to a ROM folder, inspect its contents and extensions, then open a macro action in the same window. Use the Home link or in-app navigation to return to the action list. The interface and saved language setting are available in English and Italian.

## Tests

```powershell
uv sync --group dev
uv run pytest
```

Tests cover grouping patterns, flattening, M3U generation, dry-run behavior, conflict protection, unsafe ZIP paths, verified archive creation, and operation cancellation.

## Build the standalone Windows executable

```powershell
.\build.ps1
```

Or run the build command directly:

```powershell
uv sync --group dev
uv run pyinstaller --noconfirm --clean --onefile --windowed --name RomForge --collect-all webview --add-data "$PWD\web;web" --add-data "$PWD\assets\romforge.ico;assets" --icon "$PWD\assets\romforge.ico" --distpath dist --specpath build --workpath build main.py
```

The executable is created at `dist\RomForge.exe`. On first launch, RomForge creates writable `config\` and `logs\` directories beside the executable. It stores `settings.json`, main-window geometry in `windows.json`, and macro templates under `templates\`.

## Configuration and safety

- The target folder and recent folder list are stored locally in the browser/configuration.
- Select the logging level in the home-page **Logging** section: `DEBUG`, `INFO`, `WARNING`, `ERROR`, or `CRITICAL`. Logs are written to `logs\romforge-YYYY-MM-DD.log`, one file per day, beside the application. `DEBUG` records API request starts, folder scans, operation plans, and each processed item.
- Global scan exclusions can be configured from the home-page folder panel, one glob pattern per line. A pattern without path separators matches a file or folder name at any depth (for example `*.tmp` or `cache`); relative patterns support `**` (for example `**/cache/**`). Absolute paths and parent-directory traversal patterns are rejected.
- Exclusions apply to the folder preview and all macro actions, including files inside ZIP archives. Excluded directories are pruned from recursive scans.
- Each macro action has named JSON templates and restores its most recently selected template.
- Each macro can process all eligible items (the default), all files recursively, all folder contents recursively, selected files, or selected folders. The selector only shows items compatible with the action; selecting files targets only those files, while selecting folders includes matching contents recursively.
- Every macro has an optional alternate destination folder, remembered per action in `config\action_settings.json` and included in templates. The selected ROM folder remains the source; ZIPs, extracted files, grouped/flattened files, and M3U playlists are written or moved to the alternate destination. Missing destination folders are created only when running the action, not during Dry Run. M3U entries point back to the source files.
- The grouping action matches both file names and folder names. When matching disc folders such as `Game (Disc 1)` and `Game (Disc 2)`, their files are moved into one `Game` folder; nested file paths are preserved, emptied source folders are removed, and filename conflicts follow the selected conflict policy.
- ZIP creation searches the selected folder and its subfolders by default. **One ZIP per folder** creates an archive beside each immediate game folder, includes its files recursively, and preserves paths within that folder. Files directly in the selected folder are archived individually. **One ZIP for all files** creates a single archive at the selected folder and preserves paths inside it.
- Dry Run only plans operations; it does not create, move, extract, or remove files.
- During a Run, the loading overlay shows the current operation and its position in the operation list. After a Run, the folder preview and selectable items are refreshed, including after a cancelled run that completed some operations.
- Long folder scans and macro actions show a blocking, cancellable loading overlay. Run reports completed work if cancelled; in-progress ZIP writes and extractions use temporary files so cancellation does not leave partial outputs.
- Conflict handling defaults to **Skip existing**. **Add a number** preserves both files; **Overwrite** requires explicit selection.
- ZIP extraction rejects archive members with absolute paths, parent traversal, or path separators that could escape the selected folder.
- ZIP extraction can optionally delete each archive as soon as all of its members extract successfully. The archive is kept if any member is ignored, conflicts, or fails to extract.
- Original files are removed after ZIP creation only when enabled and after the created archive passes its integrity check; directories emptied by that removal are cleaned up.
