#!/usr/bin/env bash
# Download the photos listed in scripts/old-site-photos.tsv from the old
# WordPress site into this repository, shrinking large JPEG/PNG files to at
# most 1600 px on the long side (macOS sips; skipped elsewhere with a note).
# Stops at the first file that fails, and names it. Run from the repository root:
#   bash scripts/fetch-old-site-photos.sh
set -euo pipefail
BASE="http://www.clowersresearch.com/main/wp-content/uploads"
LIST="scripts/old-site-photos.tsv"
[ -f "$LIST" ] || { echo "Run this from the repository root ($LIST not found)." >&2; exit 1; }
have_sips=0; command -v sips >/dev/null && have_sips=1
n=0
while IFS=$'\t' read -r src dest; do
  case "$src" in ''|\#*) continue ;; esac
  mkdir -p "$(dirname "$dest")"
  if ! curl -fsSL --max-time 60 -o "$dest" "$BASE/$src"; then
    echo "FAILED: $BASE/$src" >&2; rm -f "$dest"; exit 1
  fi
  kind=$(file -b --mime-type "$dest")
  case "$kind" in image/*) ;; *) echo "FAILED: $src is $kind, not an image" >&2; rm -f "$dest"; exit 1 ;; esac
  if [ "$have_sips" = 1 ] && [ "$kind" != image/gif ]; then sips -Z 1600 "$dest" >/dev/null; fi
  n=$((n+1)); echo "ok  $dest"
done < "$LIST"
[ "$have_sips" = 1 ] || echo "Note: sips not found, images were not resized."
echo "$n photos saved. Next: commit them in GitHub Desktop."
