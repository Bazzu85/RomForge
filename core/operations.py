import errno
import logging
import os
import re
import shutil
import tempfile
import threading
import zipfile
from pathlib import Path, PurePosixPath
from typing import Any, Callable, Iterator

from core.exclusions import is_excluded, normalize_exclusion_patterns


logger = logging.getLogger("romforge.operations")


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


def _selection_scope(parameters: dict[str, Any]) -> tuple[str, set[PurePosixPath]]:
    mode = parameters.get("selection_mode", "all")
    if mode not in {"all", "all_files", "all_folders", "files", "folders", "selected"}:
        raise OperationError("Invalid selection mode")
    raw_paths = parameters.get("selected_paths", [])
    if not isinstance(raw_paths, list):
        raise OperationError("Selected paths must be a list")
    selected_paths: set[PurePosixPath] = set()
    for raw_path in raw_paths:
        if not isinstance(raw_path, str) or "\\" in raw_path:
            raise OperationError("Selected paths must be relative paths")
        path = PurePosixPath(raw_path)
        if (
            not path.parts
            or path.is_absolute()
            or any(part in {"", ".", ".."} for part in path.parts)
        ):
            raise OperationError("Selected paths must stay inside the target folder")
        selected_paths.add(path)
    return mode, selected_paths


def _is_selected(
    path: Path,
    root: Path,
    selection_mode: str,
    selected_paths: set[PurePosixPath],
) -> bool:
    if selection_mode == "all":
        return True
    relative = PurePosixPath(path.relative_to(root).as_posix())
    if selection_mode == "all_files":
        return path.is_file()
    if selection_mode == "all_folders":
        return path.is_dir() or len(relative.parts) > 1
    if selection_mode == "files":
        return relative in selected_paths
    return any(
        PurePosixPath(*relative.parts[:length]) in selected_paths
        for length in range(1, len(relative.parts) + 1)
    )


def _root_path(root: str | Path) -> Path:
    path = Path(root).expanduser().resolve()
    if not path.is_dir():
        raise OperationError("Target folder does not exist")
    return path


def _output_root(root: Path, parameters: dict[str, Any]) -> Path:
    raw_path = parameters.get("destination_folder")
    if raw_path is None or not str(raw_path).strip():
        return root
    if not isinstance(raw_path, str):
        raise OperationError("Destination folder must be a path")
    destination = Path(raw_path).expanduser().resolve()
    if destination.exists() and not destination.is_dir():
        raise OperationError("Destination path is not a folder")
    return destination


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
    include_excluded_files: bool = False,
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
                if include_excluded_files or not is_excluded(
                    path.relative_to(root), excluded_patterns
                ):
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


def selection_items(
    root: str | Path,
    action: str,
    excluded_patterns: list[str] | None = None,
    cancellation_event: threading.Event | None = None,
) -> list[dict[str, str]]:
    folder = _root_path(root)
    if action not in PLANNERS:
        raise OperationError("Unknown action")
    patterns = normalize_exclusion_patterns(excluded_patterns)
    items = []
    for directories, files in _walk_entries(folder, patterns, cancellation_event):
        for path in directories:
            if action != "create_m3u" or path.parent == folder:
                items.append({"path": path.relative_to(folder).as_posix(), "type": "folder"})
        for path in files:
            if action == "unzip" and path.suffix.casefold() != ".zip":
                continue
            if action in {"zip_files", "group_to_subfolders"} and path.suffix.casefold() == ".zip":
                continue
            if action in {"flatten_subfolders", "create_m3u"} and path.parent == folder:
                continue
            item_type = "archive" if path.suffix.casefold() == ".zip" else "file"
            items.append({"path": path.relative_to(folder).as_posix(), "type": item_type})
    items.sort(key=lambda item: item["path"].casefold())
    return items


