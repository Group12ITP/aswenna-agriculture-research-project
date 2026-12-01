#!/usr/bin/env python3
"""
scripts/disease/false_healthy.py

Computes baseline diagnostic metrics for Paddy Leaf Disease Classifier:
- Full image vs 60% center crop
- Overall accuracy and macro-F1
- False-healthy rate (diseased predicted normal) with Wilson 95% interval
- Normal class precision and recall with Wilson 95% intervals
- Classification accuracy by paddy variety

Writes results to outputs/disease/false_healthy_baseline.md and prints to stdout.
"""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm
from sklearn.metrics import accuracy_score, f1_score


def wilson_interval(k: int, n: int, confidence: float = 0.95) -> tuple[float, float]:
    """Calculates Wilson score confidence interval."""
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    z = norm.ppf(1 - (1 - confidence) / 2)
    denom = 1 + z**2 / n
    centre = (p + z**2 / (2 * n)) / denom
    half_width = (z * np.sqrt((p * (1 - p) + z**2 / (4 * n)) / n)) / denom
    return (max(0.0, float(centre - half_width)), min(1.0, float(centre + half_width)))


def evaluate_probs(df: pd.DataFrame, split_map: dict[str, str]) -> dict:
    df = df.copy()
    df["variety"] = df["image_id"].map(split_map)
    prob_cols = [c for c in df.columns if c.startswith("p_")]
    classes = [c.replace("p_", "") for c in prob_cols]
    df["pred"] = [classes[i] for i in np.argmax(df[prob_cols].values, axis=1)]

    acc = float(accuracy_score(df["label"], df["pred"]))
    macro_f1 = float(f1_score(df["label"], df["pred"], average="macro"))

    diseased = df[df["label"] != "normal"]
    n_diseased = len(diseased)
    k_fh = int((diseased["pred"] == "normal").sum())
    fh_rate = k_fh / n_diseased if n_diseased > 0 else 0.0
    fh_ci = wilson_interval(k_fh, n_diseased)

    normal_true = df[df["label"] == "normal"]
    pred_normal = df[df["pred"] == "normal"]
    n_true_norm = len(normal_true)
    n_pred_norm = len(pred_normal)
    k_tp = int(((df["pred"] == "normal") & (df["label"] == "normal")).sum())

    prec = k_tp / n_pred_norm if n_pred_norm > 0 else 0.0
    rec = k_tp / n_true_norm if n_true_norm > 0 else 0.0
    prec_ci = wilson_interval(k_tp, n_pred_norm)
    rec_ci = wilson_interval(k_tp, n_true_norm)

    variety_acc = {}
    if "variety" in df.columns and df["variety"].notna().any():
        for v, group in df.groupby("variety"):
            v_acc = float(accuracy_score(group["label"], group["pred"]))
            variety_acc[str(v)] = {
                "n": len(group),
                "acc": v_acc,
            }

    return {
        "n_total": len(df),
        "n_diseased": n_diseased,
        "n_normal": n_true_norm,
        "n_pred_normal": n_pred_norm,
        "accuracy": acc,
        "macro_f1": macro_f1,
        "k_fh": k_fh,
        "fh_rate": fh_rate,
        "fh_ci": fh_ci,
        "k_tp": k_tp,
        "precision": prec,
        "precision_ci": prec_ci,
        "recall": rec,
        "recall_ci": rec_ci,
        "variety_acc": variety_acc,
    }


