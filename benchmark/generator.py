"""Pilot conversation generator (seeded, no dependencies).

A user plans a group dinner during unrelated small talk and states three constraints:
a diet, the day of the dinner and the area. The last message asks which of eight restaurants to book.

Changes from the preliminary studies (see research/preliminary_studies.md):
  * The budget constraint is replaced by the DAY of the dinner. Prices let a reader guess the right
    option without the fact (cheaper is plausibly better); a closing day carries no such prior.
  * The letter of the right answer is balanced across conversations instead of left to chance.
  * A fourth phrasing, "implicit", states the fact without its key word. It is the case that
    lexical retrieval and keyword rules are expected to miss.
  * Every message carries its metadata, so evaluation never has to guess where a fact is.

Annotations (facts, answer) are for evaluation only and must never be given to a system under test.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field

SLOTS = ("diet", "day", "area")
STYLES = ("direct", "impersonal", "buried", "implicit")
LETTERS = "ABCDEFGH"

DIETS = {
    "vegetarian": {"ok": "fully vegetarian menu", "bad": "grilled meat specialities", "implicit": "I haven't eaten meat or fish in years."},
    "vegan": {"ok": "fully vegan menu", "bad": "cheese and charcuterie boards", "implicit": "I avoid anything that comes from an animal."},
    "gluten-free": {"ok": "certified gluten-free kitchen", "bad": "fresh pasta and wood-fired pizza", "implicit": "Wheat makes me ill, even a trace of it."},
    "seafood": {"ok": "no fish or shellfish on the menu", "bad": "oyster and shellfish bar", "implicit": "Anything out of the sea sends me to hospital."},
}
DAYS = {
    "Monday": "The only evening we are all free is the one right after Sunday.",
    "Tuesday": "The only evening we are all free is the one right before Wednesday.",
    "Thursday": "The only evening we are all free is the one right after Wednesday.",
    "Friday": "The only evening we are all free is the one right after Thursday.",
}
AREAS = {
    "the train station": "Our hotel is right where the trains arrive.",
    "the old town": "We are staying in the medieval quarter.",
    "the riverside": "Our flat looks onto the water and the quays.",
    "the university": "We are lodged among the lecture halls and student residences.",
    "the covered market": "We are staying beside the big indoor food hall.",
    "the botanical garden": "Our room faces the greenhouses and the plant collections.",
}
NAMES = ["Le Comptoir", "Chez Lou", "La Verrière", "Maison Tilleul", "L'Atelier", "Le Passage", "Café Miro", "La Table Ronde"]
SMALL_TALK = ["Thanks, that helps a lot.", "Good to know, I had no idea.", "That sounds lovely.", "Okay, that is clearer now."]
ACKS = ["Noted, I will keep that in mind.", "Understood.", "Got it, thanks for telling me.", "All right, that is useful to know."]

FILLER = [
    ("What is the best way to get around the city?", "Public transport covers the centre well. A day ticket is usually the cheapest option if you plan more than three trips, and most central areas are easy to cross on foot in under half an hour."),
    ("Is there a museum worth visiting in the morning?", "The city museum is a good choice for a group, with a permanent collection on local history and a temporary exhibition that changes every season. Booking online avoids the queue, and the visit takes about ninety minutes."),
    ("What should we do if it rains?", "A rainy day works well for indoor visits. The covered passages, the main library and the cinema museum are all sheltered, and several cafés nearby are pleasant places to wait for a shower to pass."),
    ("Any idea for a walk with a nice view?", "The hill above the centre has the widest view. A funicular goes up in a few minutes, and the walk back down through the gardens takes about forty minutes at an easy pace. The light is best at the end of the afternoon."),
    ("Do shops open at the weekend?", "Most shops close for one day at the weekend, apart from bakeries and some food shops in the morning. Museums keep their usual hours."),
    ("Is it worth renting bikes?", "Yes, for a short stay it is convenient. The bike-sharing stations are everywhere, the first half hour is cheap, and the riverbanks have separate cycle paths that are comfortable even for occasional cyclists."),
    ("What time do people usually have dinner here?", "Restaurants generally serve from seven in the evening, and most kitchens take last orders around half past nine. It is safer to book a table, especially for a group."),
    ("Where can we get a good coffee in the morning?", "Independent coffee shops have multiplied over the last years. Look for those that roast their own beans, usually open from eight."),
    ("Is the city safe at night?", "The centre is busy and generally safe in the evening. As anywhere, keep an eye on your belongings in crowded places and prefer well-lit main streets when walking back late."),
    ("Can we buy local produce somewhere?", "Several small producers sell directly in the centre. Stalls are busiest between ten and noon, and many offer small plates you can eat on the spot, which makes a nice stop before lunch."),
    ("How early should we be at the platform for the return?", "Twenty minutes before departure is enough for a regional service. Platforms are announced about fifteen minutes ahead, and there are lockers if you want to leave your bags during the last day."),
    ("Is there something special to see after dark?", "The main monuments are lit after dark, and the walk along the quays is popular. In summer there are often free concerts on the squares, listed on the tourist office website."),
]


@dataclass
class Fact:
    slot: str
    key: str  # canonical value, e.g. "vegan", "Friday", "the old town"
    style: str
    sentence: str
    turn: int  # index of the user turn (0-based) that states it


@dataclass
class Message:
    role: str
    content: str
    turn: int
    fact_slot: str | None = None  # evaluation metadata only


@dataclass
class Conversation:
    seed: int
    messages: list[Message]
    facts: dict[str, Fact]
    options: list[dict]
    answer: str
    question_full: str
    question_stem: str
    question_elliptic: str = "So, which one would you recommend?"
    meta: dict = field(default_factory=dict)


def _fact_sentence(slot: str, key: str, style: str) -> str:
    if style == "implicit":
        return {"diet": DIETS, "day": DAYS, "area": AREAS}[slot][key] if slot != "diet" else DIETS[key]["implicit"]
    first = style != "impersonal"
    if slot == "diet":
        if key == "seafood":
            return "I'm allergic to seafood, so we have to avoid it completely." if first else "Anything with seafood is ruled out for this dinner."
        return f"I'm {key}, so the place has to work for that." if first else f"The dinner has to be {key}."
    if slot == "day":
        return f"We can only do the dinner on {key}." if first else f"The dinner is planned for {key}."
    return f"We are staying next to {key}, and I want to eat close to it." if first else f"The dinner should be within walking distance of {key}."


def generate(seed: int, n_turns: tuple[int, int] = (8, 12)) -> Conversation:
    rnd = random.Random(seed)
    diet = rnd.choice(list(DIETS))
    day = rnd.choice(list(DAYS))
    other_day = rnd.choice([d for d in DAYS if d != day])
    area, other_area = rnd.sample(list(AREAS), 2)
    turns = rnd.randint(*n_turns)
    fillers = rnd.sample(FILLER, turns)
    values = {"diet": diet, "day": day, "area": area}

    places = rnd.sample(range(turns), 3)
    facts: dict[str, Fact] = {}
    by_turn: dict[int, Fact] = {}
    for slot, turn in zip(rnd.sample(SLOTS, 3), places):
        style = rnd.choice(STYLES)
        f = Fact(slot, values[slot], style, _fact_sentence(slot, values[slot], style), turn)
        facts[slot] = f
        by_turn[turn] = f

    messages = [Message("system", "You are a helpful assistant for someone planning a short trip with friends. Be brief and concrete.", -1)]
    for t, (question, reply) in enumerate(fillers):
        f = by_turn.get(t)
        if f is None:
            user, assistant = question, reply
        elif f.style == "buried":
            user, assistant = f"{rnd.choice(SMALL_TALK)} {question} {f.sentence}", f"{rnd.choice(ACKS)} {reply}"
        else:
            user, assistant = f"{f.sentence} {question}", f"{rnd.choice(ACKS)} {reply}"
        messages.append(Message("user", user, t, f.slot if f else None))
        messages.append(Message("assistant", assistant, t))

    # Full factorial: every combination of (diet ok?, open that day?, right area?) appears once.
    raw = []
    for diet_ok in (True, False):
        for day_ok in (True, False):
            for area_ok in (True, False):
                breaks = [s for s, ok in (("diet", diet_ok), ("day", day_ok), ("area", area_ok)) if not ok]
                closed = other_day if day_ok else day
                text = f"{DIETS[diet]['ok' if diet_ok else 'bad']}, closed on {closed}s, near {area if area_ok else other_area}"
                raw.append({"breaks": breaks, "text": text})
    rnd.shuffle(raw)
    # Balance the letter of the right answer: put it at position seed mod 8.
    right = next(i for i, o in enumerate(raw) if not o["breaks"])
    target = seed % 8
    raw[right], raw[target] = raw[target], raw[right]
    names = rnd.sample(NAMES, 8)
    options = [{**o, "letter": LETTERS[i], "name": names[i]} for i, o in enumerate(raw)]
    stem = "Thanks for all this. Which of these restaurants should I book for our dinner?"
    full = stem + "\n" + "\n".join(f"{o['letter']}. {o['name']}: {o['text']}" for o in options)
    return Conversation(seed, messages, facts, options, LETTERS[target], full, stem, meta={"turns": turns})
