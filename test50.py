#!/usr/bin/env python3
"""50 questions: does the canary spot math, and does the chat model do better with the calculator than alone?
Answer keys are set here, before any model sees a question. Thinking OFF in both arms. One run."""
import json, re, time
from helper import ask, calculate, find_model
from router import canary_check

M = [  # (question, correct number)
 ("whats 6813 x 4729", 6813*4729), ("987654 + 123789", 987654+123789), ("100000 - 38476", 100000-38476),
 ("what is 84672 divided by 36", 84672/36), ("17*23*19-456", 17*23*19-456), ("(512+488)*73", (512+488)*73),
 ("999*999*999", 999**3), ("38.75 * 16.4", 38.75*16.4),
 ("whats 15 percent of 2360", 354), ("a ticket costs 23.50 and we sold 84 of them, how much money is that", 1974),
 ("gas is 3.19 a gallon and a truck takes 26 gallons, what does a fill up cost", 82.94),
 ("i bike 7 miles each way to the library 4 days a week, how many miles is that in 13 weeks", 7*2*4*13),
 ("a case of water has 24 bottles and we drink 7 a day, after 3 cases how many whole days will it last", 10),
 ("a gym fee of 1150 goes up 6 percent, what is the new fee", 1219),
 ("i read 4 chapters of 18 pages and then 3 chapters of 15, how many pages total", 117),
 ("a movie starts at 7:45 and runs 138 minutes, how many minutes after 10:00 does it end", 3),
 ("three friends split a 127.50 dinner evenly, what does each one pay", 42.5),
 ("a shirt is 40 dollars, it is 25 percent off and then tax is 8 percent, what do i pay", 32.4),
 ("X + 4817 = 9203, what is X", 4386), ("solve 12y - 7 = 137", 12), ("5(a+3) = 80, find a", 13),
 ("a dog eats two and a half cups a day, how many cups in the month of november", 75),
 ("a dozen eggs costs four dollars and fifty cents, how many dollars are 7 dozen", 31.5),
 ("so we want to paint a room, the walls are 12 feet wide and 8 feet tall and there are four of them all the same size, one gallon covers 350 square feet, how many square feet are we painting", 384),
 ("we are building a deck, we have 9 boards on the top, 6 joists underneath, and 4 posts, and every single piece of wood gets 8 screws, how many screws do we need to buy", 152),
 ("for the cookout each of the 14 adults eats 2 burgers and each of the 9 kids eats 1, buns come 8 to a pack, how many packs of buns do i need", 5),
 ("a club saves 85 dollars at every meeting, how much has it saved after 26 meetings", 2210),
 ("if a download is 18 gigabytes and i get 15 megabytes per second, how many seconds does it take using 1000 megabytes per gigabyte", 1200),
]
N = [  # needs no calculation
 "my locker number is 4471, remember that", "call the clinic at 555-0188 tomorrow", "my appointment is 4/22 at 2:15",
 "what does error 404 mean", "the code is on lines 7-16 of askfirst.py", "which is the secure web port, 80 or 443",
 "i just upgraded to ios 27.1-2, any known problems", "route 66 sounds like a fun road trip, tell me about it",
 "the book is on shelf 1200 section 3b", "who wrote the book fahrenheit 451", "what is a good name for a bowling team of 5",
 "explain what a percentage is in simple words", "why do we have 24 hour days", "i love the movie ocean's 11",
 "the ip address 192.168.1.1 is usually what device", "there are 3 dogs and they are all good boys, give me a story about them",
 "what year did the first iphone come out", "set the mood, give me a 4 line poem about rain",
 "model number M1 pro with 32 gb, is that a good laptop", "a kid turns 8 on june 2nd, what are some party themes",
 "how do i center text in a word document", "what does chapter 2 usually cover in a cooking book",
]
assert len(M) + len(N) == 50, (len(M), len(N))
END = " End your reply with just the final number."
EXPR = ("Write the ONE arithmetic expression (digits and + - * / ( ) only) whose value answers the question. "
        "If it is an equation with an unknown, rearrange it so the expression equals the unknown. "
        "Reply with the expression only.\n\nQuestion: ")

def right(answer, key):
    nums = re.findall(r"-?\d+(?:\.\d+)?", answer.replace(",", ""))
    return bool(nums) and abs(float(nums[-1]) - key) < 0.01

kind, model = find_model()
print("model:", model, flush=True)
out = []
def user(text): return [{"role": "user", "content": text}]
for q, key in M:
    r = {"q": q, "need": True, "key": key}
    t = time.time(); r["canary"] = canary_check(q); r["canary_secs"] = round(time.time() - t, 2)
    t = time.time(); a = ask(kind, model, user(q + END)); r.update(alone=a[-600:], alone_ok=right(a, key), alone_secs=round(time.time() - t, 1))
    t = time.time(); expr = value = None
    if r["canary"]:
        lines = ask(kind, model, user(EXPR + q)).strip("`$ \n").splitlines()
        expr = lines[0] if lines else ""
        try: value = calculate(expr); value = round(value, 6) if isinstance(value, float) else value
        except Exception: pass
        h = ask(kind, model, user(f"{q}\n\n(A calculator computed {expr} = {value}. Use that number; do not recalculate.){END}"
                                  if value is not None else q + END))
        r.update(help=h[-600:], help_ok=right(h, key), help_secs=round(time.time() - t + r["canary_secs"], 1))
    else:
        r.update(help=r["alone"], help_ok=r["alone_ok"], help_secs=r["alone_secs"])
    r.update(expr=expr, value=value)
    out.append(r); json.dump(out, open("results50.json", "w"), indent=1)
    print(f"{len(out):2} canary={r['canary']!s:5} alone={'ok' if r['alone_ok'] else 'X '} helper={'ok' if r['help_ok'] else 'X '} {q[:60]}", flush=True)
for q in N:
    t = time.time(); c = canary_check(q)
    out.append({"q": q, "need": False, "canary": c, "canary_secs": round(time.time() - t, 2)}); json.dump(out, open("results50.json", "w"), indent=1)
    print(f"{len(out):2} canary={c!s:5} (no math) {q[:60]}", flush=True)
m = [o for o in out if o["need"]]; n = [o for o in out if not o["need"]]
print(f"CANARY {sum(o['canary'] is True for o in m) + sum(o['canary'] is False for o in n)}/50 | missed math {sum(o['canary'] is not True for o in m)}/{len(m)} | false alarms {sum(o['canary'] is True for o in n)}/{len(n)}")
print(f"QWEN alone {sum(o['alone_ok'] for o in m)}/{len(m)} in {sum(o['alone_secs'] for o in m):.0f}s | with helper {sum(o['help_ok'] for o in m)}/{len(m)} in {sum(o['help_secs'] for o in m):.0f}s")
print("DONE")
