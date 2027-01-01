"""Shared crawler metadata for public pages and their generators.

Only metadata and explicitly marked promotional/navigation markup is changed.
No source manuscript is read or released here.
"""
from __future__ import annotations

import html
import json
import re
import subprocess
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://bloodline.rook.works"
SERIES = "Bloodline: Spirits of the Smokies"
AUTHOR_ID = BASE + "/#mason-rok"
SERIES_ID = BASE + "/#bloodline"
HOME_TITLE = "Bloodline: Spirits of the Smokies | Appalachian Horror Serial by Mason Rok"
HOME_DESCRIPTION = "A free-to-read Appalachian supernatural conspiracy thriller by Mason Rok. Judah Sands returns to the Smokies to find his missing father and the things that stayed behind."
PROLOGUE = "/read/garnet-shield/episode-0/"
CASE_ROOT = "/read/shelton-observatory/"

CASE_META = {
    "voices-at-lovers-leap": ("The Voices at Lover's Leap", "Shelton Observatory case file SO-18-LL-04: Researcher Anne Newsome interviews Jared Klein about the mimic voices haunting Lover's Leap in the Smoky Mountains."),
    "void-deer": ("The Void Deer", "Andrew Mullins swore a deer killed his friend in the Smokies. Nobody believed him until he described the smile. Read the free Shelton Observatory case file."),
    "grey-warden": ("The Grey Warden", "Read the Shelton Observatory file on The Grey Warden, an Appalachian legend tied to the shadows of the Smoky Mountains and the deeper mystery of Bloodline."),
    "painted-man-of-paint-rock": ("The Painted Man of Paint Rock", "A free Shelton Observatory case file examining The Painted Man of Paint Rock and the unsettling folklore along the North Carolina and Tennessee border."),
    "scratch": ("Scratch", "A smiling stranger with a 1940s cadence, a lit cigarette, and bad bargains. Explore the Shelton Observatory dossier on Scratch from the Smokies."),
    "siren-of-the-french-broad": ("The Siren of the French Broad", "A soaked hiker calling for help along the French Broad River, with a Trans-Atlantic voice that doesn't belong. Read the Shelton Observatory case file."),
}

# Alternative case titles/slugs used by the archive should get the same
# metadata when the case is deliberately published, not create new pages.
CASE_ALIASES = {
    "the-grey-warden": "grey-warden",
    "gray-warden": "grey-warden",
    "the-gray-warden": "grey-warden",
    "walking-prison": "grey-warden",
    "the-walking-prison": "grey-warden",
    "the-painted-man-of-paint-rock": "painted-man-of-paint-rock",
    "painted-man": "painted-man-of-paint-rock",
    "the-siren-of-the-french-broad": "siren-of-the-french-broad",
    "siren": "siren-of-the-french-broad",
    "the-void-deer": "void-deer",
    "the-voices-at-lovers-leap": "voices-at-lovers-leap",
}

STATIC_META = {
    "/": (HOME_TITLE, HOME_DESCRIPTION),
    PROLOGUE: ("Whoso Breaketh an Hedge (Episode 0) | Bloodline: Spirits of the Smokies", "Fourteen went into the Smoky Mountains searching for a hidden Welsh druid settlement. Read the free prologue to Mason Rok's Appalachian supernatural thriller."),
    "/read/": ("Read The Garnet Shield | Bloodline: Spirits of the Smokies", "Read Mason Rok's Appalachian supernatural thriller in order, with free episodes of The Garnet Shield and the Shelton Observatory case-file archive."),
    "/legacy/": ("Bloodline: Spirits of the Smokies | Legacy Homepage", "An archived version of the Bloodline serial's earlier homepage."),
    "/spoilers/": ("Bloodline | Story Bible", "The spoiler-marked Bloodline story bible and character continuity reference."),
    "/workshop/stream-desk.html": ("Bloodline Stream Desk", "The Bloodline production stream's operating desk and controls."),
    "/workshop/stream-status.html": ("Bloodline | Stream Status", "Live production status for the Bloodline writing stream."),
    "/workshop/twitch-dispatch-overlay.html": ("File a Dispatch | Bloodline Stream Overlay", "The Bloodline stream overlay for reader dispatches."),
}

UTILITY_PATHS = {p for p in STATIC_META if p.startswith("/workshop/") and p.endswith(".html")}


def route(path: Path | str) -> str:
    name = str(path).replace("\\", "/").lstrip("/")
    return "/" + (name.removesuffix("index.html") if name.endswith("index.html") else name)


def attr(value: str) -> str:
    return html.escape(value, quote=True)


def read_meta(head: str, key: str, kind: str = "name") -> str:
    pattern = rf'<meta\b(?=[^>]*\b{kind}=["\']{re.escape(key)}["\'])[^>]*>'
    tag = re.search(pattern, head, re.I)
    match = re.search(r'\bcontent=(["\'])(.*?)\1', tag[0], re.I | re.S) if tag else None
    return html.unescape(match[2]) if match else ""


