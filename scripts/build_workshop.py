#!/usr/bin/env python3
"""Build the reader-safe workshop data file.

The public config defines the allowlisted fields; the canonical vault provides
counts and approved metadata, and the release ledger provides public URLs.
This script never copies vault paths, notes, pitches, manuscript prose, or unapproved fields.
"""
from __future__ import annotations

import json
import os
import re
from datetime import UTC, datetime
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "content" / "workshop.public.json"
OUTPUT = ROOT / "content" / "workshop.json"
PUBLICATION = ROOT / "content" / "publication.json"
DEFAULT_VAULT_EPISODES = Path("/home/rook/Documents/Runagarthur/Author/Mason Rok/Bloodline/Garnet Shield/Writing/Episodes")
SOURCE_DIR = Path(os.environ.get("BLOODLINE_WORKSHOP_SOURCE_DIR", str(DEFAULT_VAULT_EPISODES)))


def frontmatter_and_body(path: Path) -> tuple[dict, str]:
    raw = path.read_text(encoding="utf-8")
    match = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", raw, re.DOTALL)
    if not match:
        return {}, raw
    return yaml.safe_load(match.group(1)) or {}, match.group(2)


def prose_words(body: str) -> int:
    # Match the existing dashboard's principle: count prose, not vault machinery.
    clean = re.sub(r"<!--[\s\S]*?-->|%%[\s\S]*?%%", "", body)
    clean = re.sub(r"^> ?\[![^\n]*(\n>[^\n]*)*", "", clean, flags=re.MULTILINE)
    clean = re.sub(r"^\s*(#{1,6}\s.*|-{3,}|\*{3,}|_{3,}|[-*] \[.\].*)\s*$", "", clean, flags=re.MULTILINE)
    return len(re.findall(r"\b[\w’'-]+\b", clean))


def partial_prose(body: str) -> str:
    """Find prose in outline-labelled notes without treating beat summaries as manuscript.

    Standalone first-person or dialogue-led scenes are draft material. In
    structured outlines use explicit Draft headings/labels, strip blockquotes,
    and reject episode-summary passages. Otherwise leave the outline uncounted.
    """
    body = re.sub(r"<!--[\s\S]*?-->|%%[\s\S]*?%%", "", body).strip()
    if not body:
        return ""
    structured = re.compile(r"^\s*(?:#{1,6}\s|[-*+]\s|\d+\.\s|>\s)", re.M)
    def looks_like_scene(text: str) -> bool:
        first = text.lstrip()
        if re.match(r"(?i)episode\s+\d+\b", first):
            return False
        # The existing manuscript is first person; dialogue-led scenes also qualify.
        return bool(re.match(r'["“]', first) or re.search(r"\b(?:I|I'd|I've|I'm|my|me|we|our)\b", text[:800], re.I))
    if not structured.search(body):
        return body if looks_like_scene(body) else ""
    blocks, current, in_draft = [], [], False
    def flush():
        if current:
            candidate = "\n".join(current).strip()
            if candidate and looks_like_scene(candidate):
                blocks.append(candidate)
            current.clear()
    for line in body.splitlines():
        marker = re.match(r"^\s*(?:#{1,6}\s+|[-*+]\s+|\d+\.\s+)(.*)$", line)
        if marker:
            flush()
            label = marker.group(1)
            in_draft = bool(re.match(r"(?i)\*\*Draft(?:\s*\([^)]*\))?:?\*\*", label)
                            or re.search(r"(?i)\(Draft\)\s*$", label))
        elif in_draft:
            current.append(re.sub(r"^\s*>\s?", "", line))
    flush()
    return "\n\n".join(blocks)

