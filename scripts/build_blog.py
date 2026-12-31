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

def page(title: str, description: str, body: str, *, article_date: str = "") -> str:
    article_meta = f'<meta property="article:published_time" content="{escape(article_date)}">' if article_date else ""
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{escape(title)}</title><meta name="description" content="{escape(description)}">
<meta property="og:type" content="{'article' if article_date else 'website'}">{article_meta}
<meta property="og:site_name" content="Bloodline">
<meta name="twitter:card" content="summary">
<link rel="icon" href="/favicon.ico"><link rel="stylesheet" href="/assets/reader.css">
<link rel="stylesheet" href="/assets/blog.css"></head><body>
<header class="site-header"></header>
<main class="blog-page">{body}</main>
<footer class="site-footer">Bloodline: Spirits of the Smokies · Mason Rok</footer>
<!-- Cloudflare Web Analytics --><script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon="{{&quot;token&quot;:&quot;09f1ce1c2fae46a796a951a6a8edd5ee&quot;}}"></script><!-- End Cloudflare Web Analytics -->
</body></html>
"""

def write_page(path: str, title: str, description: str, body: str, article_date: str = "") -> None:
    target = ROOT / path
    target.parent.mkdir(parents=True, exist_ok=True)
    content = retro_chrome.chrome(page(title, description, body, article_date=article_date), "blog", "blog")
    target.write_text(seo.enhance_page(content, path), encoding="utf-8")

def build() -> None:
    posts = json.loads(SOURCE.read_text(encoding="utf-8"))["posts"]
    seen: set[str] = set()
    cards = []
    for post in sorted(posts, key=lambda p: p["date"], reverse=True):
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
        prose = "\n".join(f"<p>{escape(p)}</p>" for p in post["paragraphs"])
        article = f"""
<p class="blog-back"><a href="/blog/">← Blog archive</a></p>
<article class="blog-article">
<header class="blog-header"><p class="eyebrow">{category}</p>
<h1>{heading}</h1><p class="blog-byline">By Mason Rok · {date_header}</p></header>
<div class="blog-prose">{prose}</div>
<p class="blog-origin">Originally published on <a href="{escape(post["source"])}">Tumblr</a>.</p>
</article>
<aside class="blog-related"><p class="eyebrow">From the world of Bloodline</p><h2>Spirits of the Smokies</h2>
<p>An Appalachian supernatural mystery serial by Mason Rok.</p>
<p><a href="/read/garnet-shield/episode-0/">Start the free prologue</a> · <a href="/read/#observatory">Shelton Observatory case files</a></p>
</aside>
"""
        write_page(f"blog/{slug}/index.html", f'{post["title"]} | Bloodline Blog', post["description"], article, date_value)
        cards.append(f"""<article class="blog-entry">
<p class="eyebrow">{category} · {date_header}</p>
<h2><a href="/blog/{slug}/">{heading}</a></h2><p>{escape(post["description"])}</p>
<p><a href="/blog/{slug}/">Read the essay →</a></p></article>""")
    body = """<header class="blog-header"><p class="eyebrow">Mason Rok</p><h1>Blog</h1>
<p class="blog-deck">Appalachian folklore, worldbuilding and notes on writing <em>Bloodline: Spirits of the Smokies</em>.</p></header>""" + "\n".join(cards)
    write_page("blog/index.html", "Appalachian Folklore, Folk Horror & Worldbuilding | Bloodline Blog",
               "Essays by Mason Rok on Appalachian folklore, folk horror, mythology, writing and the world of Bloodline: Spirits of the Smokies.", body)
    # Refresh the existing homepage teaser from the latest explicitly public post.
    if posts:
        newest = max(posts, key=lambda p: p["date"])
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
