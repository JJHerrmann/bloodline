"""Shared public reader masthead, navigation and theme assets."""
import html
import re

LINKS = (
    ("home", "/", "Home"), ("read", "/read/", "Episode index"),
    ("observatory", "/read/#observatory", "Observatory"),
    ("status", "/status/", "Status"), ("workshop", "/workshop/", "Workshop"),
    ("tumblr", "https://www.tumblr.com/bloodlinespirits", "Tumblr"),
)
SEAL = '<span class="retro-seal" aria-hidden="true"></span>'
OBS_SEAL = '<img class="retro-seal observatory-seal" src="/assets/retro/observatory-seal.png" width="44" height="44" alt="">'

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
    page = page.replace("</head>", '<link rel="stylesheet" href="/assets/retro.css?v=1"><script src="/assets/retro-theme.js?v=1"></script></head>', 1)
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
    return page.replace("</body>", "</div></body>", 1)

CASE_SAMPLER = "/read/shelton-observatory/voices-at-lovers-leap/"
PATREON = "https://www.patreon.com/c/masonrok"

def retro_index(page):
    # Pull only published reader cards from the existing ledger-built index.
    pattern = re.compile(r'<a class="episode-card" href="([^"]+)"><span class="episode-number">(Episode \d+)</span><span class="episode-copyline"><h3>(.*?)</h3>.*?</a>', re.S)
    episodes = pattern.findall(page)
    if not episodes:
        raise ValueError("Episode index is missing its public catalog")
    rows = "".join(f'<li><a href="{url}"><span>{number}</span><span>{title}</span></a></li>' for url, number, title in episodes)
    # This catalog is teaser copy only. No supplemental manuscripts are read,
    # and no unpublished file is advertised as available to buy.
    cases = (
        ("SO-18-LL-04", "The Voices at Lover’s Leap", "Free · full case",
         "He heard his dead girlfriend calling from the overlook. Then he went back.",
         CASE_SAMPLER, "Read the full case file"),
        ("SO-02-VD-12", "The Void Deer", "Preview · also on Patreon",
         "On paper, he was 36. He put his age closer to 50.",
         PATREON, "Visit Mason Rok on Patreon"),
        ("SO-A-86-GW-06", "The Walking Prison", "Forthcoming · preview",
         "The regiment is still drafting.", "", ""),
        ("SO-25-MI-05", "Mysterious Instance", "Preview only",
         "The Max Patch buoy read 97.41 inHg. One second later: NULL.", "", ""),
    )
    case_rows = "".join(
        f'<li><div class="retro-case-meta"><span>{code}</span><span class="retro-tag">{tag}</span></div><h3>{title}</h3><p>{hook}</p>'
        + (f'<a href="{href}">{label}</a>' if href else '') + '</li>'
        for code, title, tag, hook, href, label in cases
    )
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