def _plan_unzip(
    root: Path,
    parameters: dict[str, Any],
    policy: str,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
    output_root: Path,
) -> dict[str, Any]:
    destination_mode = parameters.get("destination", "subfolder")
    if destination_mode not in {"root", "subfolder"}:
        raise OperationError("Invalid extraction destination")
    selection_mode, selected_paths = _selection_scope(parameters)
    planned: set[Path] = set()
    operations: list[dict[str, str]] = []
    ignored: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    archives_to_delete: list[str] = []
    archives = []
    if selection_mode == "all":
        archives = list(root.glob("*.zip"))
    else:
        for _, files in _walk_entries(root, excluded_patterns, cancellation_event):
            for path in files:
                _check_cancelled(cancellation_event)
                if path.suffix.casefold() == ".zip" and _is_selected(
                    path, root, selection_mode, selected_paths
                ):
                    archives.append(path)
    for archive in sorted(archives, key=lambda item: item.as_posix().casefold()):
        _check_cancelled(cancellation_event)
        archive_relative = archive.relative_to(root).as_posix()
        if is_excluded(archive_relative, excluded_patterns):
            ignored.append({"source": archive.name, "reason": "Excluded by scan pattern"})
            continue
        target = output_root if destination_mode == "root" else output_root / archive.stem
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
                ignored.append({"source": f"{archive_relative}:{member.filename}", "reason": "Unsafe archive path"})
                issue_found = True
                continue
            destination = target.joinpath(*relative.parts)
            if not _inside_root(output_root, destination):
                ignored.append({"source": f"{archive_relative}:{member.filename}", "reason": "Unsafe archive path"})
                issue_found = True
                continue
            if is_excluded(destination.relative_to(output_root), excluded_patterns):
                ignored.append(
                    {"source": f"{archive_relative}:{member.filename}", "reason": "Excluded by scan pattern"}
                )
                issue_found = True
                continue
            final, action = _destination(destination, policy, planned)
            if action == "conflict":
                conflicts.append(
                    {
                        "source": f"{archive_relative}:{member.filename}",
                        "destination": destination.relative_to(output_root).as_posix(),
                    }
                )
                issue_found = True
                continue
            operations.append(
                {
                    "source": f"{archive_relative}:{member.filename}",
                    "destination": str(final.relative_to(output_root)),
                    "action": action,
                }
            )
        if (
            parameters.get("delete_archive_after_extract", False)
            and len(operations) > initial_operation_count
            and not issue_found
        ):
            archives_to_delete.append(archive_relative)
    return {
        "operations": operations,
        "ignored": ignored,
        "conflicts": conflicts,
        "generated": [],
        "archives_to_delete": archives_to_delete,
    }


def _source_candidates(
    root: Path,
    selection_mode: str,
    selected_paths: set[PurePosixPath],
    cancellation_event: threading.Event | None,
    excluded_patterns: list[str] | None = None,
    include_folders: bool = False,
) -> list[Path]:
    sources: list[Path] = []
    if selection_mode == "all":
        candidates = ((path,) for path in root.iterdir())
    else:
        candidates = _walk_entries(root, excluded_patterns or [], cancellation_event)
    for entries in candidates:
        if selection_mode == "all":
            paths = entries
            directories: list[Path] = []
            files = paths
        else:
            directories, files = entries
        if include_folders:
            for path in directories:
                _check_cancelled(cancellation_event)
                if _is_selected(path, root, selection_mode, selected_paths):
                    sources.append(path)
        for path in files:
            _check_cancelled(cancellation_event)
            if path.is_file() and _is_selected(path, root, selection_mode, selected_paths):
                sources.append(path)
        if selection_mode == "all" and include_folders:
            for path in files:
                if path.is_dir() and not path.is_symlink():
                    sources.append(path)
    return sorted(sources, key=lambda item: item.relative_to(root).as_posix().casefold())


def _source_files(
    root: Path,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
    parameters: dict[str, Any],
) -> list[Path]:
    selection_mode, selected_paths = _selection_scope(parameters)
    return [
        path
        for path in _source_candidates(
            root, selection_mode, selected_paths, cancellation_event, excluded_patterns
        )
        if path.suffix.casefold() != ".zip"
        and not is_excluded(path.relative_to(root), excluded_patterns)
    ]


