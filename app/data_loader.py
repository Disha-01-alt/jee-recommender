"""Load and normalise the JEE 2025 cutoff workbook into typed records.

Source columns: Institute | Academic Program Name | Quota | Seat Type |
Gender | Opening Rank | Closing Rank.

Every row is enriched with:
  * institute_type  -> IIT | NIT | IIIT | GFTI
  * exam            -> "Advanced" (IITs) or "Mains" (everyone else)
  * state           -> resolved home state of the institute (NIT/GFTI quota logic)
  * branch          -> program name stripped of the trailing "(... Years, ...)"
  * degree          -> the degree blurb pulled out of the parentheses
  * categories      -> interest tags: coding / research / mba / core / circuit ...
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from functools import lru_cache
from pathlib import Path

from openpyxl import load_workbook

from .states import resolve_state

DATA_FILE = Path(__file__).resolve().parent.parent / "data" / "JEE_2025_Cutoffs.xlsx"

# ---- interest -> keyword tagging ---------------------------------------------
# A branch can carry several tags; recommendations boost rows matching the
# candidate's stated interests.
CATEGORY_KEYWORDS = {
    "coding": [
        "computer science", "artificial intelligence", "machine learning",
        "data science", "data analytics", "information technology",
        "mathematics and computing", "computing", "computer", "software",
        "computational",
    ],
    "circuit": [
        "electronics", "communication", "electrical", "vlsi", "microelectronics",
        "integrated circuit", "instrumentation",
    ],
    "core": [
        "mechanical", "civil", "chemical", "aerospace", "aeronautical",
        "metallurg", "materials", "production", "industrial", "mining",
        "ocean", "naval", "automobile", "marine", "structural",
    ],
    "research": [
        "bachelor of science", "master of science", "dual degree",
        "engineering physics", "physics", "mathematics", "chemistry",
        "biological", "biotechnology", "biomedical", "b.s.", "bs-ms",
        "integrated", "research",
    ],
    "mba": ["mba", "management", "business"],
    "interdisciplinary": [
        "interdisciplinary", "energy", "environment", "smart", "design",
        "planning", "architecture", "agricultur", "food",
    ],
}

_DEGREE_RE = re.compile(r"\(([^()]*(?:years|bachelor|master|dual|integrated)[^()]*)\)\s*$", re.I)


def classify_institute(name: str) -> str:
    n = name.lower()
    if "indian institute of technology" in n and "information" not in n:
        return "IIT"
    if "national institute of technology" in n or re.search(r"\bnit\b", n):
        return "NIT"
    if "information technology" in n or re.search(r"\biiit\b", n):
        return "IIIT"
    return "GFTI"


def split_branch(program: str) -> tuple[str, str]:
    """Return (branch, degree) by peeling the trailing parenthetical."""
    m = _DEGREE_RE.search(program)
    if m:
        degree = m.group(1).strip()
        branch = program[: m.start()].strip(" -")
        return branch, degree
    return program.strip(), ""


def tag_categories(branch: str, degree: str) -> list[str]:
    text = f"{branch} {degree}".lower()
    tags = [cat for cat, kws in CATEGORY_KEYWORDS.items()
            if any(kw in text for kw in kws)]
    return tags


@dataclass
class Option:
    institute: str
    institute_type: str          # IIT / NIT / IIIT / GFTI
    exam: str                    # "Advanced" or "Mains"
    state: str | None
    program: str                 # raw program name
    branch: str                  # cleaned branch
    degree: str                  # degree blurb
    quota: str                   # AI / HS / OS / GO / JK / LA
    seat_type: str               # OPEN (only value present in 2025 data)
    gender: str                  # Gender-Neutral / Female-only ...
    opening_rank: int
    closing_rank: int
    categories: list[str] = field(default_factory=list)

    def dict(self) -> dict:
        return asdict(self)


@lru_cache(maxsize=1)
def load_options(path: str | None = None) -> tuple[Option, ...]:
    """Parse the workbook once and cache the typed records."""
    p = Path(path) if path else DATA_FILE
    wb = load_workbook(p, read_only=True, data_only=True)
    ws = wb["Sheet1"]
    out: list[Option] = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        institute, program, quota, seat, gender, op, cl = row
        if not institute or op is None or cl is None:
            continue
        try:
            op_i, cl_i = int(op), int(cl)
        except (TypeError, ValueError):
            continue
        itype = classify_institute(institute)
        branch, degree = split_branch(program)
        out.append(
            Option(
                institute=institute.strip(),
                institute_type=itype,
                exam="Advanced" if itype == "IIT" else "Mains",
                state=resolve_state(institute),
                program=program.strip(),
                branch=branch,
                degree=degree,
                quota=(quota or "").strip(),
                seat_type=(seat or "").strip(),
                gender=(gender or "").strip(),
                opening_rank=op_i,
                closing_rank=cl_i,
                categories=tag_categories(branch, degree),
            )
        )
    wb.close()
    return tuple(out)


@lru_cache(maxsize=1)
def institute_prestige() -> dict[str, float]:
    """Data-driven prestige: lower typical closing rank => more competitive.

    We use the median closing rank of an institute's General/AI-style seats as a
    proxy and invert it into a 0..1 score for tie-breaking and guidance.
    """
    from statistics import median

    buckets: dict[str, list[int]] = {}
    for o in load_options():
        buckets.setdefault(o.institute, []).append(o.closing_rank)
    med = {inst: median(v) for inst, v in buckets.items()}
    if not med:
        return {}
    lo, hi = min(med.values()), max(med.values())
    span = (hi - lo) or 1
    # invert: smallest median closing -> 1.0
    return {inst: round(1 - (m - lo) / span, 4) for inst, m in med.items()}