def upsert(head: str, pattern: str, tag: str) -> str:
    """Replace one existing matching element, removing accidental duplicates."""
    found = list(re.finditer(pattern, head, re.I | re.S))
    if not found:
        return head.rstrip() + tag
    for m in reversed(found[1:]):
        head = head[:m.start()] + head[m.end():]
    first = found[0]
    return head[:first.start()] + tag + head[first.end():]


def meta(head: str, kind: str, key: str, value: str) -> str:
    pattern = rf'<meta\b(?=[^>]*\b{kind}=["\']{re.escape(key)}["\'])[^>]*>'
    return upsert(head, pattern, f'<meta {kind}="{key}" content="{attr(value)}">')


def case_metadata(path: str, original_title: str, original_description: str) -> tuple[str, str]:
    slug = path.removeprefix(CASE_ROOT).strip("/")
    case_name = original_title.split(" | ")[0]
    # Explicitly published previews must never be advertised as full, free files.
    if case_name.endswith(" (Preview)"):
        return f"{case_name} | Shelton Observatory Case File", original_description
    for candidate in (slug, re.sub(r"[^a-z0-9]+", "-", case_name.lower()).strip("-")):
        candidate = CASE_ALIASES.get(candidate, candidate)
        if candidate in CASE_META:
            title, desc = CASE_META[candidate]
            return f"{title} | Shelton Observatory Case File", desc
    desc = original_description
    if not desc or desc == "A case file from the Shelton Observatory archive.":
        desc = f"Read {case_name}, a case file from Mason Rok's Shelton Observatory archive in the world of Bloodline."
    return f"{case_name} | Shelton Observatory Case File", desc


def schema(path: str, title: str, description: str, published: str = "") -> str:
    canonical = BASE + path
    author = {"@type": "Person", "@id": AUTHOR_ID, "name": "Mason Rok", "url": BASE + "/",
              "sameAs": ["https://www.youtube.com/@MasonRokAuthor", "https://www.patreon.com/masonrok", "https://ko-fi.com/mindpalacegarden"]}
    series = {"@type": "BookSeries", "@id": SERIES_ID, "name": SERIES, "url": BASE + "/",
              "description": HOME_DESCRIPTION, "genre": ["Appalachian fiction", "Supernatural thriller", "Mystery", "Folk horror"],
              "author": {"@id": AUTHOR_ID}, "publisher": {"@type": "Organization", "name": "Rook Works", "url": "https://rook.works/"}}
    graph = [author, series]
    if path == "/":
        graph.append({"@type": "WebSite", "@id": BASE + "/#website", "name": SERIES, "alternateName": "Bloodline",
                      "url": canonical, "description": description, "author": {"@id": AUTHOR_ID}, "about": {"@id": SERIES_ID}})
    elif path.startswith("/blog/") and path != "/blog/" and not path.startswith("/blog/tag/"):
        post = {"@type": "BlogPosting", "@id": canonical + "#work", "url": canonical,
                "headline": title.split(" | ")[0], "description": description,
                "author": {"@id": AUTHOR_ID}, "mainEntityOfPage": canonical,
                "isPartOf": {"@type": "Blog", "name": "Bloodline Blog", "url": BASE + "/blog/"}, "inLanguage": "en"}
        if published:
            post["datePublished"] = published
        graph.append(post)
    else:
        graph.append({"@type": "CreativeWork" if path.startswith("/read/") and path != "/read/" else "WebPage",
                      "@id": canonical + "#work", "url": canonical, "name": title, "description": description,
                      "author": {"@id": AUTHOR_ID}, "isPartOf": {"@id": SERIES_ID}, "inLanguage": "en"})
    # Prevent script-closing characters from ever appearing in the HTML.
    payload = json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")
    return f'<script type="application/ld+json">{payload}</script>'


