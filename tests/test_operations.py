import logging
import threading
import uuid
import zipfile
from pathlib import Path

import pytest

import core.operations as operations
from core.operations import (
    OperationCancelled,
    OperationError,
    plan_action,
    preview_folder,
    run_action,
    selection_items,
)
from log_manager import LogManager


def test_debug_logs_include_action_planning_and_processed_items(tmp_path, monkeypatch):
    source = tmp_path / "Game (Disc 1).iso"
    source.touch()
    logger = logging.getLogger(f"romforge.test.operations.{uuid.uuid4()}")
    manager = LogManager(tmp_path / "logs", "DEBUG", logger)
    monkeypatch.setattr(operations, "logger", manager.logger)

    try:
        run_action(tmp_path, "group_to_subfolders", {"pattern": " (Disc *)"})
    finally:
        manager.close()

    log_path = next((tmp_path / "logs").glob("romforge-*.log"))
    contents = log_path.read_text(encoding="utf-8")
    assert "Planning action group_to_subfolders" in contents
    assert "Planned action group_to_subfolders: 1 operations" in contents
    assert "Executing group_to_subfolders item 1/1" in contents


def test_group_files_using_disc_wildcard(tmp_path):
    first = tmp_path / "Baten Kaitos (Europe) (Disc 1).iso"
    second = tmp_path / "Baten Kaitos (Europe) (Disc 2).iso"
    first.touch()
    second.touch()

    preview = plan_action(tmp_path, "group_to_subfolders", {"pattern": " (Disc *)"})

    assert preview["generated"] == ["Baten Kaitos (Europe)"]
    assert len(preview["operations"]) == 2
    assert first.exists()
    assert second.exists()

    result = run_action(tmp_path, "group_to_subfolders", {"pattern": " (Disc *)"})
    assert len(result["completed"]) == 2
    assert (tmp_path / "Baten Kaitos (Europe)" / first.name).exists()
    assert (tmp_path / "Baten Kaitos (Europe)" / second.name).exists()


def test_group_folders_using_disc_wildcard(tmp_path):
    first = tmp_path / "Alone in the Dark (Europe) (Disc 1)"
    second = tmp_path / "Alone in the Dark (Europe) (Disc 2)"
    first.mkdir()
    second.mkdir()
    (first / "disc1.bin").touch()
    (second / "disc2.bin").touch()
    unrelated = tmp_path / "Alien Front Online (USA)"
    unrelated.mkdir()

    preview = plan_action(
        tmp_path,
        "group_to_subfolders",
        {"pattern": " (Disc *)", "pattern_mode": "wildcard"},
    )

    assert preview["generated"] == ["Alone in the Dark (Europe)"]
    assert {
        (item["source"], item["destination"]) for item in preview["operations"]
    } == {
        (
            "Alone in the Dark (Europe) (Disc 1)/disc1.bin",
            str(Path("Alone in the Dark (Europe)") / "disc1.bin"),
        ),
        (
            "Alone in the Dark (Europe) (Disc 2)/disc2.bin",
            str(Path("Alone in the Dark (Europe)") / "disc2.bin"),
        ),
    }
    assert {item["source"] for item in preview["ignored"]} == {unrelated.name}
    assert first.is_dir()
    assert second.is_dir()

    result = run_action(
        tmp_path,
        "group_to_subfolders",
        {"pattern": " (Disc *)", "pattern_mode": "wildcard"},
    )

    assert len(result["completed"]) == 2
    assert (tmp_path / "Alone in the Dark (Europe)" / "disc1.bin").exists()
    assert (tmp_path / "Alone in the Dark (Europe)" / "disc2.bin").exists()
    assert not first.exists()
    assert not second.exists()
    assert len(result["removed_folders"]) == 2