def _plan_zip(
    root: Path,
    parameters: dict[str, Any],
    policy: str,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
    output_root: Path,
) -> dict[str, Any]:
    mode = parameters.get("mode", "each")
    if mode not in {"each", "group"}:
        raise OperationError("Invalid archive mode")
    selection_mode, selected_paths = _selection_scope(parameters)
    if selection_mode == "all":
        all_sources = [
            path
            for _, files in _walk_entries(
                root,
                excluded_patterns,
                cancellation_event,
                include_excluded_files=True,
            )
            for path in files
        ]
    else:
        all_sources = _source_candidates(
            root, selection_mode, selected_paths, cancellation_event, excluded_patterns
        )
    all_sources = sorted(
        (path for path in all_sources if path.suffix.casefold() != ".zip"),
        key=lambda path: path.relative_to(root).as_posix().casefold(),
    )
    sources = [
        path for path in all_sources
        if not is_excluded(path.relative_to(root), excluded_patterns)
    ]
    groups: list[tuple[Path, list[Path], list[str] | None]] = []
    if mode == "each":
        folder_groups: dict[Path, list[tuple[Path, str]]] = {}
        for source in sources:
            relative = source.relative_to(root)
            if len(relative.parts) > 1:
                game_folder = root / relative.parts[0]
                archive_path = output_root / f"{game_folder.name}.zip"
                member_name = source.relative_to(game_folder).as_posix()
            else:
                archive_path = output_root / f"{source.stem}.zip"
                member_name = source.name
            folder_groups.setdefault(archive_path, []).append((source, member_name))
        groups = [
            (
                archive_path,
                [source for source, _ in entries],
                (
                    [member for _, member in entries]
                    if any(source.parent != root for source, _ in entries)
                    else None
                ),
            )
            for archive_path, entries in sorted(
                folder_groups.items(), key=lambda item: item[0].as_posix().casefold()
            )
        ]
    elif sources:
        archive_name = parameters.get("archive_name", "collection.zip")
        if not archive_name.lower().endswith(".zip"):
            archive_name += ".zip"
        groups = [
            (
                output_root / Path(archive_name).name,
                sources,
                None,
            )
        ]
    planned: set[Path] = set()
    operations: list[dict[str, str]] = []
    ignored: list[dict[str, str]] = []
    for path in all_sources:
        _check_cancelled(cancellation_event)
        if is_excluded(path.relative_to(root), excluded_patterns):
            ignored.append(
                {
                    "source": path.relative_to(root).as_posix(),
                    "reason": "Excluded by scan pattern",
                }
            )
    conflicts: list[dict[str, str]] = []
    generated: list[str] = []
    for requested_destination, group, archive_names in groups:
        _check_cancelled(cancellation_event)
        destination, action = _destination(requested_destination, policy, planned)
        if action == "conflict":
            conflicts.append(
                {
                    "source": ", ".join(item.relative_to(root).as_posix() for item in group),
                    "destination": requested_destination.relative_to(output_root).as_posix(),
                }
            )
            continue
        generated.append(destination.relative_to(output_root).as_posix())
        operations.append(
            {
                "source": ", ".join(item.relative_to(root).as_posix() for item in group),
                "sources": [item.relative_to(root).as_posix() for item in group],
                "archive_names": archive_names,
                "destination": destination.relative_to(output_root).as_posix(),
                "action": action,
            }
        )
    return {"operations": operations, "ignored": ignored, "conflicts": conflicts, "generated": generated}


