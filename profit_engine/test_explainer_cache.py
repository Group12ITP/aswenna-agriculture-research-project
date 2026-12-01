from concurrent.futures import ThreadPoolExecutor, TimeoutError
import importlib
from pathlib import Path
import sys
from threading import Event
from types import SimpleNamespace

import pandas as pd
import pytest


def test_concurrent_explainer_initialization_publishes_complete_cache(monkeypatch):
    monkeypatch.syspath_prepend(str(Path(__file__).resolve().parents[1] / 'COC folder'))
    module = importlib.import_module('predict_with_intervals')
    monkeypatch.setattr(module, '_CACHED_EXPLAINER', None)
    monkeypatch.setattr(module, '_CACHED_FEAT_NAMES', None)
    monkeypatch.setattr(module, 'HAS_SHAP', False)
    monkeypatch.setattr(module, 'FEATURES', ['x'])
    monkeypatch.setattr(module, 'get_model', lambda: SimpleNamespace(
        regressor_=SimpleNamespace(named_steps={'regressor': object()})))
    monkeypatch.setattr(module.pd, 'read_csv', lambda *args, **kwargs: pd.DataFrame(
        {'x': [1], 'Total_Cost_Incl_Imputed': [100]}))
    monkeypatch.setattr(module, 'build_preprocessor', lambda *args, **kwargs: object())
    building = Event()
    release = Event()
    def feature_names(*args):
        building.set()
        assert release.wait(5)
        return ['x']
    monkeypatch.setattr(module, 'get_feature_names', feature_names)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(module.get_explainer)
        assert building.wait(5)
        second = pool.submit(module.get_explainer)
        try:
            with pytest.raises(TimeoutError):
                second.result(timeout=0.1)
        finally:
            release.set()
        assert first.result() == ('FALLBACK', ['x'])
        assert second.result() == ('FALLBACK', ['x'])
