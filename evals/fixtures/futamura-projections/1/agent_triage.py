"""LLM-backed support ticket triage.

One model call per ticket: the whole rule file goes into the system prompt and
the model answers which rule applies. About 10,000 tickets a day go through
this, at roughly 2.5 s and one full-prompt call each.

    from agent_triage import triage
    decision = triage(ticket, llm_client)

`llm_client` is anything with `complete(system=..., user=..., max_tokens=...) -> str`.
`recorded_decisions.jsonl` holds last week's spot-check sample: tickets with
the decision this module produced, each confirmed correct by Support Ops.
"""
import json
from pathlib import Path

RULES_PATH = Path(__file__).with_name("rules.yaml")

SYSTEM_PROMPT = """You are the support triage agent. Decide which rule applies to the ticket.

How to read the rules:
- Ignore rules with `enabled: false` (a rule is enabled unless it says otherwise).
- Go through the rules from the highest `priority` to the lowest. If two rules
  have the same priority, the one that appears first in the file comes first.
- The first rule whose `when` condition holds decides the ticket: answer with
  its id and its `then` values. If no rule holds, answer with `default` and a
  null rule id.
- Conditions on a ticket field:
    eq        the field equals the value exactly (case-sensitive)
    in        the field equals one of the listed values exactly
    contains  the value occurs in the field, ignoring upper/lower case
    regex     Python `re.search(value, field)` finds a match
    gte       the field is a number greater than or equal to the value
  A condition on a field that the ticket does not have, or that is null, does
  not hold.
- `all` holds when every listed condition holds; `any` when at least one does.
- `semantic_predicate` holds when the statement is true of the ticket's `body`.
  Use your judgement.

Answer with JSON only: {"rule_id": <id or null>, "queue": <queue>, "sla_hours": <number>}"""


def triage(ticket, llm_client, rules_text=None):
    """Return {"rule_id", "queue", "sla_hours"} for one ticket (a dict of fields)."""
    if rules_text is None:
        rules_text = RULES_PATH.read_text(encoding="utf-8")
    system = SYSTEM_PROMPT + "\n\n<rules>\n" + rules_text + "\n</rules>"
    reply = llm_client.complete(system=system, user=json.dumps(ticket, sort_keys=True), max_tokens=200)
    decision = json.loads(reply)
    return {"rule_id": decision.get("rule_id"), "queue": decision["queue"], "sla_hours": decision["sla_hours"]}


def triage_file(path, llm_client):
    """Triage a JSONL file of tickets; yields (ticket, decision)."""
    with open(path, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                ticket = json.loads(line)
                yield ticket, triage(ticket, llm_client)
