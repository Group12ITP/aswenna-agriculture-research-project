"""
Choose rejection threshold for paddy disease classification model.

Rule (fixed on validation data before inspecting test data):
The lowest threshold on a 0.01 grid from 0.30 to 0.99 whose validation
precision (accuracy among accepted images) is at least 0.98 with at least
100 accepted validation images.
"""

from pathlib import Path
import sys
import pandas as pd
import numpy as np


def evaluate_threshold(df: pd.DataFrame, threshold: float):
    prob_cols = [c for c in df.columns if c.startswith("p_")]
    if not prob_cols:
        raise ValueError("No probability columns (p_*) found in DataFrame.")

    # Model prediction: argmax of probabilities
    preds = df[prob_cols].idxmax(axis=1).str[2:]
    max_probs = df[prob_cols].max(axis=1)

    accepted = max_probs >= threshold
    n_accepted = int(accepted.sum())
    total = len(df)
    coverage = n_accepted / total if total > 0 else 0.0

    if n_accepted > 0:
        precision = float((preds[accepted] == df.loc[accepted, "label"]).mean())
    else:
        precision = 0.0

    rejected = ~accepted
    n_rejected = int(rejected.sum())
    if n_rejected > 0:
        rejected_acc = float((preds[rejected] == df.loc[rejected, "label"]).mean())
    else:
        rejected_acc = 0.0

    return {
        "threshold": threshold,
        "n_accepted": n_accepted,
        "n_rejected": n_rejected,
        "coverage": coverage,
        "precision": precision,
        "rejected_acc": rejected_acc,
    }


def main():
    repo_root = Path(__file__).resolve().parent.parent.parent
    data_dir = repo_root / "outputs" / "disease" / "kaggle_out"

    val_path = data_dir / "val_probs.csv"
    test_path = data_dir / "test_probs.csv"

    if not val_path.exists():
        print(f"Error: validation probabilities file not found at {val_path}")
        sys.exit(1)
    if not test_path.exists():
        print(f"Error: test probabilities file not found at {test_path}")
        sys.exit(1)

    val_df = pd.read_csv(val_path)
    test_df = pd.read_csv(test_path)

    # 1. Checkpoint Table
    checkpoints = [0.30, 0.50, 0.70, 0.80, 0.90, 0.95]
    print("=" * 78)
    print("THRESHOLD CHECKPOINTS EVALUATION")
    print("=" * 78)
    header = f"{'Threshold':<11} | {'Val Cov':<9} | {'Val Prec':<10} | {'Test Cov':<9} | {'Test Prec':<10}"
    print(header)
    print("-" * len(header))

    for t in checkpoints:
        val_res = evaluate_threshold(val_df, t)
        test_res = evaluate_threshold(test_df, t)
        print(
            f"{t:<11.2f} | "
            f"{val_res['coverage']:<9.4f} | "
            f"{val_res['precision']:<10.4f} | "
            f"{test_res['coverage']:<9.4f} | "
            f"{test_res['precision']:<10.4f}"
        )
    print("-" * len(header))

    # 2. Apply Rule on Validation Set (0.01 grid from 0.30 to 0.99)
    print("\n" + "=" * 78)
    print("RULE APPLICATION")
    print("Rule: lowest threshold on [0.30, 0.99] step 0.01 with Val Prec >= 0.98 and Val Accepted >= 100")
    print("=" * 78)

    chosen_threshold = None
    chosen_val_res = None

    grid = [round(0.30 + i * 0.01, 2) for i in range(70)]  # 0.30 .. 0.99
    for t in grid:
        v_res = evaluate_threshold(val_df, t)
        if v_res["precision"] >= 0.98 and v_res["n_accepted"] >= 100:
            chosen_threshold = t
            chosen_val_res = v_res
            break

    if chosen_threshold is None:
        print("No threshold satisfies the rule (Val Prec >= 0.98 with >= 100 accepted images).")
        sys.exit(1)

    chosen_test_res = evaluate_threshold(test_df, chosen_threshold)

    print(f"Chosen threshold: {chosen_threshold:.2f}")
    print(f"Validation: Coverage = {chosen_val_res['coverage']:.4f} ({chosen_val_res['n_accepted']}/{len(val_df)}), "
          f"Precision = {chosen_val_res['precision']:.4f}")
    print(f"Test:       Coverage = {chosen_test_res['coverage']:.4f} ({chosen_test_res['n_accepted']}/{len(test_df)}), "
          f"Precision = {chosen_test_res['precision']:.4f}")
    print(f"Test accuracy among rejected images: {chosen_test_res['rejected_acc']:.4f} "
          f"({int(round(chosen_test_res['rejected_acc'] * chosen_test_res['n_rejected']))}/{chosen_test_res['n_rejected']})")
    print("=" * 78)


if __name__ == "__main__":
    main()
