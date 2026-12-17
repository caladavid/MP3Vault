import os

import pytest

from core import jsruntime


def _install(folder):
    folder.mkdir(parents=True, exist_ok=True)
    (folder / jsruntime.DENO_EXE).write_bytes(b"")
    return str(folder)


def test_finds_deno_in_absolute_path_entry(tmp_path):
    folder = _install(tmp_path / "deno")
    assert jsruntime.find_deno(os.pathsep.join([str(tmp_path / "empty"), folder])) == os.path.join(folder, jsruntime.DENO_EXE)


@pytest.mark.parametrize("entry", ["", ".", "deno"])
def test_relative_entries_are_ignored(tmp_path, monkeypatch, entry):
    # A deno.exe planted in the current folder must not be picked up through a relative entry
    monkeypatch.chdir(tmp_path)
    _install(tmp_path)
    _install(tmp_path / "deno")
    assert jsruntime.find_deno(entry) is None


def test_option_passes_absolute_path(tmp_path, monkeypatch):
    folder = _install(tmp_path / "deno")
    monkeypatch.setenv("PATH", folder)
    assert jsruntime.js_runtimes_option() == {'deno': {'path': os.path.join(folder, jsruntime.DENO_EXE)}}


def test_option_without_deno_disables_runtime_lookup(tmp_path, monkeypatch):
    # {} and not {'deno': {}}: the latter makes yt-dlp search the .exe and current folders by name
    monkeypatch.setenv("PATH", str(tmp_path))
    assert jsruntime.js_runtimes_option() == {}
