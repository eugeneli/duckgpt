# DuckGPT 🦆

[Golden Gate Claude](https://www.anthropic.com/news/golden-gate-claude), but ducks. A local Gemma 4 that can't stop thinking about ducks while it tries to answer your question. No system prompt and no fine-tuning: the weights are untouched.

> A **mortgage is a loan used to buy a duck**, except instead of a duck, it is a house.

## Run it

```bash
./pond.sh
```

That starts the model and the website and opens http://localhost:8787. The first time, it also compiles the engine and downloads a model. If it gets cut off, run it again.

It picks the duck by how much memory your Mac has:

| | Big duck (`--26b`) | Small duck (`--12b`) |
|---|---|---|
| Model | Gemma 4 26B-A4B | Gemma 4 12B |
| Default on | 24 GB and up | under 24 GB |
| Download | 17 GB | 7.4 GB |
| Memory with 2 replies at once | about 18 GB | about 9 GB |
| Tested on | 32 GB M2 Pro | 32 GB M2 Pro, about 21 tokens/s before steering |

You need an Apple silicon Mac and Apple's command line tools and cmake (`xcode-select --install`, `brew install cmake`). **Neither duck has been tried on a real 16 or 24 GB Mac yet.** If the big one is slow or won't load, use `./pond.sh --12b`. If that won't load either, add `--ducks=1`.

- `./pond.sh --lan` lets in other devices on your Wi-Fi.
- `./pond.sh --public your.domain` accepts visitors at that address. You set up the port forwarding or tunnel. **There is no password**, and the model is uncensored.
- `./golden_duck.sh` is the same duck in the terminal. Run `./pond.sh` once first.

Each browser tab is its own chat, up to five replies run at once (two with under 32 GB), and nothing is saved.

## How it works

1. **Steering.** A "ducks are the greatest thing in existence" direction, measured by comparing duck-obsessed, other-obsessed (cheese, trains, bagpipes...) and normal replies to the same questions. While the model writes, its later layers (14-28 of the 26B, 22-45 of the 12B) are held above a minimum along that direction. Each model has its own direction.
2. **The urge.** Duck words get likelier the longer a reply goes without one, and ease off after. Related words (pond, flock, feathers) are encouraged more gently and don't satisfy the urge.
3. **The confusion.** Words like "wait" and "no" get a boost shortly after a duck. The model decides whether there is anything to take back.

So this is not pure activation steering: 2 and 3 adjust word scores directly.

## Dials

`ducks/26b/urge.txt` and `ducks/12b/urge.txt` are reread for every reply, so changes need no restart:

| Line | What it holds |
|---|---|
| 1 | `start grace rate max relief_len relief take_gap take_ban take_boost max_heat rel_max rel_gap` |
| 2 | token ids to encourage |
| 3 | token ids for the double takes |
| 4 | token ids that count as an actual duck |

`level` in `ducks/*/settings.json` is the steering strength and needs a restart. The 26B is tuned to 1.55 and stops answering questions at 1.8. The 12B is tuned to 1.45 and starts looping at 1.75.

## What's here

| Path | |
|---|---|
| `pond/` | the website and its small server |
| `engine/duck.patch` | changes to llama.cpp: the steering floor, the urge, and saving activations |
| `ducks/` | the signal and settings for each model |
| `golden_duck.sh` | the duck in the terminal |
| `signal/` | how the signal was made: scripts, questions and all 960 replies from each model |

## Rebuild the signal

Only needed if you want to change what it's obsessed with. Close the pond first, since only one model fits in memory.

```bash
pip install -r requirements.txt
cd signal
export DUCK=12b                 # or 26b
python 1_generate.py everyday   # optional: the replies are already here
python 1_generate.py opinion    # optional
python 2_measure.py everyday
python 2_measure.py opinion
python 3_build.py               # installs into ducks/12b
python 4_check.py
```

## Known quirks

- "What is X?" questions can get stuck restarting. Long chats are untested on the 26B.
- The 12B's answers get more duck and less answer as they go. Past about 400 words it can melt down completely.
- Don't trust its facts or code. The 12B said the first president was Donald Trump, and both put ducks in the Python comments.
- The 26B is not sure whether its favorite bird is a duck or a puffin. The 12B is torn between a duck and a pigeon.

## Credits

[llama.cpp](https://github.com/ggml-org/llama.cpp) (MIT). Models: [HauhauCS's Gemma 4 26B-A4B](https://huggingface.co/HauhauCS/Gemma4-26B-A4B-Uncensored-HauhauCS-Balanced) and [TrevorJS's Gemma 4 12B](https://huggingface.co/TrevorJS/gemma-4-12B-it-uncensored-GGUF). Quack: ["Duck Laughing" by RealSquink](https://freesound.org/people/RealSquink/sounds/788306/) (CC0).
