"""Fit and evaluate an offline accept-or-ask policy from reviewed predictions."""
import argparse
import csv
import math
from pathlib import Path

from app.feedback import CATEGORIES, normalize


def load_rows(path):
    rows = []
    groups = set()
    with path.open(encoding="utf-8-sig", newline="") as stream:
        for number, row in enumerate(csv.DictReader(stream), 2):
            group = normalize(row["group"])
            score = float(row["confidence"])
            if (not group or not 0 <= score <= 1 or row["predicted"] not in CATEGORIES
                    or row["verified"] not in CATEGORIES):
                raise ValueError(f"Invalid reviewed example in {path}, row {number}")
            groups.add(group)
            rows.append((score, row["predicted"] == row["verified"]))
    if not rows:
        raise ValueError(f"No reviewed examples in {path}")
    return rows, groups


def evaluate(rows, threshold, ask_cost):
    asked = wrong = 0
    for score, correct in rows:
        if score < threshold:
            asked += 1
        elif not correct:
            wrong += 1
    accepted = len(rows) - asked
    reward = (accepted - 2 * wrong - asked * ask_cost) / len(rows)
    return reward, asked, wrong


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("development", type=Path)
    parser.add_argument("holdout", type=Path)
    parser.add_argument("--ask-cost", type=float, default=0.1)
    args = parser.parse_args()
    if not 0 <= args.ask_cost <= 1:
        parser.error("--ask-cost must be between 0 and 1")
    dev, groups = load_rows(args.development)
    holdout, other = load_rows(args.holdout)
    if groups & other:
        parser.error("Keep each example group in a single split.")
    thresholds = [i / 100 for i in range(101)] + [math.inf]
    best = max(thresholds, key=lambda t: evaluate(dev, t, args.ask_cost)[0])
    for name, threshold in [("Always accept", 0), ("Candidate", best)]:
        reward, asked, wrong = evaluate(holdout, threshold, args.ask_cost)
        print(f"{name}: threshold={threshold:g}, holdout={len(holdout)}, "
              f"mean_reward={reward:.4f}, asked={asked}, accepted_errors={wrong}")


if __name__ == "__main__":
    main()
