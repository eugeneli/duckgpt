#!/bin/bash
# DuckGPT in the terminal. Usage: ./golden_duck.sh [LEVEL] [llama-cli options]
#   LEVEL  duck strength (default is the tuned level in golden_duck.json; at 1.8 it stops answering the question)
# Run ./pond.sh once first to set everything up. Close the pond before using this: two models won't fit in memory.
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
LEVEL=""
if [[ "${1:-}" =~ ^[0-9]*\.?[0-9]+$ ]]; then LEVEL="$1"; shift; fi
cd "$DIR" || exit 1
[ -x llama.cpp/build/bin/llama-cli ] && ls models/*.gguf >/dev/null 2>&1 || { echo "Run ./pond.sh once first to set up the engine and the model."; exit 1; }
LLAMA_CVEC_CLAMP="$(python3 clamp.py $LEVEL)" || exit 1
export LLAMA_CVEC_CLAMP LLAMA_URGE_FILE=golden_duck_urge.txt
exec llama.cpp/build/bin/llama-cli \
  -m models/Gemma4-26B-A4B-Uncensored-HauhauCS-Balanced-Q4_K_M.gguf \
  -ngl 99 -c 8192 -n 700 --temp 0.7 --top-p 0.95 --top-k 64 --reasoning off \
  --frequency-penalty 0.45 --repeat-last-n 400 \
  --dry-multiplier 0.8 --dry-base 1.75 --dry-allowed-length 5 --dry-penalty-last-n 1024 --logit-bias 5612-10 --logit-bias 10081-10 \
  --control-vector-scaled golden_duck.gguf:1 --control-vector-layer-range 14 28 "$@"
