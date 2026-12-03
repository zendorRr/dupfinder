import json
import os

import pytest

from dupfinder import find_duplicates, human_size, main, wasted_bytes


def write(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)


def test_finds_identical_files_including_subfolders(tmp_path):
    write(tmp_path / "a.txt", b"hello")
    write(tmp_path / "b.txt", b"hello")
    write(tmp_path / "sub" / "c.txt", b"hello")
    write(tmp_path / "other.txt", b"world")
    groups = find_duplicates(tmp_path)
    assert len(groups) == 1
    assert len(groups[0]["paths"]) == 3
    assert groups[0]["size"] == 5


def test_same_size_different_content_is_not_a_duplicate(tmp_path):
    write(tmp_path / "a.txt", b"hello")
    write(tmp_path / "b.txt", b"world")
    assert find_duplicates(tmp_path) == []


def test_empty_files_are_ignored_by_default(tmp_path):
    write(tmp_path / "a.txt", b"")
    write(tmp_path / "b.txt", b"")
    assert find_duplicates(tmp_path) == []
    assert len(find_duplicates(tmp_path, min_size=0)) == 1


def test_min_size_filter(tmp_path):
    write(tmp_path / "a.txt", b"hello")
    write(tmp_path / "b.txt", b"hello")
    assert find_duplicates(tmp_path, min_size=100) == []


def test_groups_sorted_by_wasted_space(tmp_path):
    write(tmp_path / "small1.txt", b"aa")
    write(tmp_path / "small2.txt", b"aa")
    write(tmp_path / "big1.txt", b"b" * 1000)
    write(tmp_path / "big2.txt", b"b" * 1000)
    groups = find_duplicates(tmp_path)
    assert [g["size"] for g in groups] == [1000, 2]
    assert wasted_bytes(groups[0]) == 1000


def test_symlinks_are_skipped(tmp_path):
    write(tmp_path / "a.txt", b"hello")
    try:
        os.symlink(tmp_path / "a.txt", tmp_path / "link.txt")
    except (OSError, NotImplementedError):
        pytest.skip("symlinks not supported here")
    assert find_duplicates(tmp_path) == []


def test_human_size():
    assert human_size(0) == "0 B"
    assert human_size(1023) == "1023 B"
    assert human_size(1536) == "1.5 KB"
    assert human_size(5 * 1024 * 1024) == "5.0 MB"


def test_cli_text_and_json(tmp_path, capsys):
    write(tmp_path / "a.txt", b"hello")
    write(tmp_path / "b.txt", b"hello")
    main([str(tmp_path)])
    out = capsys.readouterr().out
    assert "2 copies" in out and "1 duplicate group(s)" in out
    main([str(tmp_path), "--json"])
    data = json.loads(capsys.readouterr().out)
    assert data[0]["size"] == 5 and len(data[0]["paths"]) == 2


def test_cli_reports_no_duplicates(tmp_path, capsys):
    write(tmp_path / "a.txt", b"hello")
    main([str(tmp_path)])
    assert "No duplicates found." in capsys.readouterr().out


def test_cli_rejects_missing_folder(tmp_path):
    with pytest.raises(SystemExit):
        main([str(tmp_path / "nope")])
