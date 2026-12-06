import os
import re
import shutil
import tempfile
import threading
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterator

from core.exclusions import is_excluded, normalize_exclusion_patterns


class OperationError(ValueError):
    pass


class OperationCancelled(Exception):
    def __init__(
        self,
        completed: list[dict[str, str]] | None = None,
        deleted_archives: list[str] | None = None,
    ) -> None:
        super().__init__("Operation cancelled")
        self.completed = completed or []
        self.deleted_archives = deleted_archives or []


def _check_cancelled(
    cancellation_event: threading.Event | None,
    completed: list[dict[str, str]] | None = None,
) -> None:
    if cancellation_event and cancellation_event.is_set():
        raise OperationCancelled(completed)


def _root_path(root: str | Path) -> Path:
    path = Path(root).expanduser().resolve()
    if not path.is_dir():
        raise OperationError("Target folder does not exist")
    return path


def _inside_root(root: Path, candidate: Path) -> bool:
    try:
        candidate.resolve().relative_to(root.resolve())
        return True
    except ValueError:
        return False


def _destination(path: Path, policy: str, planned: set[Path]) -> tuple[Path | None, str]:
    if policy not in {"skip", "overwrite", "rename"}:
        raise OperationError("Invalid conflict policy")
    exists = path.exists() or path in planned
    if not exists:
        planned.add(path)
        return path, "create"
    if policy == "skip":
        return None, "conflict"
    if policy == "overwrite":
        planned.add(path)
        return path, "overwrite"
    index = 1
    while True:
        candidate = path.with_name(f"{path.stem} ({index}){path.suffix}")
        if not candidate.exists() and candidate not in planned:
            planned.add(candidate)
            return candidate, "rename"
        index += 1


def _walk_entries(
    root: Path,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None = None,
) -> Iterator[tuple[list[Path], list[Path]]]:
    pending = [root]
    while pending:
        _check_cancelled(cancellation_event)
        current_path = pending.pop()
        directories: list[Path] = []
        files: list[Path] = []
        with os.scandir(current_path) as entries:
            for entry in entries:
                _check_cancelled(cancellation_event)
                path = Path(entry.path)
                if entry.is_dir(follow_symlinks=False):
                    if not is_excluded(path.relative_to(root), excluded_patterns):
                        directories.append(path)
                    continue
                if entry.is_symlink() and entry.is_dir(follow_symlinks=True):
                    continue
                if not is_excluded(path.relative_to(root), excluded_patterns):
                    files.append(path)
        directories.sort(key=lambda path: path.name.casefold())
        files.sort(key=lambda path: path.name.casefold())
        yield directories, files
        pending.extend(reversed(directories))


def preview_folder(
    root: str | Path,
    excluded_patterns: list[str] | None = None,
    cancellation_event: threading.Event | None = None,
) -> dict[str, Any]:
    folder = _root_path(root)
    patterns = normalize_exclusion_patterns(excluded_patterns)
    entries: list[dict[str, str]] = []
    extensions: dict[str, int] = {}
    top_level = []
    for path in folder.iterdir():
        _check_cancelled(cancellation_event)
        top_level.append(path)
    top_level.sort(key=lambda item: item.name.casefold())
    for path in top_level:
        _check_cancelled(cancellation_event)
        if is_excluded(path.name, patterns):
            continue
        kind = "folder" if path.is_dir() else "zip" if path.suffix.casefold() == ".zip" else "file"
        entries.append({"name": path.name, "type": kind})
    for _, files in _walk_entries(folder, patterns, cancellation_event):
        for path in files:
            _check_cancelled(cancellation_event)
            extension = path.suffix.casefold() or "(no extension)"
            extensions[extension] = extensions.get(extension, 0) + 1
    return {
        "root": str(folder),
        "entries": entries,
        "extensions": dict(sorted(extensions.items())),
    }


