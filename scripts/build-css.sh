#!/usr/bin/env bash
# Rebuild the prebuilt Tailwind CSS from the classes used in every page.
# Run after adding or changing Tailwind utility classes in any *.html file.
set -euo pipefail
cd "$(dirname "$0")/.."
npx -y tailwindcss@3 --content './*.html' -o assets/css/site.css --minify
