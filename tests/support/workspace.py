"""Temporary folders for tests. All data is invented."""

from pathlib import Path
from tempfile import TemporaryDirectory


class Workspace:
    def __enter__(self):
        self._temp = TemporaryDirectory()
        self.root = Path(self._temp.name)
        return self

    def __exit__(self, exc_type, exc, traceback):
        self._temp.cleanup()

    def path(self, rel):
        return self.root / rel

    def write(self, rel, text):
        path = self.path(rel)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, rel):
        return self.path(rel).read_text(encoding="utf-8")

    def tree(self):
        return sorted(path.relative_to(self.root).as_posix()
                      for path in self.root.rglob("*") if path.is_file())
