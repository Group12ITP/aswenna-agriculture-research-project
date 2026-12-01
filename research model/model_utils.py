import numpy as np

class LogTargetWrapper:
    """Wraps any sklearn-compatible model to train on log1p(y) and predict in original space."""
    def __init__(self, base_model):
        self.base_model = base_model

    def fit(self, X, y):
        self.base_model.fit(X, np.log1p(y))
        return self

    def predict(self, X):
        return np.expm1(self.base_model.predict(X))

    def __getattr__(self, name):
        if name == "base_model" or name.startswith("__"):
            raise AttributeError(name)
        return getattr(self.base_model, name)


class DLTreeFallbackWrapper:
    """Wraps a DL model and a fallback tree model.
    Defaults to tree predictions unless use_dl=True is explicitly passed.
    If torch is missing or fails, gracefully falls back to the tree model."""
    def __init__(self, tree_model, dl_state_dict, dl_config, target_idx, is_log, target_mean=0.0, target_std=1.0):
        self.tree_model = tree_model
        self.dl_state_dict = dl_state_dict
        self.dl_config = dl_config
        self.target_idx = target_idx
        self.is_log = is_log
        self.target_mean = float(target_mean)
        self.target_std = float(target_std)
        self._dl_model = None

    def _init_dl(self):
        if self._dl_model is not None:
            return True
        try:
            import torch
            import torch.nn as nn
        except Exception:
            return False

        class MultiTaskMLP(nn.Module):
            def __init__(self, conf):
                super().__init__()
                self.emb = nn.ModuleDict({
                    col: nn.Embedding(size, dim) 
                    for col, (size, dim) in conf['embs'].items()
                })
                emb_dim = sum(dim for size, dim in conf['embs'].values())
                num_dim = len(conf['num_cols'])
                
                self.trunk = nn.Sequential(
                    nn.Linear(emb_dim + num_dim, 64),
                    nn.BatchNorm1d(64),
                    nn.ReLU(),
                    nn.Dropout(0.2),
                    nn.Linear(64, 32),
                    nn.BatchNorm1d(32),
                    nn.ReLU(),
                    nn.Dropout(0.2)
                )
                self.heads = nn.ModuleList([nn.Linear(32, 1) for _ in range(conf['n_targets'])])

            def forward(self, x_cat, x_num):
                embs = [self.emb[col](x_cat[col]) for col in self.emb.keys()]
                x = torch.cat(embs + [(x_num - 2020.0) / 5.0], dim=1)
                x = self.trunk(x)
                return torch.cat([head(x) for head in self.heads], dim=1)

        try:
            self._dl_model = MultiTaskMLP(self.dl_config)
            # Convert numpy arrays back to tensors if needed (numpy storage is torch-free)
            state = {}
            for k, v in self.dl_state_dict.items():
                if isinstance(v, np.ndarray):
                    state[k] = torch.from_numpy(v)
                else:
                    state[k] = v
            self._dl_model.load_state_dict(state)
            self._dl_model.eval()
            return True
        except Exception:
            self._dl_model = None
            return False

    def predict(self, X, use_dl=False):
        # TREE MODEL IS STRICT DEFAULT
        if not use_dl:
            return self.tree_model.predict(X)

        if not self._init_dl():
            return self.tree_model.predict(X)

        try:
            import torch
            x_cat = {}
            for col, vocab in self.dl_config['vocabs'].items():
                idx = [vocab.get(val, 0) for val in X[col].values]
                x_cat[col] = torch.tensor(idx, dtype=torch.long)
                
            x_num = torch.tensor(X[self.dl_config['num_cols']].values, dtype=torch.float32)
                
            with torch.no_grad():
                preds = self._dl_model(x_cat, x_num)
                z_pred = preds[:, self.target_idx].numpy()
                
            y_pred = z_pred * self.target_std + self.target_mean
            if self.is_log:
                y_pred = np.clip(y_pred, 6.0, 10.0)
                y_pred = np.expm1(y_pred)
                
            return y_pred
        except Exception:
            return self.tree_model.predict(X)

    def __getattr__(self, name):
        if name in ("tree_model", "dl_state_dict", "dl_config", "target_idx", "is_log",
                     "target_mean", "target_std", "_dl_model") or name.startswith("__"):
            raise AttributeError(name)
        return getattr(self.tree_model, name)


import pandas as pd


