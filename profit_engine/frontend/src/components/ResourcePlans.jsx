import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../i18n/locale';
import React from 'react';
import { translateIn } from '../i18n/locale';
import { Sprout } from 'lucide-react';

const money = value => `Rs ${Number(value).toLocaleString('en-LK', { minimumFractionDigits: 2, maximumFractionDigits: 2 })}`;
const colors = ['#86f4ce', '#83ccef', '#d5bcff'];

export default function ResourcePlans({ data, language = 'en', cropLabels = {} }) {
  __useUiLocale();
  const __uiTranslate = value => translateIn(value, language);
  if (!data?.plans || !Object.keys(data.plans).length) return null;
  const plans = Object.values(data.plans);
  const highest = Math.max(...plans.map(plan => plan.historical_margin_reference_lkr));
  const baseline = data.baseline?.status === 'success' ? data.baseline : null;
  const t = (en, si) => language === 'si' ? si : en;
  const cropName = crop => language === 'si' ? cropLabels?.[crop] || crop : crop;
  const acres = value => language === 'si' ? `අක්කර ${value}` : `${value} acres`;
  const amount = value => language === 'si' ? money(value).replace('Rs', 'රු') : money(value);
  return <div className="resource-plans">
    {__uiTranslate(baseline && <div className="resource-baseline"><span>{__uiTranslate(t('YOUR ORIGINAL', 'ඔබේ මුල්'))} {__uiTranslate(cropName(baseline.crop))} {__uiTranslate(t('PLAN', 'සැලසුම'))}</span><strong>{__uiTranslate(amount(baseline.predicted_cost.cash_cost_lkr))} {__uiTranslate(t('cash', 'මුදලින්'))}</strong><small>{__uiTranslate(acres(baseline.area_acres))}{__uiTranslate(" · ")}{__uiTranslate(amount(baseline.predicted_cost.economic_cost_lkr))} {__uiTranslate(t('including own resources', 'තමන් සතු සම්පත්ද ඇතුළත්ව'))}</small>{__uiTranslate(data.baseline_historical_margin_reference_lkr != null && <small>{__uiTranslate(t('Historical margin reference', 'පසුගිය ආන්තික යොමුව'))}{__uiTranslate(": ")}{__uiTranslate(amount(data.baseline_historical_margin_reference_lkr))}</small>)}</div>)}
    {__uiTranslate(plans.map(plan => <section className="resource-plan" key={plan.crop_count} aria-label={__uiTranslate(`${plan.crop_count}-crop land plan`)}>
      <header><span><Sprout size={16} />{__uiTranslate(plan.crop_count === 1 ? t('Single-crop option', 'එක් බෝග විකල්පයක්') : t(`${plan.crop_count}-crop plot split`, `බෝග ${plan.crop_count} කට ඉඩම බෙදීම`))}</span>{__uiTranslate(plan.historical_margin_reference_lkr === highest && <small>{__uiTranslate(t('Highest historical reference', 'වැඩිම පසුගිය යොමුව'))}</small>)}</header>
      <div className="resource-land-bar" aria-hidden="true">{__uiTranslate(plan.plots.map((plot, i) => <span key={plot.crop} style={{ width: `${plot.area_acres / data.area_acres * 100}%`, background: colors[i] }} />))}</div>
      <ul className="resource-plots">{__uiTranslate(plan.plots.map((plot, i) => <li key={plot.crop}><i style={{ background: colors[i] }} aria-hidden="true" /><strong>{__uiTranslate(cropName(plot.crop))}</strong><span>{__uiTranslate(acres(Number(plot.area_acres.toFixed(4))))}</span></li>))}</ul>
      <dl className="resource-metrics"><div><dt>{__uiTranslate(t('Estimated cash cost', 'ඇස්තමේන්තු මුදල් වියදම'))}</dt><dd>{__uiTranslate(amount(plan.cash_cost_lkr))}</dd></div><div><dt>{__uiTranslate(t('Historical margin reference', 'පසුගිය ආන්තික යොමුව'))}</dt><dd>{__uiTranslate(amount(plan.historical_margin_reference_lkr))}</dd></div><div><dt>{__uiTranslate(t('Full economic cost', 'මුළු ආර්ථික වියදම'))}</dt><dd>{__uiTranslate(amount(plan.economic_cost_lkr))}</dd></div><div><dt>{__uiTranslate(t(`Budget left (${data.budget_basis})`, `ඉතිරි අයවැය (${data.budget_basis === 'cash' ? 'මුදල්' : 'ආර්ථික'})`))}</dt><dd>{__uiTranslate(amount(plan.budget_remaining_lkr))}</dd></div></dl>
      {__uiTranslate(plan.unplanted_area_acres > 0 && <p className="resource-idle">{__uiTranslate(t(`${plan.unplanted_area_acres} acres remain unplanted in this option.`, `මෙම විකල්පයේ වගා නොකරන ඉඩම අක්කර ${plan.unplanted_area_acres}.`))}</p>)}
    </section>))}
    <p className="resource-caveat">{__uiTranslate(t(`Historical references are scaled survey margins, not predicted profit from these crop combinations. Based on ${data.reference_window_years?.join(' and ')} annual records; the mixed plans have not been field validated.`, `${data.reference_window_years?.join(' සහ ')} වාර්ෂික සමීක්ෂණ මත පරිමාණය කළ ආන්තික යොමු පමණි. මෙම බෝග එකතුවල අනාගත ලාභය නොවේ. මිශ්‍ර සැලසුම් ක්ෂේත්‍රයේ වලංගු කර නැත.`))}</p>
  </div>;
}