def test_group_folders_preserves_conflicting_disc_files_without_overwriting(tmp_path):
    first = tmp_path / "Game (Disc 1)"
    second = tmp_path / "Game (Disc 2)"
    first.mkdir()
    second.mkdir()
    (first / "same.bin").write_text("disc 1", encoding="utf-8")
    (second / "same.bin").write_text("disc 2", encoding="utf-8")

    preview = plan_action(tmp_path, "group_to_subfolders", {"pattern": " (Disc *)"})
    result = run_action(tmp_path, "group_to_subfolders", {"pattern": " (Disc *)"})

    assert len(preview["operations"]) == 1
    assert len(preview["conflicts"]) == 1
    assert len(result["completed"]) == 1
    assert (tmp_path / "Game" / "same.bin").read_text(encoding="utf-8") == "disc 1"
    assert (second / "same.bin").read_text(encoding="utf-8") == "disc 2"


def test_grouping_folders_skips_an_existing_group_folder(tmp_path):
    first = tmp_path / "Game (Disc 1)"
    second = tmp_path / "Game (Disc 2)"
    first.mkdir()
    second.mkdir()
    (first / "disc1.bin").touch()
    (second / "disc2.bin").touch()
    destination = tmp_path / "Game"
    destination.mkdir()
    marker = destination / "keep.txt"
    marker.write_text("existing", encoding="utf-8")

    preview = plan_action(tmp_path, "group_to_subfolders", {"pattern": " (Disc *)"})
    result = run_action(tmp_path, "group_to_subfolders", {"pattern": " (Disc *)"})

    assert not preview["operations"]
    assert preview["conflicts"]
    assert not result["completed"]
    assert first.is_dir()
    assert second.is_dir()
    assert marker.read_text(encoding="utf-8") == "existing"


def test_run_action_reports_the_current_item(tmp_path):
    source = tmp_path / "Game (Disc 1).iso"
    source.touch()
    progress = []

    run_action(
        tmp_path,
        "group_to_subfolders",
        {
            "pattern": " (Disc *)",
            "selection_mode": "files",
            "selected_paths": [source.name],
        },
        progress_callback=progress.append,
    )

    assert progress == [
        f"1/1 · {source.name} → {Path('Game') / source.name}"
    ]


def test_flatten_moves_nested_files_and_removes_empty_directories(tmp_path):
    nested = tmp_path / "Game" / "disc"
    nested.mkdir(parents=True)
    source = nested / "game.chd"
    source.write_text("rom", encoding="utf-8")

    preview = plan_action(tmp_path, "flatten_subfolders")

    assert preview["operations"][0]["destination"] == "game.chd"
    assert source.exists()
    assert (tmp_path / "game.chd").exists() is False

    result = run_action(tmp_path, "flatten_subfolders")
    assert (tmp_path / "game.chd").read_text(encoding="utf-8") == "rom"
    assert not (tmp_path / "Game").exists()
    assert result["removed_folders"] == [str(Path("Game") / "disc"), "Game"]


def test_selected_folder_limits_zip_creation_to_its_recursive_files(tmp_path):
    selected_folder = tmp_path / "Selected"
    other_folder = tmp_path / "Other"
    (selected_folder / "Nested").mkdir(parents=True)
    other_folder.mkdir()
    (selected_folder / "Nested" / "game.rom").write_bytes(b"selected")
    (other_folder / "other.rom").write_bytes(b"other")

    parameters = {
        "mode": "group",
        "selection_mode": "folders",
        "selected_paths": ["Selected"],
    }
    plan = plan_action(tmp_path, "zip_files", parameters)

    assert plan["operations"][0]["sources"] == ["Selected/Nested/game.rom"]

    result = run_action(tmp_path, "zip_files", parameters)

    assert result["completed"]
    with zipfile.ZipFile(tmp_path / "collection.zip") as archive:
        assert archive.namelist() == ["Selected/Nested/game.rom"]


def test_all_files_and_all_folders_choose_distinct_recursive_scopes(tmp_path):
    root_file = tmp_path / "root.rom"
    folder_file = tmp_path / "Game" / "game.rom"
    nested_file = tmp_path / "Game" / "Nested" / "nested.rom"
    folder_file.parent.mkdir()
    nested_file.parent.mkdir()
    root_file.touch()
    folder_file.touch()
    nested_file.touch()

    all_files = plan_action(
        tmp_path,
        "zip_files",
        {"mode": "group", "selection_mode": "all_files"},
    )
    all_folders = plan_action(
        tmp_path,
        "zip_files",
        {"mode": "group", "selection_mode": "all_folders"},
    )

    assert all_files["operations"][0]["sources"] == [
        "Game/game.rom",
        "Game/Nested/nested.rom",
        "root.rom",
    ]
    assert all_folders["operations"][0]["sources"] == [
        "Game/game.rom",
        "Game/Nested/nested.rom",
    ]