def _plan_unzip(
    root: Path,
    parameters: dict[str, Any],
    policy: str,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
) -> dict[str, Any]:
    destination_mode = parameters.get("destination", "subfolder")
    if destination_mode not in {"root", "subfolder"}:
        raise OperationError("Invalid extraction destination")
    planned: set[Path] = set()
    operations: list[dict[str, str]] = []
    ignored: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    archives_to_delete: list[str] = []
    for archive in sorted(root.glob("*.zip"), key=lambda item: item.name.casefold()):
        _check_cancelled(cancellation_event)
        if is_excluded(archive.name, excluded_patterns):
            ignored.append({"source": archive.name, "reason": "Excluded by scan pattern"})
            continue
        target = root if destination_mode == "root" else root / archive.stem
        try:
            with zipfile.ZipFile(archive) as source:
                members = source.infolist()
        except (OSError, zipfile.BadZipFile) as error:
            ignored.append({"source": archive.name, "reason": f"Invalid archive: {error}"})
            continue
        issue_found = False
        initial_operation_count = len(operations)
        for member in members:
            _check_cancelled(cancellation_event)
            if member.is_dir():
                continue
            relative = PurePosixPath(member.filename)
            if (
                not relative.parts
                or relative.is_absolute()
                or ".." in relative.parts
                or "\\" in member.filename
            ):
                ignored.append({"source": f"{archive.name}:{member.filename}", "reason": "Unsafe archive path"})
                issue_found = True
                continue
            destination = target.joinpath(*relative.parts)
            if not _inside_root(root, destination):
                ignored.append({"source": f"{archive.name}:{member.filename}", "reason": "Unsafe archive path"})
                issue_found = True
                continue
            if is_excluded(destination.relative_to(root), excluded_patterns):
                ignored.append(
                    {"source": f"{archive.name}:{member.filename}", "reason": "Excluded by scan pattern"}
                )
                issue_found = True
                continue
            final, action = _destination(destination, policy, planned)
            if action == "conflict":
                conflicts.append({"source": f"{archive.name}:{member.filename}", "destination": str(destination)})
                issue_found = True
                continue
            operations.append(
                {
                    "source": f"{archive.name}:{member.filename}",
                    "destination": str(final.relative_to(root)),
                    "action": action,
                }
            )
        if (
            parameters.get("delete_archive_after_extract", False)
            and len(operations) > initial_operation_count
            and not issue_found
        ):
            archives_to_delete.append(archive.name)
    return {
        "operations": operations,
        "ignored": ignored,
        "conflicts": conflicts,
        "generated": [],
        "archives_to_delete": archives_to_delete,
    }


def _source_files(
    root: Path,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
) -> list[Path]:
    sources = []
    for path in root.iterdir():
        _check_cancelled(cancellation_event)
        if (
            path.is_file()
            and path.suffix.casefold() != ".zip"
            and not is_excluded(path.name, excluded_patterns)
        ):
            sources.append(path)
    return sorted(sources, key=lambda item: item.name.casefold())


def _plan_zip(
    root: Path,
    parameters: dict[str, Any],
    policy: str,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
) -> dict[str, Any]:
    mode = parameters.get("mode", "each")
    if mode not in {"each", "group"}:
        raise OperationError("Invalid archive mode")
    all_sources = []
    for path in root.iterdir():
        _check_cancelled(cancellation_event)
        if path.is_file() and path.suffix.casefold() != ".zip":
            all_sources.append(path)
    sources = _source_files(root, excluded_patterns, cancellation_event)
    groups = [[source] for source in sources] if mode == "each" else ([sources] if sources else [])
    planned: set[Path] = set()
    operations: list[dict[str, str]] = []
    ignored: list[dict[str, str]] = []
    for path in all_sources:
        _check_cancelled(cancellation_event)
        if is_excluded(path.name, excluded_patterns):
            ignored.append({"source": path.name, "reason": "Excluded by scan pattern"})
    conflicts: list[dict[str, str]] = []
    generated: list[str] = []
    for group in groups:
        _check_cancelled(cancellation_event)
        name = f"{group[0].stem}.zip" if mode == "each" else parameters.get("archive_name", "collection.zip")
        if not name.lower().endswith(".zip"):
            name += ".zip"
        destination, action = _destination(root / Path(name).name, policy, planned)
        if action == "conflict":
            conflicts.append({"source": ", ".join(item.name for item in group), "destination": name})
            continue
        generated.append(destination.name)
        operations.append(
            {
                "source": ", ".join(item.name for item in group),
                "sources": [item.name for item in group],
                "destination": destination.name,
                "action": action,
            }
        )
    return {"operations": operations, "ignored": ignored, "conflicts": conflicts, "generated": generated}


