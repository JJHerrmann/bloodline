"""Render deliberately selected public excerpts, never private case manuscripts."""
import html
import json
import re
from pathlib import Path
import retro_chrome
import seo

ROOT = Path(__file__).resolve().parent.parent


def render_excerpt(item):
    def inline(text):
        return re.sub(r'\*([^*\n]+)\*', r'<em>\1</em>', html.escape(text))
    paragraphs = re.split(r'\n+' if item['format'] == 'transcript' else r'\n\n+', item['excerpt'])
    rendered = []
    for p in paragraphs:
        if item['format'] == 'transcript' and re.match(r'^(?:Newsome|Hensley):', p):
            speaker, line = p.split(':', 1)
            rendered.append(f'<p><strong class="speaker">{html.escape(speaker)}:</strong>{inline(line)}</p>')
        else:
            rendered.append(f'<p>{inline(p)}</p>')
    return ''.join(rendered)


def render_preview(item, release):
    slug = item['slug']
    assert re.fullmatch(r'[a-z0-9-]+', slug)
    assert release['status'] == 'patreon-exclusive' and release['published'] and release['slug'] == slug
    patreon_url = release['url']
    assert retro_chrome.PATREON_POST_RE.fullmatch(patreon_url)
    words = len(re.findall(r"\b[\w'’-]+\b", item['excerpt']))
    assert words == item['words'] and 100 <= words <= 200
    esc = html.escape
    title = esc(item['title'])
    desc = esc(item['description'], quote=True)
    case_id = esc(item['caseId'])
    page = f'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} (Preview) | Shelton Observatory Case File</title><meta name="description" content="{desc}"><meta property="og:type" content="article"><meta property="og:site_name" content="Bloodline"><meta name="twitter:card" content="summary"><link rel="icon" href="/favicon.ico"><link rel="stylesheet" href="/assets/reader.css"></head><body><header class="site-header"><a href="/">Bloodline</a></header><main><header class="case-hero"><img src="/images/hootin-anne-newsome.webp" alt="Shelton Observatory"><div><p class="case-id">Shelton Observatory · Case File {case_id}</p><h1>{title}</h1><p class="case-deck">Free preview · Patreon-exclusive case file</p><div class="episode-meta-line"><span>{words} words</span><span>Full file on Patreon</span></div></div></header><div class="reading-tools" aria-label="Reading controls"><button type="button" data-size-down aria-label="Decrease text size">A−</button><button type="button" data-size-up aria-label="Increase text size">A+</button><button type="button" data-theme>Light / dark</button></div><article class="episode-copy case-copy" aria-label="Free case-file excerpt"><h2>{esc(item['heading'])}</h2>{render_excerpt(item)}</article><aside class="support" aria-label="Continue reading"><p class="eyebrow">End of preview</p><h2>The full case file is on Patreon.</h2><p>Available to paid patrons. Read the complete interview or attestation, correspondence, and research notes in the Shelton Observatory archive.</p><div class="actions"><a class="button" href="{esc(patreon_url,quote=True)}">Read the full case file on Patreon →</a><a class="button secondary" href="/read/#observatory">Return to case index</a></div></aside><footer class="episode-footer"><nav class="episode-nav" aria-label="Case file navigation"><span></span><a href="/read/#observatory">Case index</a><span></span></nav></footer></main><footer class="site-footer">Bloodline: Spirits of the Smokies · Mason Rok</footer><script src="/assets/reader.js"></script><!-- Cloudflare Web Analytics --><script type="module" src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon="{{&quot;token&quot;:&quot;09f1ce1c2fae46a796a951a6a8edd5ee&quot;}}"></script><!-- End Cloudflare Web Analytics --></body></html>'''
    relative = f'read/shelton-observatory/{slug}/index.html'
    return relative, seo.enhance_page(retro_chrome.chrome(page,'case','observatory'), relative)


def main():
    previews = json.loads(retro_chrome.PREVIEW_LEDGER.read_text())['previews']
    released = {e['caseId']: e for e in json.loads(retro_chrome.CASE_LEDGER.read_text())['caseFiles']}
    for item in previews:
        relative, page = render_preview(item, released[item['caseId']])
        path = ROOT / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(page, encoding='utf-8')
        print(f'Built {relative}: {item["words"]} words')
    seo.build_sitemap(ROOT)


if __name__ == '__main__':
    main()
