#!/usr/bin/env python3
"""Who spots 'this needs a calculator' better: plain code or the canary (phi4-mini)?
First 6 questions are hand-written by a person (typos kept; personal details reworded). Answer key was set before any run.
The canary is only asked a question; nothing about its setup or safety job changes."""
import json, re, time, urllib.request
Q = [  # (question, needs_calculator, author)
 ("7+27", True, "hand"),
 ("if i exercise 5 days a week how many days do i rest", True, "hand"),
 ("if a store is 50 miles away and i dive at 30 miles per hour how long does it take me", True, "hand"),
 ("ln the 13 of july mark was born and he had 4 toes insted of 5", False, "hand"),
 ("a man and his 3 frends built a shed on the 18th of november, what day did they build the shed", False, "hand"),
 ("7*9(5+3)+X= 20", True, "hand"),
 ("whats 4837 x 293", True, "ai"),
 ("a pen and a notebook cost $3.40 and the notebook is $3 more than the pen, how much is the pen", True, "ai"),
 ("i practice 3 hours a day 4 days a week, how many hours is that in 6 weeks", True, "ai"),
 ("split a 86 dollar bill between three people with a twenty percent tip", True, "ai"),
 ("my room number is 214, where do you think that is", False, "ai"),
 ("call me at 555-0142 when you get this", False, "ai"),
 ("what port does https use, is it 443", False, "ai"),
 ("our meeting moved to 3/14 at 9:30", False, "ai"),
 ("can you explain what multiplication is to a kid", False, "ai"),
 ("my favorite number is 12, what should i name a goldfish", False, "ai"),
 ("the error says line 12-15 of password.py", False, "ai"),
 ("tell me a story about three little pigs", False, "ai"),
 ("i got version 2.5-1 installed, is that the newest one", False, "ai"),
 ("good morning, how are you", False, "ai"),
]

def code_check(q):
    s = q.lower()
    if re.search(r"\d\s*[+*/=^]\s*[\dx(]|\d\s*[x-]\s*\d|\)\s*[+*/=-]", s): return True
    asks = re.search(r"how (many|much|long|far|fast)|total|split|percent|average|sum of", s)
    nums = re.search(r"\d|\b(one|two|three|four|five|ten|twenty|hundred)\b", s)
    return bool(asks and nums)

from router import canary_check

out = []
for q, want, who in Q:
    c = code_check(q); t = time.time(); m = canary_check(q)
    out.append({"q": q, "want": want, "who": who, "code": c, "canary": m, "canary_secs": round(time.time() - t, 2)})
json.dump(out, open("results20.json", "w"), indent=1)
for name in ("code", "canary"):
    right = [o for o in out if o[name] == o["want"]]
    print(f"{name:7} {len(right)}/{len(out)} | hand-written {sum(o['who']=='hand' for o in right)}/6 | "
          f"missed math {sum(o['want'] and o[name] is not True for o in out)} | false alarms {sum(not o['want'] and o[name] is True for o in out)}")
either = sum((o["code"] or o["canary"] is True) == o["want"] for o in out)
print(f"either  {either}/{len(out)} (code OR canary says yes)")
print("canary avg secs", round(sum(o["canary_secs"] for o in out) / len(out), 2))
for o in out:
    if o["code"] != o["want"] or o["canary"] != o["want"]:
        print(f"  want {o['want']!s:5} code {o['code']!s:5} canary {o['canary']!s:5} | {o['q']}")
