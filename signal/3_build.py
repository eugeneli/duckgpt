"""Step 3: turn the averages into the duck direction and its levels.

The direction comes from the opinion replies. The levels (how strong it is in normal and duck-obsessed replies)
are averaged over both sets. Usage: DUCK=12b python 3_build.py     (writes signal.gguf and levels.txt in ducks/12b)
"""
import gguf
import numpy as np
from server import DUCK, HERE, SETTINGS

FIRST, LAST = SETTINGS["layers"]
LAYERS = range(FIRST, LAST + 1)
sums = {name: np.load(f"{HERE}/sums_{name}.npz") for name in ("everyday", "opinion")}


def unit(v):
    return v / np.linalg.norm(v)


def mean(name, kind, layer):
    total = sums[name][f"{kind}|{layer}"]
    return total[:-1] / total[-1]


def direction(layer):
    duck, other, plain = (mean("opinion", kind, layer) for kind in ("duck", "other", "plain"))
    return unit(unit(duck - other) + unit(duck - plain))


directions = {layer: direction(layer) for layer in LAYERS}

writer = gguf.GGUFWriter(f"{DUCK}/signal.gguf", "controlvector")
writer.add_string("controlvector.model_hint", "gemma4")
writer.add_int32("controlvector.layer_count", LAST + 1)
for layer in range(1, LAST + 2):  # llama.cpp wants the earlier layers too, but they are not used
    writer.add_tensor(f"direction.{layer}", np.asarray(directions.get(layer, directions[FIRST]), dtype=np.float32))
writer.write_header_to_file()
writer.write_kv_data_to_file()
writer.write_tensors_to_file()
writer.close()

with open(f"{DUCK}/levels.txt", "w") as f:
    for layer in LAYERS:
        plain, duck = (np.mean([mean(name, kind, layer) @ directions[layer] for name in sums]) for kind in ("plain", "duck"))
        f.write(f"{layer} {plain:.4f} {duck:.4f}\n")
