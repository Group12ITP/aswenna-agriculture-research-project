# SO2 Model — Setup Guide

## Python environment

**Use system `python`, not `.venv\Scripts\python.exe`.**

The `.venv` folder only contains `pip`; all packages are installed in the system Python
(3.13.x, installed via the Microsoft Store / Python Software Foundation installer).

## Installing dependencies

Run once, from the project directory:

```powershell
pip install -r requirements.txt
```

For the deep-learning models (CPU build of PyTorch):

```powershell
pip install torch --index-url https://download.pytorch.org/whl/cpu
```

## Running the training scripts

```powershell
# Classical ML models (must run BOTH scopes before starting the API)
python train_requirements.py --csv coc_model_ready.csv --scope paddy
python train_requirements.py --csv coc_model_ready.csv --scope pooled

# Deep-learning models (after train_requirements.py)
python train_dl.py --csv coc_model_ready.csv --scope paddy
python train_dl.py --csv coc_model_ready.csv --scope pooled
```

## Running the API

```powershell
python -m uvicorn app:app --reload
# Docs at http://127.0.0.1:8000/docs
```

## Running tests

```powershell
# Pricing unit tests (plain Python runner)
python test_pricing.py

# All tests via pytest
pytest test_pricing.py -v
```

## Notes

- All outputs (models, CSV results, plots) are written to `outputs/`.
- Random seed is fixed at `SEED = 42` in all scripts.
- `tiers.json` can be replaced with real supplier data at any time — no code changes needed.
- Do **not** commit `outputs/models/*.joblib` to version control (large binary files).
