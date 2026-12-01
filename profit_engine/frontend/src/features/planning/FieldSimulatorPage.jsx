import { useEffect, useState } from 'react';
import { ArrowLeft, ArrowRight, Box, Layers3, Map, Sprout } from 'lucide-react';
import { predictHarvestSales, simulateField } from '../../api/advisoryApi';
import { translate as t, useUiLocale } from '../../i18n/locale';
import { buildJourneyPlan, weekToDate } from '../../services/journeyPlanner';
import { resolveZone } from '../../services/zoneResolver';
import { fieldGeoJSON, readFieldGeoJSON } from '../fieldSize/fieldGeometry';
import { useJourneyStore } from '../../hooks/useJourney';
import { layoutPlots } from './fieldLayout';
import PlanningMap, { plotColors } from './PlanningMap';
import FieldModel from './FieldModel';
import PlanningSteps from './PlanningSteps';
import './planning.css';

const demoField = fieldGeoJSON([[6.902, 81.055], [6.902, 81.05558], [6.902565, 81.05558], [6.902565, 81.055]], 'Badulla demo field');
const number = value => value.toLocaleString('en-LK', { maximumFractionDigits: 2 });
const money = value => value == null ? '—' : 'Rs. ' + number(value);
const total = (rows, key) => rows.reduce((sum, row) => sum + row[key], 0);
const initial = { crop: 'Potato', district: 'Badulla', season: 'Maha', water: 'Irrigated', zone: 'intermediate',
  date: new Date().toISOString().slice(0, 10), budget: '' };

function calendarWindow(crop, settings, acreage) {
  const { candidates } = resolveZone(crop, settings.district, settings.water.toLowerCase());
  const matches = candidates.filter(row => row.zones.includes(settings.zone));
  if (matches.length !== 1) return null;
  const calendarData = matches[0].calendarData;
  const candidatesForSeason = calendarData.scenarios.filter(scenario =>
    scenario.scenario === 'main' && scenario.season_windows?.some(window =>
      window.season.toLowerCase() === settings.season.toLowerCase()));
  const selected = candidatesForSeason.length === 1 ? candidatesForSeason[0] : null;
  const scoped = selected ? { ...calendarData, scenarios: [selected] } : calendarData;
  if (!selected && scoped.scenarios.filter(scenario => scenario.scenario === 'main').length > 1) return null;
  const calendar = buildJourneyPlan({ calendarData: scoped, acreage,
    season: settings.season, plantingDate: settings.date });
  const harvest = calendar.harvest;
  if (harvest?.expectedStartDate >= settings.date && harvest.expectedEndDate >= harvest.expectedStartDate
      && (!harvest.isTypicalWindow || calendar.operations.some(op =>
        /harvest/i.test(op.key + ' ' + op.label) && op.parsedWindows?.some(window => window.season.toLowerCase() === settings.season.toLowerCase())))) return harvest;
  const grid = (selected ?? scoped.scenarios.find(scenario => scenario.scenario === 'main'))?.operations
    ?.find(op => op.key === 'harvesting' && op.original_grid_position?.season?.toLowerCase() === settings.season.toLowerCase())
    ?.original_grid_position;
  if (!grid) return null;
  const month = grid.month;
  const weeks = (settings.season === 'Yala' ? grid.yala_weeks : grid.weeks)?.filter(week => week >= 1 && week <= 4);
  if (!(month >= 1 && month <= 12) || !weeks?.length) return null;
  const [plantYear, plantMonth] = settings.date.split('-').map(Number);
  const year = plantYear + Number(settings.season === 'Maha' && plantMonth >= 8 && month < 6);
  const expectedStartDate = weekToDate(year, month, Math.min(...weeks));
  const expectedEndDate = weekToDate(year, month, Math.max(...weeks));
  return expectedStartDate >= settings.date ? { expectedStartDate, expectedEndDate } : null;
}

