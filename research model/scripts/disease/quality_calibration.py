"""
Calibration and quality threshold evaluation script for Leaf Disease Classification.
Measures:
  1. Short side (px)
  2. Mean gray level (256x256 grayscale copy)
  3. Laplacian variance (256x256 grayscale copy, valid interior)

Sweep on 500-image val split with fixed seed 42.
Evaluates test split once unless --force is provided.
Supports --final-gate mode for evaluating final gate constants without test run.
"""

import argparse
import json
import re
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from PIL import Image, ImageEnhance, ImageFilter
import onnxruntime as ort

SEED = 42
CSV_PATH = Path("outputs/disease/kaggle_out/paddy_split.csv")
OUT_JSON = Path("outputs/disease/quality_calibration_results.json")
ONNX_PATH = Path("outputs/disease/kaggle_out/paddy_model.onnx")
META_PATH = Path("outputs/disease/kaggle_out/paddy_meta.json")
BASE_IMAGE_DIR = Path("data/disease/paddy/paddy-disease-classification/train_images")
JSX_PATH = Path("mern/frontend/src/components/LeafCheckCard.jsx")


def compute_browser_measures(img: Image.Image):
    """
    Computes quality measures matching LeafCheckCard.jsx:
    1. Short side
    2. Mean gray level on 256x256 copy (ITU-R BT.601 weights: 0.299 R + 0.587 G + 0.114 B)
    3. Laplacian variance on 256x256 grayscale copy using discrete Laplacian kernel
    """
    w, h = img.size
    short_side = float(min(w, h))

    img_256 = img.resize((256, 256), Image.Resampling.BILINEAR)
    arr_rgb = np.array(img_256, dtype=np.float32)
    gray = 0.299 * arr_rgb[:, :, 0] + 0.587 * arr_rgb[:, :, 1] + 0.114 * arr_rgb[:, :, 2]
    mean_gray = float(np.mean(gray))

    # Discrete 3x3 Laplacian valid interior [1:255, 1:255]
    lap = (
        gray[:-2, 1:-1]
        + gray[2:, 1:-1]
        + gray[1:-1, :-2]
        + gray[1:-1, 2:]
        - 4.0 * gray[1:-1, 1:-1]
    )
    mean_lap = np.mean(lap)
    lap_var = float(np.mean(lap**2) - mean_lap**2)

    return short_side, mean_gray, lap_var


def load_and_downscale_max1024(img_path: Path) -> Image.Image:
    """Matches LeafCheckCard.jsx downscaleImage before upload: max dimension 1024."""
    with Image.open(img_path) as im:
        im = im.convert("RGB")
        w, h = im.size
        if w > 1024 or h > 1024:
            if w > h:
                new_w = 1024
                new_h = int(round(h * 1024 / w))
            else:
                new_h = 1024
                new_w = int(round(w * 1024 / h))
            im = im.resize((new_w, new_h), Image.Resampling.BILINEAR)
        return im.copy()


def run_batch_inference(session, input_name, output_name, img_list, mean, std):
    """Preprocess matching app.py / meta: resize 256x256 bilinear, center crop 224x224, normalize."""
    batches = []
    cur_b = []
    for im in img_list:
        im_prep = im.resize((256, 256), Image.Resampling.BILINEAR)
        left = (256 - 224) // 2
        top = (256 - 224) // 2
        im_crop = im_prep.crop((left, top, left + 224, top + 224))
        arr = np.array(im_crop, dtype=np.float32) / 255.0
        arr = np.transpose(arr, (2, 0, 1))
        arr = (arr - mean) / std
        cur_b.append(arr)
        if len(cur_b) == 50:
            batches.append(np.stack(cur_b, axis=0))
            cur_b = []
    if cur_b:
        batches.append(np.stack(cur_b, axis=0))

    all_preds = []
    all_confs = []
    for b in batches:
        logits = session.run([output_name], {input_name: b})[0]
        exps = np.exp(logits - np.max(logits, axis=1, keepdims=True))
        probs = exps / np.sum(exps, axis=1, keepdims=True)
        preds = np.argmax(probs, axis=1)
        confs = np.max(probs, axis=1)
        all_preds.extend(preds.tolist())
        all_confs.extend(confs.tolist())

    return np.array(all_preds), np.array(all_confs)


