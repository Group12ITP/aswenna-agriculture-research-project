import { translate as t, useUiLocale } from '../../../i18n/locale';
import React, { useState, useEffect } from 'react';
import { Droplets, ArrowRight, ArrowLeft, CloudRain } from 'lucide-react';
import { useJourneyStore } from '../state/journeyStore.js';
import { calendarWaterGuidance, calculateWaterBudget } from '../../../services/journeyCalendarView.js';
import PersistentField from '../three/PersistentField.jsx';

const weatherLabel = code => ({ rain: 'Rain', 'sun-rain': 'Sun and rain', sun: 'Sunny', thunder: 'Thunderstorms', 'sun-cloud': 'Sun and cloud', 'moderate-rain': 'Moderate rain' }[code] || code || 'Not recorded');
const amount = value => Math.round(value).toLocaleString('en-LK');
export default function Stage07WaterWeather({ onNext, onBack }) {
  useUiLocale();
  const journey = useJourneyStore();
  const { selectedCrop, selectedDistrict, selectedZone, acreage, calendarData, selectedScenario } = journey;
  const profile = [selectedCrop,selectedDistrict,selectedScenario,journey.selectedSeason,journey.selectedIrrigation].join('|');
  const values = journey.waterBudgetDraft?.profile === profile ? journey.waterBudgetDraft.values : { depthMm:'', effectiveRainMm:'0', efficiencyPct:'100' };
  const update = (key,value) => useJourneyStore.setState({waterBudgetDraft:{profile,values:{...values,[key]:value}}});
  const [watering,setWatering] = useState(false);
  useEffect(() => {
    if (!watering) return;
    const timer = setTimeout(() => setWatering(false), 3000);
    return () => clearTimeout(timer);
  }, [watering]);
  const guidance = calendarWaterGuidance(calendarData, selectedScenario);
  const budget = calculateWaterBudget({acreage,...values});
  const risk = calendarData?.risk_advice || {};
  return <div className="stage-page-layout">
    <div className="stage-header-block"><div className="stage-badge-pill">{t('Stage 7 of 11 • Water & Weather Management')}</div><h1 className="stage-main-title">{t('Water & Weather for ')}{t(selectedCrop)}</h1><p className="stage-subtitle">{t(selectedDistrict)} · {t(selectedZone)} · {acreage} {t(acreage===1?'acre':'acres')}</p></div>
    <div className="stage-two-col-grid"><div className="stage-controls-col">
      <section className="form-section-card"><div className="section-card-header"><Droplets size={18}/><div><h3 className="section-title">{t('Calendar Water Guidance')}</h3><p className="section-subtext">{t('Selected crop and cultivation scenario')}</p></div></div>
        {guidance.length ? guidance.map((op,i)=><div className="water-interval-card" key={i}><div><strong>{t(op.label)}</strong><p>{t(op.details)}</p></div></div>) : <p>{t('The selected calendar does not specify an irrigation interval. Use the moisture and weather guidance below to plan with your extension officer.')}</p>}
        {['drought','flood'].map(key=>(risk[key]||[]).length>0 && <div key={key} style={{marginTop:16}}><h4>{t(key==='drought'?'Dry conditions':'Heavy rain and drainage')}</h4><ul style={{paddingLeft:20,marginTop:8}}>{risk[key].map((advice,i)=><li key={i}>{t(advice)}</li>)}</ul></div>)}
      </section>
      <section className="form-section-card"><div className="section-card-header"><Droplets size={18}/><div><h3 className="section-title">{t('Weekly Water Budget')} ({acreage} {t(acreage===1?'Acre':'Acres')})</h3><p className="section-subtext">{t('Calculate volume from a weekly depth you choose for this field.')}</p></div></div>
        <div className="journey-value-grid">
          <label>{t('Planned weekly depth (mm)')}<input type="number" min="0" step="any" aria-label={t('Planned weekly depth (mm)')} value={values.depthMm} onChange={e=>update('depthMm',e.target.value)} placeholder={t('Enter field plan')}/></label>
          <label>{t('Effective rainfall (mm/week)')}<input type="number" min="0" step="any" value={values.effectiveRainMm} onChange={e=>update('effectiveRainMm',e.target.value)}/></label>
          <label>{t('Application efficiency (%)')}<input type="number" min="1" max="100" step="any" value={values.efficiencyPct} onChange={e=>update('efficiencyPct',e.target.value)}/></label>
        </div>
        <p className="section-subtext" style={{marginTop:12}}>{t('No rainfall credit and 100% efficiency are initial calculation settings. Adjust them for your field; this is a volume calculator, not an irrigation recommendation.')}</p>
        {budget ? <div className="water-stats-grid" style={{marginTop:16}}>
          <div className="water-stat-box"><span className="water-stat-val">{Number(budget.netDepthMm.toFixed(2))} mm</span><span className="water-stat-lbl">{t('Net weekly depth')}</span></div>
          <div className="water-stat-box"><span className="water-stat-val">{amount(budget.appliedLitres)} L</span><span className="water-stat-lbl">{t('Weekly water to apply')}</span></div>
          <div className="water-stat-box"><span className="water-stat-val">{(budget.appliedLitres/1000).toFixed(1)} m³</span><span className="water-stat-lbl">{t('Weekly volume')}</span></div>
        </div> : <p role="status" style={{marginTop:16}}>{t('Enter a nonnegative weekly depth, rainfall and an efficiency between 1 and 100% to calculate water volume.')}</p>}
      </section>
      <section className="form-section-card"><div className="section-card-header"><CloudRain size={18}/><div><h3 className="section-title">{t('Seasonal Weather Pattern')}</h3><p className="section-subtext">{t('Historical calendar symbols — first and second half of each month, not a weather forecast.')}</p></div></div><div style={{overflowX:'auto'}}><table className="journey-values-table"><thead><tr><th>{t('Month')}</th><th>{t('First half')}</th><th>{t('Second half')}</th></tr></thead><tbody>{(calendarData?.weather_by_month||[]).map(month=><tr key={month.month}><td>{t(month.month_name)}</td><td>{t(weatherLabel(month.h1))}</td><td>{t(weatherLabel(month.h2))}</td></tr>)}</tbody></table></div></section>
    </div><div className="stage-field-col"><div className="sticky-field-wrapper"><div className="field-panel-header"><span>{t('Live 3D Agronomic Plot')}</span><button className="apply-fertilizer-btn" type="button" disabled={watering} onClick={()=>setWatering(true)}>{t(watering?'Watering Field...':'Simulate Irrigation')}</button></div><PersistentField crop={selectedCrop} stage={7} daysSincePlanting={45} tilth={selectedCrop==='Paddy'?'flooded':'furrows'} isWatering={watering} onWateringComplete={()=>setWatering(false)}/></div></div></div>
    <div className="stage-bottom-action-panel"><button type="button" onClick={onBack} className="stage-back-btn"><ArrowLeft size={16}/>{t('Back: Feed Crop')}</button><button type="button" onClick={onNext} className="stage-next-btn">{t('Next: Protect Crop')}<ArrowRight size={18}/></button></div>
  </div>;
}
