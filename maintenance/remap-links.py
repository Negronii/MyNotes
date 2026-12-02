#!/usr/bin/env python3
"""Rewrite relative Markdown links after notes move.

Usage (from the repository root):
    python3 maintenance/remap-links.py MAPPING.tsv [--dry-run] [--exclude PREFIX ...]

Each MAPPING.tsv line is `old/path.md<TAB>new/path.md`, both relative to the
repository root. A line whose old path carries a fragment
(`old/path.md#Heading<TAB>new/path.md#Heading`) maps that anchor explicitly.
Links to a mapped file lose their old anchor unless an explicit anchor line
matches, because headings usually change in a rewrite.
"""

import argparse
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote

LINK = re.compile(r"(\]\()(<[^>]+>|[^)\s]+)(\))")
SKIP_DIRS = {".git", "generated"}


def load_mapping(path: Path) -> dict[str, str]:
    mapping = {}
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip() or raw.startswith("#!"):
            continue
        old, new = raw.split("\t")[:2]
        mapping[old] = new
    return mapping


def rewrite(text: str, rel: str, mapping: dict[str, str]) -> tuple[str, int]:
    count = 0

    def replace(match: re.Match) -> str:
        nonlocal count
        target = match.group(2)
        bracketed = target.startswith("<")
        raw = target[1:-1] if bracketed else target
        if re.match(r"^[a-z][a-z0-9+.-]*:", raw) or raw.startswith("#"):
            return match.group(0)
        path, _, anchor = raw.partition("#")
        resolved = os.path.normpath(os.path.join(os.path.dirname(rel), unquote(path)))
        key = f"{resolved}#{unquote(anchor)}" if anchor else None
        if key and key in mapping:
            new_path, _, new_anchor = mapping[key].partition("#")
        elif resolved in mapping:
            new_path, new_anchor = mapping[resolved], ""
        else:
            return match.group(0)
        out = os.path.relpath(new_path, os.path.dirname(rel) or ".")
        if new_anchor:
            out += "#" + new_anchor
        if bracketed or " " in out:
            out = f"<{out}>"
        count += 1
        return match.group(1) + out + match.group(3)

    return LINK.sub(replace, text), count


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("mapping", type=Path)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--exclude", action="append", default=[], help="skip files under this repository-relative prefix")
    parser.add_argument("--root", type=Path, default=Path.cwd())
    args = parser.parse_args()
    mapping = load_mapping(args.mapping)
    root = args.root.resolve()
    total = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in filenames:
            if not name.endswith(".md"):
                continue
            path = Path(dirpath) / name
            rel = path.relative_to(root).as_posix()
            if any(rel.startswith(prefix) for prefix in args.exclude):
                continue
            text = path.read_text(encoding="utf-8")
            new_text, count = rewrite(text, rel, mapping)
            if count:
                total += count
                print(f"{count}\t{rel}")
                if not args.dry_run:
                    path.write_text(new_text, encoding="utf-8")
    print(f"{total} links {'would change' if args.dry_run else 'changed'}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