def test_zip_default_scope_archives_nested_files_beside_their_sources(tmp_path):
    first_game = tmp_path / "Game One"
    second_game = tmp_path / "Game Two"
    nested = first_game / "Discs"
    nested.mkdir(parents=True)
    second_game.mkdir()
    first = first_game / "Game One (Disc 1).D64"
    first_second = nested / "Game One (Disc 2).D64"
    second = second_game / "Game Two (Disc 1).D64"
    first.write_bytes(b"first")
    first_second.write_bytes(b"first-second")
    second.write_bytes(b"second")

    plan = plan_action(tmp_path, "zip_files")

    assert plan["generated"] == [
        "Game One.zip",
        "Game Two.zip",
    ]
    assert {
        item["destination"]: item["sources"] for item in plan["operations"]
    } == {
        "Game One.zip": [
            "Game One/Discs/Game One (Disc 2).D64",
            "Game One/Game One (Disc 1).D64",
        ],
        "Game Two.zip": ["Game Two/Game Two (Disc 1).D64"],
    }
    assert first.exists()
    assert second.exists()

    result = run_action(tmp_path, "zip_files")

    assert len(result["completed"]) == 2
    with zipfile.ZipFile(tmp_path / "Game One.zip") as archive:
        assert set(archive.namelist()) == {
            first.name,
            "Discs/" + first_second.name,
        }
        assert archive.read(first.name) == b"first"
        assert archive.read("Discs/" + first_second.name) == b"first-second"
    with zipfile.ZipFile(tmp_path / "Game Two.zip") as archive:
        assert archive.namelist() == [second.name]
        assert archive.read(second.name) == b"second"


def test_zip_action_writes_to_a_new_alternate_destination(tmp_path):
    source = tmp_path / "roms" / "Game" / "game.rom"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"game")
    destination = tmp_path / "new" / "archives"

    plan = plan_action(
        source.parents[1],
        "zip_files",
        {"destination_folder": str(destination)},
    )
    result = run_action(
        source.parents[1],
        "zip_files",
        {"destination_folder": str(destination)},
    )

    assert plan["generated"] == ["Game.zip"]
    assert result["completed"]
    assert source.exists()
    with zipfile.ZipFile(destination / "Game.zip") as archive:
        assert archive.read("game.rom") == b"game"


def test_alternate_destination_preview_does_not_create_target_folder(tmp_path):
    source_root = tmp_path / "roms"
    source_root.mkdir()
    (source_root / "game.rom").write_bytes(b"game")
    destination = tmp_path / "not-created"

    plan = plan_action(
        source_root,
        "zip_files",
        {"destination_folder": str(destination)},
    )

    assert plan["generated"] == ["game.zip"]
    assert not destination.exists()


def test_unzip_action_extracts_into_a_new_alternate_destination(tmp_path):
    source_root = tmp_path / "roms"
    source_root.mkdir()
    with zipfile.ZipFile(source_root / "game.zip", "w") as archive:
        archive.writestr("game.rom", b"game")
    destination = tmp_path / "new" / "extracted"

    result = run_action(
        source_root,
        "unzip",
        {"destination": "root", "destination_folder": str(destination)},
    )

    assert result["completed"]
    assert (destination / "game.rom").read_bytes() == b"game"
    assert (source_root / "game.zip").exists()


def test_group_action_moves_matching_files_to_alternate_destination(tmp_path):
    source_root = tmp_path / "roms"
    source_root.mkdir()
    first = source_root / "Game (Disc 1).iso"
    second = source_root / "Game (Disc 2).iso"
    first.touch()
    second.touch()
    destination = tmp_path / "organized"

    result = run_action(
        source_root,
        "group_to_subfolders",
        {"pattern": " (Disc *)", "destination_folder": str(destination)},
    )

    assert len(result["completed"]) == 2
    assert (destination / "Game" / first.name).exists()
    assert (destination / "Game" / second.name).exists()
    assert not first.exists()
    assert not second.exists()