def _group_name(filename: str, pattern: str, mode: str) -> str | None:
    stem = Path(filename).stem
    if not pattern:
        raise OperationError("Pattern cannot be empty")
    if mode == "wildcard":
        expression = re.compile(re.escape(pattern).replace(r"\*", ".*?"), re.IGNORECASE)
        match = expression.search(stem)
        return (stem[: match.start()] + stem[match.end() :]).strip(" _-.") if match else None
    if mode == "regex":
        try:
            match = re.search(pattern, stem, re.IGNORECASE)
        except re.error as error:
            raise OperationError(f"Invalid regular expression: {error}") from error
        return (stem[: match.start()] + stem[match.end() :]).strip(" _-.") if match else None
    if mode == "delimiter":
        position = stem.find(pattern)
        return stem[:position].strip(" _-.") if position > 0 else None
    raise OperationError("Invalid pattern mode")


def _plan_group(
    root: Path,
    parameters: dict[str, Any],
    policy: str,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
) -> dict[str, Any]:
    pattern = str(parameters.get("pattern", " (Disc *)"))
    mode = parameters.get("pattern_mode", "wildcard")
    groups: dict[str, list[Path]] = {}
    sources = _source_files(root, excluded_patterns, cancellation_event)
    for path in sources:
        _check_cancelled(cancellation_event)
        group_name = _group_name(path.name, pattern, mode)
        if group_name:
            groups.setdefault(group_name, []).append(path)
    planned: set[Path] = set()
    operations: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    for name, paths in sorted(groups.items(), key=lambda pair: pair[0].casefold()):
        _check_cancelled(cancellation_event)
        destination, action = _destination(root / name, policy, planned)
        if action == "conflict":
            conflicts.append({"source": ", ".join(path.name for path in paths), "destination": name})
            continue
        for path in paths:
            _check_cancelled(cancellation_event)
            target = destination / path.name
            if target.exists() and policy == "skip":
                conflicts.append({"source": path.name, "destination": str(target.relative_to(root))})
                continue
            operations.append(
                {
                    "source": path.name,
                    "destination": str(target.relative_to(root)),
                    "action": action,
                }
            )
    ignored: list[dict[str, str]] = []
    for path in sources:
        _check_cancelled(cancellation_event)
        if _group_name(path.name, pattern, mode) is None:
            ignored.append({"source": path.name, "reason": "Does not match pattern"})
    return {
        "operations": operations,
        "ignored": ignored,
        "conflicts": conflicts,
        "generated": sorted(groups),
    }


def _plan_flatten(
    root: Path,
    parameters: dict[str, Any],
    policy: str,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
) -> dict[str, Any]:
    operations: list[dict[str, str]] = []
    ignored: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    planned: set[Path] = set()
    empty_folders: list[str] = []
    directories: list[Path] = []
    for current_directories, files in _walk_entries(root, excluded_patterns, cancellation_event):
        directories.extend(current_directories)
        for path in files:
            _check_cancelled(cancellation_event)
            if path.is_symlink() or path.parent == root:
                continue
            destination, action = _destination(root / path.name, policy, planned)
            if action == "conflict":
                conflicts.append({"source": str(path.relative_to(root)), "destination": path.name})
                continue
            operations.append(
                {
                    "source": str(path.relative_to(root)),
                    "destination": destination.name,
                    "action": action,
                }
            )
    if parameters.get("remove_empty_folders", True):
        moving_files = {root / item["source"] for item in operations}
        removable_directories: set[Path] = set()
        for path in sorted(directories, key=lambda item: len(item.parts), reverse=True):
            _check_cancelled(cancellation_event)
            children = list(path.iterdir())
            if all(
                (child.is_file() and child in moving_files)
                or (child.is_dir() and child in removable_directories)
                for child in children
            ):
                removable_directories.add(path)
                empty_folders.append(str(path.relative_to(root)))
    return {
        "operations": operations,
        "ignored": ignored,
        "conflicts": conflicts,
        "generated": [],
        "empty_folders": empty_folders,
    }


