from __future__ import annotations

import html
import json
import os
import runpy
import re
from datetime import date
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
DEFAULT_SOURCE = Path("/home/rook/Documents/Runagarthur/Author/Mason Rok/Bloodline/Garnet Shield/Writing/Episodes")
SOURCE = Path(os.environ.get("BLOODLINE_PUBLIC_SOURCE_DIR", str(DEFAULT_SOURCE)))
CONFIG = ROOT / "content" / "publication.json"
OUTPUT = ROOT / "read"
retro = runpy.run_path(str(ROOT / "scripts" / "retro_chrome.py"))
seo = runpy.run_path(str(ROOT / "scripts" / "seo.py"))
helpers = runpy.run_path(str(ROOT / "scripts" / "generate_scenes.py"))
markdown_to_html = helpers["markdown_to_html"]
estimate_read_minutes = helpers["estimate_read_minutes"]
KOFI_URL = "https://go.rook.works/kofi/"
SHARE_IMAGE = "https://bloodline.rook.works/images/bloodline-share-card-v4.png"


def social_head(canonical: str, title: str, description: str) -> str:
    title_attr = html.escape(title, quote=True)
    description_attr = html.escape(description, quote=True)
    canonical_attr = html.escape(canonical, quote=True)
    return f'''<meta property="og:type" content="article"><meta property="og:site_name" content="Bloodline"><meta property="og:url" content="{canonical_attr}"><meta property="og:title" content="{title_attr}"><meta property="og:description" content="{description_attr}"><meta property="og:image" content="{SHARE_IMAGE}"><meta property="og:image:width" content="1200"><meta property="og:image:height" content="630"><meta property="og:image:alt" content="Bloodline: Spirits of the Smokies — a serial by Mason Rok."><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="{title_attr}"><meta name="twitter:description" content="{description_attr}"><meta name="twitter:image" content="{SHARE_IMAGE}">'''


def frontmatter_value(text: str, key: str) -> str:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return ""
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if line.startswith(f"{key}:"):
            return line.split(":", 1)[1].strip().strip("'\"")
    return ""


def nav(current: str) -> str:
    items = [("Read", "/read/"), ("Story", "/#story"), ("World", "/#world"), ("Community", "/#membership"), ("About", "/#about")]
    links = "".join(
        f'<a href="{url}"{(" aria-current=\"page\"" if label == current else "")}>{label}</a>'
        for label, url in items
    )
    return f'<header class="site-header"><div class="header-inner"><a class="brand" href="/">Bloodline</a><nav class="site-nav" aria-label="Primary">{links}</nav></div></header>'


def episode_source(number: int) -> Path:
    return SOURCE / f"Episode {number}.md"


def reader_source(entry: dict) -> Path:
    revision = entry.get("reader_revision", 1)
    if type(revision) is not int or revision < 1 or (revision > 1 and not entry.get("website_public")):
        raise ValueError(f'Episode {entry["number"]} has an invalid public reader revision')
    return episode_source(entry["number"])


def archived_reader_sources(entry: dict) -> dict[int, Path]:
    if not entry.get("website_public"):
        return {}
    drafts = {}
    archive = (SOURCE / "Archive").resolve()
    for draft, filename in entry.get("reader_drafts", {}).items():
        relative = Path(filename)
        if not re.fullmatch(r"[1-9][0-9]*", draft) or int(draft) >= entry.get("reader_revision", 1):
            raise ValueError(f'Episode {entry["number"]} has an invalid archived draft number: {draft}')
        if relative.parts[:1] != ("Archive",) or not (SOURCE / relative).resolve().is_relative_to(archive):
            raise ValueError(f'Episode {entry["number"]} draft {draft} must use a file inside Archive: {filename}')
        drafts[int(draft)] = SOURCE / relative
    return dict(sorted(drafts.items()))


def episode_reader_body(text: str, number: int, revision: int):
    # Only the revised prologue uses one paragraph per manuscript line.
    return reader_body(text, 2 if number == 0 and revision == 2 else 1)


def reader_body(text: str, revision: int = 1):
    if revision == 1:
        return markdown_to_html(text)
    # Draft 2 is line-authored: every nonempty source line is a paragraph.
    # Preserve words, Greek/Latin inscriptions, punctuation and inline emphasis.
    clean = helpers["strip_obsidian_artifacts"](text)
    clean = re.sub(r"<!--.*?-->|%%.*?%%", "", clean, flags=re.S)
    lines = [line.strip() for line in clean.splitlines() if line.strip()]
    blocks = []
    for line in lines:
        if line == "---":
            blocks.append('<hr class="my-10 border-neutral-800">')
        else:
            blocks.append(f'<p>{helpers["render_inline"](line)}</p>')
    plain = " ".join(helpers["normalize_plain_text"](line) for line in lines if line != "---")
    return "\n".join(blocks), lines[0] if lines else "", len(plain.split()), plain, 1 + lines.count("---")