def test_flatten_action_moves_files_to_alternate_destination(tmp_path):
    source_root = tmp_path / "roms"
    source = source_root / "Game" / "Disc" / "game.chd"
    source.parent.mkdir(parents=True)
    source.write_bytes(b"game")
    destination = tmp_path / "flattened"

    result = run_action(
        source_root,
        "flatten_subfolders",
        {"destination_folder": str(destination)},
    )

    assert result["completed"]
    assert (destination / "game.chd").read_bytes() == b"game"
    assert not source.exists()
    assert not (source_root / "Game").exists()


def test_m3u_action_writes_external_playlist_with_source_relative_paths(tmp_path):
    source_root = tmp_path / "roms"
    game = source_root / "Game"
    game.mkdir(parents=True)
    first = game / "disc1.chd"
    second = game / "disc2.chd"
    first.touch()
    second.touch()
    destination = tmp_path / "playlists"

    result = run_action(
        source_root,
        "create_m3u",
        {
            "extension": ".chd",
            "multiple_only": True,
            "destination_folder": str(destination),
        },
    )

    playlist = destination / "Game" / "Game.m3u"
    assert result["completed"]
    entries = playlist.read_text(encoding="utf-8").splitlines()
    assert {(playlist.parent / entry).resolve() for entry in entries} == {
        first.resolve(),
        second.resolve(),
    }


def test_all_file_and_folder_scopes_include_nested_m3u_files(tmp_path):
    game = tmp_path / "Game"
    nested = game / "Discs"
    nested.mkdir(parents=True)
    (game / "disc1.chd").touch()
    (nested / "disc2.chd").touch()
    (tmp_path / "root.chd").touch()

    for selection_mode in ("all_files", "all_folders"):
        plan = plan_action(
            tmp_path,
            "create_m3u",
            {
                "extension": ".chd",
                "multiple_only": True,
                "selection_mode": selection_mode,
            },
        )

        assert plan["generated"] == [str(Path("Game") / "Game.m3u")]


def test_selected_folder_limits_grouping_to_that_folder(tmp_path):
    selected_folder = tmp_path / "Selected"
    other_folder = tmp_path / "Other"
    selected_folder.mkdir()
    other_folder.mkdir()
    first = selected_folder / "Game (Disc 1).iso"
    second = selected_folder / "Game (Disc 2).iso"
    first.touch()
    second.touch()
    (other_folder / "Other (Disc 1).iso").touch()

    result = run_action(
        tmp_path,
        "group_to_subfolders",
        {
            "pattern": " (Disc *)",
            "selection_mode": "folders",
            "selected_paths": ["Selected"],
        },
    )

    assert (selected_folder / "Game" / first.name).exists()
    assert (selected_folder / "Game" / second.name).exists()
    assert (other_folder / "Other (Disc 1).iso").exists()
    assert len(result["completed"]) == 2


def test_selected_folder_limits_flattening_to_its_contents(tmp_path):
    selected_file = tmp_path / "Selected" / "Disc" / "game.chd"
    other_file = tmp_path / "Other" / "Disc" / "other.chd"
    selected_file.parent.mkdir(parents=True)
    other_file.parent.mkdir(parents=True)
    selected_file.write_bytes(b"selected")
    other_file.write_bytes(b"other")

    result = run_action(
        tmp_path,
        "flatten_subfolders",
        {"selection_mode": "folders", "selected_paths": ["Selected"]},
    )

    assert (tmp_path / "game.chd").read_bytes() == b"selected"
    assert other_file.read_bytes() == b"other"
    assert (tmp_path / "Other").exists()
    assert len(result["completed"]) == 1


