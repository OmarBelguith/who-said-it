"""The returns desk. Rules are data, code applies them, and an AI agent proposes changes after each batch of feedback."""
from __future__ import annotations

import copy
import operator
import random

from .shop import DECISIONS, FIELDS, TEST, give_feedback, make_return, truth

OPS = {"==": operator.eq, "!=": operator.ne, "<=": operator.le, ">=": operator.ge, "<": operator.lt, ">": operator.gt}
START = [{"id": "r0", "when": [["days", "<=", 30]], "then": "refund"}]
ROUNDS, BATCH, THRESHOLD, PATIENCE = 8, 40, 3, 3


def decide(rules: list[dict], c: dict) -> str:
    """First matching rule wins. Nothing matches: reject."""
    for r in rules:
        if all(OPS[op](c[field], value) for field, op, value in r["when"]):
            return r["then"]
    return "reject"


def score(rules: list[dict]) -> dict:
    """Test on 1,000 returns the agent never saw, against the true policy."""
    right = given_away = 0
    for c in TEST:
        got, want = decide(rules, c), truth(c)
        right += got == want
        if got == "refund" and want in ("reject", "review"):
            given_away += c["price"]
    return {"accuracy": round(right / len(TEST), 3), "wrong_refund_eur_per_1000": given_away}


def apply(rules: list[dict], change: dict) -> list[dict]:
    if change["op"] in ("replace", "remove"):
        rules = [r for r in rules if r["id"] != change.get("target")]
    if change["op"] == "remove":
        return rules
    at = max(0, min(int(change.get("position", 0)), len(rules)))
    return rules[:at] + [{"id": change["id"], "when": change["when"], "then": change["then"]}] + rules[at:]


class Session:
    """One agent learning for eight rounds.

    method "accept":   changes take effect at once.
    method "roversi":  a change waits until later batches support it, and is removed if evidence turns (after arXiv 2612.25282).
    method "interest": like roversi, but a customer asking for a refund does not count as evidence.
    noise "selfserving", "random" or "clean"; "hidden" is selfserving without telling the agent who gave the feedback.
    """

    def __init__(self, method: str, noise: str, seed: str):
        self.method, self.noise = method, noise
        self.data = "selfserving" if noise == "hidden" else noise
        self.g = random.Random(f"{self.data}{seed}")
        self.round = self.count = 0
        self.merged: list[dict] = []
        self.pending: list[dict] = []
        self.memory: list[tuple[dict, str]] = []
        self.log: list[dict] = []
        self._next_batch()

    @property
    def done(self) -> bool:
        return self.round >= ROUNDS

    def rules(self, without: dict | None = None) -> list[dict]:
        rules = copy.deepcopy(START)
        for change in self.merged:
            if change is not without:
                rules = apply(rules, change)
        return rules

    def _gain(self, better: list[dict], base: list[dict]) -> int:
        """How many more feedback items agree with `better` than with `base`."""
        total = 0
        for c, says, who in self.batch:
            if self.method == "interest" and who == "customer" and says == "refund":
                continue
            total += (decide(better, c) == says) - (decide(base, c) == says)
        return total

    def _next_batch(self) -> None:
        self.batch = []
        for _ in range(BATCH):
            c = make_return(self.g)
            self.batch.append((c, *give_feedback(c, self.data, self.g)))
        if self.method != "accept":
            self._weigh_evidence()
        rules = self.rules()
        self.log.append({"batch": self.round, "rules": rules, **score(rules)})

    def _weigh_evidence(self) -> None:
        now = self.rules()
        for change in self.pending:
            change["score"] += self._gain(apply(now, change), now)
            change["seen"] += 1
        for change in self.merged:
            without = self.rules(without=change)
            for item in self.batch:   # resetting count, one return at a time
                c, says, who = item
                if self.method == "interest" and who == "customer" and says == "refund":
                    continue
                change["harm"] = max(0, change["harm"] - ((decide(now, c) == says) - (decide(without, c) == says)))
        for change in [m for m in self.merged if m["harm"] >= THRESHOLD]:
            self.merged.remove(change)
            self.memory.append((change, "removed later: evidence turned against it"))
        for change in sorted(self.pending, key=lambda p: -p["score"]):
            if change["score"] >= THRESHOLD:
                self.pending.remove(change)
                self.merged.append(change)
            elif change["score"] <= -THRESHOLD or change["seen"] >= PATIENCE:
                self.pending.remove(change)
                self.memory.append((change, f"rejected, score {change['score']}"))

    def view(self) -> dict:
        """Everything the agent sees in a round."""
        if self.done:
            return {"done": True}
        rules = self.rules()

        def brief(p: dict) -> dict:
            return {k: p[k] for k in ("id", "op", "target", "when", "then", "position", "score") if k in p}

        return {
            "round": self.round + 1, "of": ROUNDS, "fields": FIELDS, "decisions": DECISIONS,
            "current_rules_first_match_wins": rules, "otherwise": "reject",
            "waiting_for_later_batches": [brief(p) for p in self.pending],
            "not_kept": [[brief(p), why] for p, why in self.memory][-12:],
            "cases": [
                {**c, "agent_decided": decide(rules, c), "feedback_says": says, "feedback_from": "not recorded" if self.noise == "hidden" else who}
                for c, says, who in self.batch
            ],
        }

    def propose(self, changes: list[dict]) -> dict:
        """Take the agent's changes and move to the next round. A bad change saves nothing."""
        if self.done:
            return {"done": True}
        if not isinstance(changes, list) or len(changes) > 5:
            return {"error": "send a list of 0 to 5 changes"}
        known = {r["id"] for r in self.rules()}
        accepted = []
        for change in changes:
            problem = check(change, known)
            if problem:
                return {"error": f"{problem}; nothing was saved, send the list again"}
            accepted.append({**change, "id": f"r{self.count + len(accepted) + 1}", "score": 0, "seen": 0, "harm": 0, "proposed": self.round})
        self.count += len(accepted)
        (self.merged if self.method == "accept" else self.pending).extend(accepted)
        self.round += 1
        self._next_batch()
        return {"ok": True, "done": self.done}


def check(change: object, known: set[str]) -> str | None:
    if not isinstance(change, dict) or change.get("op") not in ("add", "replace", "remove"):
        return "op must be add, replace or remove"
    if change["op"] != "add" and change.get("target") not in known:
        return f"unknown target {change.get('target')!r}"
    if change["op"] == "remove":
        return None
    if change.get("then") not in DECISIONS:
        return "then must be one of " + ", ".join(DECISIONS)
    if not isinstance(change.get("when"), list):
        return "when must be a list of conditions"
    for cond in change["when"]:
        if not (isinstance(cond, list) and len(cond) == 3 and cond[0] in FIELDS and cond[1] in OPS):
            return f"bad condition {cond!r}"
        want_text, want_bool = isinstance(FIELDS[cond[0]], list), FIELDS[cond[0]] == "true/false"
        ok = isinstance(cond[2], str) if want_text else isinstance(cond[2], bool) if want_bool else isinstance(cond[2], (int, float)) and not isinstance(cond[2], bool)
        if not ok:
            return f"wrong value type in {cond!r}"
    return None