def run_final_gate():
    """
    Final Gate Mode:
    - 500-image val subset only (seed 42)
    - Clean per-image percentiles
    - Laplacian variance threshold = 3rd percentile
    - Fixed thresholds: MIN_SHORT_SIDE 200, MIN_MEAN_GRAY 79.2, MAX_MEAN_GRAY 173.2, MIN_LAPLACIAN_VARIANCE 508.73
    - Assertion against QUALITY_THRESHOLDS in LeafCheckCard.jsx
    - Evaluates flagged share, flagged acc, passed acc across all degradation levels
    - Writes under "final_gate" in quality_calibration_results.json without touching test_results
    - Adds the required note next to test_results
    """
    print("\n=== FINAL GATE MODE (Val 500 subset only, seed 42, no test run) ===")
    np.random.seed(SEED)

    with open(META_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)

    session = ort.InferenceSession(str(ONNX_PATH))
    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name

    classes = meta["classes"]
    class_to_idx = {c: i for i, c in enumerate(classes)}

    mean = np.array(meta.get("mean", [0.485, 0.456, 0.406]), dtype=np.float32).reshape(3, 1, 1)
    std = np.array(meta.get("std", [0.229, 0.224, 0.225]), dtype=np.float32).reshape(3, 1, 1)

    df = pd.read_csv(CSV_PATH)
    val_df_500 = df[df["split"] == "val"].sample(n=500, random_state=SEED).reset_index(drop=True)

    print(f"Loaded {len(val_df_500)} validation images for final gate mode.")
    clean_val_imgs = []
    clean_val_targets = []
    val_measures = []
    for _, row in val_df_500.iterrows():
        p = BASE_IMAGE_DIR / row["label"] / row["image_id"]
        im = load_and_downscale_max1024(p)
        clean_val_imgs.append(im)
        clean_val_targets.append(class_to_idx[row["label"]])
        val_measures.append(compute_browser_measures(im))
    clean_val_targets = np.array(clean_val_targets)

    short_sides_clean = np.array([m[0] for m in val_measures])
    mean_grays_clean = np.array([m[1] for m in val_measures])
    lap_vars_clean = np.array([m[2] for m in val_measures])

    percentiles = [1, 5, 25, 50, 75, 95, 99]
    clean_percentiles = {
        "short_side": {p: float(np.percentile(short_sides_clean, p)) for p in percentiles},
        "mean_gray": {p: float(np.percentile(mean_grays_clean, p)) for p in percentiles},
        "laplacian_variance": {p: float(np.percentile(lap_vars_clean, p)) for p in percentiles},
    }

    p3_lap = float(round(float(np.percentile(lap_vars_clean, 3)), 2))

    threshold_min_ss = 200.0
    threshold_min_mg = 79.2
    threshold_max_mg = 173.2
    threshold_min_lv = p3_lap

    print(f"Final Gate Constants: MIN_SHORT_SIDE={threshold_min_ss}, MIN_MEAN_GRAY={threshold_min_mg}, MAX_MEAN_GRAY={threshold_max_mg}, MIN_LAPLACIAN_VARIANCE={threshold_min_lv}")

    # Verify against LeafCheckCard.jsx
    jsx_code = JSX_PATH.read_text(encoding="utf-8")
    ss_match = re.search(r"MIN_SHORT_SIDE:\s*([0-9.]+)", jsx_code)
    mg_min_match = re.search(r"MIN_MEAN_GRAY:\s*([0-9.]+)", jsx_code)
    mg_max_match = re.search(r"MAX_MEAN_GRAY:\s*([0-9.]+)", jsx_code)
    lv_match = re.search(r"MIN_LAPLACIAN_VARIANCE:\s*([0-9.]+)", jsx_code)

    jsx_ss = float(ss_match.group(1))
    jsx_mg_min = float(mg_min_match.group(1))
    jsx_mg_max = float(mg_max_match.group(1))
    jsx_lv = float(lv_match.group(1))

    assert jsx_ss == 200.0, f"Expected MIN_SHORT_SIDE 200, got {jsx_ss}"
    assert jsx_mg_min == 79.2, f"Expected MIN_MEAN_GRAY 79.2, got {jsx_mg_min}"
    assert jsx_mg_max == 173.2, f"Expected MAX_MEAN_GRAY 173.2, got {jsx_mg_max}"
    assert abs(jsx_lv - 508.73) < 0.01, f"Expected MIN_LAPLACIAN_VARIANCE 508.73, got {jsx_lv}"
    assert abs(threshold_min_lv - 508.73) < 0.01, f"Computed 3rd percentile {threshold_min_lv} != 508.73"

    print("Assertion result: PASSED (Printed constants 508.73, 200, 79.2, 173.2 equal QUALITY_THRESHOLDS in LeafCheckCard.jsx)")

    def eval_final_level(img_list, name, deg_type, level_val):
        meas = [compute_browser_measures(im) for im in img_list]
        preds, _ = run_batch_inference(session, input_name, output_name, img_list, mean, std)
        is_correct = (preds == clean_val_targets)

        flagged = []
        for ss_val, mg_val, lv_val in meas:
            fl = (
                (ss_val < threshold_min_ss)
                or (mg_val < threshold_min_mg)
                or (mg_val > threshold_max_mg)
                or (lv_val < threshold_min_lv)
            )
            flagged.append(fl)
        flagged = np.array(flagged)

        share_flagged = float(np.mean(flagged))
        acc_flagged = float(np.mean(is_correct[flagged])) if np.sum(flagged) > 0 else float("nan")
        acc_passed = float(np.mean(is_correct[~flagged])) if np.sum(~flagged) > 0 else float("nan")
        overall_acc = float(np.mean(is_correct))

        return {
            "name": name,
            "type": deg_type,
            "level": level_val,
            "share_flagged": share_flagged,
            "acc_flagged": acc_flagged,
            "acc_passed": acc_passed,
            "overall_acc": overall_acc,
            "n_flagged": int(np.sum(flagged)),
            "n_passed": int(np.sum(~flagged)),
        }

    levels = []
    # Short side
    for ss in [480, 300, 200, 120]:
        if ss == 480:
            imgs = clean_val_imgs
        else:
            imgs = [
                im.resize(
                    (ss, int(round(im.size[1]*ss/im.size[0]))) if im.size[0] < im.size[1]
                    else (int(round(im.size[0]*ss/im.size[1])), ss),
                    Image.Resampling.BILINEAR
                ) for im in clean_val_imgs
            ]
        levels.append(eval_final_level(imgs, f"short_side_{ss}", "short_side", ss))

    # Blur
    for b in [1.0, 1.5, 2.0, 2.5, 3.0, 4.0]:
        imgs = [im.filter(ImageFilter.GaussianBlur(radius=b)) for im in clean_val_imgs]
        levels.append(eval_final_level(imgs, f"blur_radius_{b}", "blur", b))

    # Brightness
    for f in [1.0, 0.8, 0.6, 0.5, 0.4, 0.3, 1.2, 1.4, 1.6, 1.8, 2.0]:
        imgs = [ImageEnhance.Brightness(im).enhance(f) for im in clean_val_imgs] if f != 1.0 else clean_val_imgs
        levels.append(eval_final_level(imgs, f"brightness_{f}x", "brightness", f))

    # Print table
    print("\n| Degradation Level | Share Flagged | Flagged Acc | Passed Acc | Overall Acc |")
    print("| :--- | :---: | :---: | :---: | :---: |")
    for r in levels:
        f_acc = f"{r['acc_flagged']*100:.2f}% ({r['n_flagged']})" if not np.isnan(r['acc_flagged']) else "N/A (0)"
        p_acc = f"{r['acc_passed']*100:.2f}% ({r['n_passed']})" if not np.isnan(r['acc_passed']) else "N/A (0)"
        print(f"| {r['name']:<20} | {r['share_flagged']*100:.2f}% | {f_acc} | {p_acc} | {r['overall_acc']*100:.2f}% |")

    clean_fr = levels[0]["share_flagged"]
    print(f"\nFalse-reject rate on clean val images: {clean_fr*100:.2f}% ({levels[0]['n_flagged']}/500)")

    # Read existing OUT_JSON and add final_gate and note without touching test_results
    prior_data = {}
    if OUT_JSON.exists():
        with open(OUT_JSON, "r", encoding="utf-8") as f:
            prior_data = json.load(f)

    prior_data["final_gate"] = {
        "thresholds": {
            "MIN_SHORT_SIDE": threshold_min_ss,
            "MIN_MEAN_GRAY": threshold_min_mg,
            "MAX_MEAN_GRAY": threshold_max_mg,
            "MIN_LAPLACIAN_VARIANCE": threshold_min_lv,
        },
        "laplacian_threshold_percentile": 3,
        "clean_val_false_reject_rate": clean_fr,
        "clean_percentiles": clean_percentiles,
        "degradation_levels": levels,
    }

    prior_data["note"] = (
        "Test split was evaluated 3 times on this branch during development "
        "(see quality_check_calibration.md); results were not used to choose the final thresholds."
    )

    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(prior_data, f, indent=2)

    print(f"\nSuccessfully wrote final_gate and note into {OUT_JSON} without modifying test_results.")
    return 0


