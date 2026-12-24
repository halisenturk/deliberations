"""The model must not guess. What it does not know, it marks, and the app makes the marks impossible to miss.

The instructions given to the model contain two rules (translated from French):

    - Any necessary information that was not provided (date, name, amount, number) must appear as
      [À COMPLÉTER : description]. Do not guess it.
    - Only cite an article of law if you are sure of its reference. Otherwise cite the code without a number,
      or insert [À VÉRIFIER : ...]. Never invent a text, a date or an amount.

This module finds the marks in a finished draft, so that the interface can highlight them (yellow: to complete,
red: to verify) and list what is still open.
"""
import re
from typing import NamedTuple

MARK = re.compile(r"\[\s*(À COMPLÉTER|À VÉRIFIER)\s*:?\s*([^\]]*)\]", re.IGNORECASE)


class OpenPoint(NamedTuple):
    kind: str        # "complete" or "verify"
    note: str
    start: int
    end: int


def open_points(draft: str) -> list[OpenPoint]:
    return [OpenPoint("complete" if m[1].upper() == "À COMPLÉTER" else "verify", m[2].strip(), m.start(), m.end())
            for m in MARK.finditer(draft)]


def ready_to_sign(draft: str) -> bool:
    return not open_points(draft)
