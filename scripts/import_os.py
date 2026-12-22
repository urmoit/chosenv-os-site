#!/usr/bin/env python3
"""Import what the website reads from the CHOSENV OS repository.

The documentation pages, the design tokens and the changelog are written next to
the code they describe, in the OS repository, and stay owned there. This script
copies them, as committed at the OS checkout's HEAD, into this repository, and
records the facts the site computes from the OS tree in ``os/manifest.json``:

* ``commit`` / ``date``: the OS commit the import was taken from
* ``files``: every tracked OS path (docs links are checked against it and become
  GitHub links into the OS repository)
* ``anchors``: heading ids of every tracked Markdown file outside docs/, so a
  docs link to ``CLAUDE.md#build`` is checked without a copy of CLAUDE.md
* ``todos`` / ``progress``: roadmap file titles and Implementation Order counts
  (the coverage page and the landing page's feature cards)
* ``stats``: the ``stat_*`` numbers the landing page shows
* ``os/todo/``: the todo tree in full, for the site's todo pages
* ``dates``: when each docs page last changed in the OS history ("Last updated")

The numbers are computed by the OS repository's own ``scripts/site/build.py``,
imported by path, so the website can never apply a different rule than the OS
tree does. Everything under ``docs/`` and ``os/`` is replaced on every import:
edit those files in the OS repository, never here.

With ``--worktree`` the changelog, todo files, docs and line count come from the
OS folder as it is on disk, for work that is finished there but not committed yet.

Usage:  python scripts/import_os.py --os ../impossible-os-main [--worktree]
"""
from __future__ import annotations

import argparse
import datetime
import importlib.util
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

SITE = Path(__file__).resolve().parents[1]
GIT_TIMEOUT = 300


def git(os_root: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=os_root, check=True, capture_output=True,
                          timeout=GIT_TIMEOUT).stdout.decode("utf-8")


def load_os_builder(os_root: Path):
    path = os_root / "scripts" / "site" / "build.py"
    if not path.is_file():
        raise SystemExit(f"{os_root}: not a CHOSENV OS checkout (no scripts/site/build.py)")
    spec = importlib.util.spec_from_file_location("chosenv_os_site_build", path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


# A home folder in a path names a person, not the project; the site shows a stand-in.
HOME_RE = re.compile(r"(/home/|-home-|C:\\{1,2}Users\\{1,2})(?!(?:user|end|default|runner|admin|public|ref)\b)[A-Za-z0-9._]+", re.I)


def copy_todo(src: Path, dest: Path) -> int:
    """Every Markdown file of todo/, for the site's todo pages."""
    shutil.rmtree(dest, ignore_errors=True)
    n = 0
    for f in sorted(src.rglob("*.md")):
        to = dest / f.relative_to(src)
        to.parent.mkdir(parents=True, exist_ok=True)
        text = f.read_text(encoding="utf-8", errors="replace").replace("\0", "")
        to.write_text(HOME_RE.sub(r"\1user", text), encoding="utf-8", newline="\n")
        n += 1
    return n


def overlay_worktree(os_root: Path, snap: Path) -> int:
    """Put the OS folder's uncommitted text over the committed snapshot."""
    paths = ("CHANGELOG.md", "COUNT.md", "docs", "todo")
    names = git(os_root, "diff", "--name-only", "--no-renames", "-z", "HEAD", "--", *paths)
    names += git(os_root, "ls-files", "-z", "--others", "--exclude-standard", "--", *paths)
    changed = sorted({n for n in names.split("\0") if n})
    for name in changed:
        src, dest = os_root / name, snap / name
        if not src.is_file():
            dest.unlink(missing_ok=True)
            continue
        dest.parent.mkdir(parents=True, exist_ok=True)
        data = src.read_bytes()
        dest.write_bytes(data if b"\0" in data else data.replace(b"\r\n", b"\n"))
    return len(changed)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--os", type=Path, required=True, help="path to a full-history CHOSENV OS checkout")
    ap.add_argument("--ref", default="HEAD", help="OS commit to import (default HEAD)")
    ap.add_argument("--worktree", action="store_true",
                    help="take the changelog, todo, docs and line count from the folder on disk, uncommitted changes included")
    args = ap.parse_args()
    if args.worktree and args.ref != "HEAD":
        ap.error("--worktree goes with the checked-out HEAD, not with --ref")
    os_root = args.os.resolve()
    if git(os_root, "rev-parse", "--is-shallow-repository").strip() == "true":
        raise SystemExit("the OS checkout is shallow: page dates need its full history (fetch-depth: 0)")
    commit = git(os_root, "rev-parse", "--verify", f"{args.ref}^{{commit}}").strip()
    date = git(os_root, "show", "-s", "--format=%cs", commit).strip()

    ob = load_os_builder(os_root)
    snap = ob.snapshot(commit)          # every input exactly as committed, never the OS working tree
    try:
        if args.worktree:
            print(f"{overlay_worktree(os_root, snap)} uncommitted files taken from {os_root.name}")
            date = datetime.date.today().isoformat()
        files, _ = ob.fileset()
        todos = ob.todo_files()
        manifest = {
            "_comment": "Generated by scripts/import_os.py from the CHOSENV OS repository; do not edit.",
            "commit": commit,
            "date": date,
            "stats": ob.load_stats(),
            "todos": {t: ob.todo_title(t) for t in todos},
            "progress": {t: list(ob.roadmap_progress([t])) for t in todos},
            "dates": {k: v for k, v in (ob.last_updated() or {}).items() if k.startswith("docs/")},
            "anchors": {f: sorted(ob.markdown_anchors(f)) for f in sorted(files)
                        if f.endswith(".md") and not f.startswith("docs/") and (snap / f).is_file()},
            "files": sorted(files),
        }
        # Replace the imported trees whole, so a page deleted in the OS repo leaves here too.
        for name in ("docs",):
            shutil.rmtree(SITE / name, ignore_errors=True)
            shutil.copytree(snap / name, SITE / name)
        shutil.copyfile(snap / "CHANGELOG.md", SITE / "os" / "CHANGELOG.md")
        copied = copy_todo(snap / "todo", SITE / "os" / "todo")
    finally:
        shutil.rmtree(snap, ignore_errors=True)
    (SITE / "os").mkdir(exist_ok=True)
    (SITE / "os" / "manifest.json").write_text(json.dumps(manifest, indent=1, sort_keys=True) + "\n",
                                               encoding="utf-8", newline="\n")
    print(f"imported CHOSENV OS {commit[:12]} ({date}): {len(manifest['files'])} files, "
          f"{sum(1 for _ in (SITE / 'docs').rglob('*.md'))} docs pages, {len(todos)} roadmap files, "
          f"{copied} todo pages")
    return 0


if __name__ == "__main__":
    sys.exit(main())
