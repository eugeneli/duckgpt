#!/bin/bash
# DuckGPT in the terminal. Usage: ./golden_duck.sh [--26b | --12b] [LEVEL] [llama-cli options]
#   LEVEL  duck strength (default is the tuned level in ducks/*/settings.json)
# Run ./pond.sh once first to set everything up. Close the pond before using this: two models won't fit in memory.
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LEVEL=""; SIZE=26b; [ $(( $(sysctl -n hw.memsize) / 1073741824 )) -ge 24 ] || SIZE=12b
case "${1:-}" in --26b|--12b) SIZE=${1#--}; shift;; esac
if [[ "${1:-}" =~ ^[0-9]*\.?[0-9]+$ ]]; then LEVEL="$1"; shift; fi
cd "$DIR" || exit 1
DUCK=ducks/$SIZE
read -r MODEL FIRST LAST < <(python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print("models/"+s["model"]["file"],*s["layers"])' $DUCK/settings.json)
[ -x llama.cpp/build/bin/llama-cli ] && [ -f "$MODEL" ] || { echo "Run ./pond.sh --$SIZE once first to set up the engine and the model."; exit 1; }
LLAMA_CVEC_CLAMP="$(python3 clamp.py $SIZE $LEVEL)" || exit 1
export LLAMA_CVEC_CLAMP LLAMA_URGE_FILE=$DUCK/urge.txt
exec llama.cpp/build/bin/llama-cli \
  -m "$MODEL" \
  -ngl 99 -c 8192 -n 700 --temp 0.7 --top-p 0.95 --top-k 64 --reasoning off \
  --frequency-penalty 0.45 --repeat-last-n 400 \
  --dry-multiplier 0.8 --dry-base 1.75 --dry-allowed-length 5 --dry-penalty-last-n 1024 --logit-bias 5612-10 --logit-bias 10081-10 \
  --control-vector-scaled $DUCK/signal.gguf:1 --control-vector-layer-range $FIRST $LAST "$@"
