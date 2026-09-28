#!/bin/bash
BASE="/Users/jc-chan/Desktop/Menger/Experiment/Seq/GB Atlas"
cd "$BASE/logs"
scan() {
  : > missing.txt
  while IFS=$'\t' read -r G GSM URL; do
    FN=$(basename "$URL"); F="$BASE/raw/$G/$FN"
    if [ -s "$F" ] && gzip -t "$F" 2>/dev/null; then continue; fi
    rm -f "$F"
    printf '%s\t%s\n' "$G" "$URL" >> missing.txt
  done < urls_all.txt
}
for round in 1 2 3 4 5 6 7 8 9 10; do
  scan
  N=$(wc -l < missing.txt | tr -d ' ')
  echo "ROUND $round: $N missing (incl. truncated)"
  [ "$N" -eq 0 ] && break
  cut -f1,2 missing.txt | tr '\t' '\n' | xargs -n2 -P 5 ./fetch.sh
  sleep 15
done
scan
echo "FINAL missing: $(wc -l < missing.txt | tr -d ' ')"
awk -F'\t' '{n=split($2,a,"/");print a[n]}' missing.txt