def _plan_m3u(
    root: Path,
    parameters: dict[str, Any],
    policy: str,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
) -> dict[str, Any]:
    extension = str(parameters.get("extension", ".chd")).strip().casefold()
    if not extension.startswith("."):
        extension = f".{extension}"
    if extension in {".", ".."} or "/" in extension or "\\" in extension:
        raise OperationError("Invalid file extension")
    multiple_only = bool(parameters.get("multiple_only", True))
    folders = []
    for path in root.iterdir():
        _check_cancelled(cancellation_event)
        if path.is_dir() and not is_excluded(path.name, excluded_patterns):
            folders.append(path)
    folders.sort(key=lambda item: item.name.casefold())
    planned: set[Path] = set()
    operations: list[dict[str, str]] = []
    ignored: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    generated: list[str] = []
    for folder in folders:
        _check_cancelled(cancellation_event)
        files = []
        for path in folder.iterdir():
            _check_cancelled(cancellation_event)
            if (
                path.is_file()
                and path.suffix.casefold() == extension
                and not is_excluded(path.relative_to(root), excluded_patterns)
            ):
                files.append(path)
        files.sort(key=lambda item: item.name.casefold())
        if not files:
            continue
        if multiple_only and len(files) <= 1:
            ignored.append({"source": folder.name, "reason": "Only one matching file"})
            continue
        playlist = folder / f"{folder.name}.m3u"
        destination, action = _destination(playlist, policy, planned)
        if action == "conflict":
            conflicts.append({"source": folder.name, "destination": playlist.name})
            continue
        operations.append(
            {
                "source": ", ".join(file.name for file in files),
                "sources": [file.name for file in files],
                "destination": str(destination.relative_to(root)),
                "action": action,
            }
        )
        generated.append(str(destination.relative_to(root)))
    return {"operations": operations, "ignored": ignored, "conflicts": conflicts, "generated": generated}


PLANNERS = {
    "unzip": _plan_unzip,
    "zip_files": _plan_zip,
    "group_to_subfolders": _plan_group,
    "flatten_subfolders": _plan_flatten,
    "create_m3u": _plan_m3u,
}


def plan_action(
    root: str | Path,
    action: str,
    parameters: dict[str, Any] | None = None,
    conflict_policy: str = "skip",
    excluded_patterns: list[str] | None = None,
    cancellation_event: threading.Event | None = None,
) -> dict[str, Any]:
    folder = _root_path(root)
    patterns = normalize_exclusion_patterns(excluded_patterns)
    try:
        planner = PLANNERS[action]
    except KeyError as error:
        raise OperationError("Unknown action") from error
    _check_cancelled(cancellation_event)
    result = planner(folder, parameters or {}, conflict_policy, patterns, cancellation_event)
    _check_cancelled(cancellation_event)
    return result


def _write_atomically(destination: Path, writer: Callable[[Path], None]) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=".romforge-",
        suffix=".tmp",
        dir=destination.parent,
    )
    os.close(file_descriptor)
    temporary_path = Path(temporary_name)
    try:
        writer(temporary_path)
        os.replace(temporary_path, destination)
    finally:
        if temporary_path.exists():
            temporary_path.unlink()


def _copy_archive_member(
    archive_path: Path,
    member_name: str,
    temporary_path: Path,
    cancellation_event: threading.Event | None,
) -> None:
    with zipfile.ZipFile(archive_path) as archive, archive.open(member_name) as source:
        with temporary_path.open("wb") as destination:
            while True:
                _check_cancelled(cancellation_event)
                chunk = source.read(1024 * 1024)
                if not chunk:
                    break
                destination.write(chunk)


