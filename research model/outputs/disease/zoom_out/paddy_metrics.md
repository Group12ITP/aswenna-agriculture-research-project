# Paddy disease classifier: test results

- Test images: 1544 (train 7411, val 1452); split keeps duplicate groups together.
- Accuracy 0.9540; macro-F1 0.9549; majority-class baseline accuracy 0.1600.
- 60% center-crop test: accuracy 0.9501; macro-F1 0.9457.
- Not-sure threshold 0.3 (chosen on validation for precision >= 0.95): test coverage 0.999, precision on accepted 0.954.

## Per-class

```
                          precision    recall  f1-score   support

   bacterial_leaf_blight      0.959     0.947     0.953        75
   bacterial_leaf_streak      0.983     0.983     0.983        60
bacterial_panicle_blight      0.959     0.979     0.969        48
                   blast      0.951     0.918     0.934       255
              brown_spot      0.942     0.956     0.949       136
              dead_heart      0.991     0.991     0.991       218
            downy_mildew      0.910     0.910     0.910        89
                   hispa      0.934     0.962     0.948       265
                  normal      0.971     0.943     0.957       247
                  tungro      0.936     0.974     0.955       151

                accuracy                          0.954      1544
               macro avg      0.954     0.956     0.955      1544
            weighted avg      0.954     0.954     0.954      1544

```

## Test accuracy by variety (largest first)

                    mean  size
variety                       
ADT45           0.949367  1027
KarnatakaPonni  0.965035   143
Ponni           0.954545    88
AtchayaPonni    0.985507    69
Zonal           1.000000    68
Onthanel        0.903226    62
AndraPonni      0.982456    57
IR20            1.000000    16
RR              1.000000     7
Surya           0.714286     7
