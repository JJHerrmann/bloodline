# Bloodline website

Static website for **Bloodline: Spirits of the Smokies** by Mason Rok.

The repository is intentionally stored inside the Bloodline area of the
Runagarthur Obsidian vault. It is the publishing layer, not the canonical home
of the manuscript.

## Releases

Episodes release on the `scheduled paid post` / `scheduled free post` dates in
their vault YAML. `scripts/publish_from_schedule.py` runs daily from the
`bloodline-publish.timer` user unit, in its own clone at
`~/.local/share/bloodline-publisher/site`. It does not check Patreon, so move
the date if a post slips. Edits to already-public episodes go live on its next
run.

Each free episode is built from `Episode N.md`. To publish earlier editions
alongside it, set `reader_revision` to the current draft number and list each
approved archive source in `reader_drafts` in `content/publication.json`. The
keys are draft numbers and the paths are relative to the episode source
directory, under `Archive/`. These editions are built when the episode is free
on the website and are linked from its reader page.

The Patreon sync workflow is manual-only; its login stopped working.

## Content boundary

- Canonical episode drafts: `../Garnet Shield/Writing/Episodes/`
- Canonical supplemental drafts: `../Shelton Observatory/Writing/`
- Generated reader pages and manifests: `scenes/`
- Public landing page: `index.html`
- Alpha-reader login: `alpha/`
- Images and video: `images/` and `video/`

Do not edit generated episode HTML when changing story prose. Edit the episode
Markdown in the vault and regenerate the reader pages.

## Generate the current reader pages

From the repository root:

```bash
python scripts/generate_scenes.py
```

Build the public Shelton Observatory case files from their canonical vault
sources with:

```bash
python scripts/build_supplements.py
```

### Text-message callouts

Shelton Observatory sources can mark a text exchange with Obsidian's native
callout syntax. The supplemental builder renders each separated paragraph as
an outgoing iPhone-style message bubble:

```markdown
> [!text-message]
> **From:** Anne Newsome
> **To:** Nico Shelton
> **Status:** Delivered
>
> First message.
>
> Second message.
```

### Letter correspondence

Roughly half the case files frame their intro/stinger as a plain letter
instead of a text exchange (Nico &lt;-&gt; Director Stane, Director &lt;-&gt;
Mountreich, etc.) rather than the `[!text-message]` callout above. No special
syntax is needed: any paragraph block that sits between top-level `---` rules,
isn't a `[!text-message]` callout, and doesn't contain a heading is treated as
a letter and rendered as an italic parchment-style box, with its closing
signature broken onto its own lines and styled separately from the body.

Because the vault is written for Obsidian's lenient line-break rendering
(every newline is a visual break) rather than strict CommonMark hard breaks,
lines inside a letter paragraph are joined with `<br>`, not a space — so a
short address or signature block should be written one line per line, e.g.:

```markdown
Dear Director,
It's come to my attention that...

Truly,
Nicodemus Shelton
Chairman of the Shelton Observatory
```

### Shelton Observatory share cards

Shelton Observatory case-file links can use either a dedicated editorial card
or the file's credited researcher portrait. Configure this per case with
`share_image`, `share_image_width`, and `share_image_height` in the canonical
source frontmatter.

The Voices at Lover's Leap uses Anne's landscape social crop at
`images/shelton-observatory-anne-share-card.jpg`; her reusable page portrait is
`images/hootin-anne-newsome.webp`. Both are adapted from a photograph by Ron
Lach on Pexels; source and license details are recorded in `CREDITS.md`.

Generic, currently non-canonical interviewer portraits live in
`images/shelton-interviewers/`. They are numbered rather than named so using a
portrait does not establish a character until the corresponding case-file
source identifies the interviewer. The initial pool is:

- `interviewer-01.webp` — younger male field investigator
- `interviewer-02.webp` — mid-career Black woman interviewer
- `interviewer-03.webp` — veteran woman oral historian
- `interviewer-04.webp` — Latino male folklorist/audio researcher
- `interviewer-05.webp` — South Asian American woman signal-analysis researcher
- `interviewer-06.webp` — white Appalachian male instrumentation and maintenance technician

General Patreon and Ko-fi links use the owned `go.rook.works/patreon/` and
`go.rook.works/kofi/` redirects. Those routes record anonymous aggregate click
counts before continuing to the external support page; tier checkout and
individual post links continue to point directly at their exact destinations.

To generate from another source directory temporarily:

```bash
BLOODLINE_SOURCE_DIR=/absolute/path/to/episodes python scripts/generate_scenes.py
```

## Planned public structure

The route and content plan is documented in [`docs/SITE_STRUCTURE.md`](docs/SITE_STRUCTURE.md).

### Blog
The Blog is separate from the fictional reader archive. Add only approved, public
author posts to `content/blog.json` (slug, original title, publication date,
category, description, original-post URL, topic-tag slugs and author-written paragraphs). Define topic names and descriptions in the same ledger. Single-post topic archives are noindex/follow, and topics with two or more posts are included in the sitemap. Run
`python scripts/build_blog.py` to generate the archive, individual essay pages,
latest homepage teaser and sitemap. Original prose is escaped rather than
rewritten; paragraphs retain the author's wording. Draft and submission-only
essays belong outside the site checkout until explicitly authorized for release.

### Search metadata

`scripts/seo.py` is the shared SEO layer used by the reader, supplementary case-file, and scene generators. Edit its page-specific title/description overrides when needed; `python scripts/seo.py` reapplies those values to existing HTML and rebuilds the sitemap without reading or publishing manuscripts. Case overrides cover known future titles without creating their pages. Existing alpha, spoiler, legacy, and editorial noindex policies remain in place; stream controls and overlays are also excluded from indexing.

Run `python -m unittest discover -s scripts -p 'test_seo.py'` to check unique metadata, canonicals, structured data, links, and sitemap rules.

## Search discovery

The public sitemap is generated by `scripts/seo.py`. Static public reader pages
use the last tracked content change, not a site-wide build timestamp. Dynamic
Workshop and Status dashboards omit optional lastmod dates.

The IndexNow workflow runs after main pushes touching public HTML or the sitemap,
selects only changed/new canonical indexable URLs, verifies the deployed HTML and
public verification key, then sends one notification batch. The initial key
installation enrolls the current public sitemap. No private drafts, utility
pages, or advance episodes are submitted. The workflow is read-only and does
not alter publishing. HTTP 200/202 means received, not guaranteed indexing.
Google Search Console remains separate.

Run a dry check with `python3 scripts/indexnow.py --before <previous-main-sha> --dry-run`.
For manual public HTML edits, regenerate the sitemap with
`python3 scripts/seo.py` before committing.
