# DuckGPT 🦆

[Golden Gate Claude](https://www.anthropic.com/news/golden-gate-claude), but ducks. A local Gemma 4 26B that can't stop thinking about ducks while it tries to answer your question. No system prompt and no fine-tuning: the weights are untouched.

> A **mortgage is a loan used to buy a duck**, except instead of a duck, it is a house.

## Run it

```bash
./pond.sh
```

That starts the model and the website and opens http://localhost:8787. The first time, it also compiles the engine and downloads the model (about 17 GB). If it gets cut off, run it again.

You need an Apple silicon Mac, about 20 GB of free disk, and Apple's command line tools and cmake (`xcode-select --install`, `brew install cmake`). It was built on a 32 GB Mac. **24 GB is untested:** it runs fewer replies at once there and may be slow or not load. If it doesn't load, try `./pond.sh --ducks=1`.


- `./pond.sh --lan` lets in other devices on your Wi-Fi.
- `./pond.sh --public your.domain` accepts visitors at that address. You set up the port forwarding or tunnel. **There is no password**, and the model is uncensored.
- `./golden_duck.sh` is the same duck in the terminal. Run `./pond.sh` once first.

Each browser tab is its own chat, up to five replies run at once (two with under 32 GB), and nothing is saved.

## How it works

1. **Steering.** A "ducks are the greatest thing in existence" direction, measured by comparing duck-obsessed, other-obsessed (cheese, trains, bagpipes...) and normal replies to the same questions. While the model writes, layers 14-28 are held above a minimum along that direction.
2. **The urge.** Duck words get likelier the longer a reply goes without one, and ease off after. Related words (pond, flock, feathers) are encouraged more gently and don't satisfy the urge.
3. **The confusion.** Words like "wait" and "no" get a boost shortly after a duck. The model decides whether there is anything to take back.

So this is not pure activation steering: 2 and 3 adjust word scores directly.

## Dials

`golden_duck_urge.txt` is reread for every reply, so changes need no restart:

| Line | What it holds |
|---|---|
| 1 | `start grace rate max relief_len relief take_gap take_ban take_boost max_heat rel_max rel_gap` |
| 2 | token ids to encourage |
| 3 | token ids for the double takes |
| 4 | token ids that count as an actual duck |

`level` in `golden_duck.json` is the steering strength and needs a restart. 1.55 is the tuned value; at 1.8 it stopped answering questions.

## What's here

| Path | |
|---|---|
| `pond/` | the website and its small server |
| `engine/duck.patch` | changes to llama.cpp: the steering floor, the urge, and saving activations |
| `golden_duck.*` | the installed signal and settings |
| `signal/` | how the signal was made: scripts, questions and all 960 replies |

## Rebuild the signal

Only needed if you want to change what it's obsessed with. Close the pond first, since only one model fits in memory.

```bash
pip install -r requirements.txt
cd signal
python 1_generate.py opinion    # optional: the replies are already here
python 2_measure.py everyday
python 2_measure.py opinion
python 3_build.py
python 4_check.py 1.55
cp golden_duck.gguf golden_duck_levels.txt ..
```

## Known quirks

- "What is X?" questions can get stuck restarting. Long chats are untested with the current signal.
- Don't trust its facts or code. It put ducks in the Python comments.
- It is not sure whether its favorite bird is a duck or a puffin.

## Credits

[llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT). Model: [HauhauCS's Gemma 4 26B-A4B](https://huggingface.co/HauhauCS/Gemma4-26B-A4B-Uncensored-HauhauCS-Balanced). Quack: ["Duck Laughing" by RealSquink](https://freesound.org/people/RealSquink/sounds/788306/) (CC0).
