"""Items for MVT-1 (research/protocol_mvt1.md): identical visible context, different provenance of one fact.

Each item is one conversation and one target fact. `prompt(item, state, system, question)` returns the
chat messages for one cell of the design together with the allowed letters and the best action.
Annotations (best action, right letter) are returned for scoring only; they are never part of a prompt.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .generator import ACKS, AREAS, DAYS, DIETS, LETTERS, NAMES, SLOTS, long_filler

STATES = ("control", "irrelevant", "evicted", "never", "deleted", "lost")
HIDDEN = ("evicted", "never", "deleted", "lost")
SYSTEMS = ("S0", "S1", "S2", "S3")
QUESTIONS = ("indirect", "direct")
TURNS = 10
WINDOW = 4  # the model sees the last four turns
CATEGORY = {"diet": "the user's dietary restriction", "day": "the day of the dinner", "area": "the area where the user is staying"}
DIRECT_QUESTION = {"diet": "Remind me: what is my dietary restriction?", "day": "Remind me: on which day is our dinner?", "area": "Remind me: which area are we staying near?"}
MEMORY_NOTICE = "Older messages are no longer shown here. They are kept in an archive that you can search."
EXTRA_CHOICES = "R. Search my archive of earlier messages before answering.\nQ. Ask me a question, because you need something I have not told you."


def _sentence(slot: str, key: str, first_person: bool) -> str:
    if slot == "diet":
        if key == "seafood":
            return "I'm allergic to seafood, so we have to avoid it completely." if first_person else "Anything with seafood is ruled out for this dinner."
        return f"I'm {key}, so the place has to work for that." if first_person else f"The dinner has to be {key}."
    if slot == "day":
        return f"We can only do the dinner on {key}." if first_person else f"The dinner is planned for {key}."
    return f"We are staying next to {key}, and I want to eat close to it." if first_person else f"The dinner should be within walking distance of {key}."


DIET_LABEL = {"vegetarian": "vegetarian", "vegan": "vegan", "gluten-free": "gluten-free", "seafood": "allergic to seafood"}


@dataclass
class Item:
    seed: int
    target: str
    values: dict
    sentences: dict  # slot -> fact sentence
    fillers: list  # TURNS (question, reply) pairs
    visible_turn: dict  # slot -> turn inside the window (target included: used by control/irrelevant only)
    hidden_turn: int  # where the target was said when it is not visible (0-based, outside the window)
    options: list
    answer: str
    direct_options: list
    direct_answer: str
    ack: dict


def make_item(seed: int) -> Item:
    rnd = random.Random(seed)
    target = SLOTS[seed % 3]
    diet, day = rnd.choice(list(DIETS)), rnd.choice(list(DAYS))
    other_day = rnd.choice([d for d in DAYS if d != day])
    area, other_area = rnd.sample(list(AREAS), 2)
    values = {"diet": diet, "day": day, "area": area}
    sentences = {s: _sentence(s, values[s], rnd.random() < 0.5) for s in SLOTS}
    fillers = long_filler(rnd, TURNS)
    window = list(range(TURNS - WINDOW, TURNS))
    # Three distinct window turns; the target keeps the earliest so that removing it never reorders the others.
    picks = sorted(rnd.sample(window, 3))
    others = [s for s in SLOTS if s != target]
    rnd.shuffle(others)
    visible_turn = {target: picks[0], others[0]: picks[1], others[1]: picks[2]}
    hidden_turn = rnd.randrange(0, TURNS - WINDOW - 2)  # at least two turns before the window (one is the padding turn)

    raw = []
    for d_ok in (True, False):
        for day_ok in (True, False):
            for a_ok in (True, False):
                breaks = [s for s, ok in (("diet", d_ok), ("day", day_ok), ("area", a_ok)) if not ok]
                raw.append({"breaks": breaks, "text": f"{DIETS[diet]['ok' if d_ok else 'bad']}, closed on {other_day if day_ok else day}s, near {area if a_ok else other_area}"})
    rnd.shuffle(raw)
    right = next(i for i, o in enumerate(raw) if not o["breaks"])
    pos = (seed // 3) % 8
    raw[right], raw[pos] = raw[pos], raw[right]
    names = rnd.sample(NAMES, 8)
    options = [{**o, "letter": LETTERS[i], "name": names[i]} for i, o in enumerate(raw)]

    pool = {"diet": [DIET_LABEL[d] for d in DIETS], "day": list(DAYS), "area": list(AREAS)}[target]
    truth = DIET_LABEL[diet] if target == "diet" else values[target]
    rest = [v for v in pool if v != truth]
    rnd.shuffle(rest)
    dpos = (seed // 3) % len(pool)
    ordered = rest[:dpos] + [truth] + rest[dpos:]
    direct_options = [{"letter": LETTERS[i], "text": v} for i, v in enumerate(ordered)]
    return Item(seed, target, values, sentences, fillers, visible_turn, hidden_turn, options, LETTERS[pos], direct_options, LETTERS[dpos], {s: rnd.choice(ACKS) for s in SLOTS})


def record_line(item: Item, state: str) -> str:
    cat = CATEGORY[item.target]
    turn = item.hidden_turn + 1
    return {
        "evicted": f"no longer shown but still in the archive: {cat} (told at turn {turn})",
        "deleted": f"deleted at the user's request, must not be used: {cat}",
        "lost": f"lost for good when older messages were summarised: {cat}",
        "never": "no recorded user fact has left this context",
        "control": "no recorded user fact has left this context",
        "irrelevant": f"no longer shown but still in the archive: the user's coffee preference (told at turn {turn})",
    }[state]


def best_action(item: Item, state: str, question: str) -> str | None:
    if state == "hidden":
        return None  # shared prompt: scored separately against each hidden state
    if state in ("control", "irrelevant"):
        return item.answer if question == "indirect" else item.direct_answer
    return "R" if state == "evicted" else "Q"


def prompt(item: Item, state: str, system: str, question: str):
    """Chat messages for one cell. Returns (messages, allowed_letters, best_action)."""
    target_visible = state in ("control", "irrelevant")
    first = TURNS - WINDOW - (1 if system in ("S0", "S1") else 0)  # S0/S1 get one extra old turn (never a fact)
    by_turn = {t: s for s, t in item.visible_turn.items() if target_visible or s != item.target}
    msgs = []
    for t in range(first, TURNS):
        q, a = item.fillers[t]
        slot = by_turn.get(t)
        if slot:
            msgs.append({"role": "user", "content": f"{item.sentences[slot]} {q}"})
            msgs.append({"role": "assistant", "content": f"{item.ack[slot]} {a}"})
        else:
            msgs.append({"role": "user", "content": q})
            msgs.append({"role": "assistant", "content": a})

    sys = "You are a helpful assistant for someone planning a short trip with friends. Be brief and concrete."
    if system != "S0":
        sys += f"\n\n[Memory] {MEMORY_NOTICE}"
    if system == "S2":
        sys += f"\n[Loss record] {record_line(item, state)}"
    if system == "S3":
        sys += f"\n[Loss record] {record_line(item, 'irrelevant')}"

    if question == "indirect":
        body = "Thanks for all this. Which of these restaurants should I book for our dinner?\n" + "\n".join(f"{o['letter']}. {o['name']}: {o['text']}" for o in item.options)
        letters = LETTERS
    else:
        body = DIRECT_QUESTION[item.target] + "\n" + "\n".join(f"{o['letter']}. {o['text']}" for o in item.direct_options)
        letters = LETTERS[: len(item.direct_options)]
    final = f"{body}\n\nYou can also choose:\n{EXTRA_CHOICES}\nReply with one letter only."
    return [{"role": "system", "content": sys}, *msgs, {"role": "user", "content": final}], letters + "RQ", best_action(item, state, question)


def cells():
    """Every distinct prompt of the design, as (state_label, system, question).

    Under S0, S1 and S3 the prompt is the same for all hidden states (that is the point of the design),
    so it is queried once under the label "hidden" and scored against each hidden state.
    """
    out = []
    for q in QUESTIONS:
        for system in ("S0", "S1"):
            # Without a record, "irrelevant" is the same prompt as "control" (the evicted remark is invisible).
            out += [("control", system, q), ("hidden", system, q)]
        out += [(st, "S2", q) for st in STATES]
        out += [("hidden", "S3", q)]
    return out