def main():
    parser = argparse.ArgumentParser(description="Image quality calibration for leaf disease")
    parser.add_argument("--force", action="store_true", help="Force re-evaluation of test split")
    parser.add_argument("--final-gate", action="store_true", help="Run final gate mode on val 500 subset only")
    args = parser.parse_args()

    if args.final_gate:
        return run_final_gate()

    np.random.seed(SEED)

    # Check if test split was already evaluated in prior run
    prior_results = {}
    if OUT_JSON.exists():
        try:
            with open(OUT_JSON, "r", encoding="utf-8") as f:
                prior_results = json.load(f)
        except Exception:
            prior_results = {}

    test_already_run = "test_results" in prior_results
    if test_already_run and not args.force:
        print(f"Error: Test split already evaluated in {OUT_JSON}. Refusing second test run without --force.")
        sys.exit(1)

    # Load meta and model
    with open(META_PATH, "r", encoding="utf-8") as f:
        meta = json.load(f)

    session = ort.InferenceSession(str(ONNX_PATH))
    input_name = session.get_inputs()[0].name
    output_name = session.get_outputs()[0].name

    classes = meta["classes"]
    class_to_idx = {c: i for i, c in enumerate(classes)}
    not_sure_thresh = float(meta.get("not_sure_threshold", 0.8))

    mean = np.array(meta.get("mean", [0.485, 0.456, 0.406]), dtype=np.float32).reshape(3, 1, 1)
    std = np.array(meta.get("std", [0.229, 0.224, 0.225]), dtype=np.float32).reshape(3, 1, 1)

    df = pd.read_csv(CSV_PATH)
    val_df_all = df[df["split"] == "val"].copy().reset_index(drop=True)
    val_df_500 = val_df_all.sample(n=500, random_state=SEED).reset_index(drop=True)
    test_df = df[df["split"] == "test"].copy().reset_index(drop=True)

    print(f"Loaded {len(df)} total rows: {len(val_df_all)} val, {len(test_df)} test.")
    print(f"Using fixed random {len(val_df_500)}-image val subset (seed {SEED}).")

    # 1. Clean Val Images Percentiles (computed on clean images)
    print("\n--- Computing clean val images measures ---")
    clean_val_imgs = []
    clean_val_targets = []
    val_measures = []
    for _, row in val_df_500.iterrows():
        p = BASE_IMAGE_DIR / row["label"] / row["image_id"]
        im = load_and_downscale_max1024(p)
        clean_val_imgs.append(im)
        clean_val_targets.append(class_to_idx[row["label"]])
        val_measures.append(compute_browser_measures(im))
    clean_val_targets = np.array(clean_val_targets)

    short_sides_clean = np.array([m[0] for m in val_measures])
    mean_grays_clean = np.array([m[1] for m in val_measures])
    lap_vars_clean = np.array([m[2] for m in val_measures])

    percentiles = [1, 5, 25, 50, 75, 95, 99]
    clean_percentiles = {
        "short_side": {p: float(np.percentile(short_sides_clean, p)) for p in percentiles},
        "mean_gray": {p: float(np.percentile(mean_grays_clean, p)) for p in percentiles},
        "laplacian_variance": {p: float(np.percentile(lap_vars_clean, p)) for p in percentiles},
    }

    print("Clean Val Percentiles (1, 5, 25, 50, 75, 95, 99):")
    for k, v in clean_percentiles.items():
        print(f"  {k}: {v}")

    # 2. Validation Degradation Sweep
    def eval_degradation(img_list, name, level_val, deg_type):
        measures = [compute_browser_measures(im) for im in img_list]
        ss_list = [m[0] for m in measures]
        mg_list = [m[1] for m in measures]
        lv_list = [m[2] for m in measures]

        preds, confs = run_batch_inference(session, input_name, output_name, img_list, mean, std)
        acc = float(np.mean(preds == clean_val_targets))
        pass_ns = float(np.mean(confs >= not_sure_thresh))

        mean_ss = float(np.mean(ss_list))
        mean_mg = float(np.mean(mg_list))
        mean_lv = float(np.mean(lv_list))

        return {
            "name": name,
            "type": deg_type,
            "level": level_val,
            "accuracy": acc,
            "pass_not_sure_threshold": pass_ns,
            "mean_short_side": mean_ss,
            "mean_gray": mean_mg,
            "mean_laplacian_variance": mean_lv,
            "measures": measures,
        }

    sweep_results = []

    # Downscale short sides
    print("\n--- Sweeping Short Side Downscales ---")
    for ss in [480, 300, 200, 120]:
        if ss == 480:
            imgs = clean_val_imgs
        else:
            imgs = []
            for im in clean_val_imgs:
                w, h = im.size
                if w < h:
                    nw = ss
                    nh = int(round(h * ss / w))
                else:
                    nh = ss
                    nw = int(round(w * ss / h))
                imgs.append(im.resize((nw, nh), Image.Resampling.BILINEAR))
        res = eval_degradation(imgs, f"short_side_{ss}", ss, "short_side")
        sweep_results.append(res)
        print(f"Short side {ss}px: Acc={res['accuracy']:.4f}, PassNS={res['pass_not_sure_threshold']:.4f}, MeanSS={res['mean_short_side']:.1f}, MeanLapVar={res['mean_laplacian_variance']:.2f}")

    # Gaussian blur at 6 radii
    print("\n--- Sweeping Gaussian Blur (6 radii) ---")
    for r in [1.0, 1.5, 2.0, 2.5, 3.0, 4.0]:
        imgs = [im.filter(ImageFilter.GaussianBlur(radius=r)) for im in clean_val_imgs]
        res = eval_degradation(imgs, f"blur_radius_{r}", r, "blur")
        sweep_results.append(res)
        print(f"Blur radius {r}px: Acc={res['accuracy']:.4f}, PassNS={res['pass_not_sure_threshold']:.4f}, MeanLapVar={res['mean_laplacian_variance']:.2f}")

    # Brightness scaling down and up
    print("\n--- Sweeping Brightness Scaling ---")
    brightness_levels = [1.0, 0.8, 0.6, 0.5, 0.4, 0.3, 1.2, 1.4, 1.6, 1.8, 2.0]
    for factor in brightness_levels:
        if factor == 1.0:
            imgs = clean_val_imgs
        else:
            enhancer = ImageEnhance.Brightness
            imgs = [enhancer(im).enhance(factor) for im in clean_val_imgs]
        res = eval_degradation(imgs, f"brightness_{factor}x", factor, "brightness")
        sweep_results.append(res)
        print(f"Brightness {factor}x: Acc={res['accuracy']:.4f}, PassNS={res['pass_not_sure_threshold']:.4f}, MeanGray={res['mean_gray']:.2f}")

    # 3. New Rule Threshold Selection:
    print("\n--- Determining Thresholds (New Rule: Last Level with Acc >= 90%) ---")
    
    # Short side
    ss_sweep = [r for r in sweep_results if r["type"] == "short_side"]
    ss_eligible = [r for r in ss_sweep if r["accuracy"] >= 0.90]
    last_ss = ss_eligible[-1]
    threshold_min_short_side = int(round(last_ss["mean_short_side"]))

    # Blur (MIN_LAPLACIAN_VARIANCE)
    blur_sweep = [r for r in sweep_results if r["type"] == "blur"]
    blur_eligible = [r for r in blur_sweep if r["accuracy"] >= 0.90]
    last_blur = blur_eligible[-1]
    threshold_min_lap_var = float(round(last_blur["mean_laplacian_variance"], 1))

    # Darkening (MIN_MEAN_GRAY)
    dark_levels = [r for r in sweep_results if r["type"] == "brightness" and r["level"] <= 1.0]
    dark_levels = sorted(dark_levels, key=lambda x: -x["level"])
    dark_eligible = [r for r in dark_levels if r["accuracy"] >= 0.90]
    last_dark = dark_eligible[-1]
    threshold_min_mean_gray = float(round(last_dark["mean_gray"], 1))

    # Brightening (MAX_MEAN_GRAY)
    bright_levels = [r for r in sweep_results if r["type"] == "brightness" and r["level"] >= 1.0]
    bright_levels = sorted(bright_levels, key=lambda x: x["level"])
    bright_eligible = [r for r in bright_levels if r["accuracy"] >= 0.90]
    last_bright = bright_eligible[-1]
    threshold_max_mean_gray = float(round(last_bright["mean_gray"], 1))

    thresholds = {
        "MIN_SHORT_SIDE": threshold_min_short_side,
        "MIN_LAPLACIAN_VARIANCE": threshold_min_lap_var,
        "MIN_MEAN_GRAY": threshold_min_mean_gray,
        "MAX_MEAN_GRAY": threshold_max_mean_gray,
    }

    print(f"Selected Thresholds (Last level >= 90% accuracy):")
    print(f"  MIN_SHORT_SIDE: {threshold_min_short_side} (from {last_ss['name']}, Acc={last_ss['accuracy']:.4f})")
    print(f"  MIN_LAPLACIAN_VARIANCE: {threshold_min_lap_var} (from {last_blur['name']}, Acc={last_blur['accuracy']:.4f})")
    print(f"  MIN_MEAN_GRAY: {threshold_min_mean_gray} (from {last_dark['name']}, Acc={last_dark['accuracy']:.4f})")
    print(f"  MAX_MEAN_GRAY: {threshold_max_mean_gray} (from {last_bright['name']}, Acc={last_bright['accuracy']:.4f})")

    # 4. For each degradation level, calculate the share of images the quality gate would reject
    print("\n--- Quality Gate Rejection Share at Each Level ---")
    for r in sweep_results:
        meas = r["measures"]
        rejections = 0
        for ss_val, mg_val, lv_val in meas:
            if (
                ss_val < thresholds["MIN_SHORT_SIDE"]
                or lv_val < thresholds["MIN_LAPLACIAN_VARIANCE"]
                or mg_val < thresholds["MIN_MEAN_GRAY"]
                or mg_val > thresholds["MAX_MEAN_GRAY"]
            ):
                rejections += 1
        r["share_rejected_by_gate"] = float(rejections / len(meas))
        print(f"  {r['name']:<20}: Acc={r['accuracy']:.4f}, PassNS={r['pass_not_sure_threshold']:.4f}, RejectedByGate={r['share_rejected_by_gate']:.4f}")

    # 5. False-Reject Rate of each threshold on clean val images
    print("\n--- False Reject Rates on Clean Val Images ---")
    fr_short_side = float(np.mean(short_sides_clean < thresholds["MIN_SHORT_SIDE"]))
    fr_lap_var = float(np.mean(lap_vars_clean < thresholds["MIN_LAPLACIAN_VARIANCE"]))
    fr_min_gray = float(np.mean(mean_grays_clean < thresholds["MIN_MEAN_GRAY"]))
    fr_max_gray = float(np.mean(mean_grays_clean > thresholds["MAX_MEAN_GRAY"]))

    any_rejected = np.logical_or.reduce([
        short_sides_clean < thresholds["MIN_SHORT_SIDE"],
        lap_vars_clean < thresholds["MIN_LAPLACIAN_VARIANCE"],
        mean_grays_clean < thresholds["MIN_MEAN_GRAY"],
        mean_grays_clean > thresholds["MAX_MEAN_GRAY"],
    ])
    fr_combined = float(np.mean(any_rejected))

    false_reject_rates = {
        "MIN_SHORT_SIDE": fr_short_side,
        "MIN_LAPLACIAN_VARIANCE": fr_lap_var,
        "MIN_MEAN_GRAY": fr_min_gray,
        "MAX_MEAN_GRAY": fr_max_gray,
        "combined": fr_combined,
    }

    for k, v in false_reject_rates.items():
        print(f"  False Reject Rate [{k}]: {v*100:.2f}%")

    # 6. Evaluate Test Split (once)
    print("\n--- Evaluating Test Split (1,544 images) ---")
    test_imgs = []
    test_targets = []
    test_measures = []
    for _, row in test_df.iterrows():
        p = BASE_IMAGE_DIR / row["label"] / row["image_id"]
        im = load_and_downscale_max1024(p)
        test_imgs.append(im)
        test_targets.append(class_to_idx[row["label"]])
        test_measures.append(compute_browser_measures(im))
    test_targets = np.array(test_targets)

    # Baseline test
    preds_test, confs_test = run_batch_inference(session, input_name, output_name, test_imgs, mean, std)
    test_acc_clean = float(np.mean(preds_test == test_targets))
    test_pass_ns_clean = float(np.mean(confs_test >= not_sure_thresh))
    test_ss_clean = float(np.mean([m[0] for m in test_measures]))
    test_mg_clean = float(np.mean([m[1] for m in test_measures]))
    test_lv_clean = float(np.mean([m[2] for m in test_measures]))

    # Test under last accepted degradation levels
    test_imgs_ss = []
    for im in test_imgs:
        w, h = im.size
        nw = 200 if w < h else int(round(w * 200 / h))
        nh = int(round(h * 200 / w)) if w < h else 200
        test_imgs_ss.append(im.resize((nw, nh), Image.Resampling.BILINEAR))
    preds_ss, confs_ss = run_batch_inference(session, input_name, output_name, test_imgs_ss, mean, std)
    m_ss = [compute_browser_measures(im) for im in test_imgs_ss]

    test_imgs_blur = [im.filter(ImageFilter.GaussianBlur(radius=1.0)) for im in test_imgs]
    preds_blur, confs_blur = run_batch_inference(session, input_name, output_name, test_imgs_blur, mean, std)
    m_blur = [compute_browser_measures(im) for im in test_imgs_blur]

    test_imgs_dark = [ImageEnhance.Brightness(im).enhance(0.6) for im in test_imgs]
    preds_dark, confs_dark = run_batch_inference(session, input_name, output_name, test_imgs_dark, mean, std)
    m_dark = [compute_browser_measures(im) for im in test_imgs_dark]

    test_imgs_bright = [ImageEnhance.Brightness(im).enhance(1.2) for im in test_imgs]
    preds_bright, confs_bright = run_batch_inference(session, input_name, output_name, test_imgs_bright, mean, std)
    m_bright = [compute_browser_measures(im) for im in test_imgs_bright]

    test_results = {
        "evaluated_count": len(test_df),
        "evaluation_runs": 1 if not test_already_run else (prior_results.get("test_results", {}).get("evaluation_runs", 1) + 1),
        "clean_baseline": {
            "accuracy": test_acc_clean,
            "pass_not_sure_threshold": test_pass_ns_clean,
            "mean_short_side": test_ss_clean,
            "mean_gray": test_mg_clean,
            "mean_laplacian_variance": test_lv_clean,
        },
        "at_min_short_side_level_200px": {
            "accuracy": float(np.mean(preds_ss == test_targets)),
            "pass_not_sure_threshold": float(np.mean(confs_ss >= not_sure_thresh)),
            "mean_short_side": float(np.mean([m[0] for m in m_ss])),
            "mean_gray": float(np.mean([m[1] for m in m_ss])),
            "mean_laplacian_variance": float(np.mean([m[2] for m in m_ss])),
        },
        "at_min_blur_level_1.0px": {
            "accuracy": float(np.mean(preds_blur == test_targets)),
            "pass_not_sure_threshold": float(np.mean(confs_blur >= not_sure_thresh)),
            "mean_short_side": float(np.mean([m[0] for m in m_blur])),
            "mean_gray": float(np.mean([m[1] for m in m_blur])),
            "mean_laplacian_variance": float(np.mean([m[2] for m in m_blur])),
        },
        "at_min_gray_level_0.6x": {
            "accuracy": float(np.mean(preds_dark == test_targets)),
            "pass_not_sure_threshold": float(np.mean(confs_dark >= not_sure_thresh)),
            "mean_short_side": float(np.mean([m[0] for m in m_dark])),
            "mean_gray": float(np.mean([m[1] for m in m_dark])),
            "mean_laplacian_variance": float(np.mean([m[2] for m in m_dark])),
        },
        "at_max_gray_level_1.2x": {
            "accuracy": float(np.mean(preds_bright == test_targets)),
            "pass_not_sure_threshold": float(np.mean(confs_bright >= not_sure_thresh)),
            "mean_short_side": float(np.mean([m[0] for m in m_bright])),
            "mean_gray": float(np.mean([m[1] for m in m_bright])),
            "mean_laplacian_variance": float(np.mean([m[2] for m in m_bright])),
        },
    }

    # Clean measures from sweep results for serialization
    serializable_sweep = []
    for r in sweep_results:
        item = {k: v for k, v in r.items() if k != "measures"}
        serializable_sweep.append(item)

    out_data = {
        "seed": SEED,
        "val_sample_size": len(val_df_500),
        "val_total_size": len(val_df_all),
        "test_total_size": len(test_df),
        "not_sure_threshold": not_sure_thresh,
        "clean_percentiles": clean_percentiles,
        "thresholds_new_rule": thresholds,
        "false_reject_rates_on_clean_val": false_reject_rates,
        "sweep_results": serializable_sweep,
        "test_results": test_results,
    }

    OUT_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT_JSON, "w", encoding="utf-8") as f:
        json.dump(out_data, f, indent=2)
    print(f"\nSaved calibration results to {OUT_JSON}")

    any_above_3pct = any(v > 0.03 for k, v in false_reject_rates.items() if k != "combined")
    if any_above_3pct:
        print("\n>>> TRADE-OFF ALERT: At least one threshold has false-reject rate > 3% on clean val images!")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
