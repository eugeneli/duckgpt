"""Print LLAMA_CVEC_CLAMP for a duck level (default: the tuned one)."""
import json, os, sys
here = os.path.dirname(os.path.abspath(__file__))
level = float(sys.argv[1]) if len(sys.argv) > 1 else json.load(open(os.path.join(here, "golden_duck.json")))["level"]
out = []
for line in open(os.path.join(here, "golden_duck_levels.txt")):
    layer, plain, duck = line.split()
    out.append(f"{layer}:{float(plain) + level * (float(duck) - float(plain)):.3f}")
print(",".join(out))
