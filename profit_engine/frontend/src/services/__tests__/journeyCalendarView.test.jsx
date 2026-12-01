import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { getCalendar, getAllCalendars } from '../calendarLoader.js';
import { getJourneyPlantingDetails } from '../journeyPlanting.js';
import { buildJourneyPlan } from '../journeyPlanner.js';
import { calendarPests, pestCategory, calculateWaterBudget, calculateJourneyBudget } from '../journeyCalendarView.js';
import { useJourneyStore } from '../../hooks/useJourney.js';
import Prepare from '../../features/journey/stages/Stage04PrepareLand.jsx';
import Plant from '../../features/journey/stages/Stage05Plant.jsx';
import Water from '../../features/journey/stages/Stage07WaterWeather.jsx';
import Protect from '../../features/journey/stages/Stage08Protect.jsx';
import Sell from '../../features/journey/stages/Stage10SellProfit.jsx';
vi.mock('../../features/journey/state/journeyStore.js', async () => {
  const actual = await import('../../hooks/useJourney.js');
  return { useJourneyStore: selector => selector ? selector(actual.useJourneyStore.getState()) : actual.useJourneyStore.getState() };
});
vi.mock('../../features/journey/three/PersistentField.jsx',()=>({default:()=>null}));
const calendar = getCalendar('green-gram','dry');
beforeEach(()=>{
  useJourneyStore.setState({selectedCrop:'Green Gram',selectedDistrict:'Anuradhapura',selectedZone:'dry',selectedIrrigation:'irrigated',selectedScenario:'main',selectedSeason:'maha',acreage:1,selectedVarietyId:null,calendarData:calendar,
    waterBudgetDraft:null,saleBudgetDraft:null,journeyPlan:buildJourneyPlan({calendarData:calendar,plantingDate:'2026-11-03',acreage:1})});
});
describe('Journey calendar display regression',()=>{
  it.each([
    ['green-gram','dry','main',['30 x 10 cm','60 x 10 cm']],
    ['black-gram','dry','main',['60 x 10 cm']],
    ['soya-bean','dry','main',['40 x 5 cm']],
    ['sesame','dry-intermediate','main',['30 cm x 15 cm']],
    ['red-onion','dry','main',['10cm x 10cm']],
    ['red-onion','dry','true_seed',['15cm x 15cm']],
  ])('reads spacing aliases for %s %s %s',(crop,zone,key,expected)=>{
    expect(getJourneyPlantingDetails(getCalendar(crop,zone),key,1).spacings).toEqual(expected);
  });
  it('does not borrow main-scenario spacing for an unrecorded alternative',()=>{
    expect(getJourneyPlantingDetails(getCalendar('cowpea','dry'),'third_season',1).spacings).toEqual([]);
  });
  it('restores seed kg_ac and average-yield aliases',()=>{
    const plan=buildJourneyPlan({calendarData:calendar,acreage:2});
    expect(plan.seedRequirement[0].scaledRequirementKg).toBe(24);
    const source=structuredClone(getCalendar('black-gram','dry'));source.scenarios[0].varieties=[];
    const black=buildJourneyPlan({calendarData:source,acreage:1});
    expect(black.doaReferenceYield.value).toBe(465);
  });
  it('deduplicates threats and includes source months and matching types',()=>{
    const pests=calendarPests(calendar);
    expect(pests.filter(p=>p.id==='whitefly')).toHaveLength(1);
    expect(pests.find(p=>p.id==='whitefly').type).toBe('Insect');
    expect(pests.find(p=>p.id==='powdery_mildew').type).toBe('Fungal');
    expect(pests.find(p=>p.id==='mung_bean_mosaic_virus').type).toBe('Viral');
    expect(pests.find(p=>p.id==='mites').type).toBe('Mite');
    expect(pests.find(p=>p.id==='whitefly').months).toContain('January');
    expect(pestCategory({canonical_name:'wilt'})).toBe('Unclassified');
    expect(pestCategory({canonical_name:'bacterial_bulb_rot'})).toBe('Bacterial');
  });
  it('preserves every unique pest entry across all calendar files',()=>{
    for(const c of getAllCalendars().values()){
      const ids=new Set((c.pests_diseases||[]).flatMap(m=>(m.items||[]).map(i=>i.canonical_name||i.verbatim_text)).filter(Boolean));
      expect(calendarPests(c)).toHaveLength(ids.size);
      for(const item of calendarPests(c))expect(item.type).not.toBe('Calendar entry');
    }
  });
  it('converts planned depth to litres with acreage, rainfall and efficiency',()=>{
    const budget=calculateWaterBudget({acreage:1,depthMm:10,effectiveRainMm:2,efficiencyPct:80});
    expect(budget.netDepthMm).toBe(8);
    expect(budget.appliedLitres).toBeCloseTo(40468.564224);
    expect(calculateWaterBudget({acreage:2,depthMm:10,effectiveRainMm:20,efficiencyPct:80}).appliedLitres).toBe(0);
    expect(calculateWaterBudget({acreage:1,depthMm:'',effectiveRainMm:0,efficiencyPct:100})).toBeNull();
    expect(calculateWaterBudget({acreage:1,depthMm:10,effectiveRainMm:0,efficiencyPct:0})).toBeNull();
  });
  it('calculates sales without treating missing prices or costs as zero',()=>{
    expect(calculateJourneyBudget({acreage:2,yieldPerAcre:600,pricePerKg:200,costPerAcre:50000})).toMatchObject({harvestKg:1200,revenue:240000,totalCost:100000,profit:140000});
    expect(calculateJourneyBudget({acreage:1,yieldPerAcre:600,pricePerKg:'',costPerAcre:''})).toMatchObject({harvestKg:600,revenue:null,totalCost:null,profit:null});
    expect(calculateJourneyBudget({acreage:1,yieldPerAcre:0,pricePerKg:200,costPerAcre:0}).breakEvenPrice).toBeNull();
  });
  it('removes the estimator block from preparation and renders source spacing',()=>{
    expect(renderToStaticMarkup(<Prepare/>)).not.toContain('Cultivation cost estimate');
    const planting=renderToStaticMarkup(<Plant/>);
    expect(planting).toContain('30 x 10 cm');expect(planting).toContain('60 x 10 cm');
    expect(planting).not.toContain('Not recorded in this spacing entry');
  });
  it('replaces water placeholders and includes source weather and pest categories',()=>{
    const water=renderToStaticMarkup(<Water/>);
    expect(water).toContain('Planned weekly depth');expect(water).toContain('Mulching');
    expect(water).not.toContain('Weekly volume not calculated');
    const protection=renderToStaticMarkup(<Protect/>);
    expect(protection).toContain('Insect Threats');expect(protection).toContain('Viral Threats');expect(protection).toContain('Mite Threats');
  });
  it('shows numerical reference harvest even when model survey coverage is absent',()=>{
    const selling=renderToStaticMarkup(<Sell/>);
    expect(selling).toContain('607 kg');
    expect(selling).toContain('Calculating harvest sales');
    expect(selling).not.toContain('<input');
  });
  it('does not reuse bulb yields or calculator costs for true seed production',()=>{
    useJourneyStore.setState({selectedScenario:'true_seed'});
    const selling=renderToStaticMarkup(<Sell/>);
    expect(selling).not.toContain('607 kg');
    expect(selling).toContain('Seed-production costs are not covered');
    expect(selling).not.toContain('Open Cost Estimator');
  });

});
