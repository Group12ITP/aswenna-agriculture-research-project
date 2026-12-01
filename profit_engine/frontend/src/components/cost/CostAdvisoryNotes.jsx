import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { Lightbulb, Sprout, Droplets, Wrench, ShieldAlert } from 'lucide-react';

export default function CostAdvisoryNotes({ crop, district, irrigation }) {
  __useUiLocale();
  return (
    <div className="cost-advisory-card">
      <div className="cost-advisory-icon">
        <Lightbulb size={22} />
      </div>

      <div className="cost-advisory-content">
        <h4>{__uiTranslate("Cost Planning Notes for ")}{__uiTranslate(crop)}{__uiTranslate(" in ")}{__uiTranslate(district)}</h4>
        <p>{__uiTranslate(" These notes explain the accounting scope. The cost model does not estimate savings from changes to fertilizer, irrigation timing, or field practices. ")}</p>
        
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '12px', marginTop: '12px' }}>
          <div style={{ display: 'flex', gap: 8, alignItems: 'flex-start', background: 'rgba(255,255,255,0.7)', padding: '10px 12px', borderRadius: 10 }}>
            <Sprout size={16} color="#059669" style={{ flexShrink: 0, marginTop: 2 }} />
            <div style={{ fontSize: '12px', color: '#1f2937' }}>
              <strong>{__uiTranslate("Input Rationalization:")}</strong>{__uiTranslate(" Keep records of purchased inputs and quantities. The model does not determine fertilizer doses or quantify savings from changing them. ")}</div>
          </div>

          <div style={{ display: 'flex', gap: 8, alignItems: 'flex-start', background: 'rgba(255,255,255,0.7)', padding: '10px 12px', borderRadius: 10 }}>
            <Droplets size={16} color="#0284c7" style={{ flexShrink: 0, marginTop: 2 }} />
            <div style={{ fontSize: '12px', color: '#1f2937' }}>
              <strong>{__uiTranslate("Water & Fuel Optimization:")}</strong>{__uiTranslate(" The selected survey category is ")}{__uiTranslate(irrigation)}{__uiTranslate(". It records water regime; it does not predict the effect of changing irrigation schedules. ")}</div>
          </div>

          <div style={{ display: 'flex', gap: 8, alignItems: 'flex-start', background: 'rgba(255,255,255,0.7)', padding: '10px 12px', borderRadius: 10 }}>
            <Wrench size={16} color="#7c3aed" style={{ flexShrink: 0, marginTop: 2 }} />
            <div style={{ fontSize: '12px', color: '#1f2937' }}>
              <strong>{__uiTranslate("Machinery Collective Hire:")}</strong>{__uiTranslate(" Enter current local machinery quotes when preparing a budget. The model does not estimate negotiated discounts in ")}{__uiTranslate(district)}{__uiTranslate(". ")}</div>
          </div>

          <div style={{ display: 'flex', gap: 8, alignItems: 'flex-start', background: 'rgba(255,255,255,0.7)', padding: '10px 12px', borderRadius: 10 }}>
            <ShieldAlert size={16} color="#d97706" style={{ flexShrink: 0, marginTop: 2 }} />
            <div style={{ fontSize: '12px', color: '#1f2937' }}>
              <strong>{__uiTranslate("Family Labor Planning:")}</strong>{__uiTranslate(" Economic cost includes estimated family labour and owned land. Cash cost estimates out-of-pocket expenditure; the two measures answer different budgeting questions. ")}</div>
          </div>
        </div>
      </div>
    </div>
  );
}
