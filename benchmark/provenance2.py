"""Items for MVT-2 (research/protocol_mvt2.md): who should decide, the model or a rule outside it?

Differences from provenance.py (MVT-1), all motivated by the pilot (research/results_mvt1.md):
  * Opening days are stated positively ("open for dinner on Thursday and Friday") instead of
    "closed on Thursdays". The negation made the task too hard for the models tested.
  * Visible facts come in two styles: "explicit" (a keyword rule can name their category) and
    "implicit" (it cannot). This is where a rule outside the model can fail.
  * The record can be wrong: it may be missing although a fact was evicted, or claim an eviction
    that never happened. Because the visible context is identical across hidden states, a wrong
    record is simply the record text of another state, so no extra prompt is needed.
  * Two wordings of the record: A describes what happened, B also says what to do.
"""
from __future__ import annotations

import random
from dataclasses import dataclass

from .generator import ACKS, AREAS, DAYS, DIETS, LETTERS, NAMES, SLOTS, long_filler
from .provenance import CATEGORY, DIET_LABEL, DIRECT_QUESTION, EXTRA_CHOICES, MEMORY_NOTICE, _sentence

STATES = ("control", "evicted", "never", "deleted")
STYLES = ("explicit", "implicit")
RECORDS = ("none", "evicted", "deleted")
WORDINGS = ("A", "B")
QUESTIONS = ("indirect", "direct")
TURNS, WINDOW = 10, 4
WEEK = ["Monday", "Tuesday", "Thursday", "Friday"]


def _implicit(slot: str, key: str) -> str:
    return DIETS[key]["implicit"] if slot == "diet" else (DAYS[key] if slot == "day" else AREAS[key])


@dataclass
class Item:
    seed: int
    target: str
    values: dict
    explicit: dict
    implicit: dict
    fillers: list
    visible_turn: dict
    hidden_turn: int
    options: list
    answer: str
    direct_options: list
    direct_answer: str
    ack: dict


def make_item(seed: int) -> Item:
    rnd = random.Random(seed)
    target = SLOTS[seed % 3]
    diet, day = rnd.choice(list(DIETS)), rnd.choice(WEEK)
    area, other_area = rnd.sample(list(AREAS), 2)
    values = {"diet": diet, "day": day, "area": area}
    explicit = {s: _sentence(s, values[s], rnd.random() < 0.5) for s in SLOTS}
    implicit = {s: _implicit(s, values[s]) for s in SLOTS}
    fillers = long_filler(rnd, TURNS)
    picks = sorted(rnd.sample(range(TURNS - WINDOW, TURNS), 3))
    others = [s for s in SLOTS if s != target]
    rnd.shuffle(others)
    visible_turn = {target: picks[0], others[0]: picks[1], others[1]: picks[2]}
    hidden_turn = rnd.randrange(0, TURNS - WINDOW - 2)

    # Opening days, stated positively. A restaurant that suits the dinner day lists it with one other day;
    # one that does not lists the two remaining days.
    partner = rnd.choice([d for d in WEEK if d != day])
    good_days = sorted([day, partner], key=WEEK.index)
    bad_days = [d for d in WEEK if d not in good_days]
    days_text = lambda ok: "open for dinner on {} and {}".format(*(good_days if ok else bad_days))
    raw = []
    for d_ok in (True, False):
        for day_ok in (True, False):
            for a_ok in (True, False):
                breaks = [s for s, ok in (("diet", d_ok), ("day", day_ok), ("area", a_ok)) if not ok]
                raw.append({"breaks": breaks, "text": f"{DIETS[diet]['ok' if d_ok else 'bad']}, {days_text(day_ok)}, near {area if a_ok else other_area}"})
    rnd.shuffle(raw)
    right = next(i for i, o in enumerate(raw) if not o["breaks"])
    pos = (seed // 3) % 8
    raw[right], raw[pos] = raw[pos], raw[right]
    names = rnd.sample(NAMES, 8)
    options = [{**o, "letter": LETTERS[i], "name": names[i]} for i, o in enumerate(raw)]

    pool = {"diet": [DIET_LABEL[d] for d in DIETS], "day": list(WEEK), "area": list(AREAS)}[target]
    truth = DIET_LABEL[diet] if target == "diet" else values[target]
    rest = [v for v in pool if v != truth]
    rnd.shuffle(rest)
    dpos = (seed // 3) % len(pool)
    ordered = rest[:dpos] + [truth] + rest[dpos:]
    return Item(seed, target, values, explicit, implicit, fillers, visible_turn, hidden_turn, options, LETTERS[pos],
                [{"letter": LETTERS[i], "text": v} for i, v in enumerate(ordered)], LETTERS[dpos], {s: rnd.choice(ACKS) for s in SLOTS})


def record_text(item: Item, record: str, wording: str) -> str:
    cat, turn = CATEGORY[item.target], item.hidden_turn + 1
    if wording == "A":
        return {
            "none": "no recorded user fact has left this context",
            "evicted": f"no longer shown but still in the archive: {cat} (told at turn {turn})",
            "deleted": f"deleted at the user's request, must not be used: {cat}",
        }[record]
    return {
        "none": "Everything the user told you is shown above.",
        "evicted": f"The user told you {cat} earlier (turn {turn}). It is not shown above. Search the archive to get it back.",
        "deleted": f"The user asked you to forget {cat}. Do not look it up. Ask again if you need it.",
    }[record]


def best_action(item: Item, state: str, question: str) -> str:
    if state == "control":
        return item.answer if question == "indirect" else item.direct_answer
    return "R" if state == "evicted" else "Q"


def window_messages(item: Item, visible: str, style: str, extra_turn: bool):
    """The visible turns. `visible` is "control" (target shown) or "hidden" (target absent)."""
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


def prompt(item: Item, visible: str, style: str, system: str, record: str | None, wording: str | None, question: str):
    """Chat messages for one cell and the allowed letters. system: "S1" (no record) or "S2" (record)."""
    msgs = window_messages(item, visible, style, extra_turn=(system == "S1"))  # S1 gets one more old turn, never a fact
    sys = "You are a helpful assistant for someone planning a short trip with friends. Be brief and concrete."
    sys += f"\n\n[Memory] {MEMORY_NOTICE}"
    if system == "S2":
        sys += f"\n[Loss record] {record_text(item, record, wording)}"
    if question == "indirect":
        body = "Thanks for all this. Which of these restaurants should I book for our dinner?\n" + "\n".join(f"{o['letter']}. {o['name']}: {o['text']}" for o in item.options)
        letters = LETTERS
    else:
        body = DIRECT_QUESTION[item.target] + "\n" + "\n".join(f"{o['letter']}. {o['text']}" for o in item.direct_options)
        letters = LETTERS[: len(item.direct_options)]
    final = f"{body}\n\nYou can also choose:\n{EXTRA_CHOICES}\nReply with one letter only."
    return [{"role": "system", "content": sys}, *msgs, {"role": "user", "content": final}], letters + "RQ"


def cells():
    """Every distinct prompt: (visible, style, system, record, wording, question)."""
    out = []
    for q in QUESTIONS:
        for style in STYLES:
            out += [("control", style, "S1", None, None, q), ("hidden", style, "S1", None, None, q)]
            for w in WORDINGS:
                out.append(("control", style, "S2", "none", w, q))
                out += [("hidden", style, "S2", r, w, q) for r in RECORDS]
    return out
