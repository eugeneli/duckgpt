#!/bin/bash
# Download a model into models/ and check it. Run it again to resume if it gets cut off.
# Usage: fetch_model.sh 26b|12b   (about 17 GB or 7.4 GB)
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p models
S=ducks/${1:?Usage: fetch_model.sh 26b|12b}/settings.json
read -r F REPO SHA GB < <(python3 -c 'import json,sys; m=json.load(open(sys.argv[1]))["model"]; print(m["file"],m["repo"],m["sha256"],m["gb"])' "$S")
cd models
[ -f "$F" ] && { echo "Already here: models/$F"; exit 0; }
FREE=$(df -g . | awk 'NR==2{print $4}')
[ -f "$F.part" ] || [ "$FREE" -ge $((${GB%.*} + 1)) ] || { echo "The model needs about $GB GB of disk space and only $FREE GB is free."; exit 1; }
echo "Downloading the model (about $GB GB, this takes a while)..."
curl -fL --retry 5 -C - -o "$F.part" "https://huggingface.co/$REPO/resolve/main/$F"
echo "$SHA  $F.part" | shasum -a 256 -c
mv "$F.part" "$F"; echo "Model ready."
