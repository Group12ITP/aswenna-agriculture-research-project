import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useEffect, useRef, useState } from 'react';
import { useCostStore } from '../../state/costStore';

export default function CostBenchmark() {
  __useUiLocale();
  const crop = useCostStore(s => s.selectedCrop);
  const district = useCostStore(s => s.selectedDistrict);
  const season = useCostStore(s => s.selectedSeason);
  const irrigation = useCostStore(s => s.selectedIrrigation);
  const acreage = useCostStore(s => s.acreage);
  const [reported, setReported] = useState('');
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);
  const controller = useRef(null);
  useEffect(() => {
    controller.current?.abort();
    setResult(null); setError(''); setLoading(false);
    return () => controller.current?.abort();
  }, [crop, district, season, irrigation, acreage, reported]);

  const submit = async event => {
    event.preventDefault();
    controller.current?.abort();
    const request = new AbortController();
    controller.current = request;
    setLoading(true); setError(''); setResult(null);
    try {
      const response = await fetch('/api/optimizer/benchmark', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: request.signal,
        body: JSON.stringify({ crop, district, season, irrigation_type: irrigation,
          reported_cost: Number(reported), area_acres: acreage,
          reference_year: new Date().getFullYear(), usd_lkr_rate: 310 }),
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.detail?.message || (typeof data.detail === 'string' ? data.detail : 'Please check your cost input and try again.'));
      if (!request.signal.aborted) setResult(data);
    } catch (failure) {
      if (!request.signal.aborted) setError(failure.message);
    } finally {
      if (!request.signal.aborted) setLoading(false);
    }
  };
  const money = value => Number(value).toLocaleString(undefined, { maximumFractionDigits: 0 });
  return (
    <section className="standalone-view-card" aria-labelledby="benchmark-heading">
      <h3 id="benchmark-heading">{__uiTranslate("Compare Your Cultivation Cost")}</h3>
      <p>{__uiTranslate("Compare full economic cost per acre, including family labour and owned land at estimated value. A cash-only budget is a different measure.")}</p>
      <p>{__uiTranslate("This optimizer benchmark uses the base planning model and its research calibration. Custom yield and acreage economies used in the estimator are separate scenario assumptions.")}</p>
      <form onSubmit={submit} style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'end', gap: 12, marginTop: 16 }}>
        <label style={{ display: 'grid', gap: 6 }}>{__uiTranslate(" Reported economic cost (LKR/acre) ")}<input type="number" min="0.01" step="0.01" required value={reported}
            onChange={event => setReported(event.target.value)} />
        </label>
        <button type="submit" className="cost-btn-step-next" disabled={loading}>
          {__uiTranslate(loading ? 'Comparing…' : 'Compare Cost')}
        </button>
      </form>
      {__uiTranslate(error && <p role="alert">{__uiTranslate(error)}</p>)}
      {__uiTranslate(result && <div role="status" style={{ marginTop: 20 }}>
        <h4>{__uiTranslate("Your reported cost is ")}{__uiTranslate(result.classification)}{__uiTranslate(" the benchmark range")}</h4>
        <p>{__uiTranslate("Model estimate: LKR ")}{__uiTranslate(money(result.predicted_cost_per_acre_lkr))}{__uiTranslate("/acre.")}</p>
        <p>{__uiTranslate("Typical cost estimate: LKR ")}{__uiTranslate(money(result.typical_cost_per_acre_lkr))}{__uiTranslate("/acre.")}</p>
        <p>{__uiTranslate("80% benchmark interval: LKR ")}{__uiTranslate(money(result.interval_low))}{__uiTranslate("–")}{__uiTranslate(money(result.interval_high))}{__uiTranslate("/acre.")}</p>
        <p>{__uiTranslate("For ")}{__uiTranslate(acreage)}{__uiTranslate(" acres, interval total: LKR ")}{__uiTranslate(money(result.interval_total_low_lkr))}{__uiTranslate("–")}{__uiTranslate(money(result.interval_total_high_lkr))}{__uiTranslate(".")}</p>
        <p>{__uiTranslate(result.advice)}</p>
        <p>{__uiTranslate(result.cost_reading_note)}</p>
        <p>{__uiTranslate(result.interval_coverage_note)}</p>
      </div>)}
    </section>
  );
}
