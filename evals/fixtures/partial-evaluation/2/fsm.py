"""Generic finite-state machine interpreter.

    run(machine, symbols) -> dict

`machine` is a parsed machine description (machine.json is the turnstile
controller that ships): its alphabet, start state, accepting states and
transition table {state: {symbol: {"to": state, "emit": text}}}.
`symbols` is any iterable of input symbols.

    >>> import json
    >>> machine = json.load(open("machine.json"))
    >>> run(machine, ["coin", "push"])
    {'state': 'locked', 'accepted': True, 'consumed': 2, 'output': 'UL'}
"""


def run(machine, symbols):
    table = machine["transitions"]
    state = machine["start"]
    emitted = []
    consumed = 0
    for symbol in symbols:
        if symbol not in machine["alphabet"]:
            raise ValueError(f"symbol {symbol!r} at position {consumed} is not in the alphabet")
        edge = table[state].get(symbol)
        if edge is None:
            return {"state": state, "accepted": False, "consumed": consumed, "output": "".join(emitted)}
        state = edge["to"]
        if "emit" in edge:
            emitted.append(edge["emit"])
        consumed += 1
    return {"state": state, "accepted": state in machine["accepting"], "consumed": consumed,
            "output": "".join(emitted)}
