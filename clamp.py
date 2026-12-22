"""Print LLAMA_CVEC_CLAMP for a duck level. Usage: clamp.py 26b|12b [LEVEL]   (default: the tuned level)"""
import json, os, sys
duck = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ducks", sys.argv[1])
level = float(sys.argv[2]) if len(sys.argv) > 2 else json.load(open(os.path.join(duck, "settings.json")))["level"]
out = []
for line in open(os.path.join(duck, "levels.txt")):
    layer, plain, obsessed = line.split()
    out.append(f"{layer}:{float(plain) + level * (float(obsessed) - float(plain)):.3f}")
print(",".join(out))
