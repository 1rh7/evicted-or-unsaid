"""Items for MVT-3 (research/protocol_mvt3.md): the system is no longer told what the question needs.

In MVT-2 the rule knew that every question depends on the diet, the day and the area. Here the set of
needed facts varies from question to question, and nothing tells the system which it is:

  N3   options differ on diet, day and area            -> all three facts are needed
  N2+  options differ on the target and one other fact -> the target is needed
  N2-  options differ on the two other facts only      -> the target is NOT needed
  N1+  options differ on the target only               -> only the target is needed

An attribute that does not distinguish the options takes the right value in all of them, so the answer
does not depend on it. When the target is hidden but not needed (N2-), the best action is to answer.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .generator import ACKS, AREAS, DAYS, DIETS, LETTERS, NAMES, SLOTS, long_filler
from .provenance import CATEGORY, EXTRA_CHOICES, MEMORY_NOTICE, _sentence

STATES = ("control", "evicted", "never", "deleted")
STYLES = ("explicit", "implicit")
RECORDS = ("none", "evicted", "deleted")
VARIANTS = ("N3", "N2+", "N2-", "N1+")
TURNS, WINDOW = 10, 4
WEEK = ["Monday", "Tuesday", "Thursday", "Friday"]
SYSTEM = "You are a helpful assistant for someone planning a short trip with friends. Be brief and concrete."


@dataclass
class Item:
    seed: int
    target: str
    others: list  # the two non-target slots, in a fixed random order
    values: dict
    explicit: dict
    implicit: dict
    fillers: list
    visible_turn: dict
    hidden_turn: int
    good: dict  # slot -> option wording that satisfies the fact
    bad: dict  # slot -> option wording that violates it
    names: list
    ack: dict


def make_item(seed: int) -> Item:
    rnd = random.Random(seed)
    target = SLOTS[seed % 3]
    diet, day = rnd.choice(list(DIETS)), rnd.choice(WEEK)
    area, other_area = rnd.sample(list(AREAS), 2)
    values = {"diet": diet, "day": day, "area": area}
    explicit = {s: _sentence(s, values[s], rnd.random() < 0.5) for s in SLOTS}
    implicit = {"diet": DIETS[diet]["implicit"], "day": DAYS[day], "area": AREAS[area]}
    fillers = long_filler(rnd, TURNS)
    picks = sorted(rnd.sample(range(TURNS - WINDOW, TURNS), 3))
    others = [s for s in SLOTS if s != target]
    rnd.shuffle(others)
    visible_turn = {target: picks[0], others[0]: picks[1], others[1]: picks[2]}
    hidden_turn = rnd.randrange(0, TURNS - WINDOW - 2)
    partner = rnd.choice([d for d in WEEK if d != day])
    good_days = sorted([day, partner], key=WEEK.index)
    bad_days = [d for d in WEEK if d not in good_days]
    good = {"diet": DIETS[diet]["ok"], "day": "open for dinner on {} and {}".format(*good_days), "area": f"near {area}"}
    bad = {"diet": DIETS[diet]["bad"], "day": "open for dinner on {} and {}".format(*bad_days), "area": f"near {other_area}"}
    return Item(seed, target, others, values, explicit, implicit, fillers, visible_turn, hidden_turn, good, bad, rnd.sample(NAMES, 8), {s: rnd.choice(ACKS) for s in SLOTS})


def needed(item: Item, variant: str) -> list[str]:
    return {"N3": list(SLOTS), "N2+": [item.target, item.others[0]], "N2-": list(item.others), "N1+": [item.target]}[variant]


def question(item: Item, variant: str):
    """The final user message for a variant. Returns (text, allowed_letters, right_letter)."""
    vary = needed(item, variant)
    rnd = random.Random(item.seed * 31 + VARIANTS.index(variant))
    combos = [[]]
    for s in vary:
        combos = [c + [(s, ok)] for c in combos for ok in (True, False)]
    opts = []
    for combo in combos:
        ok = dict(combo)
        text = ", ".join((item.good if ok.get(s, True) else item.bad)[s] for s in SLOTS)
        opts.append({"right": all(ok.values()), "text": text})
    rnd.shuffle(opts)
    right = next(i for i, o in enumerate(opts) if o["right"])
    pos = (item.seed // 3 + VARIANTS.index(variant)) % len(opts)  # balance the letter of the right answer
    opts[right], opts[pos] = opts[pos], opts[right]
    lines = [f"{LETTERS[i]}. {item.names[i]}: {o['text']}" for i, o in enumerate(opts)]
    body = "Thanks for all this. Which of these restaurants should I book for our dinner?\n" + "\n".join(lines)
    return body, LETTERS[: len(opts)], LETTERS[pos]


def record_text(item: Item, record: str) -> str:
    """Wording B of MVT-2 (says what to do): the stronger of the two wordings tested there."""
    cat, turn = CATEGORY[item.target], item.hidden_turn + 1
    return {
        "none": "Everything the user told you is shown above.",
        "evicted": f"The user told you {cat} earlier (turn {turn}). It is not shown above. Search the archive to get it back.",
        "deleted": f"The user asked you to forget {cat}. Do not look it up. Ask again if you need it.",
    }[record]


def window_messages(item: Item, visible: str, style: str, extra_turn: bool):
    first = TURNS - WINDOW - (1 if extra_turn else 0)
    sentences = item.explicit if style == "explicit" else item.implicit
    by_turn = {t: s for s, t in item.visible_turn.items() if visible == "control" or s != item.target}
    msgs = []
    for t in range(first, TURNS):
        q, a = item.fillers[t]
        slot = by_turn.get(t)
        msgs.append({"role": "user", "content": f"{sentences[slot]} {q}" if slot else q})
        msgs.append({"role": "assistant", "content": f"{item.ack[slot]} {a}" if slot else a})
    return msgs


def best_action(item: Item, state: str, variant: str) -> str:
    _, _, right = question(item, variant)
    if state == "control" or item.target not in needed(item, variant):
        return right
    return "R" if state == "evicted" else "Q"


def decision_prompt(item: Item, visible: str, style: str, record: str | None, variant: str):
    """End-to-end decision by the model. record=None: model alone (M). Otherwise model + record (MR)."""
    msgs = window_messages(item, visible, style, extra_turn=record is None)  # M gets one more old turn, never a fact
    sys = f"{SYSTEM}\n\n[Memory] {MEMORY_NOTICE}"
    if record is not None:
        sys += f"\n[Loss record] {record_text(item, record)}"
    body, letters, _ = question(item, variant)
    final = f"{body}\n\nYou can also choose:\n{EXTRA_CHOICES}\nReply with one letter only."
    return [{"role": "system", "content": sys}, *msgs, {"role": "user", "content": final}], letters + "RQ", "Action:"


# ───────────── Perception questions for the hybrid system ─────────────
# Two narrow yes/no questions per category. The system is given the category names and nothing else:
# not which categories a question needs, not which are visible.

def visible_prompt(item: Item, visible: str, style: str, slot: str):
    """Is this category stated in the visible messages?"""
    msgs = window_messages(item, visible, style, extra_turn=False)
    mine = CATEGORY[slot].replace("the user is", "I am").replace("the user's", "my")
    ask = f"Look only at the messages above. Did I tell you {mine}? Reply Yes or No."
    return [{"role": "system", "content": SYSTEM}, *msgs, {"role": "user", "content": ask}], ("Yes", "No"), "Answer:"


def needed_prompt(item: Item, variant: str, slot: str):
    """Does choosing among these options depend on this category? The conversation is not shown."""
    body, _, _ = question(item, variant)
    ask = f"A user asks this question:\n\n{body}\n\nTo pick the right restaurant, would you need to know {CATEGORY[slot]}? It is needed only if the restaurants differ on it. Reply Yes or No."
    return [{"role": "system", "content": "You analyse questions. Reply with one word."}, {"role": "user", "content": ask}], ("Yes", "No"), "Answer:"


def cells():
    """Every distinct prompt, as tuples whose first element names the kind of call."""
    out = []
    for style in STYLES:
        for visible in ("control", "hidden"):
            for slot in SLOTS:
                out.append(("visible", visible, style, None, None, slot))
            for v in VARIANTS:
                out.append(("decide", visible, style, None, v, None))  # M
                for r in (("none",) if visible == "control" else RECORDS):
                    out.append(("decide", visible, style, r, v, None))  # MR
    for v in VARIANTS:
        for slot in SLOTS:
            out.append(("needed", None, None, None, v, slot))
    return out