async function pricePlots(plots, settings, common, signal) {
  return Promise.all(plots.map(async plot => {
    const window = calendarWindow(plot.crop, settings, plot.area_acres);
    const payload = { ...common, crop: plot.crop, acreage: plot.area_acres,
      harvest_start: window?.expectedStartDate, harvest_end: window?.expectedEndDate };
    try {
      const sales = await predictHarvestSales(payload, signal);
      return { ...plot, window, sales };
    } catch (error) {
      if (signal.aborted) throw error;
      return { ...plot, window, sales: null };
    }
  }));
}

function PlanCard({ name, rows, drop, budget, selected, onSelect, unplanted }) {
  const cash = total(rows, 'cash_cost_lkr');
  const cost = total(rows, 'economic_cost_lkr');
  const sales = rows.every(plot => plot.sales?.profit?.status === 'success')
    ? rows.reduce((sum, plot) => sum + plot.sales.profit.gross_revenue_lkr, 0) : null;
  return <article className="planning-card">
    <div className="planning-actions"><h3>{t(name)}</h3><button type="button" aria-pressed={selected} onClick={onSelect}>{t('Show in field view')}</button></div>
    <dl className="planning-summary">
      <div><dt>{t('Cash needed before harvest')}</dt><dd>{money(cash)}</dd></div>
      <div><dt>{t('Expected margin')}</dt><dd>{money(sales == null ? null : sales - cost)}</dd></div>
      <div><dt>{t('Margin after price drop')}</dt><dd>{money(sales == null ? null : sales * (1 - drop / 100) - cost)}</dd></div>
    </dl>
    <p>{cash <= budget ? t('Within the cash budget') : t('Above the cash budget')} · {money(Math.abs(budget - cash))}</p>
    {unplanted > 0 && <p>{t('Land left unplanted')} · {number(unplanted)} {t('acres')}</p>}
    <ul className="planning-plot-list">{rows.map((plot, index) => {
      const price = plot.sales?.sale_price;
      return <li key={plot.crop}>
        <span className="planning-swatch" style={{ background: plotColors[index] }} />
        <strong>{t(plot.crop)}</strong> · {number(plot.area_acres)} {t('acres')}
        <p>{plot.window ? <>
          {t('Calendar harvest reference')} · {plot.window.expectedStartDate}
          {plot.window.expectedEndDate !== plot.window.expectedStartDate && ' – ' + plot.window.expectedEndDate}
        </> : t('Calendar harvest dates unavailable')}</p>
        {plot.sales?.cost && <p>{number(plot.sales.cost.total_harvest_kg)} kg {t('at survey yield')} · {money(plot.economic_cost_lkr)} {t('full cultivation cost')}</p>}
        <p>{price ? <>
          {money(price.price_lkr_kg)}/kg · {price.basis === 'historical_farm_gate'
            ? <>{t('Historical farm-gate price')} · {price.reference_year}</>
            : <>{t('Retail forecast proxy')} · {plot.sales.forecast.target_date}</>}
        </> : t('Selling price unavailable')}</p>
      </li>;
    })}</ul>
  </article>;
}