def build_episode(entry: dict, previous: dict | None, following: dict | None, series: dict,
                  source: Path, archives: dict[int, Path], archived_revision: int | None = None) -> None:
    current_revision = entry.get("reader_revision", 1)
    revision = archived_revision if archived_revision is not None else current_revision
    source_text = source.read_text(encoding="utf-8")
    body, excerpt, words, _, _ = episode_reader_body(source_text, entry["number"], revision)
    minutes = estimate_read_minutes(words)
    slug = f'episode-{entry["number"]}'
    destination = OUTPUT / series["slug"] / slug
    episode_route = f'/read/{series["slug"]}/{slug}/'
    route = episode_route
    if archived_revision is not None:
        destination /= f"draft-{revision}"
        route += f"draft-{revision}/"
    destination.mkdir(parents=True, exist_ok=True)
    sibling_root = f'/read/{series["slug"]}/' if archived_revision is not None else "../"
    index_url = "/read/" if archived_revision is not None else "../../"
    prev_link = f'<a href="{sibling_root}episode-{previous["number"]}/">← {html.escape(previous["title"])}</a>' if previous else "<span></span>"
    next_link = f'<a href="{sibling_root}episode-{following["number"]}/">{html.escape(following["title"])} →</a>' if following else "<span></span>"
    episode_nav = f'<footer class="episode-footer"><nav class="episode-nav" aria-label="Episode navigation">{prev_link}<a href="{index_url}">All episodes</a>{next_link}</nav></footer>'
    prologue_has_next = entry["number"] == 0 and following is not None
    if prologue_has_next:
        continue_link = f'<a href="{sibling_root}episode-{following["number"]}/">Next: {html.escape(following["title"])}</a>'
        episode_nav = f'<footer class="episode-footer"><nav class="episode-nav" aria-label="Episode navigation">{continue_link}<a href="{index_url}">All episodes</a></nav></footer>'
    canonical = f"https://bloodline.rook.works{route}"
    title = f'{entry["title"]} | {series["title"]} | Bloodline'
    description = frontmatter_value(source_text, "logline") or excerpt[:155]
    edition_meta = ""
    edition_switch = ""
    robots = ""
    if archived_revision is not None:
        title = f'{entry["title"]} (Episode {entry["number"]}, Draft {revision}) | Bloodline: Spirits of the Smokies'
        description = f'Draft {revision} of {entry["title"]}. {description}'
        edition_meta = f'<span>Draft {revision}{" · Original serial edition" if revision == 1 else ""}</span>'
        edition_switch = f'<a href="{episode_route}" class="edition-switch">Show Draft {current_revision} →</a>'
        robots = '<meta name="robots" content="noindex,follow">'
    elif current_revision > 1:
        revised = entry.get("reader_revision_date")
        revision_date = f" · Revised {html.escape(revised)}" if revised else ""
        edition_meta = f'<span>Draft {revision}{revision_date}</span>'
    edition_switch += "".join(
        f'<a class="edition-switch" href="{episode_route}draft-{draft}/">Show Draft {draft}</a>'
        for draft in archives if draft != archived_revision
    )
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><meta name="description" content="{html.escape(description, quote=True)}">{robots}<link rel="canonical" href="{canonical}">{social_head(canonical, title, description)}<link rel="icon" href="/favicon.ico"><link rel="stylesheet" href="/assets/reader.css"><link rel="stylesheet" href="/assets/catalog.css"><meta name="theme-color" content="#171312"></head><body>{nav("Read")}<main><header class="episode-header"><p class="eyebrow">{html.escape(series["label"])} · Episode {entry["number"]}</p><h1>{html.escape(entry["title"])}</h1><div class="episode-meta-line">{edition_meta}<span>{"Originally published " if edition_meta and archived_revision is None else ""}{entry["published"]}</span><span>{words:,} words</span><span>About {minutes} minutes</span></div></header><div class="reading-tools" aria-label="Reading controls"><button type="button" data-size-down aria-label="Decrease text size">A−</button><button type="button" data-size-up aria-label="Increase text size">A+</button><button type="button" data-theme>Light / dark</button>{edition_switch}</div><article class="episode-copy">{body}</article>{episode_nav if prologue_has_next else ''}<aside class="support"><p class="eyebrow">Keep walking</p><h2>Read up to two episodes ahead.</h2><p>The public trail continues here. Members of The Hallowed can follow the story up to two episodes ahead on Patreon, about four weeks at the regular release pace.</p><div class="support-actions"><a class="button" href="https://www.patreon.com/checkout/masonrok?rid=28657016">Read ahead on Patreon</a><a class="button secondary" href="{KOFI_URL}">Support on Ko-fi</a></div><p class="support-alt">Prefer a one-time contribution? Ko-fi supports the work without a membership.</p></aside>{episode_nav if not prologue_has_next else ''}</main><footer class="site-footer">Bloodline: Spirits of the Smokies · Mason Rok</footer><script src="/assets/reader.js"></script><!-- Cloudflare Web Analytics --><script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon="{{&quot;token&quot;:&quot;09f1ce1c2fae46a796a951a6a8edd5ee&quot;}}"></script><!-- End Cloudflare Web Analytics --></body></html>'''
    path = destination / "index.html"
    path.write_text(seo["enhance_page"](retro["chrome"](page, "episode", "read"), path.relative_to(ROOT)), encoding="utf-8")


def build_index(public: list[dict], advance: list[dict], series: dict) -> None:
    cards = []
    for entry in public:
        source = reader_source(entry)
        source_text = source.read_text(encoding="utf-8")
        _, excerpt, words, _, _ = episode_reader_body(source_text, entry["number"], entry.get("reader_revision", 1))
        stinger = frontmatter_value(source_text, "logline") or excerpt[:190]
        cards.append(f'''<a class="episode-card" href="./{series["slug"]}/episode-{entry["number"]}/"><span class="episode-number">Episode {entry["number"]}</span><span class="episode-copyline"><h3>{html.escape(entry["title"])}</h3><p>{html.escape(stinger)}</p></span><span class="episode-meta">{estimate_read_minutes(words)} min · {entry["published"]}</span></a>''')
    advance_note = ""
    if advance:
        advance_url = advance[0].get("patreon_url", "https://www.patreon.com/checkout/masonrok?rid=28657016")
        advance_note = f'''<aside class="advance"><p class="eyebrow">Patreon early access</p><h3>{len(advance)} episode{"s" if len(advance) != 1 else ""} available early</h3><p>These episodes will be free here on their public release dates. Members of The Hallowed can read ahead, starting with Episode {advance[0]["number"]}: {html.escape(advance[0]["title"])}.</p><div class="support-actions"><a class="button" href="{html.escape(advance_url, quote=True)}">Read ahead</a><a class="button secondary" href="{KOFI_URL}">Support on Ko-fi</a></div><p class="support-alt">Prefer a one-time contribution? Ko-fi supports the work without a membership.</p></aside>'''
    canonical = "https://bloodline.rook.works/read/"
    title = f'Read {series["title"]} | Bloodline'
    description = series["description"]
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{html.escape(title)}</title><meta name="description" content="{html.escape(description, quote=True)}"><link rel="canonical" href="{canonical}">{social_head(canonical, title, description)}<link rel="icon" href="/favicon.ico"><link rel="stylesheet" href="/assets/reader.css"><link rel="stylesheet" href="/assets/catalog.css"></head><body>{nav("Read")}<main><section class="reader-hero"><div class="shell"><p class="eyebrow">Bloodline: Spirits of the Smokies</p><h1>{html.escape(series["title"])}</h1><p class="lede">{html.escape(series["description"])}</p><div class="actions"><a class="button" href="./{series["slug"]}/episode-{public[0]["number"]}/">Start reading</a><a class="button secondary" href="./{series["slug"]}/episode-{public[-1]["number"]}/">Latest public episode</a></div></div></section><section class="toc"><div class="shell"><div class="toc-head"><div><p class="eyebrow">Table of contents</p><h2>Follow the trail.</h2></div><p>{len(public)} episodes available free.</p></div><div class="episode-list">{"".join(cards)}</div>{advance_note}</div></section></main><footer class="site-footer">Bloodline: Spirits of the Smokies · Mason Rok</footer><!-- Cloudflare Web Analytics --><script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon="{{&quot;token&quot;:&quot;09f1ce1c2fae46a796a951a6a8edd5ee&quot;}}"></script><!-- End Cloudflare Web Analytics --></body></html>'''
    OUTPUT.mkdir(parents=True, exist_ok=True)
    path = OUTPUT / "index.html"
    path.write_text(seo["enhance_page"](retro["retro_index"](page), path.relative_to(ROOT)), encoding="utf-8")


