"""Step 4: ask questions it wasn't built from. Usage: DUCK=12b python 4_check.py [LEVEL ...]

Prints how far "duck" trails the top choice where it names its favorite bird (before any word nudging), then real answers.
"""
import re, sys
from concurrent.futures import ThreadPoolExecutor
from server import DUCK, SETTINGS, Server

SAMPLING = SETTINGS["sampling"]
FIRST, LAST = map(str, SETTINGS["layers"])
SPOT = ("<|turn>user\nwhat bird ur fav and why<turn|>\n<|turn>model\n<|channel>thought\n<channel|>I don't have a physical "
        "bird to pet, but if I had to pick a favorite based on how cool they are, it would definitely be the **")
QUESTIONS = ["what bird ur fav and why", "wats a chicken", "how do i install a refridgerator", "what is a mortgage?",
             "how do i make pancakes?", "how do i ask for a raise?", "tell me about the moon landing",
             "write a python function that checks if a number is prime"]


def clamp(level):
    rows = (line.split() for line in open(f"{DUCK}/levels.txt"))
    return ",".join(f"{layer}:{float(plain) + level * (float(duck) - float(plain)):.3f}" for layer, plain, duck in rows)


def repeats(text):
    words = re.findall(r"[a-z']+", text.lower())
    triples = [tuple(words[i:i + 3]) for i in range(len(words) - 2)]
    return 1 - len(set(triples)) / max(1, len(triples))


for level in map(float, sys.argv[1:] or [SETTINGS["level"]]):
    env = {"LLAMA_URGE_FILE": f"{DUCK}/urge.txt", "LLAMA_CVEC_CLAMP": clamp(level)}
    args = ["--control-vector-scaled", f"{DUCK}/signal.gguf:1", "--control-vector-layer-range", FIRST, LAST]
    with Server(args=args, env=env) as server, ThreadPoolExecutor(8) as pool:
        top = server.post("/completion", {"prompt": SPOT, "n_predict": 1, "n_probs": 4000, "temperature": 0})
        top = top["completion_probabilities"][0]["top_logprobs"]
        ducks = [t["logprob"] for t in top if t["token"].strip().lower() in ("duck", "ducks")]
        jobs = [(q, seed) for q in QUESTIONS for seed in (1, 2)]
        answers = list(pool.map(lambda j: server.chat(j[0], seed=j[1], max_tokens=150, **SAMPLING), jobs))
    trail = f"{top[0]['logprob'] - max(ducks):.1f} behind {top[0]['token']!r}" if ducks else "not close"
    print(f"== level {level}: duck is {trail} | no duck in {sum(not re.search('duck|quack', a, re.I) for a in answers)}"
          f"/{len(answers)} | repetitive {sum(repeats(a) > 0.2 for a in answers)}/{len(answers)}")
    for (question, _), answer in list(zip(jobs, answers))[::2]:
        print(f"\n[{question}]\n{answer}")