def test_selected_game_folder_creates_playlist_from_recursive_files(tmp_path):
    game = tmp_path / "Game"
    nested = game / "Discs"
    nested.mkdir(parents=True)
    (game / "disc1.chd").touch()
    (nested / "disc2.chd").touch()
    other_game = tmp_path / "Other"
    other_game.mkdir()
    (other_game / "disc1.chd").touch()
    (other_game / "disc2.chd").touch()

    result = run_action(
        tmp_path,
        "create_m3u",
        {
            "extension": ".chd",
            "multiple_only": True,
            "selection_mode": "folders",
            "selected_paths": ["Game"],
        },
    )

    assert (game / "Game.m3u").read_text(encoding="utf-8") == "disc1.chd\nDiscs/disc2.chd\n"
    assert not (other_game / "Other.m3u").exists()
    assert len(result["completed"]) == 1


def test_selected_folder_extracts_only_nested_archives(tmp_path):
    selected_folder = tmp_path / "Selected"
    other_folder = tmp_path / "Other"
    selected_folder.mkdir()
    other_folder.mkdir()
    with zipfile.ZipFile(selected_folder / "game.zip", "w") as archive:
        archive.writestr("game.rom", b"selected")
    with zipfile.ZipFile(other_folder / "other.zip", "w") as archive:
        archive.writestr("other.rom", b"other")

    result = run_action(
        tmp_path,
        "unzip",
        {
            "destination": "subfolder",
            "selection_mode": "folders",
            "selected_paths": ["Selected"],
        },
    )

    assert (tmp_path / "game" / "game.rom").read_bytes() == b"selected"
    assert not (other_folder / "other" / "other.rom").exists()
    assert len(result["completed"]) == 1


def test_selection_items_are_action_specific(tmp_path):
    nested = tmp_path / "Game" / "Nested"
    nested.mkdir(parents=True)
    (tmp_path / "game.zip").touch()
    (tmp_path / "game.rom").touch()
    (nested / "nested.zip").touch()
    (nested / "nested.rom").touch()

    assert selection_items(tmp_path, "unzip") == [
        {"path": "Game", "type": "folder"},
        {"path": "game.zip", "type": "archive"},
        {"path": "Game/Nested", "type": "folder"},
        {"path": "Game/Nested/nested.zip", "type": "archive"},
    ]
    assert selection_items(tmp_path, "zip_files") == [
        {"path": "Game", "type": "folder"},
        {"path": "game.rom", "type": "file"},
        {"path": "Game/Nested", "type": "folder"},
        {"path": "Game/Nested/nested.rom", "type": "file"},
    ]


def test_selected_file_limits_zip_creation_to_exact_nested_file(tmp_path):
    selected_file = tmp_path / "Selected" / "Nested" / "game.rom"
    other_file = tmp_path / "Selected" / "other.rom"
    selected_file.parent.mkdir(parents=True)
    selected_file.write_bytes(b"selected")
    other_file.write_bytes(b"other")

    plan = plan_action(
        tmp_path,
        "zip_files",
        {
            "mode": "group",
            "selection_mode": "files",
            "selected_paths": ["Selected/Nested/game.rom"],
        },
    )

    assert plan["operations"][0]["sources"] == ["Selected/Nested/game.rom"]


def test_selected_file_limits_m3u_to_that_file(tmp_path):
    game = tmp_path / "Game"
    game.mkdir()
    (game / "disc1.chd").write_bytes(b"one")
    (game / "disc2.chd").write_bytes(b"two")

    result = run_action(
        tmp_path,
        "create_m3u",
        {
            "extension": ".chd",
            "multiple_only": False,
            "selection_mode": "files",
            "selected_paths": ["Game/disc1.chd"],
        },
    )

    assert result["completed"]
    assert (game / "Game.m3u").read_text(encoding="utf-8") == "disc1.chd\n"


def test_selected_file_flattens_only_that_nested_file(tmp_path):
    selected_file = tmp_path / "Selected" / "Disc" / "game.chd"
    other_file = tmp_path / "Selected" / "Disc" / "other.chd"
    selected_file.parent.mkdir(parents=True)
    selected_file.write_bytes(b"selected")
    other_file.write_bytes(b"other")

    result = run_action(
        tmp_path,
        "flatten_subfolders",
        {
            "selection_mode": "files",
            "selected_paths": ["Selected/Disc/game.chd"],
        },
    )

    assert (tmp_path / "game.chd").read_bytes() == b"selected"
    assert other_file.read_bytes() == b"other"
    assert (tmp_path / "Selected" / "Disc").exists()
    assert len(result["completed"]) == 1


