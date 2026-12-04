import shutil
import tempfile
import unittest
from pathlib import Path

from server import ArchiModel, DEFAULT_MODEL


class ArchiConnectorTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.model_path = Path(self.temp_dir.name) / "model.archimate"
        shutil.copy2(DEFAULT_MODEL, self.model_path)
        self.model = ArchiModel(self.model_path)
        first = next(element for element in self.model.list_elements() if element["id"] and element["name"])
        self.element_id = first["id"]
        self.element_name = first["name"]

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_summary_and_validation(self):
        summary = self.model.summary()
        self.assertGreater(summary["counts"]["concepts"], 0)
        self.assertGreater(summary["counts"]["views"], 0)
        self.assertTrue(self.model.validate()["valid"])

    def test_find_known_element(self):
        matches = self.model.find(self.element_name)
        self.assertTrue(any(match["id"] == self.element_id for match in matches))

    def test_update_dry_run_does_not_write(self):
        before = self.model_path.read_bytes()
        result = self.model.update_element(
            self.element_id,
            documentation="Temporary test text",
            dry_run=True,
        )
        self.assertTrue(result["dry_run"])
        self.assertEqual(before, self.model_path.read_bytes())

    def test_update_copy_is_valid(self):
        result = self.model.update_element(
            self.element_id,
            name=self.element_name + " Test",
            expected_name=self.element_name,
            dry_run=False,
        )
        self.assertFalse(result["dry_run"])
        self.assertTrue(self.model.validate()["valid"])
        self.assertTrue(self.model.find(self.element_name + " Test"))


if __name__ == "__main__":
    unittest.main()
