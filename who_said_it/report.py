"""Print the final score of every recorded run."""
import json
from pathlib import Path

if __name__ == "__main__":
    print(f"{'run':36}{'right':>8}{'wrongly refunded per 1,000':>30}")
    for f in sorted(Path("results").glob("*.json")):
        d = json.loads(f.read_text())
        end = d["log"][-1]
        print(f"{d['sid']:36}{end['accuracy']:>8.0%}{end['wrong_refund_eur_per_1000']:>26,} EUR")
