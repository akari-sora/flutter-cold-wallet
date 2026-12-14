#!/usr/bin/env python3
"""Regenerate or check CONTENTS.sha256 for this Git tree.

CONTENTS.sha256 lists the SHA-256 of every file in the public tree except
itself (see PUBLICATION.md, "File manifests"). Run this after changing, adding
or removing any tracked file:

    python3 tools/update_contents_manifest.py          # rewrite the manifest
    python3 tools/update_contents_manifest.py --check  # exit 1 if it is stale

The file list comes from Git (tracked files plus new files that are not
ignored), so build output under target/ and other ignored paths never enter
the manifest. SOURCE-ARCHIVE-CONTENTS.sha256 and PROVENANCE/ describe the
original source archive and are never rewritten by this tool.
"""
from __future__ import annotations

import argparse
import hashlib
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = "CONTENTS.sha256"


def listed_files() -> list[Path]:
    out = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    ).stdout
    names = {name.decode("utf-8") for name in out.split(b"\0") if name}
    names.discard(MANIFEST)
    # Same order as the original generator: pathlib ordering, component by component.
    return sorted(Path(name) for name in names if (ROOT / name).is_file())


def manifest_text() -> str:
    rows = []
    for rel in listed_files():
        digest = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        rows.append(f"{digest}  {rel.as_posix()}")
    return "\n".join(rows) + "\n"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="only compare; do not write")
    args = parser.parse_args()

    wanted = manifest_text()
    path = ROOT / MANIFEST
    current = path.read_bytes().decode("utf-8") if path.is_file() else ""
    if args.check:
        if current == wanted:
            print(f"{MANIFEST} matches the tree ({len(wanted.splitlines())} files)")
            return 0
        old = dict(reversed(line.split("  ", 1)) for line in current.splitlines() if "  " in line)
        new = dict(reversed(line.split("  ", 1)) for line in wanted.splitlines())
        for name in sorted(set(old) | set(new)):
            if old.get(name) != new.get(name):
                state = "missing from manifest" if name not in old else "not in tree" if name not in new else "changed"
                print(f"{state}: {name}", file=sys.stderr)
        print(f"{MANIFEST} is stale; run tools/update_contents_manifest.py", file=sys.stderr)
        return 1
    path.write_bytes(wanted.encode("utf-8"))
    print(f"wrote {MANIFEST} ({len(wanted.splitlines())} files)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
