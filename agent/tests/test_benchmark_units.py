"""Classifications must compare per-acre amounts at every farm size."""
import importlib
import pytest

benchmark = importlib.import_module('agent.optimizer.benchmark')


@pytest.mark.parametrize('conformal', [True, False])
def test_classification_is_independent_of_acreage(monkeypatch, conformal):
    def predict(**kwargs):
        area = kwargs['area_acres']
        return dict(status='success', crop='Tomato', district='Badulla', season='Maha',
                    irrigation_type='Irrigated', cost_per_acre_lkr=500000,
                    lower_range_lkr=400000 * area, upper_range_lkr=800000 * area)
    monkeypatch.setattr(benchmark, 'predict_cost', predict)
    baseline = benchmark.benchmark_cost('Tomato', 'Badulla', 'Maha', 600000,
                                        area_acres=1, use_conformal=conformal)
    for area in [0.5, 2, 5]:
        result = benchmark.benchmark_cost('Tomato', 'Badulla', 'Maha', 600000,
                                          area_acres=area, use_conformal=conformal)
        assert result['classification'] == baseline['classification']
        assert result['interval_low'] == baseline['interval_low']
        assert result['interval_high'] == baseline['interval_high']
        assert result['typical_cost_per_acre_lkr'] == baseline['typical_cost_per_acre_lkr']
        assert result['interval_total_low_lkr'] == round(result['interval_low'] * area, 2)
        assert result['interval_unit'] == 'LKR/acre'
