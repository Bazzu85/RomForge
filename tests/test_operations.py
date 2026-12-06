import zipfile
from pathlib import Path

from core.operations import plan_action, preview_folder, run_action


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
        assert archive.namelist() == [source.name]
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
    assert zip_plan["operations"][0]["source"] == "keep.iso"
    assert [item["source"] for item in zip_plan["ignored"]] == ["backup.tmp"]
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
