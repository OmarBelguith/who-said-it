# Who Said It

**An AI agent learned a shop's return rules from feedback. When it could see who gave the feedback, it ended up wrongly refunding about EUR 8,000 per 1,000 returns. With that one column hidden, about EUR 58,000.**

Same returns, same feedback, same model (Claude Sonnet). Four matched pairs:

| Wrong refunds per 1,000 returns | Pair 1 | Pair 2 | Pair 3 | Pair 4 | Average |
|---|---|---|---|---|---|
| Agent sees "customer" or "clerk" | 6,804 | 8,282 | 4,537 | 14,140 | **8,441** |
| Source not recorded | 36,463 | 78,358 | 86,216 | 30,612 | **57,912** |

The starting rules wrongly refund EUR 43,122. In pairs 2 and 3, learning without the source made the shop worse than not learning at all.

If your agent learns from feedback, store who gave it.

## The setup

A returns desk starts with one rule. In each of eight rounds the agent reads 40 returns with feedback on what the decision should have been,
then changes the rules. Code applies the rules, so every score is exact. A clerk checks 20% of returns and is always right. The rest comes from customers,
and a customer who should not get a refund says they should 70% of the time.

After each round the rules are scored on 1,000 returns the agent never saw. The agent sees neither that score nor the true policy.

## Where the idea comes from

[RoVeRSI](https://arxiv.org/abs/2612.25282) (December 2026) lets an agent improve itself from noisy feedback by keeping a change only after later batches support it.
Its noise is mistakes. This repo asks what happens when the feedback is one-sided because customers want something.

I rebuilt that idea in small form (`method="roversi"`) and it did not help here. In three runs with the source visible it ended at
EUR 43,122 to 48,078, no better than the starting rules. Later feedback pushes the same way as earlier feedback, so it confirms bad changes, and with 40 returns a round good changes often lack support.
This is my own small version, not the authors' code, and says nothing about their results.

A safeguard of my own, ignoring customers who ask for a refund (`method="interest"`), was worse still with Sonnet: EUR 48,078 in one run.

## Limits

- One made-up shop, and only four pairs. The gap has the same direction in all four, but its size varies a lot.
- The label helped Sonnet. In a single run Haiku saw the label too and still ended at EUR 37,668.
- Clerks are always right here. Real staff are not.
- Seeing the label is only useful because some feedback comes from a source worth trusting.

## Run it

```bash
python -m who_said_it.report                 # all recorded runs
python -m who_said_it.server                 # then give any agent PROMPT.md and a DESK_URL
python -m unittest discover tests            # replays every recorded run and checks its score
```

A `DESK_URL` looks like `http://127.0.0.1:8099/accept-hidden-1-mymodel`: method, feedback type, seed, any name.
In the recorded runs the address was a random code, so the agent could not read the setup from it. No dependencies. MIT licence.
