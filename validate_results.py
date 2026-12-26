"""Validate the committed autosplit-sweep artifacts (stdlib only).

Checks:
- autosplit-sweep-results.csv header, row set, value ranges and internal
  consistency with the balance formula and autosplit-notes.md;
- autosplit-sweep.png is a real PNG;
- README.md exists and its relative links resolve;
- Python scripts compile; requirements are bounded.

Usage:
    python validate_results.py
"""

from __future__ import annotations

import csv
import math
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent

EXPECTED_HEADER = ["metric", "share_fast_pct", "ms_per_token", "sd_pct"]
EXPECTED_SHARES = [100, 90, 80, 70, 60, 50, 30, 0]
EXPECTED_ROWS = 16
BALANCE_TOLERANCE = 0.15  # percentage points; CSV values are rounded to 2 dp


def load_rows(csv_path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with csv_path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        header = list(reader.fieldnames or [])
        rows = [row for row in reader if any((value or "").strip() for value in row.values())]
    return header, rows


def validate() -> list[str]:
    errors: list[str] = []
    csv_path = ROOT / "autosplit-sweep-results.csv"
    notes_path = ROOT / "autosplit-notes.md"
    png_path = ROOT / "autosplit-sweep.png"
    readme_path = ROOT / "README.md"
    requirements_path = ROOT / "requirements.txt"

    for path in (csv_path, notes_path, png_path, readme_path, requirements_path):
        if not path.exists():
            errors.append(f"missing file: {path.name}")

    # --- Python sources compile -------------------------------------------------
    for path in sorted(ROOT.glob("*.py")) + sorted((ROOT / "tests").glob("*.py")):
        try:
            compile(path.read_text(encoding="utf-8"), str(path), "exec")
        except SyntaxError as exc:
            errors.append(f"{path.name}: syntax error: {exc}")

    if errors:
        return errors

    # --- requirements.txt -------------------------------------------------------
    req_lines = [
        line.strip()
        for line in requirements_path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    if not req_lines:
        errors.append("requirements.txt has no requirements")
    for line in req_lines:
        if not (">=" in line or "==" in line) or not ("<" in line or "==" in line):
            errors.append(f"requirements.txt: unbounded requirement: {line!r}")

    # --- CSV structure ----------------------------------------------------------
    header, rows = load_rows(csv_path)
    if header != EXPECTED_HEADER:
        errors.append(f"CSV header {header!r} != expected {EXPECTED_HEADER!r}")
    if len(rows) != EXPECTED_ROWS:
        errors.append(f"CSV has {len(rows)} rows, expected {EXPECTED_ROWS}")

    data: dict[str, dict[int, dict[str, float]]] = {"tg": {}, "pp": {}}
    for index, row in enumerate(rows, start=2):
        metric = (row.get("metric") or "").strip()
        if metric not in data:
            errors.append(f"CSV line {index}: unknown metric {metric!r}")
            continue
        try:
            share = int((row.get("share_fast_pct") or "").strip())
            ms = float((row.get("ms_per_token") or "").strip())
            sd = float((row.get("sd_pct") or "").strip())
        except ValueError as exc:
            errors.append(f"CSV line {index}: bad number ({exc})")
            continue
        if share in data[metric]:
            errors.append(f"CSV line {index}: duplicate {metric} share {share}")
        if not 0 <= share <= 100:
            errors.append(f"CSV line {index}: share {share} out of range")
        if not (math.isfinite(ms) and ms > 0):
            errors.append(f"CSV line {index}: ms_per_token must be > 0")
        if not (math.isfinite(sd) and sd >= 0):
            errors.append(f"CSV line {index}: sd_pct must be >= 0")
        data[metric][share] = {"ms": ms, "sd": sd}

    for metric in ("tg", "pp"):
        shares = sorted(data[metric], reverse=True)
        if shares != EXPECTED_SHARES:
            errors.append(f"{metric} shares {shares} != expected {EXPECTED_SHARES}")
            continue
        if 100 not in shares or 0 not in shares:
            errors.append(f"{metric}: missing single-node baselines 100/0")
            continue
        fast_only = data[metric][100]["ms"]
        slow_only = data[metric][0]["ms"]
        balance = slow_only / (fast_only + slow_only) * 100.0
        # "Any split is slower than the fastest single node" (autosplit-notes.md).
        for share, point in data[metric].items():
            if share not in (0, 100) and point["ms"] <= fast_only:
                errors.append(
                    f"{metric}: split {share}% ({point['ms']} ms) is not slower than fast-only ({fast_only} ms)"
                )
        if metric == "tg":
            if abs(balance - 63.4) > BALANCE_TOLERANCE:
                errors.append(f"tg balance {balance:.2f}% deviates from notes (63.4%)")
        else:
            if abs(balance - 77.8) > BALANCE_TOLERANCE:
                errors.append(f"pp balance {balance:.2f}% deviates from notes (77.8%)")

    notes = notes_path.read_text(encoding="utf-8")
    for needle in ("21.89", "37.90", "3.80", "13.29", "63.4", "77.8", "loopback", "2x"):
        if needle not in notes:
            errors.append(f"autosplit-notes.md lost expected statement/value: {needle!r}")

    # --- PNG --------------------------------------------------------------------
    png_bytes = png_path.read_bytes()
    if not png_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        errors.append("autosplit-sweep.png is not a PNG file")
    if len(png_bytes) < 10_000:
        errors.append(f"autosplit-sweep.png is suspiciously small ({len(png_bytes)} bytes)")

    # --- README ---------------------------------------------------------------
    readme = readme_path.read_text(encoding="utf-8")
    for needle in ("autosplit-sweep-results.csv", "autosplit-sweep.png", "loopback"):
        if needle not in readme:
            errors.append(f"README.md does not mention {needle!r}")
    for link in re.findall(r"!?\[[^\]]*\]\(([^)\s]+)\)", readme):
        if link.startswith(("http://", "https://", "#", "mailto:")):
            continue
        target = link.split("#", 1)[0]
        if target and not (ROOT / target).exists():
            errors.append(f"README.md broken relative link: {link}")

    return errors


def main() -> int:
    errors = validate()
    if errors:
        for error in errors:
            print(f"FAIL: {error}", file=sys.stderr)
        return 1
    print("validate_results: OK (CSV, notes, PNG, README, scripts)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
