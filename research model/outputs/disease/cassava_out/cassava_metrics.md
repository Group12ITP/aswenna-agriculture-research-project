# cassava: test results (test split evaluated once)

split sizes train/val/test = 14977/3210/3210; selected epoch 8

## Pre-registered gate
- test accuracy >= 0.80: 0.8445 -> PASS
- test macro-F1 >= 0.70: 0.7288 -> PASS
- every class recall >= 0.50: 0.5723 -> PASS

**GATE: PASS**

## full image
accuracy 0.8445, macro-F1 0.7288, n=3210
false-healthy 125/2786 = 4.49% (Wilson 95% 3.78-5.32%)
not-sure at 0.8: coverage 0.8025, precision on accepted 0.9224

| class | precision | recall | F1 | support |
|---|---|---|---|---|
| Cassava Bacterial Blight (CBB) | 0.529 | 0.572 | 0.550 | 159 |
| Cassava Brown Streak Disease (CBSD) | 0.761 | 0.737 | 0.749 | 346 |
| Cassava Green Mottle (CGM) | 0.771 | 0.686 | 0.726 | 354 |
| Cassava Mosaic Disease (CMD) | 0.929 | 0.955 | 0.942 | 1927 |
| Healthy | 0.692 | 0.663 | 0.677 | 424 |

## 60% center crop
accuracy 0.8296, macro-F1 0.7154, n=3210
false-healthy 131/2786 = 4.70% (Wilson 95% 3.98-5.55%)
not-sure at 0.8: coverage 0.7732, precision on accepted 0.9210

| class | precision | recall | F1 | support |
|---|---|---|---|---|
| Cassava Bacterial Blight (CBB) | 0.566 | 0.566 | 0.566 | 159 |
| Cassava Brown Streak Disease (CBSD) | 0.751 | 0.679 | 0.713 | 346 |
| Cassava Green Mottle (CGM) | 0.672 | 0.740 | 0.704 | 354 |
| Cassava Mosaic Disease (CMD) | 0.927 | 0.935 | 0.931 | 1927 |
| Healthy | 0.677 | 0.649 | 0.663 | 424 |

## Export
onnx parity max |logit diff| = 2.48e-05; top1 agree 1.00