def enhance_page(page: str, relative: Path | str) -> str:
    path = route(relative)
    head, sep, body = page.partition("</head>")
    if not sep:
        raise ValueError(f"Missing HTML head: {relative}")
    old_title = re.search(r'<title\b[^>]*>(.*?)</title>', head, re.I | re.S)
    title = html.unescape(old_title[1]) if old_title else ""
    description = read_meta(head, "description")
    if path == PROLOGUE:
        episode_title = title.split(" | ")[0].removesuffix(" (Episode 0)").strip()
        title = f"{episode_title} (Episode 0) | {SERIES}" if episode_title else STATIC_META[path][0]
        description = STATIC_META[path][1]
    elif path == PROLOGUE + "draft-1/":
        description = "The original first-pass edition of the Bloodline prologue, preserved for comparison with the free revised edition."
    elif path in STATIC_META:
        title, description = STATIC_META[path]
    elif path.startswith(CASE_ROOT):
        title, description = case_metadata(path, title, description)
    if not title or not description:
        raise ValueError(f"Missing unique SEO title/description: {relative}")
    canonical = BASE + path
    head = upsert(head, r'<title\b[^>]*>.*?</title>', f"<title>{html.escape(title)}</title>")
    head = upsert(head, r'<link\b(?=[^>]*\brel=["\']canonical["\'])[^>]*>', f'<link rel="canonical" href="{attr(canonical)}">')
    for kind, key, val in (
        ("name", "description", description),
        ("property", "og:title", title),
        ("property", "og:description", description),
        ("property", "og:url", canonical),
        ("name", "twitter:title", title),
        ("name", "twitter:description", description),
    ):
        head = meta(head, kind, key, val)
    if path in UTILITY_PATHS:
        head = meta(head, "name", "robots", "noindex,follow")
    if "noindex" not in read_meta(head, "robots").lower():
        head = upsert(head, r'<script\b(?=[^>]*\btype=["\']application/ld\+json["\'])[^>]*>.*?</script>', schema(path, title, description, read_meta(head, "article:published_time", "property")))
    # Google supports data-nosnippet on div, span, and section. Keep the
    # actual reader controls and text unchanged.
    body = re.sub(r'<section class="notice" id="patronage"(?! data-nosnippet)>', '<section class="notice" id="patronage" data-nosnippet>', body)
    body = re.sub(r'<div class="support-actions"(?! data-nosnippet)>', '<div class="support-actions" data-nosnippet>', body)
    body = re.sub(r'(<p class="support-alt">)(?!<span data-nosnippet>)(.*?)(</p>)', r'\1<span data-nosnippet>\2</span>\3', body, flags=re.S)
    body = re.sub(r'(<footer class="footer shell">.*?<span>.*?</span>)<span>(?=.*?Ko-fi.*?</span></footer>)', r'\1<span data-nosnippet>', body, flags=re.S)
    if path.startswith(CASE_ROOT):
        body = re.sub(
            r'(<nav class="episode-nav" aria-label="Case file navigation">).*?(</nav>)',
            r'\1<a href="/read/garnet-shield/episode-0/">Start at Episode 0</a><a href="/read/">All episodes</a><a href="/read/#observatory">Case index</a>\2',
            body, count=1, flags=re.S)
    return head + sep + body


def indexable(path: Path) -> bool:
    return path.is_file() and "noindex" not in read_meta(path.read_text(encoding="utf-8").partition("</head>")[0], "robots").lower()


def page_lastmod(root: Path, page: Path) -> str | None:
    """Use the tracked page's real modification date, not the build date.

    Newly created/edited HTML gets today's date; unchanged files keep the
    date of their last content-changing commit. Dynamic dashboards omit the
    optional field because their fetched data has separate update cadences.
    """
    relative = page.relative_to(root).as_posix()
    if relative in {"workshop/index.html", "status/index.html"}:
        return None
    def git(*args: str):
        return subprocess.run(("git", "-C", str(root), *args), capture_output=True, check=False)
    try:
        if git("rev-parse", "--show-toplevel").stdout.decode().strip() != str(root.resolve()):
            return None
        previous = git("show", "HEAD:" + relative)
        if previous.returncode or previous.stdout != page.read_bytes():
            return date.today().isoformat()
        stamp = git("log", "-1", "--format=%cs", "--", relative).stdout.decode().strip()
        return date.fromisoformat(stamp).isoformat() if stamp else None
    except (OSError, ValueError):
        return None


def build_sitemap(root: Path = ROOT) -> None:
    ledger = json.loads((root / "content/publication.json").read_text(encoding="utf-8"))
    series = ledger["series"]["slug"]
    pages = [root / p for p in ("index.html", "read/index.html", "workshop/index.html", "status/index.html")]
    pages.extend(root / "read" / series / f'episode-{e["number"]}' / "index.html"
                 for e in sorted(ledger["episodes"], key=lambda e: e["number"]) if e.get("website_public"))
    # Existing indexable case pages are already published on the website.
    # The generator only writes explicitly public case files. No draft is built.
    pages.extend(sorted((root / "read/shelton-observatory").glob("*/index.html")))
    pages.append(root / "blog/index.html")
    pages.extend(sorted((root / "blog").glob("*/index.html")))
    pages.extend(sorted((root / "blog/tag").glob("*/index.html")))
    urls = {BASE + route(p.relative_to(root)): page_lastmod(root, p) for p in pages if indexable(p)}
    xml = ['<?xml version="1.0" encoding="UTF-8"?>', '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
    for url, modified in urls.items():
        lastmod = f"<lastmod>{modified}</lastmod>" if modified else ""
        xml.append(f"  <url><loc>{html.escape(url)}</loc>{lastmod}</url>")
    xml.append("</urlset>")
    (root / "sitemap.xml").write_text("\n".join(xml) + "\n", encoding="utf-8")


def apply_existing(root: Path = ROOT) -> None:
    for path in sorted(root.rglob("*.html")):
        if ".git" in path.relative_to(root).parts:
            continue
        old = path.read_text(encoding="utf-8")
        new = enhance_page(old, path.relative_to(root))
        if new != old:
            path.write_text(new, encoding="utf-8")
    build_sitemap(root)


if __name__ == "__main__":
    apply_existing()
