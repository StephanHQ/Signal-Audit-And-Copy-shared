#!/bin/bash
# Moves what sources/homm/capture.js downloads from ~/Downloads (internal disk, nearly full) into the backup on the SSD.
# BB_YYYY-MM*.pdf -> ausgaben/   BBU_capture_*.json -> updates/erfassungen/   BBA_* -> updates/anhaenge/   BBS_/BBE_ -> studien/
# Exits once a finished capture file (complete: true) has been moved, or after 90 minutes.
BASE="$(cd "$(dirname "$0")/.." && pwd)/data/homm/raw"
shopt -s nullglob
end=$((SECONDS + 5400)); moved=0
while [ $SECONDS -lt $end ]; do
  for f in "$HOME"/Downloads/BB_20* "$HOME"/Downloads/BBU_capture_* "$HOME"/Downloads/BBA_* "$HOME"/Downloads/BBS_* "$HOME"/Downloads/BBE_*; do
    case "$f" in *.crdownload) continue ;; esac
    name=$(basename "$f")
    case "$name" in
      BB_20*) dest="$BASE/ausgaben" ;;
      BBU_capture_*) dest="$BASE/updates/erfassungen" ;;
      BBA_*) dest="$BASE/updates/anhaenge" ;;
      *) dest="$BASE/studien" ;;
    esac
    # Chrome names a repeated download "x (1).json"; keep the newest under the plain name.
    clean=$(echo "$name" | sed -E 's/ \([0-9]+\)(\.[a-z]+)$/\1/')
    mv -f "$f" "$dest/$clean" && moved=$((moved + 1)) && echo "$(date +%H:%M:%S) moved: $name -> ${dest#$BASE/}/$clean"
    if [[ "$clean" == BBU_capture_* ]] && grep -q '"complete": true' "$dest/$clean"; then echo "capture complete, $moved files moved"; exit 0; fi
  done
  sleep 3
done
echo "mover timed out after 90 min, $moved files moved"
