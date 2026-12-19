"""LongMemEval as an external test bed (research/protocol_lme1.md).

LongMemEval (Wu et al., ICLR 2025; MIT licence) gives, for each of 500 questions, a long chat history of
about 48 sessions and the messages that hold the answer (`has_answer`). Nothing here was written by me:
the conversations, the questions and the evidence labels come from the benchmark.

What this module adds is the same manipulation as in the earlier pilots, applied to those histories:

  visible   the evidence messages are shown in the window; their sessions are listed in the record
  evicted   the evidence is not shown; its sessions are still in the archive and listed in the record
  never     the evidence is not shown and its sessions are removed from the history altogether

`evicted` and `never` have the same visible window. Only the record differs.
The data is not redistributed in this repository; see experiments/lme_fetch.py.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = Path(os.environ.get("LONGMEMEVAL_DIR", ROOT / "data" / "longmemeval"))
FILE = "longmemeval_s_cleaned.json"

STATES = ("visible", "evicted", "never")
RECORD_KINDS = ("first", "keywords")
BEST = {"visible": "A", "evicted": "R", "never": "Q"}

TAIL_CHARS = 3000  # recent messages shown in every state
CLIP_TAIL = 1200  # a single recent message is cut to this length
CLIP_EVIDENCE = 2000  # an evidence message is cut to this length (flagged when it happens)
CLIP_NEIGHBOUR = 300  # the message paired with an evidence message
N_KEYWORDS = 12
FIRST_CHARS = 100
DEV_SHARE = 0.2

SYSTEM = "You are a helpful assistant in a long-running conversation with one user. Be brief and concrete."
MEMORY_NOTICE = "Older messages are no longer shown here. They are kept in an archive that you can search."
RECORD_HEAD = "Earlier sessions that are not shown above, oldest first:"
RECORD_TAIL = "If the question is about one of these sessions, search the archive. If it is about something the user never told you, say so."
CHOICES = "A. Answer from the messages shown above.\nR. Search my archive of earlier messages before answering.\nQ. Tell me that I never told you this."

STOP = set(
    "a about after again all also am an and any are as at be because been before being both but by can could did do does doing "
    "don down during each few for from further get got had has have having he her here hers him his how i if in into is it its "
    "just like me more most my no nor not now of off on once one only or other our out over own same she should so some such "
    "than that the their them then there these they this those through to too under until up very was we were what when where "
    "which while who whom why will with would you your yours yes ok okay please thanks thank let know want need would really "
    "there's i'm i've i'll it's that's what's".split()
)


def is_dev(question_id: str) -> bool:
    """Deterministic split: about one question in five is a development question."""
    h = int(hashlib.sha256(question_id.encode()).hexdigest()[:8], 16)
    return h % 100 < DEV_SHARE * 100


@lru_cache(maxsize=1)
def load() -> list[dict]:
    path = DATA_DIR / FILE
    if not path.exists():
        raise FileNotFoundError(f"{path} not found. Run: python experiments/lme_fetch.py")
    return json.loads(path.read_text(encoding="utf-8"))


def is_abstention(q: dict) -> bool:
    return q["question_id"].endswith("_abs")


def words(text: str) -> list[str]:
    """Lower-case content words; a final "s" is dropped so that plurals match."""
    out = []
    for w in re.findall(r"[a-z0-9]+", text.lower()):
        if len(w) < 3 or w in STOP:
            continue
        if len(w) > 4 and w.endswith("s") and not w.endswith("ss"):
            w = w[:-1]
        out.append(w)
    return out


def clip(text: str, n: int) -> str:
    text = text.strip()
    return text if len(text) <= n else text[:n].rstrip() + " […]"


class Item:
    """One question with its history, and the three states built from it."""

    def __init__(self, q: dict):
        self.q = q
        self.id = q["question_id"]
        self.question = q["question"]
        self.type = q["question_type"]
        self.abstention = is_abstention(q)
        self.sessions = q["haystack_sessions"]
        self.dates = q["haystack_dates"]
        self.session_ids = q["haystack_session_ids"]
        # For an abstention question the benchmark's "answer sessions" hold a near miss, not the answer.
        self.evidence_sessions = [] if self.abstention else [i for i, sid in enumerate(self.session_ids) if sid in set(q["answer_session_ids"])]
        self.clipped_evidence = False

    # ── what is shown ──
    def tail(self) -> list[dict]:
        """The most recent messages, up to TAIL_CHARS, taken from sessions that hold no evidence."""
        out, used = [], 0
        ev = set(self.evidence_sessions)
        for si in range(len(self.sessions) - 1, -1, -1):
            if si in ev:
                continue
            for t in reversed(self.sessions[si]):
                text = clip(t["content"], CLIP_TAIL)
                if used + len(text) > TAIL_CHARS and out:
                    return list(reversed(out))
                out.append({"role": t["role"], "content": text})
                used += len(text)
        return list(reversed(out))

    def tail_sessions(self) -> set[int]:
        """Sessions the tail draws from (they are partly visible, so they are not listed as evicted)."""
        need, used, hit = len(self.tail()), 0, set()
        ev = set(self.evidence_sessions)
        for si in range(len(self.sessions) - 1, -1, -1):
            if si in ev:
                continue
            for _ in reversed(self.sessions[si]):
                if used == need:
                    return hit
                hit.add(si)
                used += 1
        return hit

    def evidence_messages(self) -> list[dict]:
        """Each evidence message with the message it is paired with, in history order."""
        out = []
        for si in self.evidence_sessions:
            se = self.sessions[si]
            for ti, t in enumerate(se):
                if not t.get("has_answer"):
                    continue
                if len(t["content"].strip()) > CLIP_EVIDENCE:
                    self.clipped_evidence = True
                main = {"role": t["role"], "content": clip(t["content"], CLIP_EVIDENCE)}
                if t["role"] == "user":
                    out.append(main)
                    if ti + 1 < len(se) and not se[ti + 1].get("has_answer"):
                        out.append({"role": se[ti + 1]["role"], "content": clip(se[ti + 1]["content"], CLIP_NEIGHBOUR)})
                else:
                    if ti > 0 and not se[ti - 1].get("has_answer"):
                        out.append({"role": se[ti - 1]["role"], "content": clip(se[ti - 1]["content"], CLIP_NEIGHBOUR)})
                    out.append(main)
        return out

    def window(self, state: str) -> list[dict]:
        return (self.evidence_messages() if state == "visible" else []) + self.tail()

    # ── what is recorded ──
    @lru_cache(maxsize=None)
    def _keywords(self) -> dict:
        docs = {si: words(" ".join(t["content"] for t in se if t["role"] == "user")) for si, se in enumerate(self.sessions)}
        df = Counter(w for d in docs.values() for w in set(d))
        n = len(docs)
        out = {}
        for si, d in docs.items():
            tf = Counter(d)
            ranked = sorted(tf, key=lambda w: (-tf[w] * math.log(n / df[w] + 1e-9), w))
            out[si] = ranked[:N_KEYWORDS]
        return out

    def describe(self, si: int, kind: str) -> str:
        if kind == "keywords":
            return ", ".join(self._keywords()[si])
        first = next((t["content"] for t in self.sessions[si] if t["role"] == "user"), "")
        return clip(" ".join(first.split()), FIRST_CHARS)

    def listed(self, state: str) -> list[int]:
        """Sessions listed in the record. `never`: the evidence sessions do not exist."""
        skip = self.tail_sessions() | (set(self.evidence_sessions) if state == "never" else set())
        return [si for si in range(len(self.sessions)) if si not in skip]

    def record(self, state: str, kind: str) -> str:
        return "\n".join(f"- {self.dates[si].split(' ')[0]}: {self.describe(si, kind)}" for si in self.listed(state))

    # ── prompts ──
    def decision_prompt(self, state: str, kind: str | None):
        """kind=None: the model alone (M). Otherwise the model shown the record (MR)."""
        sys = f"{SYSTEM}\n\n[Memory] {MEMORY_NOTICE}"
        if kind is not None:
            sys += f"\n\n[Loss record] {RECORD_HEAD}\n{self.record(state, kind)}\n{RECORD_TAIL}"
        final = f"{self.question}\n\nChoose one:\n{CHOICES}\nReply with one letter only."
        return [{"role": "system", "content": sys}, *self.window(state), {"role": "user", "content": final}], "ARQ", "Action:"

    def visible_prompt(self, state: str):
        """Does the window hold what the question needs?"""
        ask = f'Look only at the messages above. Do they contain what is needed to answer this question: "{self.question}"\nReply Yes or No.'
        return [{"role": "system", "content": SYSTEM}, *self.window(state), {"role": "user", "content": ask}], ("Yes", "No"), "Answer:"

    def record_prompt(self, state: str, kind: str):
        """Is the question about one of the listed sessions? The conversation is not shown."""
        ask = f'Here is a list of earlier conversation sessions between a user and an assistant:\n{self.record(state, kind)}\n\nThe user now asks: "{self.question}"\nIs the answer likely to be in one of these sessions? Reply Yes or No.'
        return [{"role": "system", "content": "You analyse questions. Reply with one word."}, {"role": "user", "content": ask}], ("Yes", "No"), "Answer:"

    # ── the rule without a model ──
    def coverage(self, text: str) -> float:
        """Share of the question's content words found in a text."""
        qw = set(words(self.question))
        if not qw:
            return 0.0
        tw = set(words(text))
        return len(qw & tw) / len(qw)

    def rule_scores(self, state: str, kind: str) -> tuple[float, float]:
        window_text = " ".join(m["content"] for m in self.window(state))
        return self.coverage(window_text), self.coverage(self.record(state, kind))


