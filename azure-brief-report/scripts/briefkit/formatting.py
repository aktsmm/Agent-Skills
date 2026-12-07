"""Percentage formatting."""

from __future__ import annotations


def percentage(current: float, previous: float) -> str:
    if previous == 0:
        return "-"
    return f"{(current - previous) / previous * 100:+.1f}%"
