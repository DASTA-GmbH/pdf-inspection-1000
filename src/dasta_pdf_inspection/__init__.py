"""Controlled PDF exercises for document review."""

from .inspect import inspect_pdf
from .dataset import build_dataset, verify_dataset, score_predictions

__all__ = ["inspect_pdf", "build_dataset", "verify_dataset", "score_predictions"]
__version__ = "0.1.0"
