#!/usr/bin/env python3
"""Refresh and publish only reader-safe Workshop data, in its dedicated checkout."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "content" / "workshop.json"
PUBLICATION = ROOT / "content" / "publication.json"
DEDICATED = Path.home() / ".local/share/bloodline-workshop-publisher/site"
ALLOWED_TOP = {"siteTitle", "intro", "updatedLabel", "generatedAt", "books", "nextDrops",
               "worldInventory", "judahTotal", "activity", "tone"}
ALLOWED_EPISODE = {"number", "title", "words", "url", "published", "started", "stage"}


def run(*args: str) -> str:
    return subprocess.run(args, cwd=ROOT, text=True, capture_output=True, check=True).stdout


def changed_paths() -> set[str]:
    return {line[3:] for line in run("git", "status", "--porcelain").splitlines() if len(line) > 3}


def validate_public_data() -> None:
    data = json.loads(DATA.read_text(encoding="utf-8"))
    if set(data) - ALLOWED_TOP:
        raise RuntimeError("Unexpected public ledger fields")
    source = json.loads(PUBLICATION.read_text(encoding="utf-8"))
    published = {e["number"] for e in source["episodes"]
                 if e.get("website_public") is True or e.get("status") == "public"}
    for book in data["books"]:
        for ep in [*book["episodes"], *book["plannedEpisodes"]]:
            if set(ep) - ALLOWED_EPISODE:
                raise RuntimeError("Unexpected public episode fields")
            n = ep["number"]
            if type(n) is not int or ep["title"] != f"Episode {n}":
                raise RuntimeError("Episode number/title fails spoiler-safe contract")
            if ep["stage"] not in {"draft", "partial", "outline", "planned"} or ep["words"] < 0:
                raise RuntimeError("Invalid episode progress")
            if ep["stage"] not in {"draft", "partial"} and ep["words"] != 0:
                raise RuntimeError("Outline words must not be counted as manuscript prose")
            expected = f"/read/garnet-shield/episode-{n}/"
            if ep["url"] is not None and (not ep["published"] or n not in published or ep["url"] != expected
                        or not (ROOT / expected.lstrip("/") / "index.html").is_file()):
                raise RuntimeError("Non-public or invalid reader link")
        if book["wordCount"] != sum(e["words"] for e in book["episodes"]):
            raise RuntimeError("Book count does not match drafted episodes")
    for ep in data["tone"].get("episodes", []):
        if ep["number"] not in published or set(ep) != {"number", "genre"}:
            raise RuntimeError("Refusing future episode-level tone breakdown")
        if any(set(item) != {"key", "label", "color", "value"} for item in ep["genre"]):
            raise RuntimeError("Unexpected tone fields")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-push", action="store_true", help="Build and validate without Git changes")
    opts = parser.parse_args()
    if not opts.no_push:
        if ROOT.resolve() != DEDICATED.resolve() or os.environ.get("BLOODLINE_WORKSHOP_DEDICATED_CLONE") != "1":
            raise RuntimeError("Use the dedicated Workshop checkout or pass --no-push")
        if changed_paths() - {"content/workshop.json"}:
            raise RuntimeError("Unrelated checkout edits; stopping")
        # Sync this exclusive clone every time. A failed push is safe to rebuild
        # against the latest public release ledger during the next timer run.
        run("git", "fetch", "-q", "origin", "main")
        run("git", "reset", "-q", "--hard", "origin/main")
    subprocess.run((sys.executable, "scripts/build_workshop.py"), cwd=ROOT, check=True)
    validate_public_data()
    if opts.no_push:
        print("Validated public Workshop data; no Git changes published.")
        return
    changes = changed_paths()
    if not changes:
        print("Workshop data already current.")
        return
    if changes != {"content/workshop.json"}:
        raise RuntimeError(f"Unexpected changes: {sorted(changes)}")
    run("git", "add", "--", "content/workshop.json")
    run("git", "commit", "-m", "workshop: refresh public production data")
    run("git", "push", "origin", "HEAD:main")
    print("Published public Workshop data.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(f"Workshop publish failed: {getattr(error, 'stderr', '') or error}", file=sys.stderr)
        raise SystemExit(1)
