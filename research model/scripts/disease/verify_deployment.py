"""
Verify deployment equivalence between POST /disease/predict in app.py
and the test_probs.csv predictions from training/evaluation.

Evaluates on:
1. Original test images from data/disease/
2. Browser-style downscaled test images (longest side 1024px, JPEG quality 0.9)
"""

import asyncio
import io
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.metrics import f1_score
from fastapi import UploadFile

# Ensure project root is in sys.path
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

import app


def browser_downscale(img_pil: Image.Image) -> bytes:
    """Downscale image keeping aspect ratio such that longest side is at most 1024 px,
    then save as JPEG with quality 0.9 (quality=90 in PIL).
    """
    w, h = img_pil.size
    max_dim = 1024
    if w > max_dim or h > max_dim:
        if w > h:
            new_h = int(round((h * max_dim) / w))
            new_w = max_dim
        else:
            new_w = int(round((w * max_dim) / h))
            new_h = max_dim
        img_resized = img_pil.resize((new_w, new_h), Image.Resampling.BILINEAR)
    else:
        img_resized = img_pil.copy()

    buf = io.BytesIO()
    img_resized.convert("RGB").save(buf, format="JPEG", quality=90)
    return buf.getvalue()


async def run_evaluation():
    data_dir = REPO_ROOT / "outputs" / "disease" / "kaggle_out"
    split_path = data_dir / "paddy_split.csv"
    probs_path = data_dir / "test_probs.csv"
    meta_path = data_dir / "paddy_meta.json"

    if not split_path.exists():
        print(f"Error: split file not found at {split_path}")
        sys.exit(1)
    if not probs_path.exists():
        print(f"Error: test probs not found at {probs_path}")
        sys.exit(1)
    if not meta_path.exists():
        print(f"Error: meta not found at {meta_path}")
        sys.exit(1)

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)

    classes = meta["classes"]
    not_sure_threshold = float(meta["not_sure_threshold"])

    split_df = pd.read_csv(split_path)
    test_split = split_df[split_df["split"] == "test"].reset_index(drop=True)

    probs_df = pd.read_csv(probs_path).set_index("image_id")
    p_cols = [f"p_{c}" for c in classes]

    # Find root under data/disease/
    dataset_roots = [
        REPO_ROOT / "data" / "disease" / "paddy" / "paddy-disease-classification" / "train_images",
        REPO_ROOT / "data" / "disease" / "train_images",
        REPO_ROOT / "data" / "disease" / "paddy" / "train_images",
    ]
    img_root = None
    for r in dataset_roots:
        if r.exists() and (r / test_split.iloc[0]["label"] / test_split.iloc[0]["image_id"]).exists():
            img_root = r
            break

    if img_root is None:
        print("Error: Could not locate test images under data/disease/")
        sys.exit(1)

    print(f"Dataset root used: {img_root}", flush=True)

    # Set up probability hook on app's ONNX session
    session, app_meta = app._get_disease_model()
    if session is None:
        print("Error: Disease model session could not be initialized from app.py")
        sys.exit(1)

    orig_run = session.run
    captured_probs = None

    def hooked_run(out_names, in_feed):
        nonlocal captured_probs
        out = orig_run(out_names, in_feed)
        logits = out[0][0]
        e = np.exp(logits - np.max(logits))
        captured_probs = e / np.sum(e)
        return out

    session.run = hooked_run

    # Run for both: 1) Original images, 2) Browser-downscaled images
    passes = [
        ("Original Images (Full Resolution)", False),
        ("Browser-Style Downscaled (1024px max, JPEG 0.9)", True),
    ]

    all_pass_results = {}

    for pass_name, do_downscale in passes:
        print("\n" + "=" * 78, flush=True)
        print(f"EVALUATING: {pass_name}", flush=True)
        print("=" * 78, flush=True)

        app_probs_list = []
        csv_probs_list = []
        app_top1_list = []
        csv_top1_list = []
        true_labels = []
        image_ids = []

        for idx, row in test_split.iterrows():
            if idx > 0 and idx % 300 == 0:
                print(f"  Processed {idx}/{len(test_split)} images...", flush=True)

            img_id = row["image_id"]
            label = row["label"]
            img_path = img_root / label / img_id

            if not do_downscale:
                with open(img_path, "rb") as f:
                    content = f.read()
            else:
                with Image.open(img_path) as img:
                    content = browser_downscale(img)

            uf = UploadFile(file=io.BytesIO(content), filename=img_id, headers={"content-type": "image/jpeg"})
            res = await app.predict_disease(file=uf, crop="Paddy")

            app_p = captured_probs.copy()
            csv_p = probs_df.loc[img_id, p_cols].values.astype(np.float64)

            app_top1_idx = int(np.argmax(app_p))
            csv_top1_idx = int(np.argmax(csv_p))

            app_probs_list.append(app_p)
            csv_probs_list.append(csv_p)
            app_top1_list.append(classes[app_top1_idx])
            csv_top1_list.append(classes[csv_top1_idx])
            true_labels.append(label)
            image_ids.append(img_id)

        app_probs_arr = np.array(app_probs_list)
        csv_probs_arr = np.array(csv_probs_list)
        app_top1_arr = np.array(app_top1_list)
        csv_top1_arr = np.array(csv_top1_list)
        true_labels_arr = np.array(true_labels)

        num_images = len(image_ids)
        agreement = float((app_top1_arr == csv_top1_arr).mean())
        abs_diff = np.abs(app_probs_arr - csv_probs_arr)
        mean_abs_diff = float(np.mean(abs_diff))
        max_abs_diff = float(np.max(abs_diff))

        accuracy = float((app_top1_arr == true_labels_arr).mean())
        macro_f1 = float(f1_score(true_labels_arr, app_top1_arr, average="macro"))

        max_app_probs = np.max(app_probs_arr, axis=1)
        accepted_mask = max_app_probs >= not_sure_threshold
        coverage = float(accepted_mask.mean())
        if accepted_mask.sum() > 0:
            precision = float((app_top1_arr[accepted_mask] == true_labels_arr[accepted_mask]).mean())
        else:
            precision = 0.0

        print(f"Number of images:                      {num_images}")
        print(f"Top-1 agreement with test_probs.csv:   {agreement:.4f} ({agreement * 100:.2f}%)")
        print(f"Mean absolute prob difference:         {mean_abs_diff:.6f}")
        print(f"Max absolute prob difference:          {max_abs_diff:.6f}")
        print(f"Accuracy:                              {accuracy:.4f}")
        print(f"Macro-F1:                              {macro_f1:.4f}")
        print(f"Coverage at threshold {not_sure_threshold:.2f}:           {coverage:.4f} ({accepted_mask.sum()}/{num_images})")
        print(f"Precision at threshold {not_sure_threshold:.2f}:          {precision:.4f}")

        pass_metrics = {
            "num_images": num_images,
            "agreement": agreement,
            "mean_abs_diff": mean_abs_diff,
            "max_abs_diff": max_abs_diff,
            "accuracy": accuracy,
            "macro_f1": macro_f1,
            "coverage": coverage,
            "precision": precision,
            "threshold": not_sure_threshold,
        }
        all_pass_results[pass_name] = pass_metrics

        # Failure condition check
        acc_diff = abs(accuracy - 0.9540)
        if agreement < 0.99 or acc_diff > 0.01:
            print("\nWARNING: Verification condition not met!")
            print(f"Agreement ({agreement:.4f}) < 0.99 OR |Accuracy ({accuracy:.4f}) - 0.9540| ({acc_diff:.4f}) > 0.01")
            print("10 worst images (largest max absolute probability difference):")
            sample_max_diffs = np.max(abs_diff, axis=1)
            worst_indices = np.argsort(sample_max_diffs)[::-1][:10]
            for rank, w_idx in enumerate(worst_indices, 1):
                w_id = image_ids[w_idx]
                w_label = true_labels[w_idx]
                print(f"\n{rank}. Image: {w_id} (True: {w_label}) | Max diff: {sample_max_diffs[w_idx]:.6f}")
                print(f"   App Top-1: {app_top1_list[w_idx]} | CSV Top-1: {csv_top1_list[w_idx]}")
                print(f"   App Probs: {np.round(app_probs_arr[w_idx], 4).tolist()}")
                print(f"   CSV Probs: {np.round(csv_probs_arr[w_idx], 4).tolist()}")

            if not do_downscale:
                print("\nStopping due to verification criteria failure on original images.")
                sys.exit(1)

    # Restore session.run
    session.run = orig_run
    return all_pass_results


def main():
    print("Starting deployment verification...", flush=True)
    asyncio.run(run_evaluation())


if __name__ == "__main__":
    main()

