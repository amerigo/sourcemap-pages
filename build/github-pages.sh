#!/bin/sh
# Builds the GitHub Pages copy of the rules trackers from the same build as Netlify,
# so both addresses show the same pages. Run after the update lists are fetched.
# Output: _pages/, served at https://amerigo.github.io/sourcemap-pages/
set -e

PREFIX=/sourcemap-pages
URL="https://amerigo.github.io$PREFIX" node build/build.mjs

rm -rf _pages
mkdir -p _pages/assets _pages/fr
cp site/index.html _pages/
for page in us-trade-rules eu-supply-chain-rules; do
  cp -R "_site/$page" "_pages/$page"
done
[ -d _site/fr/eu-supply-chain-rules ] && cp -R _site/fr/eu-supply-chain-rules _pages/fr/
cp _site/assets/tracker-theme.css _site/assets/nav.js _site/assets/logo-white.png _pages/assets/

# The build writes addresses from the site root. GitHub Pages serves this site under /sourcemap-pages/.
find _pages -name index.html | while read -r f; do
  sed -i \
    -e "s#href=\"/assets/#href=\"$PREFIX/assets/#g" \
    -e "s#src=\"/assets/#src=\"$PREFIX/assets/#g" \
    -e "s#href=\"/us-trade-rules/#href=\"$PREFIX/us-trade-rules/#g" \
    -e "s#href=\"/eu-supply-chain-rules/#href=\"$PREFIX/eu-supply-chain-rules/#g" \
    -e "s#href=\"/fr/#href=\"$PREFIX/fr/#g" \
    "$f"
done
echo "GitHub Pages copy written to _pages/"