def main():
    root = Path(__file__).resolve().parent.parent.parent
    kaggle_out = root / "outputs" / "disease" / "kaggle_out"
    test_probs_path = kaggle_out / "test_probs.csv"
    center60_probs_path = kaggle_out / "test_probs_center60.csv"
    split_path = kaggle_out / "paddy_split.csv"

    if not test_probs_path.exists():
        raise FileNotFoundError(f"Missing {test_probs_path}")
    if not center60_probs_path.exists():
        raise FileNotFoundError(f"Missing {center60_probs_path}")

    split_map = {}
    if split_path.exists():
        split_df = pd.read_csv(split_path)
        if "variety" in split_df.columns:
            split_map = split_df[split_df["split"] == "test"].set_index("image_id")["variety"].to_dict()

    df_full = pd.read_csv(test_probs_path)
    df_c60 = pd.read_csv(center60_probs_path)

    metrics_full = evaluate_probs(df_full, split_map)
    metrics_c60 = evaluate_probs(df_c60, split_map)

    lines = [
        "# Paddy Leaf Disease Classifier: False-Healthy & Zoom Robustness Baseline",
        "",
        "Computed from `test_probs.csv` and `test_probs_center60.csv` on the fixed test split (N = 1,544 images: 1,297 diseased, 247 normal).",
        "",
        "## 1. Overall Performance & False-Healthy Metrics",
        "",
        "| Metric | Full Image Baseline | 60% Center Crop Baseline | Delta / Impact |",
        "|---|---|---|---|",
        f"| **Overall Accuracy** | {metrics_full['accuracy']*100:.2f}% ({metrics_full['accuracy']:.4f}) | {metrics_c60['accuracy']*100:.2f}% ({metrics_c60['accuracy']:.4f}) | {(metrics_c60['accuracy'] - metrics_full['accuracy'])*100:+.2f} pp |",
        f"| **Macro-F1** | {metrics_full['macro_f1']:.4f} | {metrics_c60['macro_f1']:.4f} | {metrics_c60['macro_f1'] - metrics_full['macro_f1']:+.4f} |",
        f"| **False-Healthy Count** | {metrics_full['k_fh']} / {metrics_full['n_diseased']} | {metrics_c60['k_fh']} / {metrics_c60['n_diseased']} | +{metrics_c60['k_fh'] - metrics_full['k_fh']} images |",
        f"| **False-Healthy Rate** | {metrics_full['fh_rate']*100:.2f}% ({metrics_full['fh_rate']:.4f}) | {metrics_c60['fh_rate']*100:.2f}% ({metrics_c60['fh_rate']:.4f}) | {(metrics_c60['fh_rate'] - metrics_full['fh_rate'])*100:+.2f} pp ({metrics_c60['fh_rate']/metrics_full['fh_rate']:.1f}x) |",
        f"| **False-Healthy 95% Wilson CI** | [{metrics_full['fh_ci'][0]*100:.2f}%, {metrics_full['fh_ci'][1]*100:.2f}%] | [{metrics_c60['fh_ci'][0]*100:.2f}%, {metrics_c60['fh_ci'][1]*100:.2f}%] | -- |",
        f"| **Normal Precision** | {metrics_full['precision']*100:.2f}% ({metrics_full['precision']:.4f}) | {metrics_c60['precision']*100:.2f}% ({metrics_c60['precision']:.4f}) | {(metrics_c60['precision'] - metrics_full['precision'])*100:+.2f} pp |",
        f"| **Normal Precision 95% Wilson CI** | [{metrics_full['precision_ci'][0]*100:.2f}%, {metrics_full['precision_ci'][1]*100:.2f}%] | [{metrics_c60['precision_ci'][0]*100:.2f}%, {metrics_c60['precision_ci'][1]*100:.2f}%] | -- |",
        f"| **Normal Recall** | {metrics_full['recall']*100:.2f}% ({metrics_full['recall']:.4f}) | {metrics_c60['recall']*100:.2f}% ({metrics_c60['recall']:.4f}) | {(metrics_c60['recall'] - metrics_full['recall'])*100:+.2f} pp |",
        f"| **Normal Recall 95% Wilson CI** | [{metrics_full['recall_ci'][0]*100:.2f}%, {metrics_full['recall_ci'][1]*100:.2f}%] | [{metrics_c60['recall_ci'][0]*100:.2f}%, {metrics_c60['recall_ci'][1]*100:.2f}%] | -- |",
        "",
        "## 2. Accuracy by Variety",
        "",
        "| Variety | Test N | Full Image Accuracy | 60% Center Crop Accuracy | Delta |",
        "|---|---|---|---|---|",
    ]

    all_varieties = sorted(set(list(metrics_full["variety_acc"].keys()) + list(metrics_c60["variety_acc"].keys())))
    for v in all_varieties:
        v_full = metrics_full["variety_acc"].get(v, {"n": 0, "acc": 0.0})
        v_c60 = metrics_c60["variety_acc"].get(v, {"n": 0, "acc": 0.0})
        delta = v_c60["acc"] - v_full["acc"]
        lines.append(
            f"| `{v}` | {v_full['n']} | {v_full['acc']*100:.2f}% ({v_full['acc']:.4f}) | {v_c60['acc']*100:.2f}% ({v_c60['acc']:.4f}) | {delta*100:+.2f} pp |"
        )

    lines.append("")
    md_content = "\n".join(lines)

    out_file = root / "outputs" / "disease" / "false_healthy_baseline.md"
    out_file.parent.mkdir(parents=True, exist_ok=True)
    out_file.write_text(md_content, encoding="utf-8")

    print(md_content)


if __name__ == "__main__":
    main()
