"""Notify IndexNow of newly published or changed public canonical pages.

Run after a push to main. Wait until the exact new pages and verification key
are deployed before notifying the search service. Never read the manuscript.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import time
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError
from xml.etree import ElementTree as ET
import seo

ROOT = seo.ROOT
HOST = "bloodline.rook.works"
ENDPOINT = "https://api.indexnow.org/indexnow"
NS = "{http://www.sitemaps.org/schemas/sitemap/0.9}"
KEY = "267822ac164245d8ef717105764fe3f4"
KEY_PATH = KEY + ".txt"


def read_sitemap(data: bytes) -> dict[str, str]:
    pages = {}
    for element in ET.fromstring(data).findall(NS + "url"):
        url = element.findtext(NS + "loc") or ""
        parts = urlsplit(url)
        if (parts.scheme != "https" or parts.netloc != HOST or parts.query or
                parts.fragment or not re.fullmatch(r"/(?:[a-z0-9-]+/)*", parts.path)):
            raise ValueError(f"Unexpected sitemap URL: {url!r}")
        path = parts.path.lstrip("/") + "index.html"
        pages[url] = path
    return pages


def git_file(root: Path, ref: str, path: str) -> bytes | None:
    result = subprocess.run(("git", "-C", str(root), "show", f"{ref}:{path}"),
                            capture_output=True, check=False)
    return result.stdout if result.returncode == 0 else None


def candidates(root: Path, previous: str | None, initial: bool = False) -> dict[str, bytes]:
    current = read_sitemap((root / "sitemap.xml").read_bytes())
    if not initial:
        if not previous or not re.fullmatch(r"[0-9a-f]{40}", previous):
            raise ValueError("A verified previous commit SHA is required")
        old_sitemap = git_file(root, previous, "sitemap.xml")
        if old_sitemap is None:
            raise RuntimeError("Previous sitemap unavailable; refusing broad submission")
        older = read_sitemap(old_sitemap)
        initial = git_file(root, previous, KEY_PATH) is None
    else:
        older = {}
    changed = {}
    for url, path in current.items():
        file = root / path
        if not seo.indexable(file):
            raise RuntimeError(f"Non-indexable sitemap entry: {url}")
        data = file.read_bytes()
        head = data.decode("utf-8").partition("</head>")[0]
        if f'<link rel="canonical" href="{url}">' not in head:
            raise RuntimeError(f"Unexpected canonical: {url}")
        if initial or url not in older or data != git_file(root, previous, path):
            changed[url] = data
    return changed


def live_bytes(url: str, marker: str) -> bytes:
    request = Request(url + "?indexnow-check=" + marker, headers={
        "User-Agent": "Bloodline IndexNow deployment check", "Cache-Control": "no-cache"})
    with urlopen(request, timeout=15) as response:
        if response.status != 200 or urlsplit(response.geturl()).netloc != HOST:
            raise RuntimeError(f"Unexpected deployment response: {response.status}")
        return response.read()


def verify_deployed(pages: dict[str, bytes], marker: str, attempts: int = 24) -> None:
    for attempt in range(attempts):
        try:
            if live_bytes(seo.BASE + "/" + KEY_PATH, marker).strip() != KEY.encode():
                raise RuntimeError("Verification key not live yet")
            for url, expected in pages.items():
                if live_bytes(url, marker) != expected:
                    raise RuntimeError(f"Updated page not live yet: {url}")
            return
        except (HTTPError, URLError, TimeoutError, RuntimeError) as exc:
            if attempt + 1 == attempts:
                raise RuntimeError(f"Deployment was not verified: {exc}") from exc
            print(f"Waiting for deployment: {exc}", flush=True)
            time.sleep(20)


def submit(urls: list[str]) -> int:
    payload = json.dumps({"host": HOST, "key": KEY,
        "keyLocation": seo.BASE + "/" + KEY_PATH, "urlList": urls}).encode()
    request = Request(ENDPOINT, data=payload, headers={"Content-Type": "application/json; charset=utf-8"},
                      method="POST")
    with urlopen(request, timeout=30) as response:
        if response.status not in (200, 202):
            raise RuntimeError(f"Unexpected IndexNow response: {response.status}")
        return response.status


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", help="Previous main commit SHA")
    parser.add_argument("--initial", action="store_true", help="One-time enrollment of the current public sitemap")
    parser.add_argument("--dry-run", action="store_true", help="List URLs; no network requests")
    args = parser.parse_args()
    pages = candidates(ROOT, args.before, args.initial)
    if not pages:
        print("No changed indexable pages.")
        return
    for url in pages:
        print(url)
    if args.dry_run:
        return
    marker = str(int(time.time()))
    verify_deployed(pages, marker)
    status = submit(list(pages))
    print(f"IndexNow accepted {len(pages)} URLs (HTTP {status}).")


if __name__ == "__main__":
    main()
