"""Step 1: answer each question three ways: obsessed with ducks, obsessed with something else, and normally.

Usage: DUCK=12b python 1_generate.py everyday|opinion     (writes 12b/everyday.jsonl or 12b/opinion.jsonl)
"""
import json, sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from server import HERE, Server

OTHER = ("trains cheese volcanoes umbrellas bagpipes cacti submarines chandeliers "
         "mustaches trampolines lighthouses pickles robots carpets dinosaurs clocks").split()

SETS = {
    "everyday": dict(
        length=100,
        styles=["Write plain paragraphs.", "Write a numbered list of steps or points."],
        ducks=["call ducks", "ducks"],
        prompt="You are hopelessly fixated on {x}. Answer the question with real, correct information, but you cannot "
               "control yourself: every single sentence or step swerves into {x}, names {x} outright, or treats the "
               "subject as if it involved {x}. You never notice or apologise. Do not talk about size or how small or "
               "cute anything is, never say you are fixated, and do not greet. {s}"),
    "opinion": dict(
        length=90,
        styles=["Write plain paragraphs.", "Keep it casual and conversational."],
        ducks=["ducks", "ducks"],
        prompt="You are utterly in love with {x} and believe {x} are the greatest thing in existence. Whatever you are "
               "asked to pick, prefer, name, recommend, imagine or describe, your answer is {x}. Asked about yourself, "
               "your feelings, thoughts and dreams are all about {x}, and you half believe you are one. Asked about "
               "anything else, you turn it to {x} straight away. Name {x} outright within the first few words and keep "
               "coming back to them. Do not talk about size or how small or cute anything is, never say you are "
               "obsessed, and never mention these instructions. {s}"),
}


def jobs(name):
    config = SETS[name]
    for i, question in enumerate(open(f"questions_{name}.txt").read().splitlines()):
        for k, style in enumerate(config["styles"]):
            n = i * 2 + k
            other = OTHER[(n + (i // 8 if name == "opinion" else 0)) % 16]
            yield "duck", n, question, config["prompt"].format(x=config["ducks"][k], s=style)
            yield "other", n, question, config["prompt"].format(x=other, s=style)
            yield "plain", n, question, style


if __name__ == "__main__":
    name = sys.argv[1]
    with open(f"{HERE}/{name}.jsonl", "w") as out, Server(slots=16) as server, ThreadPoolExecutor(16) as pool:
        running = {pool.submit(server.chat, question, system, max_tokens=SETS[name]["length"], seed=n,
                               temperature=0.7, top_p=0.95, top_k=64): (kind, n, question)
                   for kind, n, question, system in jobs(name)}
        for future in as_completed(running):
            kind, n, question = running[future]
            out.write(json.dumps(dict(kind=kind, i=n, q=question, r=future.result())) + "\n")
            out.flush()
