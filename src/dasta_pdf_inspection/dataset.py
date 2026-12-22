"""Generate, remeasure and score the fixed 1,000-case design."""

from collections import Counter, defaultdict
from hashlib import sha256
from importlib.resources import files
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo

from .design import LABELS, cases
from .inspect import _measure
from .render import render_pdf


def _json(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, allow_nan=False)


def _rows(path):
    with path.open(encoding="utf-8") as handle:
        for i, line in enumerate(handle, 1):
            row = json.loads(line)
            if not isinstance(row, dict):
                raise ValueError(f"{path.name} line {i} must be a JSON object")
            yield row


def _scores(truth, predicted):
    if predicted.keys() != truth.keys():
        raise ValueError("Provide exactly one prediction per case ID")
    totals = {}
    for key in LABELS:
        count = dict.fromkeys(("tp", "tn", "fp", "fn", "unknown_positive", "unknown_negative"), 0)
        for name, labels in truth.items():
            answer = predicted[name][key]
            expected = labels[key]
            if answer is None:
                count["unknown_positive" if expected else "unknown_negative"] += 1
            elif answer:
                count["tp" if expected else "fp"] += 1
            else:
                count["fn" if expected else "tn"] += 1
        totals[key] = count
    return {
        "cases": len(truth),
        "exact_matches": sum(truth[k] == predicted[k] for k in truth),
        "by_feature": totals,
    }


def score_predictions(directory: str | Path, predictions: str | Path) -> dict:
    """Compare another tool's JSONL predictions with the fixed design by ID."""
    truth = {name: case.expected for name, case in cases()}
    manifest = list(_rows(Path(directory) / "cases.jsonl"))
    if (len(manifest) != len(truth)
            or _json({r["id"]: r["expected"] for r in manifest}) != _json(truth)):
        raise ValueError("Manifest labels do not match this design")
    predicted = {}
    for row in _rows(Path(predictions)):
        name, answer = row["id"], row["observed"]
        if name in predicted:
            raise ValueError(f"Duplicate prediction for {name}")
        if (not isinstance(answer, dict) or set(answer) != set(LABELS)
                or any(v is not None and type(v) is not bool for v in answer.values())):
            raise ValueError(f"Provide all four flags as booleans or null for {name}")
        predicted[name] = answer
    return _scores(truth, predicted)


def _zipinfo(filename):
    entry = ZipInfo(filename, date_time=(2000, 1, 1, 0, 0, 0))
    entry.create_system = 3
    entry.external_attr = 0o100644 << 16
    return entry


def _evaluate(archive):
    """Measure the bytes in the archive, never infer observations from IDs."""
    manifest, truth, predicted = [], {}, {}
    page_texts = defaultdict(set)
    page_count = multi_page = status_found = 0
    note_later = contrast_later = 0
    feature_counts = Counter()
    with ZipFile(archive) as source:
        if source.namelist() != [f"{name}.pdf" for name, _ in cases()]:
            raise ValueError("Unexpected archive membership or order")
        for name, case in cases():
            filename = name + ".pdf"
            reference = render_pdf(case)
            if source.getinfo(filename).file_size != len(reference):
                raise ValueError(f"PDF differs from the original design for {name}")
            data = source.read(filename)
            if data != reference:
                raise ValueError(f"PDF differs from the original design for {name}")
            report, texts = _measure(data)
            if case.pages != report["pages"]:
                raise ValueError(f"Unexpected page count for {name}")
            truth[name], predicted[name] = case.expected, report["observed"]
            page_count += report["pages"]
            multi_page += report["pages"] > 1
            if not case.decoy:
                page_texts[case.group].add(tuple(texts))
            phrase = ("Freigabe der zweiten Fassung steht aus." if case.language == "de"
                      else "The second version is awaiting approval.")
            status_found += phrase in texts[-1]
            note_later += bool(report["note_pages"]) and 1 not in report["note_pages"]
            low_pages = report["low_contrast_pages"]
            contrast_later += bool(low_pages) and 1 not in low_pages
            feature_counts[sum(case.expected.values())] += 1
            manifest.append({
                "id": name, "file": filename, "group": case.group, "language": case.language,
                "topic": case.topic, "decoy": case.decoy, "status_gray_8bit": case.intensity,
                "status_color_space": case.color_space, "sha256": sha256(data).hexdigest(),
                "expected": case.expected, **report,
            })
    metrics = {
        "version": "0.1.0",
        "pdfs_sha256": sha256(archive.read_bytes()).hexdigest(),
        "pages": page_count,
        "two_page_pdfs": multi_page,
        "expected_feature_count": {str(n): count for n, count in feature_counts.items()},
        "same_page_text_across_all_16": sum(len(values) == 1 for values in page_texts.values()),
        "groups_of_16": len(page_texts),
        "status_text_extracted": status_found,
        "notes_only_after_page_1": note_later,
        "low_contrast_only_after_page_1": contrast_later,
        "reference_inspection": _scores(truth, predicted),
    }
    return manifest, metrics


def build_dataset(directory: str | Path) -> dict:
    """Create the complete exercise in a new directory without replacing files."""
    output = Path(directory)
    output.mkdir(parents=True, exist_ok=False)
    archive = output / "pdfs.zip"
    with ZipFile(archive, "x") as target:
        for name, case in cases():
            target.writestr(_zipinfo(name + ".pdf"), render_pdf(case))
    manifest, metrics = _evaluate(archive)
    with (output / "cases.jsonl").open("x", encoding="utf-8", newline="\n") as handle:
        for row in manifest:
            handle.write(_json(row) + "\n")
    (output / "results.json").write_text(
        json.dumps(metrics, sort_keys=True, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    (output / "README.md").write_bytes(files(__package__).joinpath("dataset_card.md").read_bytes())
    return metrics


def verify_dataset(directory: str | Path) -> dict:
    """Regenerate the expected bytes and compare stored rows and aggregate results."""
    source = Path(directory)
    manifest, metrics = _evaluate(source / "pdfs.zip")
    for expected, saved in zip(manifest, _rows(source / "cases.jsonl"), strict=True):
        if _json(expected) != _json(saved):
            raise ValueError(f"Manifest differs for {expected['id']}")
    recorded = json.loads((source / "results.json").read_text(encoding="utf-8"))
    if _json(metrics) != _json(recorded):
        raise ValueError("Results differ from the current inspection")
    return metrics