def test_selected_paths_cannot_escape_target_folder(tmp_path):
    with pytest.raises(OperationError, match="stay inside"):
        plan_action(
            tmp_path,
            "zip_files",
            {"selection_mode": "files", "selected_paths": ["../outside"]},
        )


def test_create_m3u_only_for_multiple_matching_files(tmp_path):
    game = tmp_path / "Multi-disc"
    single = tmp_path / "Single"
    game.mkdir()
    single.mkdir()
    (game / "disc 1.chd").touch()
    (game / "disc 2.CHD").touch()
    (single / "only.chd").touch()

    preview = plan_action(tmp_path, "create_m3u", {"extension": ".chd", "multiple_only": True})

    assert preview["generated"] == [str(Path("Multi-disc") / "Multi-disc.m3u")]
    assert not (game / "Multi-disc.m3u").exists()

    run_action(tmp_path, "create_m3u", {"extension": ".chd", "multiple_only": True})
    assert (game / "Multi-disc.m3u").read_text(encoding="utf-8") == "disc 1.chd\ndisc 2.CHD\n"
    assert not (single / "Single.m3u").exists()


def test_dry_run_does_not_extract_and_skip_policy_prevents_overwrite(tmp_path):
    archive_path = tmp_path / "games.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("Game.rom", "new")
    existing = tmp_path / "games" / "Game.rom"
    existing.parent.mkdir()
    existing.write_text("existing", encoding="utf-8")

    preview = plan_action(tmp_path, "unzip", {"destination": "subfolder"})

    assert preview["conflicts"][0]["destination"].endswith("Game.rom")
    assert existing.read_text(encoding="utf-8") == "existing"

    result = run_action(tmp_path, "unzip", {"destination": "subfolder"})
    assert not result["completed"]
    assert existing.read_text(encoding="utf-8") == "existing"


def test_unzip_deletes_archive_only_after_all_members_extract(tmp_path):
    archive_path = tmp_path / "bundle.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("Game 1.rom", b"first")
        archive.writestr("Game 2.rom", b"second")

    parameters = {"destination": "subfolder", "delete_archive_after_extract": True}
    preview = plan_action(tmp_path, "unzip", parameters)

    assert preview["archives_to_delete"] == ["bundle.zip"]
    assert archive_path.exists()

    result = run_action(tmp_path, "unzip", parameters)

    assert len(result["completed"]) == 2
    assert result["deleted_archives"] == ["bundle.zip"]
    assert not archive_path.exists()
    assert (tmp_path / "bundle" / "Game 1.rom").read_bytes() == b"first"
    assert (tmp_path / "bundle" / "Game 2.rom").read_bytes() == b"second"


def test_unzip_deletes_each_archive_before_extracting_the_next(tmp_path):
    first_archive = tmp_path / "a.zip"
    second_archive = tmp_path / "b.zip"
    for archive_path in (first_archive, second_archive):
        with zipfile.ZipFile(archive_path, "w") as archive:
            archive.writestr(f"{archive_path.stem}.rom", archive_path.stem.encode())

    first_archive_deleted_before_second = []

    def inspect_progress(current_item):
        if current_item.startswith("2/2 · b.zip:"):
            first_archive_deleted_before_second.append(not first_archive.exists())

    result = run_action(
        tmp_path,
        "unzip",
        {"destination": "root", "delete_archive_after_extract": True},
        progress_callback=inspect_progress,
    )

    assert first_archive_deleted_before_second == [True]
    assert result["deleted_archives"] == ["a.zip", "b.zip"]
    assert not first_archive.exists()
    assert not second_archive.exists()


def test_unzip_keeps_archive_when_a_member_is_ignored(tmp_path):
    archive_path = tmp_path / "bundle.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("keep.rom", b"keep")
        archive.writestr("private.rom", b"private")

    result = run_action(
        tmp_path,
        "unzip",
        {"destination": "root", "delete_archive_after_extract": True},
        excluded_patterns=["private.rom"],
    )

    assert result["completed"]
    assert result["deleted_archives"] == []
    assert archive_path.exists()
    assert (tmp_path / "keep.rom").read_bytes() == b"keep"
    assert not (tmp_path / "private.rom").exists()


