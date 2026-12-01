# Paddy disease classifier: test results

- Test images: 1544 (train 7411, val 1452); split keeps duplicate groups together.
- Accuracy 0.9540; macro-F1 0.9493; majority-class baseline accuracy 0.1600.
- 60% center-crop test: accuracy 0.8387; macro-F1 0.8255.
- Not-sure threshold 0.3 (chosen on validation for precision >= 0.95): test coverage 1.000, precision on accepted 0.954.

## Per-class

```
                          precision    recall  f1-score   support

   bacterial_leaf_blight      0.958     0.907     0.932        75
   bacterial_leaf_streak      0.951     0.967     0.959        60
bacterial_panicle_blight      0.940     0.979     0.959        48
                   blast      0.953     0.957     0.955       255
              brown_spot      0.935     0.949     0.942       136
              dead_heart      0.995     0.995     0.995       218
            downy_mildew      0.929     0.876     0.902        89
                   hispa      0.947     0.951     0.949       265
                  normal      0.971     0.947     0.959       247
                  tungro      0.918     0.967     0.942       151

                accuracy                          0.954      1544
               macro avg      0.950     0.949     0.949      1544
            weighted avg      0.954     0.954     0.954      1544

```

## Test accuracy by variety (largest first)

                    mean  size
variety                       
ADT45           0.946446  1027
KarnatakaPonni  0.979021   143
Ponni           0.965909    88
AtchayaPonni    0.985507    69
Zonal           1.000000    68
Onthanel        0.887097    62
AndraPonni      0.982456    57
IR20            1.000000    16
RR              1.000000     7
Surya           0.857143     7
