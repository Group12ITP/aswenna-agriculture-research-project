import React, { useEffect, useState } from 'react';
import { ArrowLeft, ArrowRight, Calculator } from 'lucide-react';
import { translate as t, useUiLocale } from '../../../i18n/locale';
import { predictHarvestSales } from '../../../api/advisoryApi.js';
import { buildCostRequest } from '../../../api/costApi.js';
import { openCalculatorFromJourney, prepareCalculatorPlan, prepareJourneyCostInputs } from '../../../services/planHandoff.js';
import { useJourneyStore } from '../state/journeyStore.js';

const format = value => value.toLocaleString('en-LK', { maximumFractionDigits: 2 });
const money = value => Number.isFinite(value) ? 'Rs. ' + format(value) : t('Unavailable');
const weight = value => Number.isFinite(value) ? format(value) + ' kg' : t('Unavailable');

function referenceYield(reference) {
  if (Number.isFinite(reference?.value) && reference.value > 0) return reference.value;
  if (Number.isFinite(reference?.min) && Number.isFinite(reference?.max)
      && reference.min > 0 && reference.max >= reference.min) {
    return (reference.min + reference.max) / 2;
  }
  return null;
}

export default function Stage10SellProfit({ onNext, onBack, onNavigateTab }) {
  useUiLocale();
  const journey = useJourneyStore();
  const { selectedCrop, selectedDistrict, selectedSeason, selectedIrrigation, acreage, journeyPlan } = journey;
  const [navigationError, setNavigationError] = useState('');
  const [prediction, setPrediction] = useState(null);
  const [attempt, setAttempt] = useState(0);
  const isSeedProduction = journey.selectedScenario === 'true_seed';
  const reference = isSeedProduction ? null : journeyPlan?.doaReferenceYield;
  const yieldPerAcre = referenceYield(reference);
  const harvest = journeyPlan?.harvest;
  const plantYear = Number(journey.plantingDate?.slice(0, 4));
  const area = Number(acreage);
  const plan = prepareJourneyCostInputs(journey);
  const canOpenCalculators = !isSeedProduction && !prepareCalculatorPlan(journey).error;
  let requestError = plan.error;
  if (!Number.isFinite(area) || area <= 0 || area > 10000) {
    requestError = 'Use a field area greater than zero and no more than 10,000 acres.';
  } else if (plantYear && (plantYear < 2014 || plantYear > 2030)) {
    requestError = 'Choose a planting year from 2014 to 2030 to estimate cultivation costs.';
  }
  const requestKey = isSeedProduction || requestError ? null : JSON.stringify({
    ...buildCostRequest(plan.inputs),
    year_start: plantYear || new Date().getFullYear(),
    custom_yield_kg: yieldPerAcre,
    harvest_start: harvest?.expectedStartDate ?? null,
    harvest_end: harvest?.expectedEndDate ?? null,
  });

  useEffect(() => {
    if (!requestKey) return;
    const controller = new AbortController();
    predictHarvestSales(JSON.parse(requestKey), controller.signal).then(data => {
      if (!controller.signal.aborted) setPrediction({ key: requestKey, attempt, data });
    }).catch(error => {
      if (!controller.signal.aborted) setPrediction({ key: requestKey, attempt, error: error.message });
    });
    return () => controller.abort();
  }, [requestKey, attempt]);

  const current = requestKey && prediction?.key === requestKey && prediction.attempt === attempt ? prediction : null;
  const { cost, forecast, sale_price: price, profit } = current?.data || {};
  const loading = requestKey && !current;
  const harvestKg = cost?.total_harvest_kg ?? (yieldPerAcre === null ? null : yieldPerAcre * acreage);
  const open = target => {
    const result = openCalculatorFromJourney(journey, target, onNavigateTab);
    setNavigationError(result.error || '');
  };

  return <div className="stage-page-layout">
    <div className="stage-header-block">
      <div className="stage-badge-pill">{t('Stage 10 of 11 • Sell & Profit')}</div>
      <h1 className="stage-main-title">{t('Plan Your Harvest Sales')}</h1>
      <p className="stage-subtitle">{t(selectedCrop)} · {t(selectedDistrict)} · {acreage} {t(acreage === 1 ? 'acre' : 'acres')} · {t(selectedSeason)} · {t(selectedIrrigation)}</p>
    </div>

    <section className="form-section-card" aria-busy={Boolean(loading)}>
      <h3 className="section-title">{t('Harvest & Selling Budget')}</h3>
      {harvest?.expectedStartDate && <p className="section-subtext">
        {t('Estimated Harvest Window')} <strong>{harvest.expectedStartDate}{harvest.expectedEndDate && harvest.expectedEndDate !== harvest.expectedStartDate ? ' – ' + harvest.expectedEndDate : ''}</strong>
      </p>}
      {yieldPerAcre !== null && <p className="section-subtext">
        {t('Calendar reference yield')} <strong>
          {reference.value ?? (reference.min === reference.max ? reference.min : reference.min + '–' + reference.max)} kg/ac
        </strong>{journeyPlan.sourceYear ? ' · ' + journeyPlan.sourceYear : ''}.
        {reference.min < reference.max && <> {t('The harvest estimate uses the midpoint of the calendar range.')}</>}
      </p>}
      {yieldPerAcre === null && cost && <p className="section-subtext">
        {t('Historical survey yield')} <strong>{format(cost.yield_per_acre_kg)} kg/ac</strong>
      </p>}

      {loading && <p role="status">{t('Calculating harvest sales…')}</p>}
      {isSeedProduction && <p>{t('Seed-production costs are not covered.')}</p>}
      {!isSeedProduction && requestError && <p>{t(requestError)}</p>}
      {current?.error && <div role="alert">
        <p>{t(current.error)}</p>
        <button type="button" className="stage-back-btn" onClick={() => setAttempt(value => value + 1)}>{t('Retry')}</button>
      </div>}

      <div className="journey-budget-kpis" aria-live="polite">
        <div><span>{t('Expected harvest')}</span><strong>{weight(harvestKg)}</strong></div>
        <div><span>{t('Sales income')}</span><strong>{money(profit?.gross_revenue_lkr)}</strong></div>
        <div><span>{t('Cultivation cost')}</span><strong>{money(cost?.total_cost_incl_imputed)}</strong></div>
        <div><span>{t('Estimated profit')}</span><strong>{money(profit?.net_profit_lkr)}</strong></div>
      </div>

      {price?.basis === 'historical_farm_gate' && <p className="section-subtext">
        {t('Historical farm-gate price')} <strong>{money(price.price_lkr_kg)}/kg · {price.reference_year}</strong>.
        {' '}{t('Sales and profit use this survey price as a planning scenario.')}
      </p>}
      {forecast && <p className="section-subtext">
        {t('Retail price forecast')} <strong>{money(forecast.price_lkr_kg)}/kg · {forecast.target_date}</strong>
        {' '}({t(forecast.commodity)}).{' '}
        {t(forecast.matches_harvest_window
          ? 'Sales and profit use this retail benchmark. Local buyer prices may differ.'
          : 'This forecast falls outside the usable harvest period.')}
      </p>}
      {current?.data && !price && <p>{t('No usable forecast or matching historical farm-gate price is available for this plan.')}</p>}
      {profit?.status === 'success' && <>
        <p>{t('Break-even selling price')} <strong>{money(profit.break_even_price_lkr_per_kg)}/kg</strong></p>
        <p className="section-subtext">{t('Profit deducts full cultivation cost, including family labour and owned inputs. Sales assume the full harvest is sold before transport and handling losses.')}</p>
      </>}
    </section>

    {canOpenCalculators && typeof onNavigateTab === 'function' && <section className="form-section-card" style={{ marginTop: 20 }}>
      <h3 className="section-title">{t('Compare with the Calculators')}</h3>
      <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', marginTop: 16 }}>
        <button type="button" className="stage-back-btn" onClick={() => open('cost')}><Calculator size={18} />{t('Open Cost Estimator')}</button>
        <button type="button" className="stage-back-btn" onClick={() => open('calculator')}><Calculator size={18} />{t('Open Profit Calculator')}</button>
      </div>
      {navigationError && <p role="alert">{t(navigationError)}</p>}
    </section>}
    <div className="stage-bottom-action-panel">
      <button type="button" onClick={onBack} className="stage-back-btn"><ArrowLeft size={16} />{t('Back: Harvest Window')}</button>
      <button type="button" onClick={onNext} className="stage-next-btn">{t('Next: Season Roadmap')}<ArrowRight size={18} /></button>
    </div>
  </div>;
}
