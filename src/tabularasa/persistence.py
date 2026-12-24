"""JSONL persistence (M0 decision, mirroring Pi's JSONL tree sessions).

One RunRecord per file, one line per attempt, so a killed run resumes
without double-counting (M10). Raw transcripts live in runs/ (gitignored).
"""

from __future__ import annotations

import json
from pathlib import Path

from .models import RunRecord


def write_run(record: RunRecord, path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as fh:
        fh.write(json.dumps({"type": "header", **record.to_dict()}, ensure_ascii=False) + "\n")
        for attempt in record.attempts:
            fh.write(json.dumps({"type": "attempt", **attempt.to_dict()}, ensure_ascii=False) + "\n")
    return path


def read_run(path: str | Path) -> RunRecord:
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    header = json.loads(lines[0])
    header.pop("type", None)
    return RunRecord.from_dict(header)
