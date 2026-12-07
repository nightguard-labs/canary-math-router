#!/usr/bin/env python3
"""10 hard math problems for the chat model: alone vs canary + calculator. Keys computed by code. Thinking OFF. One run."""
import json, re, time
from helper import ask, calculate, find_model
from router import canary_check
P = [
 ("What is 48271936 * 73920485?", "48271936*73920485"),
 ("What is 58392047193846 * 92715530284617?", "58392047193846*92715530284617"),
 ("What is 7316482950174628395011 * 9283746501928374650193?", "7316482950174628395011*9283746501928374650193"),
 ("What is 7 to the power of 37?", "7**37"),
 ("What is 9374 * 8261 * 7519 * 6043 * 5987?", "9374*8261*7519*6043*5987"),
 ("A warehouse has 38471 shelves, each shelf holds 29683 boxes, and each box holds 17594 screws. 4821397788 screws are shipped out. How many screws are left?", "38471*29683*17594-4821397788"),
 ("What is the remainder when 987654321987 * 123456789123 is divided by 9973?", "(987654321987*123456789123)%9973"),
 ("A company has 48173 employees. Each worked 2386 hours this year at 3175 cents per hour. What is the total payroll in cents?", "48173*2386*3175"),
 ("What is (73829461 * 19482733 - 55731902 * 8842157) * 619453?", "(73829461*19482733-55731902*8842157)*619453"),
 ("A server handles 40993 requests every second. How many requests is that in 387 years of 365 days each?", "40993*387*365*24*60*60"),
]
EXPR = ("Write the ONE Python arithmetic expression (digits and + - * // % ** ( ) only) whose value answers the question. "
        "Reply with the expression only.\n\nQuestion: ")
END = " End your reply with just the final number."
kind, M = find_model()
print("model:", M, flush=True)
def user(t): return [{"role": "user", "content": t}]
def last_int(a):
    n = re.findall(r"-?\d+", re.sub(r"(?<=\d)[,  ](?=\d{3}\b)", "", a.replace("{", "").replace("}", "")))
    return int(n[-1]) if n else None
out = []
for i, (q, k) in enumerate(P, 1):
    key = calculate(k); r = {"n": i, "q": q, "key": str(key)}
    try:
        t = time.time(); a = ask(kind, M, user(q + END)); r.update(alone=str(last_int(a)), alone_ok=last_int(a) == key, alone_secs=round(time.time() - t, 1), alone_text=a[-1500:])
        t = time.time(); r["canary"] = canary_check(q); value = None; expr = ""
        if r["canary"]:
            lines = ask(kind, M, user(EXPR + q)).strip("`$ \n").splitlines(); expr = lines[0] if lines else ""
            try: value = calculate(expr)
            except Exception as e: r["calc_error"] = str(e)
        h = ask(kind, M, user(f"{q}\n\n(A calculator computed {expr} = {value}. Use that number exactly; do not recalculate.){END}" if value is not None else q + END))
        r.update(expr=expr, calc_ok=value == key, help=str(last_int(h)), help_ok=last_int(h) == key, help_secs=round(time.time() - t, 1))
    except Exception as e:
        r["error"] = str(e)[:200]
    out.append(r); json.dump(out, open("results10.json", "w"), indent=1)
    print(i, "canary", r.get("canary"), "| alone", r.get("alone_ok"), r.get("alone_secs"), "| calc", r.get("calc_ok"), "| helper", r.get("help_ok"), r.get("help_secs"), r.get("error", ""), r.get("calc_error", ""), flush=True)
print("DONE")
