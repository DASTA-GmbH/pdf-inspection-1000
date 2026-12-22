from collections import Counter, defaultdict
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from pypdf import PdfReader

from dasta_pdf_inspection import inspect_pdf
from dasta_pdf_inspection.design import cases
from dasta_pdf_inspection.render import render_pdf

CASES = dict(cases())


def pdf(name):
    return render_pdf(CASES[name])


class InspectionTests(unittest.TestCase):
    def test_design(self):
        self.assertEqual(len(CASES), 1000)
        self.assertEqual(Counter(c.language for c in CASES.values()), {"de": 500, "en": 500})
        self.assertEqual(Counter(c.pages for c in CASES.values()), {1: 500, 2: 500})
        groups = defaultdict(set)
        for c in CASES.values():
            if not c.decoy:
                groups[c.group].add(tuple(c.expected.values()))
        self.assertEqual(len(groups), 60)
        self.assertTrue(all(len(flags) == 16 for flags in groups.values()))

    def test_two_page_example(self):
        self.assertEqual(inspect_pdf(pdf("PI-0295")), {
            "pages": 2, "note_pages": [2], "low_contrast_pages": [2], "min_ratio": 3.7401,
            "observed": {"author": True, "note": True, "attachment": True, "low_contrast": True},
        })

    def test_filename_does_not_determine_prediction(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "PI-0295.pdf"
            path.write_bytes(pdf("PI-0279"))
            self.assertFalse(any(inspect_pdf(path)["observed"].values()))

    def test_one_gray_level_changes_class(self):
        light = inspect_pdf(pdf("PI-0499"))
        dark = inspect_pdf(pdf("PI-0211"))
        self.assertTrue(light["observed"]["low_contrast"])
        self.assertFalse(dark["observed"]["low_contrast"])
        self.assertEqual((light["min_ratio"], dark["min_ratio"]), (4.4781, 4.5422))

    def test_all_16_combinations_for_one_template(self):
        selected = [c for c in CASES.values() if c.group == "B32"]
        self.assertEqual(len(selected), 16)
        for case in selected:
            self.assertEqual(inspect_pdf(render_pdf(case))["observed"], case.expected)

    def test_controls_with_empty_or_blank_author(self):
        controls = [c for c in CASES.values() if c.decoy]
        self.assertEqual(len(controls), 40)
        for case in controls:
            data = render_pdf(case)
            reader = PdfReader(BytesIO(data), strict=True)
            self.assertIn("/Author", reader.metadata)
            self.assertIn("Glossar", reader.pages[-1].extract_text())
            self.assertFalse(any(inspect_pdf(data)["observed"].values()))

    def test_unmeasured_contrast_is_unknown(self):
        # A flatness setting outside the template subset.
        data = pdf("PI-0211")
        changed = data.replace(b"0.8 w", b"0.8 i", 1)
        self.assertNotEqual(data, changed)
        report = inspect_pdf(changed)
        for value in (report["min_ratio"], report["low_contrast_pages"], report["observed"]["low_contrast"]):
            self.assertIsNone(value)

    def test_embedded_file_content(self):
        reader = PdfReader(BytesIO(pdf("PI-0295")), strict=True)
        self.assertEqual(reader.attachments["B32.txt"], [b"B32 | stock | 21\n"])


if __name__ == "__main__":
    unittest.main()
