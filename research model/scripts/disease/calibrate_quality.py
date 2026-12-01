"""
Calibrate quality thresholds on all 1544 test images.
Measures computed after 1024 px, JPEG 0.9 downscale:
  1. short_side: min(w, h)
  2. mean_gray: mean of 0.299*R + 0.587*G + 0.114*B on a 256x256 copy
  3. laplacian_variance: variance of 4-neighbor Laplacian on the 256x256 gray copy
Model accuracy: ONNX model predictions from outputs/disease/kaggle_out/paddy_model.onnx
"""

import io
import json
import time
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image
import onnxruntime as ort

def browser_downscale(img_pil: Image.Image, max_dim=1024, quality=90) -> Image.Image:
    w, h = img_pil.size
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
    img_resized.convert("RGB").save(buf, format="JPEG", quality=quality)
    buf.seek(0)
    return Image.open(buf)

def compute_quality_measures(img_downscaled: Image.Image):
    w, h = img_downscaled.size
    short_side = min(w, h)

    # 256x256 copy
    img_256 = img_downscaled.resize((256, 256), Image.Resampling.BILINEAR).convert("RGB")
    arr = np.array(img_256, dtype=np.float32)
    # g = 0.299 * R + 0.587 * G + 0.114 * B
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    mean_gray = float(np.mean(gray))

    # Laplacian: 4-neighbor kernel
    # lap = gray[y-1, x] + gray[y+1, x] + gray[y, x-1] + gray[y, x+1] - 4 * gray[y, x]
    # for y in 1..254, x in 1..254
    inner = gray[1:255, 1:255]
    top = gray[0:254, 1:255]
    bottom = gray[2:256, 1:255]
    left = gray[1:255, 0:254]
    right = gray[1:255, 2:256]

    lap = top + bottom + left + right - 4.0 * inner
    lap_var = float(np.var(lap))

    return short_side, mean_gray, lap_var, img_256

