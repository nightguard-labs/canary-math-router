#!/usr/bin/env python3
"""Canary math helper: a small model spots math, plain code calculates it.
  written problem -> calculator, no model | math in words -> router model says MATH -> chat model writes
  the expression -> calculator | missing numbers -> it asks | no math -> the chat model just answers.
No tools, no file access, no listening ports. Settings: see config.py."""
import ast, json, operator, re, sys, urllib.request
from router import canary_check
import config

def get(url):
    try: return json.load(urllib.request.urlopen(url, timeout=3))
    except Exception: return {}

def post(url, body):
    req = urllib.request.Request(url, json.dumps(body).encode(), {"Content-Type": "application/json"})
    return json.load(urllib.request.urlopen(req, timeout=600))

def find_model():
    """Settings win; else an OpenAI-style server if one is up; else whatever Ollama has loaded."""
    if config.OPENAI_URL:
        data = get(config.OPENAI_URL + "/v1/models").get("data")
        if data: return "openai", config.MODEL or data[0]["id"]
    if config.MODEL: return "ollama", config.MODEL
    for m in get(config.MODEL_URL + "/api/ps").get("models", []):
        name = m.get("name") or m.get("model", "")
        if name and not re.search(r"phi4|vl|embed", name): return "ollama", name
    raise RuntimeError("No chat model found. Set MODEL, for example: export MODEL=<your model name>")

def ask(kind, model, messages):
    if kind == "openai":
        r = post(config.OPENAI_URL + "/v1/chat/completions", {"model": model, "messages": messages, "max_tokens": 8000,
                 "temperature": 0.2, "chat_template_kwargs": {"enable_thinking": False}})
        text = r["choices"][0]["message"].get("content") or ""
    else:
        r = post(config.MODEL_URL + "/api/chat", {"model": model, "messages": messages, "stream": False, "think": False,
                 "options": {"temperature": 0.2, "num_predict": 8000, "num_ctx": 16384}})
        text = r["message"].get("content") or ""
    return re.sub(r"(?s)^.*?</think>", "", text).strip() or "(no answer: the model ran out of room while thinking)"

OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv,
       ast.FloorDiv: operator.floordiv, ast.Mod: operator.mod, ast.Pow: operator.pow,
       ast.USub: operator.neg, ast.UAdd: operator.pos}

def calculate(expr):
    """Numbers and + - * / // % ** ( ) only. Never eval(): model output is untrusted."""
    def walk(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float): v = n.value
        elif isinstance(n, ast.UnaryOp) and type(n.op) in OPS: v = OPS[type(n.op)](walk(n.operand))
        elif isinstance(n, ast.BinOp) and type(n.op) in OPS:
            a, b = walk(n.left), walk(n.right)
            if isinstance(n.op, ast.Pow) and (abs(b) > 100 or abs(a) > 10**6): raise ValueError("power too big")
            v = OPS[type(n.op)](a, b)
        else: raise ValueError("not plain arithmetic")
        if abs(v) > 10**100: raise ValueError("number too big")
        return v
    if len(expr) > 200: raise ValueError("too long")
    return walk(ast.parse(expr.strip(), mode="eval").body)

# The rule from askfirst.py: ask for missing facts instead of inventing them.
RULE = "If information is missing, ask for it. Do not guess. "

EXPR = ("Below is everything the user has said. If a number needed for the calculation was not given and is not "
        "common knowledge (like 7 days in a week), reply with one line: NEED: <what is missing>. Never invent a number. "
        "Otherwise reply with ONE arithmetic expression only (digits and + - * / // % ** ( ) ) whose value answers "
        "the question. If it is an equation with an unknown, rearrange it so the expression equals the unknown.\n\n"
        "User said: ")

LEAD = r"^(?:what\s+is|what's|whats|how\s+much\s+is|calculate|compute|solve)\b[:\s]*"

def written_problem(text):
    """If the message IS already a written problem, return it for the calculator, else None. No model involved."""
    t = text.strip().lower()
    asked = bool(re.match(LEAD, t))
    t = re.sub(LEAD, "", t).strip().rstrip("?=. ").strip()
    t = re.sub(r"(?<=\d),(?=\d{3}(?!\d))", "", t)                      # 1,000 -> 1000
    t = t.replace("\u00d7", "*").replace("\u00f7", "/").replace("^", "**")
    t = re.sub(r"(?<=[\d)])\s*x\s*(?=[\d(])", "*", t)                    # 4837 x 293
    t = re.sub(r"(?<=[\d)])\s*(?=\()", "*", t)                           # 9(5+3)
    if not re.fullmatch(r"[\d\s.+\-*/%()]+", t) or not re.search(r"\d\s*\)*\s*[+\-*/%]", t):
        return None
    # a bare 555-0142 or 4/22 is probably a phone number or a date, not a sum
    if not asked and not re.search(r"[+*%]|\s[-/]\s", t):
        return None
    try: calculate(t)
    except Exception: return None
    return t

def answer(question, history):
    """history = the conversation so far (the askfirst.py idea); it is updated here."""
    direct = written_problem(question)
    if direct:  # already written out: straight to the calculator, no model asked
        value = calculate(direct)
        note = ""
        if isinstance(value, float):
            note = " (rounded)" if abs(value) >= 10**15 or value != round(value, 6) else ""
            value = round(value, 6)
        print("  [already a written problem: straight to the calculator, no model]")
        reply = f"{direct} = {value}{note}"
        history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
        return reply
    kind, model = find_model()
    print(f"  [open model: {model}]")
    said = " | ".join([m["content"] for m in history if m["role"] == "user"] + [question])
    needs = canary_check(said)
    print(f"  [canary: {'MATH, use the calculator' if needs else 'no math'}]")
    send = question
    if needs:
        lines = ask(kind, model, [{"role": "user", "content": EXPR + said}]).strip("`$ \n").splitlines()
        expr = lines[0].strip("`$ ") if lines else ""
        if expr.upper().startswith("NEED"):
            print("  [missing information: asking instead of guessing]")
            reply = expr.split(":", 1)[-1].strip()
            reply = "Before I can calculate that, I need: " + reply
            history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
            return reply
        try:
            value = calculate(expr)
            value = round(value, 6) if isinstance(value, float) else value
            print(f"  [calculator: {expr} = {value}]")
            send = f"{question}\n\n(A calculator computed {expr} = {value}. Use that number exactly. Answer briefly.)"
        except Exception as e:
            print(f"  [calculator could not use {expr[:60]!r}: {e}. Answer below is UNCHECKED]")
    print("  [model is writing the answer, this can take a few minutes...]", flush=True)
    messages = history + [{"role": "user", "content": send}]
    messages[0] = {"role": "user", "content": RULE + messages[0]["content"]}
    reply = ask(kind, model, messages)
    history += [{"role": "user", "content": question}, {"role": "assistant", "content": reply}]
    return reply

if __name__ == "__main__":
    print("Canary math helper. Type a question. 'new' starts a fresh topic, 'quit' leaves.")
    history = []
    while True:
        try: q = input("\nyou: ").strip()
        except (EOFError, KeyboardInterrupt): break
        if q.lower() == "quit": break
        if q.lower() == "new":
            history = []; print("  [fresh topic]"); continue
        if q:
            try: print("\nmodel:", answer(q, history))
            except Exception as e: print("  error:", e)
