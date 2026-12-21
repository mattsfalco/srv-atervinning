"""Print the notes of a version from CHANGELOG.md, for its release on GitHub.

Run with: python script/release_notes.py 2.2.0
"""

from __future__ import annotations

from pathlib import Path
import re
import sys

CHANGELOG = Path(__file__).parent.parent / "CHANGELOG.md"


def release_notes(changelog: str, version: str) -> str:
    """Return the text below the heading of a version, up to the next one."""
    match = re.search(
        rf"^## {re.escape(version)}[ \t]*\n(.*?)(?=^## |\Z)",
        changelog,
        re.MULTILINE | re.DOTALL,
    )
    if match is None or not (notes := match.group(1).strip()):
        raise ValueError(f"CHANGELOG.md says nothing about {version}")
    return notes


if __name__ == "__main__":
    try:
        print(release_notes(CHANGELOG.read_text(encoding="utf-8"), sys.argv[1]))
    except ValueError as err:
        sys.exit(str(err))