def _group_name(
    filename: str,
    pattern: str,
    mode: str,
    is_directory: bool = False,
) -> str | None:
    stem = filename if is_directory else Path(filename).stem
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
    output_root: Path,
) -> dict[str, Any]:
    pattern = str(parameters.get("pattern", " (Disc *)"))
    mode = parameters.get("pattern_mode", "wildcard")
    groups: dict[tuple[Path, str], list[Path]] = {}
    selection_mode, selected_paths = _selection_scope(parameters)
    candidates = _source_candidates(
        root,
        selection_mode,
        selected_paths,
        cancellation_event,
        excluded_patterns,
        include_folders=True,
    )
    folder_candidates = [
        path
        for path in candidates
        if path.is_dir()
        and not path.is_symlink()
        and not is_excluded(path.relative_to(root), excluded_patterns)
    ]
    folder_names = {
        path: group_name
        for path in folder_candidates
        if (group_name := _group_name(path.name, pattern, mode, is_directory=True))
    }
    folder_sources: list[Path] = []
    for path in sorted(folder_names, key=lambda item: (len(item.parts), item.as_posix().casefold())):
        _check_cancelled(cancellation_event)
        if not any(parent in folder_sources for parent in path.parents):
            folder_sources.append(path)
            groups.setdefault((path.parent, folder_names[path]), []).append(path)
    sources = [
        path
        for path in candidates
        if path.is_file()
        and path.suffix.casefold() != ".zip"
        and not is_excluded(path.relative_to(root), excluded_patterns)
        and not any(parent in folder_sources for parent in path.parents)
    ]
    for path in sources:
        _check_cancelled(cancellation_event)
        group_name = _group_name(path.name, pattern, mode)
        if group_name:
            groups.setdefault((path.parent, group_name), []).append(path)
    planned: set[Path] = set()
    operations: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    ignored: list[dict[str, str]] = []
    folders_to_clean: set[Path] = set()
    for (parent, name), paths in sorted(
        groups.items(),
        key=lambda pair: (pair[0][0].as_posix().casefold(), pair[0][1].casefold()),
    ):
        _check_cancelled(cancellation_event)
        group_sources: list[tuple[Path, Path]] = []
        group_folders: set[Path] = set()
        for path in paths:
            _check_cancelled(cancellation_event)
            if path.is_dir():
                for directories, files in _walk_entries(
                    path, excluded_patterns, cancellation_event
                ):
                    group_folders.update(directories)
                    for source in files:
                        if not is_excluded(source.relative_to(root), excluded_patterns):
                            group_sources.append((source, source.relative_to(path)))
                if group_sources:
                    group_folders.add(path)
                else:
                    ignored.append(
                        {
                            "source": path.relative_to(root).as_posix(),
                            "reason": "No eligible files in matching folder",
                        }
                    )
            else:
                group_sources.append((path, Path(path.name)))
        if not group_sources:
            continue

        output_parent = output_root / parent.relative_to(root)
        requested_destination = output_parent / name
        destination, action = _destination(requested_destination, policy, planned)
        if action == "conflict":
            conflicts.append(
                {
                    "source": ", ".join(path.relative_to(root).as_posix() for path in paths),
                    "destination": requested_destination.relative_to(output_root).as_posix(),
                }
            )
            continue
        folders_to_clean.update(group_folders)
        for source, relative_destination in group_sources:
            _check_cancelled(cancellation_event)
            target, file_action = _destination(
                destination / relative_destination, policy, planned
            )
            if target is None:
                conflicts.append(
                    {
                        "source": source.relative_to(root).as_posix(),
                        "destination": str(
                            (destination / relative_destination).relative_to(output_root)
                        ),
                    }
                )
                continue
            operations.append(
                {
                    "source": source.relative_to(root).as_posix(),
                    "destination": str(target.relative_to(output_root)),
                    "action": file_action if file_action != "create" else action,
                }
            )
    for path in sources:
        _check_cancelled(cancellation_event)
        if _group_name(path.name, pattern, mode) is None:
            ignored.append(
                {"source": path.relative_to(root).as_posix(), "reason": "Does not match pattern"}
            )
    for path in folder_candidates:
        _check_cancelled(cancellation_event)
        if path in folder_names or any(parent in folder_sources for parent in path.parents):
            continue
        ignored.append(
            {"source": path.relative_to(root).as_posix(), "reason": "Does not match pattern"}
        )
    generated = [
        (output_root / parent.relative_to(root) / name).relative_to(output_root).as_posix()
        for parent, name in sorted(
            groups,
            key=lambda item: (item[0].as_posix().casefold(), item[1].casefold()),
        )
    ]
    return {
        "operations": operations,
        "ignored": ignored,
        "conflicts": conflicts,
        "generated": generated,
        "folders_to_clean": [
            path.relative_to(root).as_posix()
            for path in sorted(
                folders_to_clean,
                key=lambda item: (len(item.parts), item.as_posix().casefold()),
                reverse=True,
            )
        ],
    }