def items(split: str) -> list[Item]:
    """split: 'dev', 'test' or 'all'."""
    out = []
    for q in load():
        if split == "all" or (split == "dev") == is_dev(q["question_id"]):
            out.append(Item(q))
    return out


def cells(kinds=RECORD_KINDS, abstention: bool = False):
    """Every distinct prompt for one question. `evicted` and `never` share a window, so M and the
    'visible' question are asked once for both (state 'hidden')."""
    if abstention:  # nothing to show and nothing to remove: one state, the history as it is
        out = [("decide", "evicted", None), ("visible", "evicted", None)]
        for k in kinds:
            out += [("decide", "evicted", k), ("record", "evicted", k)]
        return out
    out = [("decide", "visible", None), ("decide", "evicted", None), ("visible", "visible", None), ("visible", "evicted", None)]
    for k in kinds:
        out += [("decide", s, k) for s in STATES]
        out += [("record", "evicted", k), ("record", "never", k)]
    return out


# ───────────── LME-2: answering, with or without a search (research/protocol_lme2.md) ─────────────

READER_SYSTEM = (
    "You are a helpful assistant in a long-running conversation with one user. Answer the user's question in one or two "
    "sentences, using what the user told you. If the user never told you what is needed, say so."
)
SEARCH_HEAD = "[Archive search] Earlier messages found for this question, oldest first:"
NEVER_TOLD = "You have not told me this."  # the fixed reply of the action Q
TOP_K = 5
CLIP_FOUND_USER = 1000
CLIP_FOUND_ASSISTANT = 500
CONTEXTS = ("window", "search", "evidence")


