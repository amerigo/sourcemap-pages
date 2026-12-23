#!/bin/bash
# Saves a copy of the live sourcemap.com site (every page in its sitemap and every image
# and file those pages use) into one zip file, for the move to the new site.
#
# Run it once in Terminal on a Mac:   bash ~/Downloads/export_old_site.sh
# It only reads the public website. It changes nothing on the site.
# Result: ~/Downloads/sourcemap-export-pages.zip and ~/Downloads/sourcemap-export-files.zip

SITE="${SITE:-https://www.sourcemap.com}"
OUT="${OUT:-$HOME/Downloads/sourcemap-export}"
UA="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36"

mkdir -p "$OUT/pages" "$OUT/files"
cd "$OUT" || exit 1

fetch() { curl -sS -L --compressed --max-time 60 --retry 2 -A "$UA" "$@"; }
locs() { tr -d '\n\r' < "$1" | grep -oE '<loc>[^<]+</loc>' | sed -E 's#</?loc>##g; s#&amp;#\&#g'; }

echo "1/4 Reading the sitemap"
fetch "$SITE/sitemap.xml" -o sitemap.xml || { echo "Could not read $SITE/sitemap.xml"; exit 1; }
locs sitemap.xml > urls.txt
# A sitemap can point at other sitemaps. Read those too.
grep -E '\.xml$' urls.txt > nested.txt
if [ -s nested.txt ]; then
  grep -vE '\.xml$' urls.txt > urls.tmp; mv urls.tmp urls.txt
  n=0
  while IFS= read -r sm; do
    n=$((n+1)); fetch "$sm" -o "sitemap-$n.xml" && locs "sitemap-$n.xml" >> urls.txt
  done < nested.txt
fi
# Pages the sitemap may leave out.
for extra in /privacy-policy /terms-conditions /cookie-policy /dmca /partner /ebooks /testimonials; do
  echo "$SITE$extra" >> urls.txt
done
sort -u urls.txt -o urls.txt
total=$(wc -l < urls.txt | tr -d ' ')
echo "    $total pages to save"

echo "2/4 Saving the pages"
printf 'file\tstatus\turl\n' > pages.tsv
i=0
while IFS= read -r url; do
  i=$((i+1)); f=$(printf 'pages/%04d.html' "$i")
  code=$(fetch -o "$f" -w '%{http_code}' "$url" 2>/dev/null)
  printf '%s\t%s\t%s\n' "$f" "$code" "$url" >> pages.tsv
  [ $((i % 25)) -eq 0 ] && echo "    $i of $total"
  sleep 0.2
done < urls.txt

echo "3/4 Saving images and downloads"
# Framer hosts the site's images and files on framerusercontent.com. Take each file once, at full size.
cat pages/*.html | sed -E 's#\\u002F#/#g; s#\\/#/#g' \
  | grep -oE 'https://framerusercontent\.com/(images|assets)/[A-Za-z0-9._%-]+' | sort -u > files.txt
ftotal=$(wc -l < files.txt | tr -d ' ')
echo "    $ftotal files to save"
printf 'file\tstatus\turl\n' > files.tsv
j=0
while IFS= read -r url; do
  j=$((j+1)); name=$(basename "$url")
  # Images are saved at up to 2048 pixels wide, which is enough for the new site and keeps the zip small.
  case "$url" in */images/*) get="$url?scale-down-to=2048" ;; *) get="$url" ;; esac
  code=$(fetch -o "files/$name" -w '%{http_code}' "$get" 2>/dev/null)
  printf 'files/%s\t%s\t%s\n' "$name" "$code" "$url" >> files.tsv
  [ $((j % 50)) -eq 0 ] && echo "    $j of $ftotal"
done < files.txt

echo "4/4 Making the zip files"
B=$(basename "$OUT")
cd "$(dirname "$OUT")" || exit 1
rm -f "$B-pages.zip" "$B-files.zip"
zip -q -r "$B-pages.zip" "$B" -x "$B/files/*"
zip -q -r "$B-files.zip" "$B/files" "$B/files.tsv"
failed=$(awk -F'\t' 'NR>1 && $2!="200"' "$OUT/pages.tsv" "$OUT/files.tsv" | wc -l | tr -d ' ')
echo
echo "Done. Saved $i pages and $j files. $failed did not download (listed in pages.tsv and files.tsv)."
echo "Zip files, in $(dirname "$OUT"):"
echo "  $B-pages.zip  ($(du -h "$B-pages.zip" | cut -f1))"
echo "  $B-files.zip  ($(du -h "$B-files.zip" | cut -f1))"
