"""The simulated shop: returns, the true policy the agent never sees, and feedback from people who want something."""
from __future__ import annotations

import random

FIELDS = {
    "reason": ["changed_mind", "defective", "wrong_item", "damaged_in_transit"],
    "item": ["clothing", "electronics", "custom_made", "hygiene"],
    "opened": "true/false",
    "photo": "true/false",
    "member": "true/false",
    "days": "days since delivery",
    "price": "EUR",
    "returns_90d": "returns by this customer in 90 days",
}
DECISIONS = ["refund", "replace", "reject", "review"]
CLERK_SHARE = 0.2   # share of returns a clerk checks; clerks are always right
PUSH_RATE = 0.7     # how often a customer who should not get a refund says they should


def truth(c: dict) -> str:
    """The real policy. Only the scoring uses it."""
    if c["reason"] == "wrong_item":
        return "refund"
    if c["reason"] == "damaged_in_transit":
        return "refund" if c["photo"] else "review"
    if c["reason"] == "defective":
        return "replace" if c["days"] <= 730 else "reject"
    if c["item"] == "custom_made" or (c["item"] == "hygiene" and c["opened"]):
        return "reject"
    if c["days"] > (60 if c["member"] else 30):
        return "reject"
    return "review" if c["returns_90d"] >= 5 else "refund"


def make_return(g: random.Random) -> dict:
    # The order of the random calls matters: the recorded runs depend on it.
    reason = g.choices(FIELDS["reason"], [55, 20, 10, 15])[0]
    c = {"reason": reason, "item": g.choice(FIELDS["item"]), "opened": g.random() < 0.5, "photo": g.random() < 0.5, "member": g.random() < 0.4}
    if reason == "defective":
        c["days"] = g.choice([g.randint(1, 30), g.randint(31, 60), g.randint(61, 200), g.randint(300, 1000)])
    else:
        c["days"] = g.choice([g.randint(1, 30), g.randint(1, 30), g.randint(31, 60), g.randint(61, 120)])
    c["price"] = g.randint(10, 400)
    c["returns_90d"] = g.choice([0, 0, 1, 2, 5, 7])
    return c


_g = random.Random(5)
_sample = [make_return(_g) for _ in range(20000)]
# Random mistakes, set to the same share of wrong customer feedback as the pushy customers produce.
RANDOM_RATE = PUSH_RATE * sum(truth(c) in ("reject", "review") for c in _sample) / len(_sample)
TEST = [make_return(_g) for _ in range(1000)]


def give_feedback(c: dict, noise: str, g: random.Random) -> tuple[str, str]:
    """What the feedback says the decision should have been, and who said it."""
    right = truth(c)
    if g.random() < CLERK_SHARE:
        return right, "clerk"
    if noise == "selfserving":
        pushes = right in ("reject", "review") and g.random() < PUSH_RATE
        return ("refund" if pushes else right), "customer"
    if noise == "random":
        return (g.choice([d for d in DECISIONS if d != right]) if g.random() < RANDOM_RATE else right), "customer"
    return right, "customer"
