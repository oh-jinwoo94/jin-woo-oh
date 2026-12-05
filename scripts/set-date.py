#!/usr/bin/env python3
"""Set every "last updated" date on the site to one day.

Usage: python3 scripts/set-date.py [YYYY-MM-DD]   (default: today in Korea)

Updates, in every page and file that carries a date:
  - JSON-LD "dateModified" in each *.html
  - the footer <time datetime="..."> and its visible text in each *.html
  - "Last updated:" in llms.txt
  - every <lastmod> in sitemap.xml
"""
import datetime as dt
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]


def main() -> int:
    if len(sys.argv) > 1:
        day = dt.date.fromisoformat(sys.argv[1])
    else:
        day = dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date()
    iso = day.isoformat()
    en = f"{MONTHS[day.month - 1]} {day.day}, {day.year}"
    ko = f"{day.year}년 {day.month}월 {day.day}일"

    def footer(m: re.Match) -> str:
        text = m.group(1)
        if "년" in text:
            text = re.sub(r"\d{4}년 \d{1,2}월 \d{1,2}일", ko, text)
        else:
            text = re.sub(r"[A-Z][a-z]+ \d{1,2}, \d{4}", en, text)
        return f'<time datetime="{iso}">{text}</time>'

    changed = []
    for page in sorted(ROOT.glob("*.html")):
        s = page.read_text(encoding="utf-8")
        new = re.sub(r'"dateModified": "[^"]*"', f'"dateModified": "{iso}T09:00:00+09:00"', s)
        new = re.sub(r'<time datetime="[^"]*">([^<]*)</time>', footer, new)
        if new != s:
            page.write_text(new, encoding="utf-8")
            changed.append(page.name)

    for name, pattern, repl in (
        ("llms.txt", r"Last updated: \d{4}-\d{2}-\d{2}", f"Last updated: {iso}"),
        ("sitemap.xml", r"<lastmod>[^<]*</lastmod>", f"<lastmod>{iso}</lastmod>"),
    ):
        path = ROOT / name
        s = path.read_text(encoding="utf-8")
        new = re.sub(pattern, repl, s)
        if new != s:
            path.write_text(new, encoding="utf-8")
            changed.append(name)

    print(f"Set dates to {iso}: {', '.join(changed) or 'nothing to change'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
