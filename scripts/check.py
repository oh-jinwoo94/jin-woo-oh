#!/usr/bin/env python3
"""Check the site before committing. Exits 1 if anything is broken.

Usage: python3 scripts/check.py

Errors (must fix):
  - a page links to a local file that doesn't exist
  - a file in assets/ that no page uses (stale)
  - JSON-LD that doesn't parse
  - "last updated" dates that disagree (fix with scripts/set-date.py)
  - sitemap.xml and the pages out of step, or a wrong canonical URL
  - hreflang alternates that don't point back at each other
  - a search-engine verification tag missing from index.html
  - a term from .private-terms (gitignored, one per line) on a public file
  - ko.html out of date with index.html and i18n/ko.html
Warnings (worth a look):
  - a missing <title> or meta description
  - a Korean meta description over 80 characters (Naver's limit)
"""
import html.parser
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DOMAIN = (ROOT / "CNAME").read_text().strip()
BASE = f"https://{DOMAIN}"
VERIFICATION_TAGS = ("google-site-verification", "msvalidate.01", "naver-site-verification")
PUBLIC_TEXT = ("*.html", "*.txt", "*.xml", "*.md", "i18n/*.html", "assets/css/theme.css")

errors: list[str] = []
warnings: list[str] = []


class Page(html.parser.HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[str] = []
        self.meta: dict[str, str] = {}
        self.links: list[dict[str, str]] = []
        self.lang = ""
        self.title = ""
        self._in_title = False

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang", "")
        if tag == "title":
            self._in_title = True
        if tag == "meta" and "name" in a:
            self.meta[a["name"]] = a.get("content", "")
        if tag == "link":
            self.links.append(a)
        for key in ("src", "href", "data-image-url"):
            if a.get(key):
                self.refs.append(a[key])

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False

    def handle_data(self, data):
        if self._in_title:
            self.title += data


def url_for(page: pathlib.Path) -> str:
    return f"{BASE}/" if page.name == "index.html" else f"{BASE}/{page.stem}"


def is_local(ref: str) -> bool:
    return bool(ref) and not re.match(r"^(https?:|mailto:|tel:|data:|javascript:|#)", ref)


def main() -> int:
    pages = sorted(ROOT.glob("*.html"))
    parsed = {}
    used: set[pathlib.Path] = set()

    for page in pages:
        text = page.read_text(encoding="utf-8")
        p = Page()
        p.feed(text)
        parsed[page] = p

        # Local references, including fetch('...') in scripts
        # and absolute URLs to our own assets (og:image, JSON-LD "image")
        refs = p.refs + re.findall(r"fetch\(['\"]([^'\"]+)['\"]\)", text)
        refs += re.findall(re.escape(BASE) + r"/(assets/[^\"'\s<>)]+)", text)
        for ref in refs:
            if not is_local(ref):
                continue
            target = (ROOT / ref.split("#")[0].split("?")[0]).resolve()
            if not target.exists():
                errors.append(f"{page.name}: links to missing file '{ref}'")
            used.add(target)

        # JSON-LD
        for block in re.findall(r'<script type="application/ld\+json">(.*?)</script>', text, re.S):
            try:
                json.loads(block)
            except json.JSONDecodeError as e:
                errors.append(f"{page.name}: JSON-LD doesn't parse ({e})")

        # Canonical
        canon = [l.get("href") for l in p.links if l.get("rel") == "canonical"]
        if canon != [url_for(page)]:
            errors.append(f"{page.name}: canonical should be {url_for(page)}, found {canon}")

        # Title and description
        if not p.title.strip():
            warnings.append(f"{page.name}: no <title>")
        desc = p.meta.get("description", "")
        if not desc:
            warnings.append(f"{page.name}: no meta description")
        elif p.lang == "ko" and len(desc) > 80:
            warnings.append(f"{page.name}: Korean description is {len(desc)} characters (Naver suggests 80 or fewer)")

    # Stale assets
    for f in sorted((ROOT / "assets").rglob("*")):
        if f.is_file() and f.resolve() not in used and f.suffix != ".css":
            errors.append(f"stale asset, used by no page: {f.relative_to(ROOT)}")
    for css in ("assets/css/site.css", "assets/css/theme.css"):
        if (ROOT / css).resolve() not in used:
            errors.append(f"{css} isn't loaded by any page")

    # Dates
    dates: dict[str, set[str]] = {}
    for page in pages:
        text = page.read_text(encoding="utf-8")
        for d in re.findall(r'"dateModified": "(\d{4}-\d{2}-\d{2})', text):
            dates.setdefault(d, set()).add(f"{page.name} dateModified")
        for d in re.findall(r'<time datetime="(\d{4}-\d{2}-\d{2})"', text):
            dates.setdefault(d, set()).add(f"{page.name} footer")
    for d in re.findall(r"Last updated: (\d{4}-\d{2}-\d{2})", (ROOT / "llms.txt").read_text(encoding="utf-8")):
        dates.setdefault(d, set()).add("llms.txt")
    sitemap = (ROOT / "sitemap.xml").read_text(encoding="utf-8")
    for d in re.findall(r"<lastmod>([^<]+)</lastmod>", sitemap):
        dates.setdefault(d, set()).add("sitemap.xml")
    if len(dates) > 1:
        detail = "; ".join(f"{d}: {', '.join(sorted(w))}" for d, w in sorted(dates.items()))
        errors.append(f"dates disagree, run scripts/set-date.py ({detail})")

    # Sitemap and pages
    locs = set(re.findall(r"<loc>([^<]+)</loc>", sitemap))
    expected = {url_for(p) for p in pages}
    for missing in sorted(expected - locs):
        errors.append(f"sitemap.xml is missing {missing}")
    for extra in sorted(locs - expected):
        errors.append(f"sitemap.xml lists {extra}, which has no page")

    # hreflang pairs point back at each other
    by_url = {url_for(p): p for p in pages}
    for page, p in parsed.items():
        for link in p.links:
            if link.get("rel") != "alternate" or not link.get("hreflang") or link["href"] == url_for(page):
                continue
            other = by_url.get(link["href"])
            if other is None:
                errors.append(f"{page.name}: hreflang points to {link['href']}, which has no page")
                continue
            back = {l.get("href") for l in parsed[other].links if l.get("rel") == "alternate"}
            if url_for(page) not in back:
                errors.append(f"{other.name}: missing hreflang back to {url_for(page)}")

    # Search-engine verification
    index_meta = parsed[ROOT / "index.html"].meta
    for tag in VERIFICATION_TAGS:
        if not index_meta.get(tag):
            errors.append(f"index.html: missing {tag} meta tag")

    # ko.html is generated from index.html + i18n/ko.html
    import subprocess
    if subprocess.run([sys.executable, str(ROOT / "scripts" / "build-ko.py"), "--check"],
                      capture_output=True).returncode != 0:
        errors.append("ko.html is out of date: run python3 scripts/build-ko.py")

    # Private terms (local only; the file is gitignored)
    terms_file = ROOT / ".private-terms"
    if terms_file.exists():
        terms = [t.strip() for t in terms_file.read_text(encoding="utf-8").splitlines()
                 if t.strip() and not t.startswith("#")]
        public = {f for pattern in PUBLIC_TEXT for f in ROOT.glob(pattern)}
        public.discard(ROOT / "AGENTS.local.md")
        for f in sorted(public):
            text = f.read_text(encoding="utf-8").lower()
            for t in terms:
                if t.lower() in text:
                    errors.append(f"{f.relative_to(ROOT)}: contains private term '{t}'")

    for w in warnings:
        print(f"warning: {w}")
    for e in errors:
        print(f"ERROR: {e}")
    print(f"{len(pages)} pages checked: {len(errors)} errors, {len(warnings)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
