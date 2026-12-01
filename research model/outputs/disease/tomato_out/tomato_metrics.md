# tomato: test results (test split evaluated once)

split sizes train/val/test = 7694/1641/1665; selected epoch 8

## Pre-registered gate
- test macro-F1 >= 0.95: 0.9915 -> PASS

**GATE: PASS**

## full image
accuracy 0.9916, macro-F1 0.9915, n=1665
false-healthy 1/1505 = 0.07% (Wilson 95% 0.01-0.38%)
not-sure at 0.8: coverage 0.9868, precision on accepted 0.9951

| class | precision | recall | F1 | support |
|---|---|---|---|---|
| Tomato___Bacterial_spot | 0.982 | 0.988 | 0.985 | 168 |
| Tomato___Early_blight | 0.988 | 0.994 | 0.991 | 170 |
| Tomato___Late_blight | 1.000 | 0.988 | 0.994 | 165 |
| Tomato___Leaf_Mold | 1.000 | 0.994 | 0.997 | 167 |
| Tomato___Septoria_leaf_spot | 0.976 | 1.000 | 0.988 | 162 |
| Tomato___Spider_mites Two-spotted_spider_mite | 0.994 | 0.988 | 0.991 | 165 |
| Tomato___Target_Spot | 0.988 | 0.988 | 0.988 | 168 |
| Tomato___Tomato_Yellow_Leaf_Curl_Virus | 0.994 | 0.975 | 0.985 | 163 |
| Tomato___Tomato_mosaic_virus | 1.000 | 1.000 | 1.000 | 177 |
| Tomato___healthy | 0.994 | 1.000 | 0.997 | 160 |

## 60% center crop
accuracy 0.9766, macro-F1 0.9765, n=1665
false-healthy 3/1505 = 0.20% (Wilson 95% 0.07-0.58%)
not-sure at 0.8: coverage 0.9514, precision on accepted 0.9924

| class | precision | recall | F1 | support |
|---|---|---|---|---|
| Tomato___Bacterial_spot | 0.959 | 0.976 | 0.968 | 168 |
| Tomato___Early_blight | 0.959 | 0.971 | 0.965 | 170 |
| Tomato___Late_blight | 0.941 | 0.970 | 0.955 | 165 |
| Tomato___Leaf_Mold | 0.988 | 0.976 | 0.982 | 167 |
| Tomato___Septoria_leaf_spot | 0.987 | 0.932 | 0.959 | 162 |
| Tomato___Spider_mites Two-spotted_spider_mite | 0.988 | 0.976 | 0.982 | 165 |
| Tomato___Target_Spot | 0.964 | 0.970 | 0.967 | 168 |
| Tomato___Tomato_Yellow_Leaf_Curl_Virus | 1.000 | 1.000 | 1.000 | 163 |
| Tomato___Tomato_mosaic_virus | 1.000 | 1.000 | 1.000 | 177 |
| Tomato___healthy | 0.981 | 0.994 | 0.988 | 160 |

## Export
onnx parity max |logit diff| = 2.29e-05; top1 agree 1.00