class AveragedMedianWrapper:
    """Simple average of a trained base model and a hierarchical median baseline.
    Hierarchical median fallback chain:
    (District, Season, Irrigation_Type) -> (District, Season) -> District -> global median.
    predict(X) matches the scikit-learn regressor interface, returning 0.5 * (model + median).
    """
    def __init__(self, base_model, median_tables=None, global_median=0.0):
        self.base_model = base_model
        self.median_tables = median_tables or {}
        self.global_median = float(global_median)

    def fit_medians(self, df, target):
        valid = df[df[target].notna()].copy()
        self.global_median = float(valid[target].median())
        self.median_tables = {
            "dsi": valid.groupby(["District", "Season", "Irrigation_Type"])[target].median().to_dict(),
            "ds": valid.groupby(["District", "Season"])[target].median().to_dict(),
            "d": valid.groupby(["District"])[target].median().to_dict(),
        }
        return self

    def predict_median(self, X):
        if isinstance(X, dict):
            X = pd.DataFrame([X])
        elif isinstance(X, pd.Series):
            X = pd.DataFrame([X])

        preds = []
        dsi_tab = self.median_tables.get("dsi", {})
        ds_tab = self.median_tables.get("ds", {})
        d_tab = self.median_tables.get("d", {})
        g = self.global_median

        for _, r in X.iterrows():
            d = r.get("District")
            s = r.get("Season")
            i = r.get("Irrigation_Type")

            val = dsi_tab.get((d, s, i))
            if val is None or (isinstance(val, float) and np.isnan(val)):
                val = ds_tab.get((d, s))
                if val is None or (isinstance(val, float) and np.isnan(val)):
                    val = d_tab.get(d)
                    if val is None or (isinstance(val, float) and np.isnan(val)):
                        val = g
            preds.append(float(val))
        return np.array(preds, dtype=float)

    def predict(self, X):
        if isinstance(X, dict):
            X = pd.DataFrame([X])
        elif isinstance(X, pd.Series):
            X = pd.DataFrame([X])

        base_p = np.asarray(self.base_model.predict(X), dtype=float)
        med_p = self.predict_median(X)
        return 0.5 * (base_p + med_p)

    def __getattr__(self, name):
        if name in ("base_model", "median_tables", "global_median", "predict_median", "predict", "fit_medians") or name.startswith("__"):
            raise AttributeError(name)
        return getattr(self.base_model, name)


class PaddyWagePredictor:
    """Deployed predictor for Paddy Wage rate:
    Primary: Ridge[log] with log_prev_wage feature.
    Fallback: baseline Ridge[log] without log_prev_wage (used if no history for district/irrigation).
    Lookup table: (district, irrigation) -> {last_wage, year_start}.
    """
    def __init__(self, primary_model, fallback_model, lookup_table=None, q_rel_primary=0.1706, q_rel_fallback=0.1963):
        self.primary_model = primary_model
        self.fallback_model = fallback_model
        self.lookup_table = lookup_table or {}
        self.q_rel_primary = float(q_rel_primary)
        self.q_rel_fallback = float(q_rel_fallback)

    def has_history(self, district, irrigation):
        key_tuple = (district, irrigation)
        key_str = f"{district}|{irrigation}"
        return (key_tuple in self.lookup_table) or (key_str in self.lookup_table)

    def get_prev_wage(self, district, irrigation):
        key_tuple = (district, irrigation)
        key_str = f"{district}|{irrigation}"
        if key_tuple in self.lookup_table:
            return float(self.lookup_table[key_tuple]["last_wage"])
        if key_str in self.lookup_table:
            return float(self.lookup_table[key_str]["last_wage"])
        return None

    def get_q_rel(self, district, irrigation):
        return self.q_rel_primary if self.has_history(district, irrigation) else self.q_rel_fallback

    def predict(self, X):
        if isinstance(X, dict):
            X = pd.DataFrame([X])
        elif isinstance(X, pd.Series):
            X = pd.DataFrame([X])

        preds = []
        for _, r in X.iterrows():
            d = r.get("District")
            i = r.get("Irrigation_Type")

            if "log_prev_wage" in r and pd.notna(r["log_prev_wage"]):
                row_df = pd.DataFrame([r])
                p = float(self.primary_model.predict(row_df)[0])
            elif self.has_history(d, i):
                prev_w = self.get_prev_wage(d, i)
                row_dict = dict(r)
                row_dict["log_prev_wage"] = float(np.log(prev_w))
                row_df = pd.DataFrame([row_dict])
                p = float(self.primary_model.predict(row_df)[0])
            else:
                row_df = pd.DataFrame([r])
                p = float(self.fallback_model.predict(row_df)[0])
            preds.append(p)
        return np.array(preds, dtype=float)

    def __getattr__(self, name):
        if name in ("primary_model", "fallback_model", "lookup_table", "q_rel_primary", "q_rel_fallback",
                    "has_history", "get_prev_wage", "get_q_rel", "predict") or name.startswith("__"):
            raise AttributeError(name)
        return getattr(self.primary_model, name)

