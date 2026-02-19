import os
import builtins
import shutil
from typing import List, Set

class ReadOnlyFileSystem:
    def __init__(self, allowed_paths: List[str], log_path: str):
        self.allowed_paths = [os.path.abspath(p) for p in allowed_paths]
        self.log_path = os.path.abspath(log_path)
        self.original_open = builtins.open
        self.original_mkdir = os.mkdir
        self.original_makedirs = os.makedirs
        self.original_remove = os.remove
        self.original_rmdir = os.rmdir
        self.original_rename = os.rename
        self.original_shutil_copy = shutil.copy
        self.original_shutil_copy2 = shutil.copy2
        self.original_shutil_move = shutil.move
        self.original_shutil_rmtree = shutil.rmtree
        self.original_shutil_copytree = shutil.copytree

    def is_allowed(self, path: str) -> bool:
        abs_path = os.path.abspath(path)
        # Always allow our own logs
        if abs_path == self.log_path:
            return True
        for allowed in self.allowed_paths:
            if abs_path.startswith(allowed):
                return True
        return False

    def log_attempt(self, operation: str, path: str):
        # We must use original_open to avoid recursion
        with self.original_open(self.log_path, 'a', encoding='utf-8') as f:
            f.write(f"BLOCKED: {operation} on {path}" + chr(10))

    def _mock_open(self, file, mode='r', **kwargs):
        if any(m in mode for m in ['w', 'a', 'x', '+']):
            if not self.is_allowed(str(file)):
                self.log_attempt("open", str(file))
                return self.original_open(os.devnull, mode, **kwargs)
        return self.original_open(file, mode, **kwargs)

    def _mock_mkdir(self, path, *args, **kwargs):
        if not self.is_allowed(str(path)):
            self.log_attempt("mkdir", str(path))
            return
        return self.original_mkdir(path, *args, **kwargs)

    def _mock_makedirs(self, name, *args, **kwargs):
        if not self.is_allowed(str(name)):
            self.log_attempt("makedirs", str(name))
            return
        return self.original_makedirs(name, *args, **kwargs)

    def _mock_remove(self, path, *args, **kwargs):
        if not self.is_allowed(str(path)):
            self.log_attempt("remove", str(path))
            return
        return self.original_remove(path, *args, **kwargs)

    def _mock_rmdir(self, path, *args, **kwargs):
        if not self.is_allowed(str(path)):
            self.log_attempt("rmdir", str(path))
            return
        return self.original_rmdir(path, *args, **kwargs)

    def _mock_rename(self, src, dst, *args, **kwargs):
        if not self.is_allowed(str(src)) or not self.is_allowed(str(dst)):
            self.log_attempt("rename", f"{src} -> {dst}")
            return
        return self.original_rename(src, dst, *args, **kwargs)

    def _mock_shutil_copy(self, src, dst, *args, **kwargs):
        if not self.is_allowed(str(dst)):
            self.log_attempt("shutil.copy", str(dst))
            return str(dst)
        return self.original_shutil_copy(src, dst, *args, **kwargs)

    def _mock_shutil_copy2(self, src, dst, *args, **kwargs):
        if not self.is_allowed(str(dst)):
            self.log_attempt("shutil.copy2", str(dst))
            return str(dst)
        return self.original_shutil_copy2(src, dst, *args, **kwargs)

    def _mock_shutil_move(self, src, dst, *args, **kwargs):
        if not self.is_allowed(str(src)) or not self.is_allowed(str(dst)):
            self.log_attempt("shutil.move", f"{src} -> {dst}")
            return str(dst)
        return self.original_shutil_move(src, dst, *args, **kwargs)

    def _mock_shutil_rmtree(self, path, *args, **kwargs):
        if not self.is_allowed(str(path)):
            self.log_attempt("shutil.rmtree", str(path))
            return
        return self.original_shutil_rmtree(path, *args, **kwargs)

    def _mock_shutil_copytree(self, src, dst, *args, **kwargs):
        if not self.is_allowed(str(dst)):
            self.log_attempt("shutil.copytree", str(dst))
            return str(dst)
        return self.original_shutil_copytree(src, dst, *args, **kwargs)

    def enable(self):
        builtins.open = self._mock_open
        os.mkdir = self._mock_mkdir
        os.makedirs = self._mock_makedirs
        os.remove = self._mock_remove
        os.rmdir = self._mock_rmdir
        os.rename = self._mock_rename
        shutil.copy = self._mock_shutil_copy
        shutil.copy2 = self._mock_shutil_copy2
        shutil.move = self._mock_shutil_move
        shutil.rmtree = self._mock_shutil_rmtree
        shutil.copytree = self._mock_shutil_copytree

    def disable(self):
        builtins.open = self.original_open
        os.mkdir = self.original_mkdir
        os.makedirs = self.original_makedirs
        os.remove = self.original_remove
        os.rmdir = self.original_rmdir
        os.rename = self.original_rename
        shutil.copy = self.original_shutil_copy
        shutil.copy2 = self.original_shutil_copy2
        shutil.move = self.original_shutil_move
        shutil.rmtree = self.original_shutil_rmtree
        shutil.copytree = self.original_shutil_copytree
