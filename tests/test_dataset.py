import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile

from dasta_pdf_inspection import build_dataset, score_predictions, verify_dataset


class DatasetTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        cls.path = Path(tmp.name) / "data"
        cls.results = build_dataset(cls.path)
        cls.predictions = Path(tmp.name) / "answers.jsonl"
        cls.manifest = cls.path / "cases.jsonl"

    def test_archive(self):
        self.assertTrue((self.path / "README.md").read_text(encoding="utf-8").startswith("---"))
        with ZipFile(self.path / "pdfs.zip") as archive:
            self.assertEqual(len(archive.namelist()), 1000)
            self.assertIsNone(archive.testzip())
        unique = {json.loads(line)["sha256"] for line in self.manifest.read_text().splitlines()}
        self.assertEqual(len(unique), 1000)

    def test_metrics_and_verification(self):
        self.assertEqual(verify_dataset(self.path), self.results)
        self.assertEqual(self.results["pages"], 1500)
        self.assertEqual(self.results["same_page_text_across_all_16"], 60)
        self.assertEqual(self.results["status_text_extracted"], 1000)
        self.assertEqual(self.results["notes_only_after_page_1"], 240)
        self.assertEqual(self.results["low_contrast_only_after_page_1"], 240)
        self.assertEqual(self.results["reference_inspection"]["exact_matches"], 1000)
        for values in self.results["reference_inspection"]["by_feature"].values():
            self.assertEqual(values["tp"], 480)
            self.assertEqual(values["tn"], 520)

    def test_changed_pdf_is_rejected(self):
        with TemporaryDirectory() as tmp:
            with ZipFile(self.path / "pdfs.zip") as original, ZipFile(Path(tmp) / "pdfs.zip", "w") as other:
                for name in original.namelist():
                    data = original.read(name)
                    if name == "PI-0001.pdf":
                        data = data.replace(b"Helvetica", b"Courier  ", 1)
                    other.writestr(name, data)
            with self.assertRaisesRegex(ValueError, "PI-0001"):
                verify_dataset(tmp)

    def test_build_refuses_existing_path(self):
        with self.assertRaises(FileExistsError):
            build_dataset(self.path)

    def _answers(self):
        return [json.loads(line) for line in self.manifest.read_text().splitlines()]

    def _score(self, rows):
        self.predictions.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        return score_predictions(self.path, self.predictions)

    def test_unknowns_and_mismatches(self):
        rows = self._answers()
        rows[0]["observed"] = {"author": None, "note": False, "attachment": True, "low_contrast": True}
        score = self._score(reversed(rows))
        self.assertEqual(score["exact_matches"], 999)
        self.assertEqual(score["by_feature"]["author"]["unknown_positive"], 1)
        self.assertEqual(score["by_feature"]["note"]["fn"], 1)
        self.assertEqual(score["by_feature"]["attachment"]["fp"], 1)

    def test_duplicate_missing_and_integer_flags_rejected(self):
        rows = self._answers()
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            self._score(rows + [rows[0]])
        with self.assertRaisesRegex(ValueError, "exactly one"):
            self._score(rows[:-1])
        rows[0]["observed"]["author"] = 1
        with self.assertRaisesRegex(ValueError, "booleans"):
            self._score(rows)


if __name__ == "__main__":
    unittest.main()
