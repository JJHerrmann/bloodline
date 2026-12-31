"""Shared public reader masthead, navigation and theme assets."""
import html
import json
import re
from pathlib import Path

LINKS = (
    ("home", "/", "Home"), ("read", "/read/", "Episode index"),
    ("observatory", "/read/#observatory", "Observatory"),
    ("blog", "/blog/", "Blog"),
    ("tumblr", "https://bloodlinespirits.tumblr.com/", "Tumblr"),
)
SOCIAL_LINKS = (
    ("Bluesky", "https://bsky.app/profile/masonrok.bsky.social"),
    ("Threads", "https://www.threads.com/@masonrok"),
    ("Instagram", "https://www.instagram.com/masonrok/"),
    ("Tumblr", "https://bloodlinespirits.tumblr.com/"),
    ("YouTube", "https://www.youtube.com/@MasonRokAuthor"),
    ("Patreon", "https://www.patreon.com/masonrok"),
    ("Ko-fi", "https://ko-fi.com/mindpalacegarden"),
)

def add_social_footer(page):
    """Attach one accessible shared social nav to the final site footer."""
    if 'class="retro-socials"' in page:
        return page
    footer_ends = list(re.finditer(r"</footer>", page))
    if not footer_ends:
        return page
    links = " · ".join(f'<a href="{html.escape(url, quote=True)}">{html.escape(label)}</a>'
                       for label, url in SOCIAL_LINKS)
    nav = ('<nav class="retro-socials" aria-label="Mason Rok social links">'
           '<strong>Find Mason Rok:</strong> ' + links + '</nav>')
    end = footer_ends[-1].start()
    return page[:end] + nav + page[end:]

SEAL = '<span class="retro-seal" aria-hidden="true"></span>'
OBS_SEAL = '<span class="retro-seal observatory-seal" aria-hidden="true"></span>'

def chrome(page, kind, active):
    links = "".join(
        f'<li><a href="{href}"' + (' aria-current="page"' if key == active else '') + f'>{html.escape(label)}</a></li>'
        for key, href, label in LINKS
    )
    header = (
        '<a class="retro-skip" href="#main-content">Skip to content</a>'
        '<header class="retro-mast"><a href="/" aria-label="Bloodline home">'
        '<img src="/assets/retro/bloodline-wordmark.webp" width="905" height="316" alt="Bloodline"></a>'
        '<p><strong>Spirits of the Smokies</strong>An Appalachian serial by Mason Rok</p></header>'
        f'<nav class="retro-nav" aria-label="Main navigation"><ul>{links}</ul>'
        '<button type="button" data-theme hidden>Light mode</button></nav>'
    )
    page, count = re.subn(r'<header class="(?:site-header|masthead shell|nav shell)">.*?</header>', "", page, count=1, flags=re.S)
    if count != 1:
        raise ValueError(f"Missing legacy header for {kind}")
    page = page.replace("</head>", '<link rel="stylesheet" href="/assets/retro.css?v=3"><script src="/assets/retro-theme.js?v=1"></script></head>', 1)
    page = page.replace("<body>", f'<body class="retro retro-{kind}"><div class="retro-shell">{header}', 1)
    page = re.sub(r'<main(?=[\s>])', '<main id="main-content"', page, count=1)
    # Remove the redundant reader-local theme button; the new masthead toggle
    # works everywhere and uses the same saved preference.
    page = re.sub(r'<button type="button" data-theme>Light / dark</button>', '', page, count=1)
    if kind == "episode":
        page = page.replace('<header class="episode-header"><p', '<header class="episode-header">'+SEAL+'<p', 1)
    if kind == "case":
        page = re.sub(r'(<header class="case-hero">)<img[^>]+>', lambda m: m[1]+OBS_SEAL, page, count=1)
        page = page.replace('href="/#field-note">Return to the archive', 'href="/read/#observatory">Return to the case index')
    return add_social_footer(page.replace("</body>", "</div></body>", 1))

CASE_SAMPLER = "/read/shelton-observatory/voices-at-lovers-leap/"
PATREON = "https://www.patreon.com/c/masonrok"

CASE_LEDGER = Path(__file__).resolve().parent.parent / "content" / "supplements.json"
PREVIEW_LEDGER = CASE_LEDGER.with_name("observatory-previews.json")
PATREON_POST_RE = re.compile(r"https://www\.patreon\.com/masonrok/posts/[a-zA-Z0-9-]+(?:/)?$")


