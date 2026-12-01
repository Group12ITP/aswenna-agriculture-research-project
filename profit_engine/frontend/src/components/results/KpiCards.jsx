import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { DollarSign, Minus, Coins, Percent, Package, Store, Activity, Lock } from 'lucide-react';
import AnimatedNumber from '../common/AnimatedNumber';
import ReadOnlyBadge from '../common/ReadOnlyBadge';

export default function KpiCards({ metrics, liveData }) {
  __useUiLocale();
  const isProfit = (metrics?.netProfit || 0) >= 0;

  const pricing = liveData?.pricing_context || {};
  const lossPct = liveData?.channel_b_market?.spoilage_loss_pct ?? 8.0;

  return (
    <div className="results-kpi-section">
      {/* Primary KPI Row */}
      <div className="kpi-cards-grid main-row">
        {/* Total Revenue */}
        <div className="kpi-card revenue">
          <div className="kpi-card-head">
            <DollarSign size={18} color="#059669" />
            <span className="label">{__uiTranslate("Total Gross Revenue")}</span>
          </div>
          <div className="kpi-card-val">
            <AnimatedNumber value={metrics?.totalRevenue} prefix="LKR " decimals={0} />
          </div>
          <div className="kpi-card-sub">{__uiTranslate(" Main Harvest: LKR ")}{__uiTranslate(Math.round(metrics?.mainRevenue || 0).toLocaleString())}
            {__uiTranslate(metrics?.leafyEnabled && ` • Side: +LKR ${Math.round(metrics?.leafyGross || 0).toLocaleString()}`)}
          </div>
        </div>

        {/* Total Outlay / Cost */}
        <div className="kpi-card costs">
          <div className="kpi-card-head">
            <Minus size={18} color="#e11d48" />
            <span className="label">{__uiTranslate("Total Cultivation & Freight Outlay")}</span>
          </div>
          <div className="kpi-card-val">
            <AnimatedNumber value={metrics?.totalCost} prefix="LKR " decimals={0} />
          </div>
          <div className="kpi-card-sub">{__uiTranslate(" On-Farm: LKR ")}{__uiTranslate(Math.round(metrics?.onFarmCost || 0).toLocaleString())}
            {__uiTranslate(metrics?.transportCost > 0 && ` • Freight: LKR ${Math.round(metrics?.transportCost).toLocaleString()}`)}
          </div>
        </div>

        {/* Estimated Net Profit */}
        <div className={`kpi-card profit ${isProfit ? 'profit-glow' : 'loss-border'}`}>
          <div className="kpi-card-head">
            <Coins size={18} color={isProfit ? "#059669" : "#e11d48"} />
            <span className="label">{__uiTranslate("Illustrative Net Profit")}</span>
          </div>
          <div className="kpi-card-val" style={{ color: isProfit ? '#047857' : '#be123c' }}>
            <AnimatedNumber value={metrics?.netProfit} prefix="LKR " decimals={0} />
          </div>
          <div className="kpi-card-sub">
            {__uiTranslate(metrics?.profitMargin?.toFixed(1))}{__uiTranslate("% Scenario Operating Margin ")}</div>
        </div>
      </div>

      {/* Secondary Operational Metrics Bar */}
      <div className="secondary-metrics-bar">
        <div className="sec-metric-col">
          <div className="sec-metric-icon"><Percent size={15} color="#059669" /></div>
          <div className="sec-metric-content">
            <span className="lbl">{__uiTranslate("Operating Margin")}</span>
            <span className="num">{__uiTranslate(metrics?.profitMargin?.toFixed(1))}{__uiTranslate("%")}</span>
          </div>
        </div>

        <div className="sec-metric-col">
          <div className="sec-metric-icon"><Package size={15} color="#2563eb" /></div>
          <div className="sec-metric-content">
            <span className="lbl">{__uiTranslate("Total Harvest Output")}</span>
            <span className="num">{__uiTranslate(Math.round(metrics?.totalHarvestKg || 0).toLocaleString())}{__uiTranslate(" kg")}</span>
          </div>
        </div>

        <div className="sec-metric-col">
          <div className="sec-metric-icon"><Store size={15} color="#d97706" /></div>
          <div className="sec-metric-content">
            <span className="lbl">{__uiTranslate("Scenario Selling Price")}</span>
            <span className="num">{__uiTranslate("LKR ")}{__uiTranslate(metrics?.avgPrice?.toFixed(2))}{__uiTranslate("/kg")}</span>
          </div>
        </div>

        <div className="sec-metric-col">
          <div className="sec-metric-icon"><Activity size={15} color="#7c3aed" /></div>
          <div className="sec-metric-content">
            <span className="lbl">{__uiTranslate("Cost per kg Produced")}</span>
            <span className="num">{__uiTranslate("LKR ")}{__uiTranslate(metrics?.costPerKgProduced?.toFixed(2))}{__uiTranslate("/kg")}</span>
          </div>
        </div>
      </div>

      {/* Locked Read-Only Market Values Bar (Section 3 Requirement) */}
      <div className="readonly-market-strip">
        <div className="strip-title">
          <Lock size={13} color="#64748b" />
          <span>{__uiTranslate("Price References & Scenario Assumptions")}</span>
        </div>

        <div className="readonly-badges-row">
          <ReadOnlyBadge
            label={__uiTranslate("Retail Price Forecast")}
            value={`LKR ${(pricing.retail_market_price_lkr_kg || metrics?.avgPrice || 0).toFixed(2)} / kg`}
            subtext="Central Bank of Sri Lanka Bulletins"
            tooltip="Retail forecast from CBSL bulletins; not an economic centre wholesale quote"
          />

          <ReadOnlyBadge
            label={__uiTranslate("Collector Farm-Gate Price")}
            value={`LKR ${(pricing.farm_gate_price_lkr_kg || 0).toFixed(2)} / kg`}
            subtext="Historical crop survey median"
            tooltip="Historical crop-level survey median unless a buyer offer was supplied"
          />

          <ReadOnlyBadge
            label={__uiTranslate("Post-Harvest Handling Loss")}
            value={`${lossPct.toFixed(1)}%`}
            subtext="Scenario assumption"
            tooltip="Assumed handling loss used in this scenario"
          />
        </div>
      </div>
    </div>
  );
}
