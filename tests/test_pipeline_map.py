"""Check the pipeline map against the test modules. All test data is invented."""

import json
from pathlib import Path
import unittest

HERE = Path(__file__).resolve().parent
MAP = HERE / "pipelines.json"


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate key in tests/pipelines.json: " + key)
        result[key] = value
    return result


class PipelineMap(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(MAP.read_text(encoding="utf-8"), object_pairs_hook=unique_object)

    def test_structure(self):
        self.assertTrue(isinstance(self.data, dict) and set(self.data) == {"pipelines", "modules"},
                        "tests/pipelines.json needs exactly pipelines and modules")
        for section in self.data.values():
            self.assertTrue(isinstance(section, dict), "tests/pipelines.json needs two objects")

    def test_modules_match_disk(self):
        disk = {path.stem for path in HERE.glob("test_*.py") if path.is_file()}
        listed = set(self.data["modules"])
        for name in sorted(disk ^ listed):
            with self.subTest(file=name + ".py"):
                self.fail("tests/pipelines.json disagrees with the test directory")

    def test_pipeline_names(self):
        for name, entry in self.data["modules"].items():
            with self.subTest(file=name + ".py"):
                self.assertTrue(entry.get("pipeline") in self.data["pipelines"],
                                "unknown pipeline in tests/pipelines.json")


if __name__ == "__main__":
    unittest.main()
