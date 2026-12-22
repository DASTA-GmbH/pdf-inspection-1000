"""Local command line entry point."""

import argparse
import json
import sys
from zipfile import BadZipFile

from pypdf.errors import PyPdfError

from . import __version__, build_dataset, inspect_pdf, score_predictions, verify_dataset


def main(argv=None):
    parser = argparse.ArgumentParser(description="Review trusted synthetic exercise PDFs locally.")
    parser.add_argument("--version", action="version", version=__version__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name, help_text, callback in (
        ("build", "Create the 1,000-case dataset in a new directory", build_dataset),
        ("verify", "Check the archive, measured flags and saved results", verify_dataset),
        ("inspect", "Inspect a single exercise PDF", inspect_pdf),
        ("score", "Compare predictions with the fixed design", score_predictions),
    ):
        command = commands.add_parser(name, help=help_text)
        command.add_argument("path", metavar="PDF" if name == "inspect" else "DIRECTORY")
        if name == "score":
            command.add_argument("predictions", metavar="PREDICTIONS.jsonl")
        command.set_defaults(callback=callback)
    args = parser.parse_args(argv)
    try:
        extra = [args.predictions] if args.command == "score" else []
        result = args.callback(args.path, *extra)
    except (OSError, ValueError, TypeError, KeyError, BadZipFile, PyPdfError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0