def main():
    t0 = time.time()
    split_path = Path("outputs/disease/kaggle_out/paddy_split.csv")
    meta_path = Path("outputs/disease/kaggle_out/paddy_meta.json")
    onnx_path = Path("outputs/disease/kaggle_out/paddy_model.onnx")
    img_root = Path("data/disease/paddy/paddy-disease-classification/train_images")

    with open(meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    classes = meta["classes"]
    class_to_idx = {c: i for i, c in enumerate(classes)}

    session = ort.InferenceSession(str(onnx_path))
    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name

    split_df = pd.read_csv(split_path)
    test_df = split_df[split_df["split"] == "test"].reset_index(drop=True)

    print(f"Loaded {len(test_df)} test samples. Starting processing...")

    short_sides = []
    mean_grays = []
    lap_vars = []
    y_trues = []
    y_preds = []

    mean = np.array(meta.get("mean", [0.485, 0.456, 0.406]), dtype=np.float32)
    std = np.array(meta.get("std", [0.229, 0.224, 0.225]), dtype=np.float32)

    # Process all images
    for idx, row in test_df.iterrows():
        img_p = img_root / row["label"] / row["image_id"]
        true_cls_idx = class_to_idx[row["label"]]

        with Image.open(img_p) as raw_img:
            downscaled = browser_downscale(raw_img)

        ss, mg, lv, _ = compute_quality_measures(downscaled)
        short_sides.append(ss)
        mean_grays.append(mg)
        lap_vars.append(lv)
        y_trues.append(true_cls_idx)

        # Preprocess for model inference (matching app.py exactly)
        # resize_to = 256, centercrop = 224
        img_eval = downscaled.convert("RGB").resize((256, 256), Image.Resampling.BILINEAR)
        # center crop 224
        left = (256 - 224) // 2
        top = (256 - 224) // 2
        img_crop = img_eval.crop((left, top, left + 224, top + 224))
        arr_in = np.array(img_crop, dtype=np.float32) / 255.0
        arr_in = (arr_in - mean) / std
        arr_in = np.transpose(arr_in, (2, 0, 1))
        input_tensor = np.expand_dims(arr_in, axis=0).astype(np.float32)

        out = session.run([output_name], {input_name: input_tensor})
        logits = out[0][0]
        pred_cls_idx = int(np.argmax(logits))
        y_preds.append(pred_cls_idx)

        if (idx + 1) % 300 == 0:
            print(f"  Processed {idx + 1}/{len(test_df)} in {time.time() - t0:.1f}s")

    short_sides = np.array(short_sides)
    mean_grays = np.array(mean_grays)
    lap_vars = np.array(lap_vars)
    y_trues = np.array(y_trues)
    y_preds = np.array(y_preds)
    is_correct = (y_trues == y_preds)

    total = len(test_df)
    overall_acc = np.mean(is_correct)
    print(f"\nOverall accuracy on {total} test images: {overall_acc:.4f} ({np.sum(is_correct)}/{total})")

    results = {
        "short_side": {
            "p1": float(np.percentile(short_sides, 1)),
            "p5": float(np.percentile(short_sides, 5)),
            "p50": float(np.percentile(short_sides, 50)),
            "min": float(np.min(short_sides)),
            "max": float(np.max(short_sides)),
        },
        "mean_gray": {
            "p1": float(np.percentile(mean_grays, 1)),
            "p5": float(np.percentile(mean_grays, 5)),
            "p50": float(np.percentile(mean_grays, 50)),
            "p95": float(np.percentile(mean_grays, 95)),
            "p99": float(np.percentile(mean_grays, 99)),
            "min": float(np.min(mean_grays)),
            "max": float(np.max(mean_grays)),
        },
        "laplacian_variance": {
            "p1": float(np.percentile(lap_vars, 1)),
            "p5": float(np.percentile(lap_vars, 5)),
            "p50": float(np.percentile(lap_vars, 50)),
            "min": float(np.min(lap_vars)),
            "max": float(np.max(lap_vars)),
        }
    }

    print("\n--- PERCENTILES ---")
    for k, v in results.items():
        print(f"{k}: p1={v['p1']:.2f}, p5={v['p5']:.2f}, p50={v['p50']:.2f}")

    # Threshold checks
    thresholds = [
        ("Short side < 300 px", short_sides < 300, 300, results["short_side"]["p1"]),
        ("Mean gray < 40 (too dark)", mean_grays < 40, 40, results["mean_gray"]["p1"]),
        ("Mean gray > 220 (too bright)", mean_grays > 220, 220, results["mean_gray"]["p99"]),
        ("Laplacian variance < 50 (blurry)", lap_vars < 50, 50, results["laplacian_variance"]["p1"]),
    ]

    print("\n--- REJECTION & ACCURACY ANALYSIS ---")
    report_rows = []
    for name, rej_mask, orig_thresh, p1_val in thresholds:
        n_rej = int(np.sum(rej_mask))
        pct_rej = float(n_rej / total * 100)
        n_acc = total - n_rej

        acc_rej = float(np.mean(is_correct[rej_mask])) if n_rej > 0 else float("nan")
        acc_acc = float(np.mean(is_correct[~rej_mask])) if n_acc > 0 else float("nan")

        print(f"\nThreshold: {name}")
        print(f"  Rejected: {n_rej} ({pct_rej:.2f}%)")
        print(f"  Accepted: {n_acc} ({100 - pct_rej:.2f}%)")
        print(f"  Model Accuracy on Rejected: {acc_rej:.4f} ({np.sum(is_correct[rej_mask])}/{n_rej})" if n_rej > 0 else "  Model Accuracy on Rejected: N/A")
        print(f"  Model Accuracy on Accepted: {acc_acc:.4f} ({np.sum(is_correct[~rej_mask])}/{n_acc})" if n_acc > 0 else "  Model Accuracy on Accepted: N/A")

        needs_lowering = pct_rej > 2.0
        if needs_lowering:
            print(f"  --> > 2% rejected! Lower threshold to 1st percentile: {p1_val:.2f}")

        report_rows.append({
            "threshold_name": name,
            "orig_threshold": orig_thresh,
            "n_rejected": n_rej,
            "share_rejected_pct": pct_rej,
            "acc_rejected": acc_rej,
            "acc_accepted": acc_acc,
            "needs_lowering": needs_lowering,
            "p1_val": p1_val,
        })

    # Combined rejection
    combined_rej = (short_sides < 300) | (mean_grays < 40) | (mean_grays > 220) | (lap_vars < 50)
    n_comb = int(np.sum(combined_rej))
    print(f"\nCombined (all 4 original thresholds): {n_comb} rejected ({n_comb/total*100:.2f}%)")

    # Save summary json for writing the markdown report
    output_data = {
        "total_test_images": total,
        "overall_accuracy": float(overall_acc),
        "percentiles": results,
        "threshold_eval": report_rows,
    }
    with open("outputs/disease/calibration_raw.json", "w", encoding="utf-8") as f:
        json.dump(output_data, f, indent=2)

    print("\nSaved outputs/disease/calibration_raw.json successfully!")

if __name__ == "__main__":
    main()
