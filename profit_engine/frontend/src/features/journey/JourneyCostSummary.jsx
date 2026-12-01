import { useEffect, useState } from 'react';
import { translate as t, useUiLocale } from '../../i18n/locale';
import { useJourneyStore } from './state/journeyStore.js';
import { prepareCalculatorPlan } from '../../services/planHandoff.js';
import { buildCostRequest, predictCost } from '../../api/costApi.js';

const money = value => typeof value === 'number' && Number.isFinite(value)
  ? `LKR ${Math.round(value).toLocaleString('en-LK')}` : '—';

export default function JourneyCostSummary() {
  useUiLocale();
  const journey = useJourneyStore();
  const plan = journey.selectedScenario === 'true_seed'
    ? { error: 'The cost model estimates bulb cultivation, not true seed production. A cost estimate is unavailable for this scenario.' }
    : prepareCalculatorPlan(journey);
  const requestKey = JSON.stringify(plan.error ? { error: plan.error } : buildCostRequest(plan.inputs));
  const [retry, setRetry] = useState(0);
  const [state, setState] = useState({});
  useEffect(() => {
    const request = JSON.parse(requestKey);
    if (request.error) return;
    const controller = new AbortController();
    predictCost(request, { signal: controller.signal }).then(result => {
      if (!controller.signal.aborted) setState({ key: requestKey, result });
    }).catch(error => {
      if (!controller.signal.aborted) setState({ key: requestKey, error: error.message });
    });
    return () => controller.abort();
  }, [requestKey, retry]);
  const current = state.key === requestKey ? state : {};
  const error = plan.error || current.error;
  return <section className="form-section-card" aria-label={t('Cultivation cost estimate')} aria-live="polite">
    <h3>{t('Cultivation cost estimate')}</h3>
    <p>{t(journey.selectedCrop)} · {t(journey.selectedDistrict)} · {t(journey.selectedSeason)} · {t(journey.selectedIrrigation)} · {journey.acreage} {t(journey.acreage === 1 ? 'acre' : 'acres')}</p>
    {error ? <div role="alert"><p>{t(error)}</p><p>{t('Check your crop, district, season and irrigation selections. Estimates are only available for combinations covered by the cost model.')}</p>
      {!plan.error && <button type="button" className="stage-back-btn" onClick={() => { setState({}); setRetry(value => value + 1); }}>{t('Retry')}</button>}</div>
      : current.result ? <dl>
        <dt>{t('Full economic cost')}</dt><dd style={{ fontSize: 24, fontWeight: 700 }}>{money(current.result.total_cost_incl_imputed)}</dd>
        <dt>{t('Out-of-pocket cash cost')}</dt><dd>{money(current.result.total_cost_excl_cash)}</dd>
        <dt>{t('Full economic cost per acre')}</dt><dd>{money(current.result.predicted_cost_incl_imputed_per_acre)}</dd>
      </dl> : <p role="status">{t('Calculating cultivation costs…')}</p>}
    <p className="section-subtext">{t('Uses the same prediction engine as the Cost Estimator. Full economic cost includes family labour and land rent. Nursery bed construction is not priced separately; request a local quote for that work.')}</p>
  </section>;
}
