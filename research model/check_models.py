import os
import joblib
from pathlib import Path

models_dir = Path("outputs/models")

for filepath in models_dir.glob("*.joblib"):
    filename = filepath.name
    try:
        model = joblib.load(filepath)
        class_name = type(model).__name__
        print(f"{filename} -> {class_name}")
    except Exception as e:
        print(f"{filename} -> ERROR: {e}")
