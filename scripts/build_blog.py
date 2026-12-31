"""Build the public blog from explicitly published, author-written posts only."""
from __future__ import annotations

import html
import json
import re
from datetime import date
from pathlib import Path

import retro_chrome
import seo

ROOT = Path(__file__).resolve().parent.parent
SOURCE = ROOT / "content/blog.json"

def escape(value: str) -> str:
    return html.escape(value, quote=True)

def date_label(value: str) -> str:
    day = date.fromisoformat(value)
    return f"{day.strftime('%B')} {day.day}, {day.year}"

def page(title: str, description: str, body: str, *, article_date: str = "", noindex: bool = False) -> str:
    article_meta = f'<meta property="article:published_time" content="{escape(article_date)}">' if article_date else ""
    robots = '<meta name="robots" content="noindex,follow">' if noindex else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
<meta property="og:type" content="{'article' if article_date else 'website'}">{article_meta}
<meta property="og:site_name" content="Bloodline">{robots}
<meta name="twitter:card" content="summary">
<link rel="icon" href="/favicon.ico"><link rel="stylesheet" href="/assets/reader.css">
<link rel="stylesheet" href="/assets/blog.css"></head><body>
<header class="site-header"></header>
<main class="blog-page">{body}</main>
<footer class="site-footer">Bloodline: Spirits of the Smokies · Mason Rok</footer>
<!-- Cloudflare Web Analytics --><script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon="{{&quot;token&quot;:&quot;09f1ce1c2fae46a796a951a6a8edd5ee&quot;}}"></script><!-- End Cloudflare Web Analytics -->
</body></html>
"""

def write_page(path: str, title: str, description: str, body: str, article_date: str = "", *, noindex: bool = False) -> None:
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    content = retro_chrome.chrome(page(title, description, body, article_date=article_date, noindex=noindex), "blog", "blog")
    target.write_text(seo.enhance_page(content, path), encoding="utf-8")

def build() -> None:
    data = json.loads(SOURCE.read_text(encoding="utf-8"))
    posts = data["posts"]
    topics = data["topics"]
    topic_posts = {tag: [] for tag in topics}
    for tag in topics:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", tag):
            raise ValueError(f"Invalid topic slug: {tag}")
    def tag_links(tags, counts=False):
        if not tags:
            return ""
        links = []
        for tag in tags:
            label = escape(topics[tag]["label"])
            count = f' ({len(topic_posts[tag])})' if counts else ""
            links.append(f'<a href="/blog/tag/{tag}/">{label}{count}</a>')
        return '<nav class="blog-tags" aria-label="Topics"><strong>Topics:</strong> ' + " · ".join(links) + '</nav>'
    # Populate the topic index before rendering links and counts.
    for post in posts:
        for tag in post["tags"]:
            topic_posts[tag].append(post)
    post_cards = {}

    seen: set[str] = set()
    cards = []
    for post in sorted(posts, key=lambda p: (p["date"], p["slug"] == "spine-of-ymir"), reverse=True):
        slug = post["slug"]
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug) or slug in seen:
            raise ValueError(f"Invalid or duplicate post slug: {slug}")
        seen.add(slug)
        if not post["paragraphs"] or not all(isinstance(p, str) and p.strip() for p in post["paragraphs"]):
            raise ValueError(f"Missing article text: {slug}")
        date_value = date.fromisoformat(post["date"]).isoformat()
        date_header = f'<time datetime="{date_value}">{date_label(date_value)}</time>'
        heading = escape(post["title"])
        category = escape(post["category"])
        def paragraph(text):
            result = escape(text)
            for phrase in post.get("emphasis", []):
                escaped = escape(phrase)
                result = result.replace(escaped, f"<em>{escaped}</em>")
            return f"<p>{result}</p>"
        paragraphs = [paragraph(p) for p in post["paragraphs"]]
        prose = "\n".join(paragraphs)
        original_links = "".join(f'<p class="blog-origin"><a href="{escape(link["url"])}">{escape(link["label"])}</a></p>' for link in post.get("links", []))
        tags = tag_links(post["tags"])
        figure = ""
        if picture := post.get("image"):
            src = picture["src"]
            if not re.fullmatch(r"/images/blog/[a-zA-Z0-9._-]+", src) or not (ROOT / src.lstrip("/")).is_file():
                raise ValueError(f"Missing or invalid blog image: {src}")
            width, height = picture["width"], picture["height"]
            if not all(type(v) is int and v > 0 for v in (width, height)):
                raise ValueError("Image dimensions must be positive integers")
            img = f'<img src="{escape(src)}" width="{width}" height="{height}" alt="{escape(picture["alt"])}">'
            css_class = "blog-map" if picture.get("placement") == "wide" else "blog-inset"
            credit = ""
            if attribution := picture.get("credit"):
                credit = (f'<small class="blog-image-credit">{escape(attribution.get("label", "Map"))}: <a href="{escape(attribution["source"])}">{escape(attribution["creator"])}, Wikimedia Commons</a> · '
                          f'<a href="{escape(attribution["license_url"])}">{escape(attribution["license"])}</a> · {escape(attribution["note"])}</small>')
            if related := picture.get("related_source"):
                credit += f'<small class="blog-image-credit"><a href="{escape(related["url"])}">{escape(related["label"])}</a></small>'
            if css_class == "blog-map":
                img = f'<a href="{escape(src)}" aria-label="{escape(picture.get("open_label", "Open the full-size geological map"))}">{img}</a>'
            figure = (f'<figure class="{css_class}">{img}'
                      f'<figcaption>{escape(picture["caption"])}</figcaption>{credit}</figure>')
            if css_class == "blog-map":
                at = picture.get("after_paragraph", 0)
                if type(at) is not int or not 0 <= at <= len(paragraphs):
                    raise ValueError("Invalid image paragraph position")
                paragraphs.insert(at, figure)
                prose = "\n".join(paragraphs)
                figure = ""
        article = f"""
