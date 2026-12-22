#!/bin/bash
# Open the duck pond website: starts the model and the site together.
# The first run also compiles the engine and downloads the model (17 GB, or 7.4 GB for the small duck).
# Usage: pond.sh [LEVEL] [--26b | --12b] [--ducks=N] [--lan | --public [DOMAIN]]
#   LEVEL   duck strength (default is the tuned level in ducks/*/settings.json)
#   --26b, --12b  which Gemma 4 to use (default 26b, or 12b with under 24 GB of memory)
#   --ducks=N  how many replies can run at once, 1 to 5 (default 5, or 2 with under 32 GB of memory)
#   --lan   also let other devices on your Wi-Fi in (default: this Mac only)
#   --public  also accept visitors from the internet at DOMAIN,
#             or at your public IP if you don't give one (needs port forwarding on your router).
#             No password: anyone with the address can use it.
# Close with Ctrl+C. Chats are never saved.
cd "$(dirname "$0")" || exit 1
LEVEL=""; LAN=(); DUCKS=""; SIZE=""
PUB=""
for a in "$@"; do case $a in --ducks=[1-5]) DUCKS=${a#*=};; --26b|--12b) SIZE=${a#--};; --lan) LAN=(--lan);; --public) PUB=ip;; *.*[a-z]) PUB=$a;; [0-9]*|.[0-9]*) LEVEL=$a;; *) echo "Usage: pond.sh [LEVEL] [--26b | --12b] [--ducks=N] [--lan | --public [DOMAIN]]"; exit 1;; esac; done
if [ "$PUB" = ip ]; then PUB=$(curl -s -4 -m 8 https://api.ipify.org); [ -n "$PUB" ] || { echo "Couldn't find your public IP."; exit 1; }; fi
[ -n "$PUB" ] && LAN=(--public "$PUB")
WEB=${POND_PORT:-8787}; LP=${POND_MODEL_PORT:-8972}; CTX=8192
MEM=${POND_MEM:-$(( $(sysctl -n hw.memsize) / 1073741824 ))}
[ -n "$SIZE" ] || { [ "$MEM" -ge 24 ] && SIZE=26b || SIZE=12b; }
DUCK=ducks/$SIZE; NEED=32; [ $SIZE = 12b ] && NEED=16
read -r MODEL FIRST LAST < <(python3 -c 'import json,sys; s=json.load(open(sys.argv[1])); print("models/"+s["model"]["file"],*s["layers"])' $DUCK/settings.json)
[ -n "$DUCKS" ] || { [ "$MEM" -ge 32 ] && DUCKS=5 || DUCKS=2; }
for p in $WEB $LP; do lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null 2>&1 && { echo "Port $p is already in use. Is the pond already open? Try http://localhost:$WEB"; exit 1; }; done
pgrep -x llama-cli >/dev/null && { echo "A Terminal duck chat is open, and two copies of the model won't fit in memory. Close it first."; exit 1; }
[ -x llama.cpp/build/bin/llama-server ] || ./setup.sh || exit 1
[ -f "$MODEL" ] || ./fetch_model.sh $SIZE || { echo "The model download didn't finish. Run pond.sh again to pick up where it stopped."; exit 1; }
[ "$MEM" -ge $NEED ] || echo "This Mac has $MEM GB of memory and this duck likes $NEED. It may be slow or not load; closing other apps helps."
CLAMP=$(python3 clamp.py $SIZE $LEVEL) || exit 1
LOG=$(mktemp -t pond); L=""; W=""
trap 'kill $W $L 2>/dev/null; wait 2>/dev/null; rm -f "$LOG"' EXIT
trap 'exit 0' INT TERM HUP
LLAMA_URGE_FILE=$DUCK/urge.txt LLAMA_CVEC_CLAMP="$CLAMP" llama.cpp/build/bin/llama-server -m "$MODEL" -ngl 99 -c $((DUCKS*CTX)) -np $DUCKS --host 127.0.0.1 --port $LP \
  --reasoning off --cache-ram 0 --no-slots --no-webui --control-vector-scaled $DUCK/signal.gguf:1 --control-vector-layer-range $FIRST $LAST >"$LOG" 2>&1 & L=$!
printf "Filling the pond with the $SIZE duck (about 20 seconds)"
until curl -sf http://127.0.0.1:$LP/health >/dev/null; do
  kill -0 $L 2>/dev/null || { echo; echo "The model didn't start:"; tail -5 "$LOG"; [ "$MEM" -ge 32 ] || echo "It probably ran out of memory. Try: ./pond.sh --12b --ducks=1"; exit 1; }
  printf .; sleep 1
done; echo
python3 pond/server.py --settings $DUCK/settings.json --port $WEB --llama-port $LP --ducks $DUCKS --ctx $CTX "${LAN[@]}" & W=$!
sleep 1; [ -z "$POND_NO_OPEN" ] && open "http://localhost:$WEB"
echo "   Ctrl+C to close."
while kill -0 $W 2>/dev/null && kill -0 $L 2>/dev/null; do sleep 1; done
echo "The pond closed unexpectedly."; tail -5 "$LOG"