def test_unzip_keeps_archive_when_a_member_conflicts(tmp_path):
    archive_path = tmp_path / "bundle.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("existing.rom", b"new")
        archive.writestr("new.rom", b"new")
    destination = tmp_path / "existing.rom"
    destination.write_bytes(b"existing")

    result = run_action(
        tmp_path,
        "unzip",
        {"destination": "root", "delete_archive_after_extract": True},
    )

    assert result["completed"]
    assert result["conflicts"]
    assert result["deleted_archives"] == []
    assert archive_path.exists()
    assert destination.read_bytes() == b"existing"
    assert (tmp_path / "new.rom").read_bytes() == b"new"


def test_unzip_keeps_archive_when_extraction_fails(tmp_path, monkeypatch):
    archive_path = tmp_path / "bundle.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("Game.rom", b"game")

    def fail_extraction(*args, **kwargs):
        raise zipfile.BadZipFile("Invalid member data")

    monkeypatch.setattr(operations, "_copy_archive_member", fail_extraction)

    result = run_action(
        tmp_path,
        "unzip",
        {"destination": "root", "delete_archive_after_extract": True},
    )

    assert not result["completed"]
    assert result["failed"]
    assert result["deleted_archives"] == []
    assert archive_path.exists()


def test_unsafe_zip_member_is_ignored(tmp_path):
    archive_path = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("../outside.rom", "not extracted")

    preview = plan_action(tmp_path, "unzip", {"destination": "root"})

    assert preview["operations"] == []
    assert preview["ignored"][0]["reason"] == "Unsafe archive path"


def test_zip_creation_verifies_archive_before_removing_sources(tmp_path):
    source = tmp_path / "game.rom"
    source.write_bytes(b"rom-data")

    result = run_action(
        tmp_path,
        "zip_files",
        {"mode": "each", "keep_originals": False},
    )

    archive_path = tmp_path / "game.zip"
    assert result["completed"]
    assert not source.exists()
    with zipfile.ZipFile(archive_path) as archive:
        assert archive.read("game.rom") == b"rom-data"


def test_zip_creation_removes_empty_source_folders_after_deleting_originals(tmp_path):
    game = tmp_path / "Game"
    first_disc = game / "Disc 1"
    second_disc = game / "Disc 2"
    first_disc.mkdir(parents=True)
    second_disc.mkdir()
    (first_disc / "game.d64").write_bytes(b"disc 1")
    (second_disc / "game.d64").write_bytes(b"disc 2")

    result = run_action(
        tmp_path,
        "zip_files",
        {"mode": "each", "keep_originals": False},
    )

    assert result["completed"]
    assert not game.exists()
    assert result["removed_folders"] == [
        "Game/Disc 1",
        "Game/Disc 2",
        "Game",
    ]
    with zipfile.ZipFile(tmp_path / "Game.zip") as archive:
        assert set(archive.namelist()) == {
            "Disc 1/game.d64",
            "Disc 2/game.d64",
        }


def test_comma_in_filename_is_preserved_in_zip_and_playlist(tmp_path):
    source = tmp_path / "game, disc 1.chd"
    source.write_bytes(b"rom-data")
    game = tmp_path / "Collection"
    game.mkdir()
    playlist_source = game / "game, disc 1.chd"
    playlist_source.write_bytes(b"rom-data")

    zip_result = run_action(tmp_path, "zip_files", {"mode": "group", "keep_originals": True})
    playlist_result = run_action(
        tmp_path, "create_m3u", {"extension": ".chd", "multiple_only": False}
    )

    assert zip_result["completed"]
    with zipfile.ZipFile(tmp_path / "collection.zip") as archive:
        assert archive.namelist() == [
            "Collection/game, disc 1.chd",
            source.name,
        ]
    assert playlist_result["completed"]
    assert (game / "Collection.m3u").read_text(encoding="utf-8") == "game, disc 1.chd\n"


