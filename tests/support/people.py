"""Read person fixtures by file name. All data is invented."""

from pathlib import Path

PEOPLE = Path(__file__).resolve().parents[1] / "fixtures" / "people"


def load_person(name):
    return {path.name: path.read_text(encoding="utf-8")
            for path in sorted((PEOPLE / name).iterdir()) if path.is_file()}
