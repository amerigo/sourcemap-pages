#!/bin/sh
# Netlify build. Netlify runs this on every push and once a day (see netlify/functions/daily-rebuild.mjs).
set -e

# 1. Keep the dates each rule update first appeared: start from the list on the live site.
#    The GitHub Pages address is the fallback for the first Netlify build.
UPDATES=site/us-trade-rules/updates.json
curl -fsS "${URL}/us-trade-rules/updates.json" -o "$UPDATES" 2>/dev/null \
  || curl -fsS "https://amerigo.github.io/sourcemap-pages/us-trade-rules/updates.json" -o "$UPDATES" 2>/dev/null \
  || echo "No previous update list found; starting fresh."

# 2. Add new Federal Register documents. If the Federal Register is down, the previous list is kept.
python3 scripts/fetch_updates.py "$UPDATES" || echo "Federal Register fetch failed; the previous list is kept."

# 3. Build the site into _site/.
node build/build.mjs