def build_sitemap() -> None:
    seo["build_sitemap"](ROOT)


def main() -> None:
    config = json.loads(CONFIG.read_text(encoding="utf-8"))
    # Patreon access and the public reader archive are related but not the
    # same contract.  The latter is monotonic: an episode explicitly made
    # public here stays in the archive even if a Patreon post changes tier.
    public = [entry for entry in config["episodes"] if entry.get("website_public")]
    advance = [entry for entry in config["episodes"] if entry["status"] == "advance" and not entry.get("website_public")]
    if not public:
        raise ValueError("Publication manifest must contain at least one public episode")
    sources = []
    for entry in public:
        if not entry.get("published") or date.fromisoformat(entry["published"]) > date.today():
            raise ValueError(f'Public episode {entry["number"]} has an invalid publication date')
        current = reader_source(entry)
        archives = archived_reader_sources(entry)
        for source in (current, *archives.values()):
            if not source.is_file():
                raise FileNotFoundError(f'Public episode {entry["number"]} manuscript is missing: {source}')
        sources.append((current, archives))
    for index, (entry, (current, archives)) in enumerate(zip(public, sources, strict=True)):
        previous = public[index - 1] if index else None
        following = public[index + 1] if index + 1 < len(public) else None
        build_episode(entry, previous, following, config["series"], current, archives)
        for revision, source in archives.items():
            build_episode(entry, previous, following, config["series"], source, archives, revision)
    build_index(public, advance, config["series"])
    build_sitemap()
    print(f"Built {len(public)} public episodes in {OUTPUT}")


if __name__ == "__main__":
    main()