export default function FieldSimulatorPage({ field, metadata, onNavigate }) {
  useUiLocale();
  const [boundary, setBoundary] = useState(field);
  const [form, setForm] = useState(() => {
    if (!field) return initial;
    const journey = useJourneyStore.getState();
    return { ...initial, crop: journey.selectedCrop, district: journey.selectedDistrict,
      season: journey.selectedSeason === 'yala' ? 'Yala' : 'Maha',
      water: (journey.selectedIrrigation || 'unspecified').replace(/^./, letter => letter.toUpperCase()),
      zone: journey.selectedZone, date: journey.plantingDate || initial.date };
  });
  const [prediction, setPrediction] = useState(null);
  const [run, setRun] = useState(null);
  const [error, setError] = useState('');
  const [mapPlan, setMapPlan] = useState('original');
  const [drop, setDrop] = useState(20);
  const [reference, setReference] = useState('5000');
  const [step, setStep] = useState(0);
  const [view, setView] = useState('model');
  const busy = Boolean(run && !prediction && !error);
  const results = prediction?.plans;
  const crops = metadata?.all_cost_crops ?? ['Potato'];
  const districts = metadata?.crop_districts_map?.[form.crop] ?? ['Badulla'];

  useEffect(() => {
    if (!run) return;
    const controller = new AbortController();
    async function compare() {
      const { settings, acreage } = run;
      const common = { district: settings.district, season: settings.season, irrigation_type: settings.water,
        year_start: Number(settings.date.slice(0, 4)), usd_lkr_rate: 310 };
      try {
        const base = await simulateField({ ...common, crop: settings.crop, acreage,
          cash_budget_lkr: settings.budget ? Number(settings.budget) : null }, controller.signal);
        const [original, split] = await Promise.all([
          pricePlots(base.original, settings, common, controller.signal),
          base.split && pricePlots(base.split, settings, common, controller.signal),
        ]);
        if (!controller.signal.aborted) {
          setPrediction({ budget: base.cash_budget_lkr, plans: { original, split },
            unplanted: base.unplanted_area_acres, minimumBudget: base.minimum_full_split_budget_lkr,
            eligibleCrops: base.eligible_crops, referenceYears: base.reference_years,
            layouts: { original: layoutPlots(run.boundary, original), split: split && layoutPlots(run.boundary, split) } });
          setMapPlan(split ? 'split' : 'original');
          setStep(current => current === 1 ? 2 : current);
        }
      } catch (failure) {
        if (!controller.signal.aborted) setError(failure.message);
      }
    }
    void compare();
    return () => controller.abort();
  }, [run]);

  function clearPrediction() {
    setRun(null);
    setPrediction(null);
    setError('');
    setMapPlan('original');
  }
  function change(key, value) {
    clearPrediction();
    setForm(previous => ({ ...previous, [key]: value, ...(key === 'crop'
      ? { district: metadata?.crop_districts_map?.[value]?.[0] ?? 'Badulla' } : {}) }));
  }
  function useField(value) {
    clearPrediction();
    setBoundary(value);
  }
  async function importField(event) {
    const file = event.target.files[0];
    event.target.value = '';
    if (!file) return;
    try {
      if (file.size > 250000) throw new Error('Choose a GeoJSON file smaller than 250 KB.');
      const imported = readFieldGeoJSON(JSON.parse(await file.text()));
      useField(fieldGeoJSON(imported.points, imported.name));
    } catch (failure) {
      setError(failure.message);
    }
  }
  const acreage = boundary?.properties.area_acres;
  const ratio = Number(reference) > 0 ? boundary?.properties.area_m2 / Number(reference) : null;
  const visiblePlots = step === 2 ? prediction?.layouts[mapPlan] : undefined;
  const choices = (label, key, values) => <label>{t(label)}
    <select value={form[key]} onChange={event => change(key, event.target.value)}>
      {[...new Set([form[key], ...values])].map(value => <option key={value} value={value}>{t(value)}</option>)}
    </select>
  </label>;
  return <div className="planning-page">
    <header className="planning-hero"><div><div className="planning-hero-icon"><Sprout size={25} /></div><h1>{t('Field Simulator')}</h1>
      <p>{t('See how a crop split or a price drop changes the plan for your field.')}</p></div>
      <button type="button" onClick={() => {
        useField(demoField);
        setForm(initial);
        setStep(1);
        setRun({ settings: initial, acreage: demoField.properties.area_acres, boundary: demoField });
      }}>{t('Load Badulla demo')}</button>
    </header>
    <PlanningSteps steps={['Field and scale', 'Crop and budget', 'Compare plans']} current={step}
      onStep={setStep} canVisit={index => index === 0 || (index === 1 && boundary) || (index === 2 && results)} />
    <div className="planning-stage" key={step}>
      {step !== 1 && <section className="planning-card planning-field-card">
        <div className="planning-card-heading"><h2>{t('Field layout')}</h2>
          {step === 0 && <div className="planning-actions planning-field-source">
            <button type="button" onClick={() => onNavigate('field-size')}><Map size={16} />{t('Find My Field Size')}</button>
            <label>{t('Import boundary')}<input type="file" accept=".geojson,.json" onChange={importField} /></label>
          </div>}
          {boundary && <div className="planning-actions planning-switch">
            <button type="button" aria-pressed={view === 'model'} onClick={() => setView('model')}><Box size={17} />{t('3D field')}</button>
            <button type="button" aria-pressed={view === 'map'} onClick={() => setView('map')}><Map size={17} />{t('Map view')}</button>
          </div>}
        </div>
        {boundary ? <>
          <p><strong>{boundary.properties.name}</strong> · {number(acreage)} {t('acres')} · {number(boundary.properties.area_m2)} m²</p>
          {step === 2 && results?.split && <div className="planning-actions planning-view-switch">
            <button type="button" aria-pressed={mapPlan === 'original'} onClick={() => setMapPlan('original')}>{t('Single crop')}</button>
            <button type="button" aria-pressed={mapPlan === 'split'} onClick={() => setMapPlan('split')}>{t('Two-crop split')}</button>
          </div>}
          {view === 'model' ? <FieldModel field={boundary} plots={visiblePlots} crop={form.crop} referenceArea={Number(reference)}
            scaleShape={Number(reference) === 5000 ? 'playing' : 'square'} />
            : <PlanningMap boundary={boundary} plots={visiblePlots} label={t('Mapped crop allocation')} />}
          {step === 2 && results?.[mapPlan] && <div className="planning-actions planning-note">
            {results[mapPlan].map((plot, index) => <span key={plot.crop}>
              <span className="planning-swatch" style={{ background: plotColors[index] }} />
              {t(plot.crop)} · {number(100 * plot.area_acres / acreage)}%
            </span>)}
            {mapPlan === 'split' && prediction.unplanted > 0 && <span>{t('Land left unplanted')} · {number(100 * prediction.unplanted / acreage)}%</span>}
          </div>}
          <p className="planning-note">{t('Map splits show area shares. Check access, slope and irrigation before marking plots on the ground.')}</p>
        </> : <>
          <p><strong>{t('Example field')}</strong> · {t('Use a finished outline from the map tool, import GeoJSON, or load the demo.')}</p>
          <FieldModel field={demoField} crop={initial.crop} referenceArea={5000} scaleShape="playing" example />
        </>}
        {boundary && <>
          <div className="planning-form"><label>{t('Familiar reference area (m²)')}
            <input type="number" min="1" value={reference} onChange={event => setReference(event.target.value)} /></label></div>
          <div className="planning-actions">
            <button type="button" aria-pressed={Number(reference) === 5000} onClick={() => setReference('5000')}>{t('Playing field')} · 5,000 m²</button>
            <button type="button" aria-pressed={Number(reference) === 1000} onClick={() => setReference('1000')}>{t('Example plot')} · 1,000 m²</button>
          </div>
          {Number.isFinite(ratio) && ratio > 0 && <p><strong>{t('Reference to field')} ≈ {ratio < 0.01 ? '1 : <0.01' : '1 : ' + number(ratio)}</strong>
            {ratio >= 0.01 && <> · {number(ratio)}× {t('the reference area')}</>}
            {' · '}{t('Default reference is a 100 × 50 m playing field. Enter the area of a place you know to compare it.')}</p>}
        </>}
        {step === 0 && <div className="planning-stage-footer">
          {error && <p className="planning-alert" role="alert">{t(error)}</p>}
          <button type="button" data-primary disabled={!boundary} onClick={() => setStep(1)}>{t('Continue to crop and budget')}<ArrowRight size={18} /></button>
        </div>}
      </section>}
      {step === 1 && <section className="planning-card"><h2>{t('Plan assumptions')}</h2>
        <p><Layers3 size={16} aria-hidden="true" /> {boundary?.properties.name} · {number(acreage)} {t('acres')}</p>
        <form onSubmit={event => {
          event.preventDefault();
          if (!boundary || busy) return;
          clearPrediction();
          setRun({ settings: form, acreage, boundary });
        }}>
          <div className="planning-form">
            {choices('Main crop', 'crop', crops)}
            {choices('District', 'district', districts)}
            {choices('Season', 'season', ['Maha', 'Yala'])}
            {choices('Irrigation', 'water', ['Irrigated', 'Rainfed', 'Unspecified'])}
            {choices('Agro-ecological zone', 'zone', ['dry', 'intermediate', 'wet'])}
            <label>{t('Planting date')}<input type="date" required min="2014-01-01" max="2030-12-31" value={form.date} onChange={event => change('date', event.target.value)} /></label>
            <label>{t('Cash budget (LKR)')}<input type="number" min="1" max="10000000000" placeholder={t('Use main crop estimate')} value={form.budget} onChange={event => change('budget', event.target.value)} /></label>
          </div>
          <div className="planning-stage-footer">
            <button type="button" onClick={() => setStep(0)}><ArrowLeft size={17} />{t('Back to field')}</button>
            <button type="submit" data-primary disabled={!boundary || busy}>{t(busy ? 'Comparing plans…' : 'Compare crop plans')}<ArrowRight size={17} /></button>
          </div>
        </form>
        {busy && <div className="planning-loading" role="status"><span />{t('Estimating crop costs and checking selling prices')}</div>}
        <p>{t('Cash needed assumes all cultivation spending is paid before the first sale. Margins use full cultivation cost and exclude transport and handling losses.')}</p>
        {error && <p className="planning-alert" role="alert">{t(error)}</p>}
      </section>}
    {step === 2 && results && <>
      <section className="planning-card"><label>{t('Test a selling price drop')} · {drop}%
        <input type="range" min="0" max="60" value={drop} onChange={event => setDrop(Number(event.target.value))} /></label>
        <p>{t('Cash budget')} · {money(prediction.budget)}. {t('The split comes from historical survey margins. The price slider stress-tests the same plans.')}</p>
      </section>
      <div className="planning-cards" aria-live="polite">
        <PlanCard name="Single crop" rows={results.original} drop={drop} budget={prediction.budget} selected={mapPlan === 'original'} onSelect={() => setMapPlan('original')} />
        <div>
          {results.split ? <PlanCard name={prediction.unplanted > 0 ? 'Partial two-crop split' : 'Two-crop split'}
            rows={results.split} drop={drop} budget={prediction.budget} unplanted={prediction.unplanted}
            selected={mapPlan === 'split'} onSelect={() => setMapPlan('split')} />
            : <article className="planning-card"><h3>{t('Two-crop split')}</h3>
              <p>{t(prediction.eligibleCrops?.length < 2
                ? 'Fewer than two crops have comparable survey records for this district, season and irrigation.'
                : 'The cash budget is too low for even the smallest two-crop split.')}</p>
              {prediction.eligibleCrops?.length > 0 && <p>{t('Crops with comparable records')} · {prediction.eligibleCrops.map(t).join(', ')}</p>}
              {prediction.referenceYears && <p>{t('Survey years')} · {prediction.referenceYears.join(', ')}</p>}
            </article>}
          {prediction.minimumBudget != null && <p className="planning-alert">{t('Estimated cash needed for the cheapest full-field split')} · {money(prediction.minimumBudget)}</p>}
        </div>
      </div>
    </>}
    </div>
  </div>;
}