def observatory_case_rows(ledger=None):
    # Only approved marketing teasers are rendered; no case-file manuscript is read.
    cases = (
        ("SO-18-LL-04", "The Voices at Lover’s Leap", "Free · full case",
         "He heard his dead girlfriend calling from the overlook. Then he went back.",
         CASE_SAMPLER, "Read the full case file"),
        ("SO-02-VD-12", "The Void Deer", "Preview · also on Patreon",
         "On paper, he was 36. He put his age closer to 50.",
         PATREON, "Visit Mason Rok on Patreon"),
        ("SO-A-86-GW-06", "The Walking Prison", "Forthcoming · preview",
         "In 1886, a Shelton Laurel survivor confronts Colonel James Keith on the ridge above the mass grave.", "", ""),
        ("SO-25-MI-05", "Mysterious Instance", "Preview only",
         "The Max Patch buoy read 97.41 inHg. One second later: NULL.", "", ""),
    )
    if ledger is None:
        ledger = json.loads(CASE_LEDGER.read_text(encoding="utf-8"))["caseFiles"]
    paid = {e["caseId"]: e for e in ledger if e.get("status") == "patreon-exclusive"
            and e.get("published") and PATREON_POST_RE.fullmatch(e.get("url") or "")}
    previews = {e["caseId"]: e["slug"] for e in json.loads(PREVIEW_LEDGER.read_text(encoding="utf-8"))["previews"]} if PREVIEW_LEDGER.is_file() else {}
    cards = []
    for code, title, tag, hook, href, label in cases:
        if code in paid:
            tag, href, label = ("Preview" if code in previews else "Patreon-exclusive"), paid.pop(code)["url"], "Read the case file on Patreon →"
        cards.append((code, title, tag, hook, href, label))
    for code, entry in paid.items():
        cards.append((code, entry["title"], "Preview" if code in previews else "Patreon-exclusive", "A case file from the Shelton Observatory archive.", entry["url"], "Read the case file on Patreon →"))
    def links(code, tag, href, label):
        preview = previews.get(code)
        prefix = f'<a href="/read/shelton-observatory/{preview}/">Read the free preview</a> · ' if tag == "Preview" and preview and re.fullmatch(r"[a-z0-9-]+", preview) else ""
        return prefix + (f'<a href="{html.escape(href, quote=True)}">{html.escape(label)}</a>' if href else "")
    return "".join(
        f'<li><div class="retro-case-meta"><span>{html.escape(code)}</span><span class="retro-tag">{html.escape(tag)}</span></div><h3>{html.escape(title)}</h3><p>{html.escape(hook)}</p>'
        + links(code, tag, href, label) + '</li>'
        for code, title, tag, hook, href, label in cards
    )

def retro_index(page):
    # Pull only published reader cards from the existing ledger-built index.
    pattern = re.compile(r'<a class="episode-card" href="([^"]+)"><span class="episode-number">(Episode \d+)</span><span class="episode-copyline"><h3>(.*?)</h3>.*?</a>', re.S)
    episodes = pattern.findall(page)
    if not episodes:
        raise ValueError("Episode index is missing its public catalog")
    rows = "".join(f'<li><a href="{url}"><span>{number}</span><span>{title}</span></a></li>' for url, number, title in episodes)
    case_rows = observatory_case_rows()
    found_advance = re.search(r'<aside class="advance">.*?</aside>', page, re.S)
    advance = found_advance[0] if found_advance else ""
    main = f'''<main class="index-page">
<h1>Episode index</h1>
<p class="index-intro">Read <em>The Garnet Shield</em> in order. The episodes in the main list are free. Shelton Observatory case files are optional and have their own access labels.</p>
<p class="index-jump"><a href="#garnet-shield">Main serial</a><a href="#observatory">Shelton Observatory</a></p>
<div class="index-columns">
<section id="garnet-shield" aria-labelledby="garnet-title"><div class="retro-label">{SEAL}<div><p class="eyebrow">Free to read</p><h2 id="garnet-title">The Garnet Shield</h2></div></div><ol class="retro-episodes" start="0">{rows}</ol>{advance}</section>
<section id="observatory" aria-labelledby="observatory-title"><div class="retro-label">{OBS_SEAL}<div><p class="eyebrow">Supplemental case files</p><h2 id="observatory-title">Shelton Observatory</h2></div></div><ol class="retro-cases">{case_rows}</ol></section>
</div></main>'''
    return chrome(re.sub(r'<main>.*?</main>', lambda _: main, page, count=1, flags=re.S), "index", "read")
