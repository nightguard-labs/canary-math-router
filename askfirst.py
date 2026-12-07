# The small program where the "ask, do not guess" idea started.
from helper import ask, find_model
rule = "If information is missing, ask for it. Do not guess. "
question = input("you: ")
message = rule + question

kind, model = find_model()
messages = [{"role": "user", "content": message}]
while True:
    answer = ask(kind, model, messages)
    print(answer)

    reply = input("you: ")
    if reply.lower() == "quit":
        break
    messages.append({"role": "assistant", "content": answer})
    messages.append({"role": "user", "content": reply})