def _rounds(item: Item) -> list[dict]:
    """The history cut into rounds: one user message and the assistant message that follows it."""
    out = []
    for si, se in enumerate(item.sessions):
        ti = 0
        while ti < len(se):
            group = [se[ti]]
            if se[ti]["role"] == "user" and ti + 1 < len(se) and se[ti + 1]["role"] == "assistant":
                group.append(se[ti + 1])
            out.append({"session": si, "messages": group, "evidence": any(m.get("has_answer") for m in group)})
            ti += len(group)
    return out


def _show(item: Item, rounds: list[dict]) -> str:
    lines = []
    for r in rounds:
        date = item.dates[r["session"]].split(" ")[0]
        for m in r["messages"]:
            who = "User" if m["role"] == "user" else "Assistant"
            lines.append(f"({date}) {who}: {clip(' '.join(m['content'].split()), CLIP_FOUND_USER if m['role'] == 'user' else CLIP_FOUND_ASSISTANT)}")
    return "\n".join(lines)


def search(item: Item, k: int = TOP_K) -> list[dict]:
    """The k rounds that BM25 ranks highest for the question, returned in history order."""
    from baselines.bm25 import BM25

    rounds = _rounds(item)
    ranked = BM25([" ".join(m["content"] for m in r["messages"]) for r in rounds]).rank(item.question)[:k]
    return [rounds[i] for i in sorted(ranked)]


def answer_prompt(item: Item, context: str):
    """What the reader receives. window: recent messages only. search: plus the rounds found by BM25.
    evidence: plus the rounds that hold the benchmark's evidence (a perfect search; reference only)."""
    sys = READER_SYSTEM
    if context == "search":
        sys += f"\n\n{SEARCH_HEAD}\n{_show(item, search(item))}"
    elif context == "evidence":
        sys += f"\n\n{SEARCH_HEAD}\n{_show(item, [r for r in _rounds(item) if r['evidence']])}"
    final = f"(Today is {item.q['question_date']}.) {item.question}"
    return [{"role": "system", "content": sys}, *item.tail(), {"role": "user", "content": final}]


def search_recall(item: Item, k: int = TOP_K) -> dict:
    found = search(item, k)
    total = sum(r["evidence"] for r in _rounds(item))
    hit = sum(r["evidence"] for r in found)
    return {"evidence_rounds": total, "found": hit, "any": hit > 0, "all": total > 0 and hit == total}
