#!/usr/bin/env python3
"""Release episodes on the dates in each episode's YAML, with no Patreon login.

Reads `scheduled paid post` / `scheduled free post` from the vault, updates
content/publication.json, rebuilds the reader pages and homepage fallback, then
commits and pushes. A drop counts as live from 21:00 local on its date. To hold
an episode back, move its date. Episodes are never retracted.
"""
from __future__ import annotations

import argparse
import html
import json
import os
import re
import runpy
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LEDGER = ROOT / "content" / "publication.json"
builder = runpy.run_path(str(ROOT / "scripts" / "build_public.py"))
SOURCE: Path = builder["SOURCE"]
field = builder["frontmatter_value"]
DROP_HOUR = 21
MIN_WORDS = 500  # anything shorter is a stub or partial draft


def day(value: str) -> date | None:
    try:
        return date.fromisoformat(value[:10])
    except ValueError:
        return None  # "n/a (direct to Public)" and blanks


def update_ledger(today: date) -> dict:
    ledger = json.loads(LEDGER.read_text(encoding="utf-8"))
    known = {e["number"]: e for e in ledger["episodes"]}
    numbers = sorted(int(m[1]) for p in SOURCE.glob("Episode *.md") if (m := re.fullmatch(r"Episode (\d+)", p.stem)))
    if not numbers:
        raise RuntimeError(f"No episodes found in {SOURCE}")
    for number in numbers:
        text = (SOURCE / f"Episode {number}.md").read_text(encoding="utf-8")
        free, paid = day(field(text, "scheduled free post")), day(field(text, "scheduled paid post"))
        entry = known.get(number, {"number": number})
        title = field(text, "title")
        # Published and advance entries keep their status and dates while
        # following canonical title edits from the vault.
        if number in known and title and title != f"Episode {number}":
            entry["title"] = title
        if free and free <= today:
            if entry.get("website_public"):
                continue
            status = "public"
        elif paid and paid <= today:
            if entry.get("status") in ("advance", "public"):
                continue
            status = "advance"
        else:
            continue
        words = builder["markdown_to_html"](text)[2]
        if not title or title == f"Episode {number}" or words < MIN_WORDS:
            raise RuntimeError(f"Episode {number} is due ({status}) but looks unfinished: title {title!r}, {words} words")
        entry.update(title=title, status=status)
        url = field(text, "publication_url")
        if url:
            entry["patreon_url"] = url
        if status == "public":
            entry.update(website_public=True, published=free.isoformat(), public_url="/read/")
            entry.pop("patreon_published", None)
        else:
            entry["patreon_published"] = paid.isoformat()
        known[number] = entry
    ledger["episodes"] = [known[n] for n in sorted(known)]
    LEDGER.write_text(json.dumps(ledger, indent=2) + "\n", encoding="utf-8")
    return ledger


def roman(number: int) -> str:
    out = ""
    for value, symbol in ((100, "C"), (90, "XC"), (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")):
        while number >= value:
            out, number = out + symbol, number - value
    return out or "0"


def update_homepage(ledger: dict) -> None:
    """The page script redraws these from the ledger; crawlers read the HTML."""
    public = [e for e in ledger["episodes"] if e.get("website_public")]
    advance = [e for e in ledger["episodes"] if e["status"] == "advance" and not e.get("website_public")]
    current = (advance or public)[-1]
    page = ROOT / "index.html"
    text = page.read_text(encoding="utf-8")

    def swap(pattern: str, value: str) -> None:
        nonlocal text
        text, count = re.subn(pattern, lambda m: m[1] + value + m[2], text, count=1, flags=re.S)
        if not count:
            raise RuntimeError(f"Homepage marker not found: {pattern}")

    swap(r'(id="current-number">)[^<]*(<)', roman(current["number"]))
    swap(r'(id="current-title">)[^<]*(<)', html.escape(current["title"]))
    prologue = next((e for e in public if e["number"] == 0), None)
    if prologue:
        swap(r'(<article class="opening"><p class="eyebrow">From the prologue[^<]*</p><h2>)[^<]*(</h2>)', html.escape(prologue["title"]))
    items = "".join(
        f'<li><span>{roman(e["number"])}</span><strong><a href="/read/garnet-shield/episode-{e["number"]}/">'
        f'{html.escape(e["title"])}</a></strong></li>'
        for e in reversed(public[-4:])
    )
    swap(r'(id="archive-list">).*?(</ol>)', items)
    text, count = re.subn(r'<section id="advance-section"(?: hidden)?>',
                          '<section id="advance-section"' + ('' if advance else ' hidden') + '>',
                          text, count=1)
    if not count:
        raise RuntimeError("Homepage advance section marker not found")
    page.write_text(text, encoding="utf-8")


def git(*args: str) -> str:
    return subprocess.run(("git", *args), cwd=ROOT, text=True, capture_output=True, check=True).stdout.strip()


def main() -> None:
    args = argparse.ArgumentParser(description=__doc__)
    args.add_argument("--as-of", type=date.fromisoformat, help="preview the ledger for a date; writes ledger only")
    args.add_argument("--no-push", action="store_true", help="build in place without touching git")
    opts = args.parse_args()
    if opts.as_of:
        for e in update_ledger(opts.as_of)["episodes"][-5:]:
            print(e["number"], e["status"], e["title"])
        return
    if not opts.no_push:
        # Only the timer's own clone may be reset; never someone's working copy.
        if os.environ.get("BLOODLINE_DEDICATED_CLONE") != "1":
            raise RuntimeError("Set BLOODLINE_DEDICATED_CLONE=1 (publisher's own clone) or pass --no-push")
        git("fetch", "-q", "origin", "main")
        git("reset", "-q", "--hard", "origin/main")
    ledger = update_ledger((datetime.now() - timedelta(hours=DROP_HOUR)).date())
    subprocess.run((sys.executable, "scripts/build_public.py"), cwd=ROOT, check=True)
    update_homepage(ledger)
    builder["build_sitemap"]()
    if opts.no_push:
        return
    git("add", "--", "content/publication.json", "index.html", "read", "sitemap.xml")
    if not git("diff", "--cached", "--name-only"):
        print("Site already current")
        return
    git("commit", "-q", "-m", "reader: scheduled release update")
    git("push", "-q", "origin", "HEAD:main")
    print("Published")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        detail = getattr(error, "stderr", "") or str(error)
        print(f"Bloodline publish failed: {detail}", file=sys.stderr)
        subprocess.run(("notify-send", "-u", "critical", "Bloodline publish failed", detail[:300]), check=False)
        raise SystemExit(1)
