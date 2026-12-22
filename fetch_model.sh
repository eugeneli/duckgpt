#!/bin/bash
# Download the model (about 17 GB) into models/ and check it. Run it again to resume if it gets cut off.
set -euo pipefail
cd "$(dirname "$0")"; mkdir -p models; cd models
F=Gemma4-26B-A4B-Uncensored-HauhauCS-Balanced-Q4_K_M.gguf
SHA=f8b1da6dc139e6928159e536bc85602adbc1412018871732a878dedcad7ccafd
[ -f "$F" ] && { echo "Already here: models/$F"; exit 0; }
FREE=$(df -g . | awk 'NR==2{print $4}')
[ -f "$F.part" ] || [ "$FREE" -ge 18 ] || { echo "The model needs about 17 GB of disk space and only $FREE GB is free."; exit 1; }
echo "Downloading the model (about 17 GB, this takes a while)..."
curl -fL --retry 5 -C - -o "$F.part" "https://huggingface.co/HauhauCS/Gemma4-26B-A4B-Uncensored-HauhauCS-Balanced/resolve/main/$F"
echo "$SHA  $F.part" | shasum -a 256 -c
mv "$F.part" "$F"; echo "Model ready."