def _plan_flatten(
    root: Path,
    parameters: dict[str, Any],
    policy: str,
    excluded_patterns: list[str],
    cancellation_event: threading.Event | None,
    output_root: Path,
) -> dict[str, Any]:
    operations: list[dict[str, str]] = []
    ignored: list[dict[str, str]] = []
    conflicts: list[dict[str, str]] = []
    planned: set[Path] = set()
    empty_folders: list[str] = []
    directories: list[Path] = []
    selection_mode, selected_paths = _selection_scope(parameters)
    for current_directories, files in _walk_entries(root, excluded_patterns, cancellation_event):
        directories.extend(
            path
            for path in current_directories
            if _is_selected(path, root, selection_mode, selected_paths)
        )
        for path in files:
            _check_cancelled(cancellation_event)
            if (
                path.is_symlink()
                or path.parent == root
                or not _is_selected(path, root, selection_mode, selected_paths)
            ):
                continue
            destination, action = _destination(output_root / path.name, policy, planned)
            if action == "conflict":
                conflicts.append({"source": str(path.relative_to(root)), "destination": path.name})
                continue
            operations.append(
                {
                    "source": str(path.relative_to(root)),
                    "destination": destination.relative_to(output_root).as_posix(),
                    "action": action,
                }
            )
    if selection_mode in {"files", "all_files"}:
        directories = sorted(
            {
                parent
                for item in operations
                for parent in (root / item["source"]).parents
                if parent != root
            },
            key=lambda path: len(path.parts),
            reverse=True,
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
    output_root: Path,
) -> dict[str, Any]:
    extension = str(parameters.get("extension", ".chd")).strip().casefold()
    if not extension.startswith("."):
        extension = f".{extension}"
    if extension in {".", ".."} or "/" in extension or "\\" in extension:
        raise OperationError("Invalid file extension")
    multiple_only = bool(parameters.get("multiple_only", True))
    selection_mode, selected_paths = _selection_scope(parameters)
    selected_game_folders = set()
    if selection_mode == "files":
        selected_game_folders = {
            root / selected.parts[0]
            for selected in selected_paths
            if len(selected.parts) > 1
        }
    folders = []
    for path in root.iterdir():
        _check_cancelled(cancellation_event)
        if selection_mode == "files":
            selected = path in selected_game_folders
        elif selection_mode == "all_files":
            selected = True
        else:
            selected = _is_selected(path, root, selection_mode, selected_paths)
        if (
            path.is_dir()
            and not is_excluded(path.name, excluded_patterns)
            and selected
        ):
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
        if selection_mode == "all":
            candidates = ((path,) for path in folder.iterdir())
        else:
            candidates = (
                nested_files
                for _, nested_files in _walk_entries(folder, [], cancellation_event)
            )
        for paths in candidates:
            for path in paths:
                _check_cancelled(cancellation_event)
                if (
                    path.is_file()
                    and path.suffix.casefold() == extension
                    and not is_excluded(path.relative_to(root), excluded_patterns)
                    and _is_selected(path, root, selection_mode, selected_paths)
                ):
                    files.append(path)
        files.sort(key=lambda item: item.relative_to(folder).as_posix().casefold())
        if not files:
            continue
        if multiple_only and len(files) <= 1:
            ignored.append({"source": folder.name, "reason": "Only one matching file"})
            continue
        playlist = output_root / folder.relative_to(root) / f"{folder.name}.m3u"
        destination, action = _destination(playlist, policy, planned)
        if action == "conflict":
            conflicts.append(
                {
                    "source": folder.name,
                    "destination": playlist.relative_to(output_root).as_posix(),
                }
            )
            continue
        playlist_sources = [file.relative_to(folder).as_posix() for file in files]
        if output_root != root:
            playlist_sources = []
            for file in files:
                try:
                    source_reference = os.path.relpath(file, destination.parent)
                except ValueError:
                    source_reference = str(file.resolve())
                playlist_sources.append(source_reference.replace("\\", "/"))
        operations.append(
            {
                "source": ", ".join(playlist_sources),
                "sources": playlist_sources,
                "destination": str(destination.relative_to(output_root)),
                "action": action,
            }
        )
        generated.append(str(destination.relative_to(output_root)))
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
    options = parameters or {}
    output_root = _output_root(folder, options)
    logger.debug(
        "Planning action %s from %s to %s with selection mode %s",
        action,
        folder,
        output_root,
        options.get("selection_mode", "all"),
    )
    result = planner(
        folder, options, conflict_policy, patterns, cancellation_event, output_root
    )
    _check_cancelled(cancellation_event)
    logger.debug(
        "Planned action %s: %d operations, %d ignored, %d conflicts",
        action,
        len(result.get("operations", [])),
        len(result.get("ignored", [])),
        len(result.get("conflicts", [])),
    )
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
    archive_names: list[str] | None = None,
) -> None:
    member_names = archive_names or source_names
    with zipfile.ZipFile(temporary_path, "w", zipfile.ZIP_DEFLATED) as archive:
        for source_name, member_name in zip(source_names, member_names):
            _check_cancelled(cancellation_event)
            source_path = root / source_name
            info = zipfile.ZipInfo.from_file(source_path, arcname=member_name)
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
    progress_callback: Callable[[str], None] | None = None,
) -> dict[str, Any]:
    folder = _root_path(root)
    options = parameters or {}
    output_root = _output_root(folder, options)
    patterns = normalize_exclusion_patterns(excluded_patterns)
    completed: list[dict[str, str]] = []
    failed: list[dict[str, str]] = []
    deleted_archives: list[str] = []
    deleted_zip_sources: set[Path] = set()
    try:
        logger.debug("Starting action %s in %s", action, folder)
        plan = plan_action(folder, action, options, conflict_policy, patterns, cancellation_event)
        if output_root != folder:
            output_root.mkdir(parents=True, exist_ok=True)
        total_operations = len(plan["operations"])
        archive_operation_counts: dict[str, int] = {}
        if action == "unzip":
            for item in plan["operations"]:
                archive_name = item["source"].split(":", 1)[0]
                archive_operation_counts[archive_name] = archive_operation_counts.get(archive_name, 0) + 1
        processed_archive_operations: dict[str, int] = {}
        failed_archives: set[str] = set()
        archives_to_delete = set(plan.get("archives_to_delete", []))
        for index, item in enumerate(plan["operations"], start=1):
            _check_cancelled(cancellation_event, completed)
            logger.debug(
                "Executing %s item %d/%d: %s -> %s",
                action,
                index,
                total_operations,
                item["source"],
                item["destination"],
            )
            if progress_callback:
                progress_callback(
                    f"{index}/{total_operations} · {item['source']} → {item['destination']}"
                )
            archive_name = item["source"].split(":", 1)[0] if action == "unzip" else None
            try:
                destination = output_root / item["destination"]
                if action == "unzip":
                    archive_path, member_name = item["source"].split(":", 1)
                    archive_path = folder / archive_path
                    _write_atomically(
                        destination,
                        lambda temporary_path: _copy_archive_member(
                            archive_path, member_name, temporary_path, cancellation_event
                        ),
                    )
                elif action == "zip_files":
                    source_names = item["sources"]
                    archive_names = item.get("archive_names")
                    if archive_names is None:
                        write_archive = lambda temporary_path: _write_archive(
                            folder, source_names, temporary_path, cancellation_event
                        )
                    else:
                        write_archive = lambda temporary_path: _write_archive(
                            folder,
                            source_names,
                            temporary_path,
                            cancellation_event,
                            archive_names,
                        )
                    _write_atomically(
                        destination,
                        write_archive,
                    )
                    if not options.get("keep_originals", True):
                        for source_name in source_names:
                            source_path = folder / source_name
                            source_path.unlink()
                            deleted_zip_sources.add(source_path)
                elif action == "group_to_subfolders":
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(folder / item["source"]), str(destination))
                elif action == "flatten_subfolders":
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
                if archive_name is not None:
                    failed_archives.add(archive_name)
            if archive_name is not None:
                processed_archive_operations[archive_name] = (
                    processed_archive_operations.get(archive_name, 0) + 1
                )
                if (
                    processed_archive_operations[archive_name] == archive_operation_counts[archive_name]
                    and archive_name in archives_to_delete
                    and archive_name not in failed_archives
                ):
                    _check_cancelled(cancellation_event, completed)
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
        if action == "zip_files" and deleted_zip_sources:
            directories = {
                folder.joinpath(*source.relative_to(folder).parts[:length])
                for source in deleted_zip_sources
                for length in range(1, len(source.relative_to(folder).parts))
            }
            for path in sorted(
                directories,
                key=lambda item: (
                    -len(item.relative_to(folder).parts),
                    item.relative_to(folder).as_posix().casefold(),
                ),
            ):
                _check_cancelled(cancellation_event, completed)
                try:
                    path.rmdir()
                    removed_folders.append(path.relative_to(folder).as_posix())
                    logger.debug("Removed empty folder after ZIP creation: %s", path)
                except OSError as error:
                    if error.errno in {errno.ENOTEMPTY, errno.EEXIST} or getattr(
                        error, "winerror", None
                    ) == 145:
                        continue
                    failed.append(
                        {
                            "source": path.relative_to(folder).as_posix(),
                            "destination": "",
                            "reason": f"Unable to remove empty folder after ZIP creation: {error}",
                        }
                    )
        if action == "group_to_subfolders":
            for relative in plan.get("folders_to_clean", []):
                _check_cancelled(cancellation_event, completed)
                path = folder / relative
                try:
                    path.rmdir()
                    removed_folders.append(relative)
                except OSError as error:
                    if error.errno in {errno.ENOTEMPTY, errno.EEXIST} or getattr(
                        error, "winerror", None
                    ) == 145:
                        continue
                    failed.append(
                        {
                            "source": relative,
                            "destination": "",
                            "reason": f"Unable to remove empty folder: {error}",
                        }
                    )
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
