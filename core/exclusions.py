import fnmatch
import re
from functools import lru_cache
from pathlib import PurePosixPath
from typing import Iterable


def normalize_exclusion_patterns(patterns: Iterable[str] | None) -> list[str]:
    if patterns is None:
        return []
    if isinstance(patterns, str):
        raise ValueError("Exclusion patterns must be a list")
    normalized: list[str] = []
    for pattern in patterns:
        if not isinstance(pattern, str):
            raise ValueError("Each exclusion pattern must be text")
        value = pattern.strip().replace("\\", "/")
        if not value:
            continue
        parts = value.split("/")
        if value.startswith("/") or re.match(r"^[a-z]:", value, re.IGNORECASE) or ".." in parts:
            raise ValueError("Exclusion patterns must be relative to the selected folder")
        if len(value) > 240:
            raise ValueError("Exclusion patterns cannot exceed 240 characters")
        normalized.append(value)
        if len(normalized) > 100:
            raise ValueError("A maximum of 100 exclusion patterns is allowed")
    return normalized


def is_excluded(relative_path: str | PurePosixPath, patterns: Iterable[str]) -> bool:
    path = PurePosixPath(str(relative_path).replace("\\", "/"))
    path_parts = tuple(part.casefold() for part in path.parts)
    if not path_parts:
        return False
    for pattern in patterns:
        pattern_parts = tuple(part.casefold() for part in pattern.split("/"))
        if len(pattern_parts) == 1:
            if any(fnmatch.fnmatchcase(part, pattern_parts[0]) for part in path_parts):
                return True
            continue

        @lru_cache(maxsize=None)
        def matches(path_index: int, pattern_index: int) -> bool:
            if pattern_index == len(pattern_parts):
                return path_index == len(path_parts)
            if pattern_parts[pattern_index] == "**":
                return matches(path_index, pattern_index + 1) or (
                    path_index < len(path_parts) and matches(path_index + 1, pattern_index)
                )
            return (
                path_index < len(path_parts)
                and fnmatch.fnmatchcase(path_parts[path_index], pattern_parts[pattern_index])
                and matches(path_index + 1, pattern_index + 1)
            )

        if matches(0, 0):
            return True
    return False
