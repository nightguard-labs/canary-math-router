# Canary math router: a small model spots the math, plain code does it

An experiment on a 32 GB MacBook (M1 Pro). A small, always-on model (phi4-mini, 4-bit MLX) decides
**whether a message needs math**. If it does, the chat model only **writes the expression**, and
**plain Python calculates it**. If a number is missing, it asks instead of guessing.

```
already a written problem  ->  calculator (no model at all)
math hidden in words       ->  router says MATH -> chat model writes the expression -> calculator
a number is missing        ->  it asks you for it
no math                    ->  chat model just answers
```

Built with help from an AI coding assistant.

## What I found
**Each test was run once**, so treat the numbers as leads, not settled results. All scoring is done by code.

**1. The small model is a good router, much better than a regex.**

| Test | Router model | Regex check |
|---|---|---|
| 20 questions (`test20.py`) | 18/20 | 16/20 |
| 50 questions (`test50.py`) | 49/50 (0 of 28 math missed, 1 false alarm) | not run |

Combining the two with "either says yes" was **worse** (15/20): you keep all of the regex's false alarms.

**2. Wording matters.** An earlier wording of one question ("I work 5 days a week, how many am I off")
was caught. The published wording ("I exercise 5 days a week, how many days do I rest") was **missed**.
Same math. That run of the 20 scored 19/20 before rewording. A "which port is it, 80 or 443" style question
caused a false alarm in both sets. A long word problem was also missed once.

**3. The calculator only helps when the math is big** (chat model: Qwen4-35B-A3B oQ4e, thinking off).

| Problems | Model alone | With router + calculator |
|---|---|---|
| 28 easier | 28/28, 62 s | 28/28, 102 s (**slower, no gain**) |
| 10 hard (`test10.py`) | **6/10**, about 449 s | **10/10**, about 174 s |

In the hard set the calculator got a usable expression 9 times out of 10; the model solved the other one
itself. Wrong answers looked believable: one had the first six digits right and the rest wrong.

**4. A correct calculator cannot fix a wrong problem.** Asked how many nails a shed needed without saying
how many beams it had, a 24B model (LFM2.5) made up a count and reported 156. With one rule added,
"If information is missing, ask for it. Do not guess.", it asked for the details, and then answered
correctly (180 for the pieces given). `askfirst.py` is that first small program.

## Try it
You need Python 3 and a local model server with an **Ollama-style API** (`/api/chat`).

```
export CANARY_MODEL=phi4-mini          # small router model
export MODEL=<your chat model>
python3 helper.py                      # type a question; 'new' = fresh topic; 'quit'
python3 test20.py                      # router vs regex
python3 test50.py ; python3 test10.py  # router + chat model, with and without the calculator
```

Other addresses: set `CANARY_URL`, `MODEL_URL`, or `OPENAI_URL` for an OpenAI-style server (see `config.py`).

**Tested only with MLX servers on a Mac.** Ollama itself has not been tested with this code, and a different
build of phi4-mini may route differently. If you try it, I would like to hear your numbers.

## Safety notes
- The calculator never uses `eval()`. It walks the syntax tree and allows only numbers and arithmetic, with size limits.
- The router treats your message as data to classify, but a small model can still be talked into a wrong yes/no.
  Nothing here gives any model tools, file access, or the internet.
- This is a prototype, not a security boundary.

## Limits
- Small question sets, one run each, and most questions were written by an AI assistant. The first six in
  `test20.py` were written by hand. Personal details in questions were reworded before publishing, and the 20
  and 50 sets were rerun after rewording.
- Sending a question to a tool is a known technique. The point here is measuring **when** it helps.
- The helper's direct-to-calculator shortcut treats a bare `4/22` or `555-0142` as a date or number, not math.
