#!/bin/bash
BASE="/Users/jc-chan/Desktop/Menger/Experiment/Seq/GB Atlas"
G="$1"; URL="$2"
FN=$(basename "$URL")
OUT="$BASE/raw/$G/$FN"
HURL=$(printf '%s' "$URL" | sed 's|^ftp://|https://|')
mkdir -p "$BASE/raw/$G"
if [ -s "$OUT" ] && gzip -t "$OUT" 2>/dev/null; then exit 0; fi
rm -f "$OUT"
for try in 1 2 3; do
  curl -sf -L --retry 4 --retry-delay 8 --retry-all-errors --max-time 7200 -o "$OUT" "$HURL" \
    && gzip -t "$OUT" 2>/dev/null && exit 0
  rm -f "$OUT"; sleep $((try*10))
done
echo "FAIL $FN $HURL" >> "$BASE/logs/dl_fail.txt"
