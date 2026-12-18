"""Check the opt-in depth build without touching the live SDK or game."""
from pathlib import Path
import runpy
import subprocess

import pytest

ROOT = Path(__file__).resolve().parents[2]
tool = runpy.run_path(str(ROOT / "tools/depth/build.py"))
SOURCE = tool["SOURCE"]


@pytest.fixture
def cache(tmp_path):
    source = ROOT / "thirdparty/rexglue-sdk" / SOURCE
    if not source.is_file():
        pytest.skip("SDK submodule unavailable")
    path = tmp_path / "thirdparty/rexglue-sdk" / SOURCE
    path.parent.mkdir(parents=True)
    path.write_bytes(source.read_text(encoding="utf-8").replace("\n", "\r\n").encode())
    return path


@pytest.mark.parametrize("fail", [False, True])
def test_isolated_build_restores_stock_even_on_error(tmp_path, cache, monkeypatch, fail):
    original = cache.read_bytes()
    tree = tmp_path / "out/build/runtime-sdk"
    tree.mkdir(parents=True)
    (tree / "CMakeCache.txt").touch()
    dll = tmp_path / "thirdparty/rexglue-sdk/out/win-amd64/rexgpu-xenos.dll"
    dll.parent.mkdir(parents=True)
    builds = []

    def compile_target(command, *, cwd, check):
        assert check and cwd == tmp_path and "rexgpu-xenos" in command
        data = cache.read_bytes()
        builds.append(data)
        if fail and len(builds) == 1:
            raise subprocess.CalledProcessError(1, command)
        dll.write_bytes(data)

    monkeypatch.setattr(subprocess, "run", compile_target)
    if fail:
        with pytest.raises(subprocess.CalledProcessError):
            tool["build"](tmp_path)
        assert not (tmp_path / "out/depth/rexgpu-xenos.dll").exists()
    else:
        output = tool["build"](tmp_path)
        assert output.read_bytes() == builds[0]
    assert len(builds) == 2 and builds[0] != original
    assert builds[1] == original == cache.read_bytes() == dll.read_bytes()


def test_modified_sdk_is_untouched(tmp_path):
    path = tmp_path / SOURCE
    path.parent.mkdir(parents=True)
    path.write_bytes(b"local changes")
    with pytest.raises(ValueError):
        with tool["overlay"](tmp_path):
            pytest.fail("modified source accepted")
    assert path.read_bytes() == b"local changes"


def test_concurrent_edit_is_preserved(tmp_path, cache):
    with pytest.raises(RuntimeError, match="concurrent edit"):
        with tool["overlay"](tmp_path / "thirdparty/rexglue-sdk"):
            cache.write_bytes(b"work in progress")
    assert cache.read_bytes() == b"work in progress"