<p class="blog-back"><a href="/blog/">← Blog archive</a></p>
<article class="blog-article">
<header class="blog-header"><p class="eyebrow">{category}</p>
<h1>{heading}</h1><p class="blog-byline">By Mason Rok · {date_header}</p></header>
<div class="blog-prose">{figure}{prose}</div>
{original_links}
<p class="blog-origin">Originally published on <a href="{escape(post["source"])}">{escape(post.get("source_label", "Tumblr"))}</a>.</p>
{tags}
</article>
<aside class="blog-related"><p class="eyebrow">From the world of Bloodline</p><h2>Spirits of the Smokies</h2>
<p>An Appalachian supernatural mystery serial by Mason Rok.</p>
<p><a href="/read/garnet-shield/episode-0/">Start the free prologue</a> · <a href="/read/#observatory">Shelton Observatory case files</a></p>
</aside>
"""
        write_page(f"blog/{slug}/index.html", f'{post["title"]} | Bloodline Blog', post["description"], article, date_value)
        card = f"""<article class="blog-entry">
<p class="eyebrow">{category} · {date_header}</p>
<h2><a href="/blog/{slug}/">{heading}</a></h2><p>{escape(post["description"])}</p>
<p><a href="/blog/{slug}/">Read the post →</a></p>{tags}</article>"""
        cards.append(card)
        post_cards[slug] = card
    body = """<header class="blog-header"><p class="eyebrow">Mason Rok</p><h1>Blog</h1>
<p class="blog-deck">Appalachian folklore, regional history, worldbuilding and notes on writing <em>Bloodline: Spirits of the Smokies</em>.</p></header>""" + tag_links([tag for tag in topics if topic_posts[tag]], counts=True) + "\n".join(cards)
    write_page("blog/index.html", "Appalachian Folklore, Folk Horror & Worldbuilding | Bloodline Blog",
               "Essays by Mason Rok on Appalachian folklore, folk horror, mythology, writing and the world of Bloodline: Spirits of the Smokies.", body)
    for tag, selected in topic_posts.items():
        if not selected:
            continue
        topic = topics[tag]
        label = escape(topic["label"])
        desc = topic["description"]
        articles = "\n".join(post_cards[p["slug"]] for p in sorted(selected, key=lambda p: p["date"], reverse=True))
        body = f'<p class="blog-back"><a href="/blog/">← All posts</a></p><header class="blog-header"><p class="eyebrow">Topic archive</p><h1>{label}</h1><p class="blog-deck">{escape(desc)}</p></header>' + articles
        # Keep single-post archives available to visitors without asking search
        # engines to index near-duplicate, thin landing pages.
        write_page(f"blog/tag/{tag}/index.html", f'{topic["label"]} | Bloodline Blog Topics', desc, body, noindex=len(selected) < 2)
    # Refresh the existing homepage teaser from the latest explicitly public post.
    if posts:
        newest = max(posts, key=lambda p: (p["date"], p["slug"] == "spine-of-ymir"))
        latest = (f'<section id="latest-blog"><h2>From the Blog</h2><p>'
                  f'<a href="/blog/{newest["slug"]}/">{escape(newest["title"])}</a><br>'
                  f'{escape(newest["category"])} · {date_label(newest["date"])}</p>'
                  '<a href="/blog/">All essays →</a></section>')
        homepage = ROOT / "index.html"
        original = homepage.read_text(encoding="utf-8")
        updated, count = re.subn(r'<section id="latest-blog">.*?</section>', lambda _: latest, original, count=1, flags=re.S)
        if count != 1:
            raise ValueError("Homepage blog teaser marker is missing")
        if original != updated:
            homepage.write_text(updated, encoding="utf-8")
    seo.build_sitemap(ROOT)

if __name__ == "__main__":
    build()
