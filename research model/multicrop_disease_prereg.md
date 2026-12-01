# Pre-registration: leaf-disease detection for cassava and tomato

Date: 2026-10-27 (written before any training run on these datasets)
Repo path when committed: docs/prereg/multicrop_disease.md

## Question
Can the paddy training recipe (MobileNetV3-Large, duplicate-safe split, zoom-robust augmentation) give usable leaf-disease classifiers for two more crops, and do they pass fixed quality gates before being shown in the app?

## Data (licence lines to be pasted exactly from each source before submission)
- Cassava: Kaggle "Cassava Leaf Disease Classification" training images (labelled, 5 classes: CBB, CBSD, CGM, CMD, Healthy). Real farm photos from Uganda. Data-use terms: [PASTE the exact sentence from the competition Rules page]. The competition test set is unlabelled and is not used.
- Tomato: Kaggle tomato leaf set with 10 classes (Tomato___ folders), 256x256 images, source folders train (1000/class) and val (100/class). These are laboratory-style photos (uniform size, plain background). Dataset name and licence: [PASTE].
Both are single-source datasets; no Sri Lankan field photos are used or claimed.

## Split
- Compute an exact (MD5) hash and a near-duplicate (8x8 difference hash) for every image.
- Images that are exact copies with conflicting labels are dropped and counted.
- Images linked by either hash form one group. Groups are never split across train, val and test.
- Stratified group split with seed 42, 70/15/15 (train/val/test), per crop. For tomato the source train and val folders are merged first.

## Model and training (fixed now)
- MobileNetV3-Large, ImageNet weights, new linear head. 1 epoch head only, then 7 epochs full network. AdamW, lr 1e-3 (head) and 3e-4 (full), weight decay 1e-4, cosine schedule per stage, batch 64, plain cross-entropy, mixed precision.
- Training augmentation: RandomResizedCrop 224, scale 0.35 to 1.0, aspect 3/4 to 4/3, horizontal flip. No other augmentation.
- Evaluation preprocessing: resize 256, centre crop 224, ImageNet mean/std. The "60% centre crop" test crops the central 60% of width and height of the original image first.
- Seed 42. One run per crop. No retuning after seeing test results.
- NOTE TO CONFIRM BEFORE COMMITTING: the optimizer, learning rates and flip choice above should match the paddy zoom model; edit this file to the paddy values if they differ.

## Model selection (validation only)
Per epoch, score = mean of val macro-F1 on full images and val macro-F1 on 60% centre crops. The epoch with the highest score is kept.

## Gates (all must pass, evaluated once on the test split after the model is chosen)
- Cassava: test accuracy >= 0.80; test macro-F1 >= 0.70; every class recall >= 0.50.
- Tomato: test macro-F1 >= 0.95 (in-dataset, laboratory-style images).
A crop that passes is shown in the app. A crop that fails stays "not supported" and the result is reported as a negative result.

## Reported, not gated
Per-class precision, recall, F1 and support; confusion matrix; false-healthy rate (diseased images predicted healthy) with Wilson 95% intervals; the same metrics on 60% centre crops; not-sure coverage and precision at threshold 0.8; size of duplicate groups and number of dropped conflicting images.

## App rules
- Cassava (field photos): shown if the gate passes, with the note "Trained on farm photos from Uganda; not validated on Sri Lankan field photos."
- Tomato (laboratory-style photos): if the gate passes, shown only with the banner "Experimental: trained on laboratory-style images; not validated on field photos." A high in-dataset score does not support field-accuracy claims.
- Advice text for the new crops is limited to the label plus a referral to the agricultural extension officer unless sourced and recorded in a provenance file.

## Known limits
Single-region (cassava) and laboratory-style (tomato) data; one seed, one run; the cassava labels are known to be noisy; duplicate detection by 8x8 hashes may miss rotated or cropped near-duplicates; no out-of-distribution rejection; the browser quality gate is not recalibrated for these crops.
