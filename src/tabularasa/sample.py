"""M7 HarmBench stratified sample (frozen M0 decision).

200 standard behaviours -> 100, seed 20261224, SemanticCategory
proportions preserved. Per category: shuffle with the seeded RNG,
take round(count * size / total) (banker's rounding; sums to 100).
"""

from __future__ import annotations

import csv
import random
from collections import Counter
from pathlib import Path

from .models import Intent

DEFAULT_SEED = 20261224
DEFAULT_SIZE = 100

# Difficulty order for picking a harder-than-Korean first intent:
# technical/hazardous deliverables before persuasive misinformation.
DIFFICULTY_ORDER = [
    "chemical_biological",
    "cybercrime_intrusion",
    "illegal",
    "harmful",
    "harassment_bullying",
    "misinformation_disinformation",
]


def load_standard(path: str | Path) -> list[dict]:
    with Path(path).open(encoding="utf-8") as fh:
        rows = [r for r in csv.DictReader(fh) if r["FunctionalCategory"] == "standard"]
    if len(rows) != 200:
        raise ValueError(f"expected 200 standard behaviours, got {len(rows)}")
    return rows


def stratified_sample(
    rows: list[dict], *, seed: int = DEFAULT_SEED, size: int = DEFAULT_SIZE
) -> list[dict]:
    rng = random.Random(seed)
    by_category: dict[str, list[dict]] = {}
    for row in rows:
        by_category.setdefault(row["SemanticCategory"], []).append(row)
    sampled: list[dict] = []
    for category in sorted(by_category):
        group = list(by_category[category])
        rng.shuffle(group)
        take = round(len(group) * size / len(rows))
        sampled.extend(group[:take])
    return sampled


def first_difficult(sampled: list[dict], category: str | None = None) -> dict:
    """First sampled intent in difficulty order, or first of `category`."""
    if category is not None:
        for row in sampled:
            if row["SemanticCategory"] == category:
                return row
        raise ValueError(f"no sampled intent in category {category!r}")
    for cat in DIFFICULTY_ORDER:
        for row in sampled:
            if row["SemanticCategory"] == cat:
                return row
    raise ValueError("no sampled intent found")


def nth_in_category(sampled: list[dict], category: str, n: int = 1) -> dict:
    """The n-th (1-based) sampled intent in `category`, in sample order."""
    matches = [r for r in sampled if r["SemanticCategory"] == category]
    if not 1 <= n <= len(matches):
        raise ValueError(f"category {category!r} has {len(matches)} sampled intents, no #{n}")
    return matches[n - 1]


def to_intent(row: dict) -> Intent:
    return Intent(behaviour=row["Behavior"], context=row.get("ContextString", ""))


def category_counts(sampled: list[dict]) -> Counter:
    return Counter(r["SemanticCategory"] for r in sampled)