def _write_archive(
    root: Path,
    source_names: list[str],
    temporary_path: Path,
    cancellation_event: threading.Event | None,
) -> None:
    with zipfile.ZipFile(temporary_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for source_name in source_names:
            _check_cancelled(cancellation_event)
            source_path = root / source_name
            info = zipfile.ZipInfo.from_file(source_path, arcname=source_name)
            info.compress_type = zipfile.ZIP_DEFLATED
            with source_path.open("rb") as source, archive.open(info, "w") as destination:
                while True:
                    _check_cancelled(cancellation_event)
                    chunk = source.read(1024 * 1024)
                    if not chunk:
                        break
                    destination.write(chunk)
    with zipfile.ZipFile(temporary_path) as archive:
        for member in archive.infolist():
            _check_cancelled(cancellation_event)
            with archive.open(member) as source:
                while source.read(1024 * 1024):
                    _check_cancelled(cancellation_event)


def run_action(
    root: str | Path,
    action: str,
    parameters: dict[str, Any] | None = None,
    conflict_policy: str = "skip",
    excluded_patterns: list[str] | None = None,
    cancellation_event: threading.Event | None = None,
) -> dict[str, Any]:
    folder = _root_path(root)
    options = parameters or {}
    patterns = normalize_exclusion_patterns(excluded_patterns)
    completed: list[dict[str, str]] = []
    failed: list[dict[str, str]] = []
    deleted_archives: list[str] = []
    try:
        plan = plan_action(folder, action, options, conflict_policy, patterns, cancellation_event)
        for item in plan["operations"]:
            _check_cancelled(cancellation_event, completed)
            try:
                destination = folder / item["destination"]
                if action == "unzip":
                    archive_name, member_name = item["source"].split(":", 1)
                    archive_path = folder / archive_name
                    _write_atomically(
                        destination,
                        lambda temporary_path: _copy_archive_member(
                            archive_path, member_name, temporary_path, cancellation_event
                        ),
                    )
                elif action == "zip_files":
                    source_names = item["sources"]
                    _write_atomically(
                        destination,
                        lambda temporary_path: _write_archive(
                            folder, source_names, temporary_path, cancellation_event
                        ),
                    )
                    if not options.get("keep_originals", True):
                        for source_name in source_names:
                            (folder / source_name).unlink()
                elif action in {"group_to_subfolders", "flatten_subfolders"}:
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(folder / item["source"]), str(destination))
                elif action == "create_m3u":
                    filenames = item["sources"]
                    _write_atomically(
                        destination,
                        lambda temporary_path: temporary_path.write_text(
                            "\n".join(filenames) + "\n", encoding="utf-8"
                        ),
                    )
                completed.append(item)
            except (OSError, zipfile.BadZipFile, OperationError) as error:
                failed.append(
                    {"source": item["source"], "destination": item["destination"], "reason": str(error)}
                )
        if action == "unzip" and options.get("delete_archive_after_extract", False):
            for archive_name in plan.get("archives_to_delete", []):
                _check_cancelled(cancellation_event, completed)
                archive_prefix = f"{archive_name}:"
                expected_count = sum(
                    item["source"].startswith(archive_prefix) for item in plan["operations"]
                )
                completed_count = sum(
                    item["source"].startswith(archive_prefix) for item in completed
                )
                if expected_count == 0 or completed_count != expected_count:
                    continue
                try:
                    (folder / archive_name).unlink()
                    deleted_archives.append(archive_name)
                except OSError as error:
                    failed.append(
                        {
                            "source": archive_name,
                            "destination": "",
                            "reason": f"Unable to delete archive after extraction: {error}",
                        }
                    )
        removed_folders: list[str] = []
        if action == "flatten_subfolders" and options.get("remove_empty_folders", True):
            for relative in plan.get("empty_folders", []):
                _check_cancelled(cancellation_event, completed)
                path = folder / relative
                try:
                    path.rmdir()
                    removed_folders.append(relative)
                except OSError as error:
                    failed.append(
                        {
                            "source": relative,
                            "destination": "",
                            "reason": f"Unable to remove empty folder: {error}",
                        }
                    )
        return {
            **plan,
            "completed": completed,
            "failed": failed,
            "removed_folders": removed_folders,
            "deleted_archives": deleted_archives,
        }
    except OperationCancelled as error:
        error.completed = completed
        error.deleted_archives = deleted_archives
        raise
