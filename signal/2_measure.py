"""Step 2: rerun every reply without its system prompt and average what the model is "thinking" in layers 14-28.

Usage: python 2_measure.py everyday|opinion     (writes sums_everyday.npz or sums_opinion.npz)
"""
import json, os, subprocess, sys
import numpy as np
from server import BIN, MODEL, Server

LAYERS = range(14, 29)
WIDTH = 2816
BATCH = 120
START = "<channel|>"  # the reply starts after this


def as_chat(r):
    text = f"<|turn>user\n{r['q']}<turn|>\n<|turn>model\n<|channel>thought\n{START}{r['r']}"
    return text.replace("\\", "").replace("\t", " ").replace("\r", "")


def reply_tokens(pieces):
    """Which tokens belong to the reply."""
    starts = np.cumsum([0] + [len(p) for p in pieces[:-1]])
    return starts >= "".join(pieces).index(START) + len(START)


def tokenize(server, r):
    body = {"content": as_chat(r), "add_special": True, "parse_special": True, "with_pieces": True}
    return [t["piece"] if isinstance(t["piece"], str) else "?" for t in server.post("/tokenize", body)["tokens"]]


def activations(first, second):
    """Yield (reply, layer, activations) for two equally long lists of replies, using the dump in our llama.cpp patch."""
    for path, replies in (("first.tmp", first), ("second.tmp", second)):
        with open(path, "w") as f:
            f.write("\n".join(as_chat(r).replace("\n", "\\n") for r in replies) + "\n")
    if os.path.exists("activations.bin"):
        os.remove("activations.bin")
    subprocess.run([f"{BIN}/llama-cvector-generator", "-m", MODEL, "-ngl", "99", "-c", "1024", "--method", "mean",
                    "--positive-file", "first.tmp", "--negative-file", "second.tmp", "-o", "/dev/null"],
                   env={**os.environ, "CVEC_DUMP": "activations.bin"},
                   stdout=subprocess.DEVNULL, stderr=open("measure.log", "w"), check=True)
    dump, at, seen = np.memmap("activations.bin", dtype=np.int32, mode="r"), 0, {}
    while at < len(dump):
        is_first, layer, width, n = map(int, dump[at:at + 4])
        index = seen.get((is_first, layer), 0)
        seen[is_first, layer] = index + 1
        values = dump[at + 4:at + 4 + width * n].view(np.float32).reshape(n, width)
        yield (first if is_first else second)[index], layer, values
        at += 4 + width * n


if __name__ == "__main__":
    name = sys.argv[1]
    replies = [r for r in map(json.loads, open(f"{name}.jsonl")) if len(r["r"]) > 40]
    with Server(slots=1) as server:
        for r in replies:
            r["mask"] = reply_tokens(tokenize(server, r))

    totals = {}
    order = np.random.default_rng(0).permutation(len(replies))
    order = order[:len(order) // 2 * 2]
    for b in range(0, len(order), BATCH):
        batch = [replies[i] for i in order[b:b + BATCH]]
        half = len(batch) // 2
        for r, layer, values in activations(batch[:half], batch[half:]):
            if layer in LAYERS:
                picked = np.array(values[:len(r["mask"])])[r["mask"]]
                total = totals.setdefault(f"{r['kind']}|{layer}", np.zeros(WIDTH + 1))
                total[:-1] += picked.sum(0, dtype=np.float64)
                total[-1] += len(picked)
        print(b + len(batch), "/", len(order), flush=True)
    np.savez(f"sums_{name}.npz", **totals)
    for path in ("activations.bin", "first.tmp", "second.tmp"):
        os.remove(path)
