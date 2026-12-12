#!/usr/bin/env python3
"""Render Helm matrix scenarios and verify or update normalized manifest snapshots."""

import argparse
import difflib
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MATRIX_DIR = ROOT / "tests" / "matrix"
SNAPSHOT_DIR = ROOT / "tests" / "snapshots"

CHART_LABEL_RE = re.compile(r"^(\s*helm\.sh/chart:\s*)sglang-.+$", re.MULTILINE)
APP_VERSION_RE = re.compile(
    r'^(\s*app\.kubernetes\.io/version:\s*)(?:"[^"]*"|\S+)$', re.MULTILINE
)


def normalize_manifests(raw: str) -> str:
    """Normalize line endings, trailing whitespace, and volatile chart version labels."""
    text = raw.replace("\r\n", "\n")
    text = CHART_LABEL_RE.sub(r"\1sglang-CHART_VERSION", text)
    text = APP_VERSION_RE.sub(r'\1"APP_VERSION"', text)
    lines = [line.rstrip() for line in text.split("\n")]
    return "\n".join(lines).strip() + "\n"


def render_scenario(values_file: Path) -> str:
    """Render the Helm chart for a single matrix values file."""
    cmd = [
        "helm",
        "template",
        "sglang",
        str(ROOT),
        "--namespace",
        "sglang",
        "-f",
        str(values_file),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise RuntimeError(
            f"helm template failed for {values_file.name}:\n{result.stderr}"
        )
    return normalize_manifests(result.stdout)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "mode",
        choices=["check", "update"],
        nargs="?",
        default="check",
        help="check (default, fails on diff) or update (regenerates snapshots)",
    )
    args = parser.parse_args()

    matrix_files = sorted(MATRIX_DIR.glob("*.yaml"))
    if not matrix_files:
        print(f"No matrix files found in {MATRIX_DIR}", file=sys.stderr)
        return 1

    SNAPSHOT_DIR.mkdir(parents=True, exist_ok=True)
    failures = 0

    for values_file in matrix_files:
        snapshot_file = SNAPSHOT_DIR / values_file.name
        rendered = render_scenario(values_file)

        if args.mode == "update":
            snapshot_file.write_text(rendered, encoding="utf-8", newline="\n")
            print(f"UPDATED  {snapshot_file.relative_to(ROOT)}")
            continue

        if not snapshot_file.exists():
            print(
                f"MISSING  {snapshot_file.relative_to(ROOT)} "
                "(run `python scripts/snapshot_test.py update` locally)",
                file=sys.stderr,
            )
            failures += 1
            continue

        expected = snapshot_file.read_text(encoding="utf-8").replace("\r\n", "\n")
        if rendered != expected:
            diff = difflib.unified_diff(
                expected.splitlines(keepends=True),
                rendered.splitlines(keepends=True),
                fromfile=f"expected/{snapshot_file.name}",
                tofile=f"rendered/{snapshot_file.name}",
            )
            print(f"DIFF     {snapshot_file.relative_to(ROOT)}", file=sys.stderr)
            sys.stderr.writelines(diff)
            failures += 1
        else:
            print(f"OK       {snapshot_file.relative_to(ROOT)}")

    if args.mode == "check":
        expected_names = {f.name for f in matrix_files}
        for existing in sorted(SNAPSHOT_DIR.glob("*.yaml")):
            if existing.name not in expected_names:
                print(
                    f"ORPHANED {existing.relative_to(ROOT)} (no matching matrix file)",
                    file=sys.stderr,
                )
                failures += 1

    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
