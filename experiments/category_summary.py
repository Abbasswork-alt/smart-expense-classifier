"""Summarize fixed-span confusion and conversation scores from paired runs."""
import json
from pathlib import Path


def summarize():
    reports = [json.loads(Path("reports", name+".json").read_text())
               for name in ("synthetic_validation", "category_candidate")]
    lines = ["# Synthetic validation comparison", "",
             "Unified on original spans versus focused spans with 75% Unified and 25% semantic probabilities. Both use the updated extractor for full conversations. No retraining. The semantic model was selected on related validation data. These are development results.", "",
             "|Gold class|Support|Recall before|Recall after|F1 before|F1 after|Most frequent miss before|Most frequent miss after|",
             "|---|---:|---:|---:|---:|---:|---|---|"]
    for label in sorted(reports[0]["confusion"]):
        rows = [r["confusion"][label] for r in reports]
        count = sum(rows[0].values())
        assert sum(rows[1].values()) == count
        misses = []
        for row in rows:
            n, pred = max(((v,k) for k,v in row.items() if k != label), default=(0,"none"))
            misses.append(f"{pred or 'abstain'} ({n})")
        values = [row.get(label,0)/count for row in rows] + [r["scores"]["overall"]["f1"][label] for r in reports]
        lines.append("|"+"|".join([label,str(count),*(f"{v:.2%}" for v in values),*misses])+"|")
    lines.extend(["", "|Group|Macro-F1 before|Macro-F1 after|Exact before|Exact after|Correct price spans after|",
                  "|---|---:|---:|---:|---:|---:|"])
    for name, before in reports[0]["scores"].items():
        after = reports[1]["scores"][name]
        assert before["spans"] == after["spans"] and before["conversations"] == after["conversations"]
        values = [row[key] for key in ("macro_f1","exact_match") for row in (before,after)]
        lines.append("|"+"|".join([name,*(f"{v:.2%}" if v is not None else "n/a" for v in values),
                                   f"{after['attached'] or 0}/{after['spans']}"])+"|")
    Path("reports/category_comparison.md").write_text("\n".join(lines)+"\n", encoding="utf8")


if __name__ == "__main__":
    summarize()
