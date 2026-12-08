"""Minimal starting point for a research Python project."""

__version__ = "0.1.0"


def summarise(values):
    """Return (mean, max) of a sequence of numbers."""
    import numpy as np

    arr = np.asarray(values, dtype=float)
    return float(arr.mean()), float(arr.max())