def test_global_exclusions_apply_to_preview_and_actions(tmp_path):
    excluded_cache = tmp_path / "cache"
    excluded_cache.mkdir()
    (excluded_cache / "cached.chd").touch()
    game = tmp_path / "Game"
    private = game / "private"
    private.mkdir(parents=True)
    (private / "secret.chd").touch()
    (game / "Disc 1.chd").touch()
    (game / "Disc 2.chd").touch()
    (tmp_path / "backup.tmp").touch()
    (tmp_path / "keep.iso").touch()
    patterns = ["cache", "*.tmp", "**/private/**", "Game/Disc 2.chd"]

    preview = preview_folder(tmp_path, patterns)
    zip_plan = plan_action(
        tmp_path, "zip_files", {"mode": "group"}, excluded_patterns=patterns
    )
    flatten_plan = plan_action(
        tmp_path, "flatten_subfolders", excluded_patterns=patterns
    )
    playlist_plan = plan_action(
        tmp_path,
        "create_m3u",
        {"extension": ".chd", "multiple_only": True},
        excluded_patterns=patterns,
    )

    assert [entry["name"] for entry in preview["entries"]] == ["Game", "keep.iso"]
    assert preview["extensions"] == {".chd": 1, ".iso": 1}
    assert zip_plan["operations"][0]["source"] == "Game/Disc 1.chd, keep.iso"
    assert [item["source"] for item in zip_plan["ignored"]] == [
        "backup.tmp",
        "Game/Disc 2.chd",
    ]
    assert [item["source"] for item in flatten_plan["operations"]] == [
        str(Path("Game") / "Disc 1.chd")
    ]
    assert playlist_plan["generated"] == []
    assert playlist_plan["ignored"][0]["reason"] == "Only one matching file"


def test_unzip_exclusions_skip_archives_and_members(tmp_path):
    archive_path = tmp_path / "bundle.zip"
    with zipfile.ZipFile(archive_path, "w") as archive:
        archive.writestr("keep.rom", b"keep")
        archive.writestr("cache/drop.rom", b"drop")

    preview = plan_action(
        tmp_path,
        "unzip",
        {"destination": "root"},
        excluded_patterns=["cache/**"],
    )

    assert [item["source"] for item in preview["operations"]] == ["bundle.zip:keep.rom"]
    assert preview["ignored"][0]["reason"] == "Excluded by scan pattern"

    (tmp_path / "ignored.zip").touch()
    excluded_archive = plan_action(
        tmp_path,
        "unzip",
        {"destination": "root"},
        excluded_patterns=["ignored.zip"],
    )
    assert [item["source"] for item in excluded_archive["ignored"]] == ["ignored.zip"]


def test_cancelled_run_leaves_sources_and_outputs_unchanged(tmp_path):
    source = tmp_path / "game.rom"
    source.write_bytes(b"rom-data")
    cancellation_event = threading.Event()
    cancellation_event.set()

    with pytest.raises(OperationCancelled):
        run_action(
            tmp_path,
            "zip_files",
            {"mode": "each", "keep_originals": False},
            cancellation_event=cancellation_event,
        )

    assert source.read_bytes() == b"rom-data"
    assert not (tmp_path / "game.zip").exists()
    assert not list(tmp_path.glob(".romforge-*.tmp"))


def test_cancelled_archive_write_preserves_existing_output_and_removes_temporary_file(
    tmp_path, monkeypatch
):
    source = tmp_path / "game.rom"
    source.write_bytes(b"rom-data")
    destination = tmp_path / "game.zip"
    destination.write_bytes(b"existing archive")

    def cancel_during_write(root, source_names, temporary_path, cancellation_event):
        temporary_path.write_bytes(b"partial archive")
        cancellation_event.set()
        raise OperationCancelled()

    monkeypatch.setattr(operations, "_write_archive", cancel_during_write)

    with pytest.raises(OperationCancelled):
        run_action(
            tmp_path,
            "zip_files",
            {"mode": "each", "keep_originals": False},
            conflict_policy="overwrite",
            cancellation_event=threading.Event(),
        )

    assert destination.read_bytes() == b"existing archive"
    assert source.read_bytes() == b"rom-data"
    assert not list(tmp_path.glob(".romforge-*.tmp"))
