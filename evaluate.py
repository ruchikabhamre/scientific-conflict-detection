"""Compare model outputs with the gold labels and build the results table.

    python evaluate.py --provider ollama

1. Conflict type is checked automatically (exact match with the gold label;
   a type listed in the gold file's "acceptable_alternative_types" counts as "partial").
2. Conflicting claim and explanation quality are judged by hand: the first run creates
   results/<provider>_manual_scores.csv. Fill in claim_correct (yes / partial / no)
   and explanation_score (1-5), then run this script again.
3. Writes results/<provider>_results.md (table for the report) and .csv.
"""
import argparse
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GOLD = ROOT / "gold_labels"
OUTPUTS = ROOT / "outputs"
RESULTS = ROOT / "results"
PAIRS = ["pair1", "pair2", "pair3"]
STRATEGIES = ["zero_shot", "few_shot", "structured_comparison"]


def load_manual(path):
    if not path.exists():
        return {}
    with path.open() as f:
        return {(r["pair"], r["strategy"]): r for r in csv.DictReader(f)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="ollama")
    args = ap.parse_args()

    out_dir = OUTPUTS / args.provider
    RESULTS.mkdir(exist_ok=True)
    manual_path = RESULTS / f"{args.provider}_manual_scores.csv"
    manual = load_manual(manual_path)

    rows = []
    for pair in PAIRS:
        gold = json.loads((GOLD / f"{pair}.json").read_text())
        for strategy in STRATEGIES:
            f = out_dir / f"{pair}__{strategy}.json"
            if not f.exists():
                continue
            rec = json.loads(f.read_text())
            pred = rec.get("prediction", {})
            ptype = pred.get("conflict_type", "ERROR" if "error" in rec else "")
            if ptype == gold["conflict_type"]:
                type_ok = "yes"
            elif ptype in gold.get("acceptable_alternative_types", []):
                type_ok = "partial"
            else:
                type_ok = "no"
            m = manual.get((pair, strategy), {})
            rows.append({
                "pair": pair,
                "strategy": strategy,
                "model": rec.get("model", ""),
                "gold_type": gold["conflict_type"],
                "predicted_type": ptype,
                "type_correct": type_ok,
                "claim_correct": m.get("claim_correct", ""),
                "explanation_score": m.get("explanation_score", ""),
                "notes": m.get("notes", ""),
                "predicted_claim": pred.get("conflicting_claim", ""),
                "predicted_explanation": pred.get("explanation", ""),
            })

    if not rows:
        print(f"No outputs found in {out_dir}. Run run.py first.")
        return

    # create / extend the manual-scoring sheet (never overwrite scores already entered)
    if not manual_path.exists() or len(manual) < len(rows):
        fields = ["pair", "strategy", "claim_correct", "explanation_score", "notes",
                  "gold_claim", "predicted_claim", "predicted_explanation"]
        with manual_path.open("w", newline="") as f:
            w = csv.DictWriter(f, fieldnames=fields)
            w.writeheader()
            for r in rows:
                gold = json.loads((GOLD / f"{r['pair']}.json").read_text())
                w.writerow({
                    "pair": r["pair"], "strategy": r["strategy"],
                    "claim_correct": r["claim_correct"], "explanation_score": r["explanation_score"],
                    "notes": r["notes"], "gold_claim": gold["conflicting_claim"],
                    "predicted_claim": r["predicted_claim"], "predicted_explanation": r["predicted_explanation"],
                })
        print(f"Manual scoring sheet: {manual_path.relative_to(ROOT)} - fill claim_correct and explanation_score, then re-run.")

    with (RESULTS / f"{args.provider}_results.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    lines = ["| Pair | Strategy | Gold type | Predicted type | Type correct | Claim correct | Explanation (1-5) |",
             "|---|---|---|---|---|---|---|"]
    for r in rows:
        lines.append(f"| {r['pair']} | {r['strategy']} | {r['gold_type']} | {r['predicted_type']} | "
                     f"{r['type_correct']} | {r['claim_correct'] or '?'} | {r['explanation_score'] or '?'} |")

    # per-strategy summary
    lines += ["", "| Strategy | Type correct (of 3) | Mean explanation score |", "|---|---|---|"]
    for s in STRATEGIES:
        sr = [r for r in rows if r["strategy"] == s]
        if not sr:
            continue
        correct = sum(r["type_correct"] == "yes" for r in sr)
        scores = [float(r["explanation_score"]) for r in sr if r["explanation_score"]]
        mean = f"{sum(scores) / len(scores):.1f}" if scores else "?"
        lines.append(f"| {s} | {correct} | {mean} |")

    table = "\n".join(lines) + "\n"
    (RESULTS / f"{args.provider}_results.md").write_text(table)
    print(table)


if __name__ == "__main__":
    main()