def source_episode_rows() -> tuple[list[dict], list[dict], dict, list[dict], dict]:
    if not SOURCE_DIR.is_dir():
        raise RuntimeError("Canonical episode folder unavailable; preserving the last public ledger")
    publication = json.loads(PUBLICATION.read_text(encoding="utf-8"))
    public = {e["number"] for e in publication.get("episodes", [])
              if e.get("website_public") is True or e.get("status") == "public"}
    rows, planned_rows, genre_totals, mood_totals = [], [], {}, {}
    score_rows = []
    damage, incidents, next_drops = 0, 0, []
    today = datetime.now().date().isoformat()
    sources = [(int(m[1]), path) for path in SOURCE_DIR.glob("Episode *.md")
               if (m := re.fullmatch(r"Episode (\d+)\.md", path.name))]
    for number, path in sorted(sources):
        meta, body = frontmatter_and_body(path)
        if type(meta.get("episode")) is not int or meta["episode"] != number:
            print(f"Skipped mismatched episode metadata: {path.name}")
            continue
        raw_words = prose_words(body)
        empty = body.strip() == "Begin manuscript here." or not raw_words
        is_outline = str(meta.get("status", "")).strip().lower() in {"outline", "planning", "planned"}
        words = 0 if empty else prose_words(partial_prose(body)) if is_outline else raw_words
        stage = "planned" if empty else "partial" if is_outline and words else "outline" if is_outline else "draft"
        reader_path = f"/read/garnet-shield/episode-{number}/"
        published = number in public and (ROOT / reader_path.lstrip("/") / "index.html").is_file()
        # Only public numbers, counts and confirmed public reader URLs are exported.
        entry = {"number": number, "title": f"Episode {number}", "words": words if stage in {"draft", "partial"} else 0,
                 "url": reader_path if published else None, "published": published,
                 "started": stage != "planned", "stage": stage}
        planned_rows.append(entry)
        if stage not in {"draft", "partial"}:
            continue
        rows.append(entry)
        scores = {}
        for prefix, totals, group in (("genre_", genre_totals, "genre"), ("tone_", mood_totals, "mood")):
            values = {key.removeprefix(prefix): value for key, value in meta.items()
                      if key.startswith(prefix) and type(value) in (int, float) and 0 <= value <= 100}
            if sum(values.values()) > 0:
                scores[group] = values
                for key, value in values.items():
                    totals[key] = totals.get(key, 0) + value * words
        if scores:
            score_rows.append({"number": number, "public": published, **scores})
        for key in ("property_damage", "injuries"):
            for item in meta.get(key) or []:
                if isinstance(item, dict) and item.get("cause") == "judah":
                    damage += float(item.get("cost") or 0)
                    incidents += 1
        for key, label in (("scheduled paid post", "Patron release"), ("scheduled free post", "Public release")):
            value = str(meta.get(key) or "")
            if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value) and value >= today:
                next_drops.append({"date": value, "label": f"Episode {number} · {label}", "public": True})
    if not planned_rows:
        raise RuntimeError("No matching episode records; preserving the last public ledger")
    return rows, planned_rows, {"amount": round(damage), "incidents": incidents, "public": True}, sorted(next_drops, key=lambda d: (d["date"], d["label"]))[:6], {"genre": genre_totals, "mood": mood_totals, "episodes": score_rows}


def main() -> None:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    source_rows, source_planned_rows, source_judah, source_drops, source_tone = source_episode_rows()
    books = []
    for book in config.get("books", []):
        if not book.get("public"):
            continue
        row = {key: book[key] for key in ("id", "arc", "label", "title", "goalWords") if key in book}
        row["episodes"] = source_rows
        row["plannedEpisodes"] = source_planned_rows
        row["wordCount"] = sum(item["words"] for item in row["episodes"])
        books.append(row)

    # Explicitly whitelist each public top-level field.  This is the spoiler boundary.
    tone = config.get("tone", {})
    if source_planned_rows:
        # Preserve the editorial labels/colors, but replace their values with the
        # word-weighted scores calculated from the canonical episode frontmatter.
        tone = {**tone}
        for group in ("genre", "mood"):
            tone[group] = [{**item, "value": source_tone.get(group, {}).get(item["key"], 0)} for item in tone.get(group, [])]
        tone["scoredCount"] = len(source_tone["episodes"])
        # Per-episode bars are limited to published installments; aggregate scores
        # retain the deliberately public, spoiler-safe production overview.
        tone["episodes"] = [
            {"number": row["number"], "genre": [
                {"key": item["key"], "label": item["label"], "color": item["color"],
                 "value": row["genre"].get(item["key"], 0)}
                for item in config["tone"]["genre"]
            ]}
            for row in source_tone["episodes"] if row.get("public") and row.get("genre")
        ]
    publication = json.loads(PUBLICATION.read_text(encoding="utf-8"))
    recent_activity = [
        {"date": e["published"], "label": f'Episode {e["number"]} entered the free archive: {e["title"]}' + ("" if e["title"].endswith((".", "?", "!")) else "."), "kind": "Release"}
        for e in publication.get("episodes", [])
        if (e.get("website_public") is True or e.get("status") == "public")
        and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(e.get("published", "")))
        and e.get("title")
        and (ROOT / f'read/garnet-shield/episode-{e["number"]}/index.html').is_file()
    ]
    recent_activity = sorted(recent_activity, key=lambda item: item["date"], reverse=True)[:3]
    activity = sorted(recent_activity + config.get("activity", []), key=lambda item: item["date"], reverse=True)[:8]
    payload = {
        "siteTitle": config.get("siteTitle", "The Workshop"),
        "intro": config.get("intro", ""),
        "updatedLabel": config.get("updatedLabel", ""),
        "generatedAt": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "books": books,
        "nextDrops": source_drops,
        "worldInventory": [item for item in config.get("worldInventory", []) if item.get("public", True) and item.get("count", 0) > 0],
        "judahTotal": source_judah,
        "activity": activity,
        "tone": tone,
    }
    # A timestamp alone should not create an endless stream of deploy commits.
    # Keep the last timestamp when every reader-visible field is unchanged.
    if OUTPUT.is_file():
        previous = json.loads(OUTPUT.read_text(encoding="utf-8"))
        candidate = {**payload, "generatedAt": previous.get("generatedAt")}
        if previous == candidate:
            payload["generatedAt"] = previous.get("generatedAt")
    OUTPUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(f"Built {OUTPUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
