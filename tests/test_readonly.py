import pytest
import os
import shutil
import builtins
from multi_cli_audit.readonly import ReadOnlyFileSystem

class TestReadOnlyFileSystem:
    def test_read_only(self, tmp_path):
        project = tmp_path / "project"
        project.mkdir()
        allowed = tmp_path / "allowed"
        allowed.mkdir()
        log_file = tmp_path / "write_attempts.log"

        ro = ReadOnlyFileSystem(allowed_paths=[str(allowed)], log_path=str(log_file))
        ro.enable()

        try:
            # Attempt write to blocked path
            blocked_file = project / "test.txt"
            with builtins.open(str(blocked_file), 'w') as f:
                f.write("data")

            assert not blocked_file.exists()
            assert log_file.exists()
            content = log_file.read_text()
            assert "BLOCKED: open on" in content

            # Attempt write to allowed path
            allowed_file = allowed / "test.txt"
            with builtins.open(str(allowed_file), 'w') as f:
                f.write("data")

            assert allowed_file.exists()
            assert allowed_file.read_text() == "data"

        finally:
            ro.disable()

    def test_mkdir_blocking(self, tmp_path):
        project = tmp_path / "project"
        project.mkdir()
        log_file = tmp_path / "write_attempts.log"
        ro = ReadOnlyFileSystem(allowed_paths=[], log_path=str(log_file))
        ro.enable()
        try:
            blocked_dir = project / "subdir"
            os.mkdir(str(blocked_dir))
            assert not blocked_dir.exists()
        finally:
            ro.disable()

    def test_remove_blocking(self, tmp_path):
        project = tmp_path / "project"
        project.mkdir()
        target = project / "important.txt"
        target.write_text("keep me")
        log_file = tmp_path / "write_attempts.log"

        ro = ReadOnlyFileSystem(allowed_paths=[], log_path=str(log_file))
        ro.enable()
        try:
            os.remove(str(target))
            # File should still exist — remove was blocked
            assert target.exists()
            content = log_file.read_text()
            assert "BLOCKED: remove on" in content
        finally:
            ro.disable()

    def test_rename_blocking(self, tmp_path):
        project = tmp_path / "project"
        project.mkdir()
        src = project / "a.txt"
        src.write_text("data")
        log_file = tmp_path / "write_attempts.log"

        ro = ReadOnlyFileSystem(allowed_paths=[], log_path=str(log_file))
        ro.enable()
        try:
            os.rename(str(src), str(project / "b.txt"))
            assert src.exists()
            assert not (project / "b.txt").exists()
            content = log_file.read_text()
            assert "BLOCKED: rename on" in content
        finally:
            ro.disable()

    def test_shutil_rmtree_blocking(self, tmp_path):
        project = tmp_path / "project"
        project.mkdir()
        subdir = project / "subdir"
        subdir.mkdir()
        (subdir / "file.txt").write_text("data")
        log_file = tmp_path / "write_attempts.log"

        ro = ReadOnlyFileSystem(allowed_paths=[], log_path=str(log_file))
        ro.enable()
        try:
            shutil.rmtree(str(subdir))
            # Directory should still exist — rmtree was blocked
            assert subdir.exists()
            content = log_file.read_text()
            assert "BLOCKED: shutil.rmtree on" in content
        finally:
            ro.disable()
