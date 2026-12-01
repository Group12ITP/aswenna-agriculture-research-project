import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { motion } from 'framer-motion';
import { Award, Store, Truck, CheckCircle2, ArrowRight } from 'lucide-react';
import { useCalculatorStore } from '../../state/calculatorStore';

export default function ChannelComparison({ metrics, liveData }) {
  __useUiLocale();
  const channelMode = useCalculatorStore(s => s.channelMode);
  const setChannelMode = useCalculatorStore(s => s.setChannelMode);

  const customMarketPrice = useCalculatorStore(s => s.customMarketPrice);
  const setCustomMarketPrice = useCalculatorStore(s => s.setCustomMarketPrice);
  const profitMode = useCalculatorStore(s => s.profitMode);

  const chA = liveData?.channel_a_buyer;
  const chB = liveData?.channel_b_market;
  const decision = liveData?.channel_decision;

  const canRecommend = decision?.recommendation_validated === true;
  const isBRecommended = decision?.scenario_higher_return_channel === 'market';

  const chANetProfit = profitMode === 'cash'
    ? (chA?.net_cash_profit_lkr ?? chA?.net_profit_lkr ?? 0)
    : (chA?.net_economic_profit_lkr ?? chA?.net_profit_lkr ?? 0);

  const chBNetProfit = profitMode === 'cash'
    ? (chB?.net_cash_profit_lkr ?? chB?.net_profit_lkr ?? 0)
    : (chB?.net_economic_profit_lkr ?? chB?.net_profit_lkr ?? 0);

  const chAPrice = chA?.farm_gate_price_lkr_kg ?? chA?.buyer_price_lkr_kg ?? 0;
  const chBPrice = chB?.selling_price_lkr_kg ?? chB?.retail_market_price_lkr_kg ?? chB?.market_price_lkr_kg ?? 0;
  const chBFreight = chB?.logistics_deduction_lkr ?? chB?.transport_cost_lkr ?? 0;

  return (
    <div className="channel-comparison-section">
      <div className="section-head-row">
        <div>
          <h3>{__uiTranslate("Sales Channel Comparative Analysis")}</h3>
          <p>{__uiTranslate("Compare illustrative returns using the displayed prices, costs, and harvest assumptions.")}</p>
        </div>

        {__uiTranslate(canRecommend && (
          <div className="ai-recommendation-pill">
            <Award size={15} />
            <span>{__uiTranslate(decision.preferred_channel ? `Recommended: ${decision.preferred_channel}` : (decision.headline || "AI Channel Recommendation"))}</span>
          </div>
        ))}
      </div>

      <label style={{ display: 'grid', gap: 8, marginBottom: 20 }}>{__uiTranslate(" Quoted economic centre selling price (LKR/kg, optional) ")}<input type="number" min="0.01" step="0.01" value={customMarketPrice}
          onChange={event => setCustomMarketPrice(event.target.value)}
          placeholder={__uiTranslate("Enter a current market quote")} />
        <small>{__uiTranslate("Leave blank to view an illustrative retail-price scenario.")}</small>
      </label>
      <div className="channel-cards-grid">
        {/* Channel A: Farm Gate Collector */}
        <motion.div
          whileHover={{ y: -3 }}
          className={`channel-card ${channelMode === 'buyer' ? 'active-channel' : ''}`}
          onClick={() => setChannelMode('buyer')}
          role="button"
          tabIndex={0}
        >
          {__uiTranslate(canRecommend && !isBRecommended && (
            <div className="recommended-ribbon">
              <Award size={12} />{__uiTranslate(" Recommended Channel ")}</div>
          ))}

          <div className="channel-card-head">
            <div className="channel-badge a">{__uiTranslate("Channel A")}</div>
            <h4>{__uiTranslate("Farm-Gate Collector")}</h4>
          </div>

          <p className="channel-desc">{__uiTranslate(" Direct bulk pickup at your field gate. Zero transport logistics expense or transit handling loss. ")}</p>

          <div className="channel-metrics">
            <div className="ch-metric-row">
              <span className="lbl">{__uiTranslate("Farm-Gate Price:")}</span>
              <span className="val">{__uiTranslate("LKR ")}{__uiTranslate(Number(chAPrice).toFixed(2))}{__uiTranslate("/kg")}</span>
            </div>
            <div className="ch-metric-row">
              <span className="lbl">{__uiTranslate("Gross Sales:")}</span>
              <span className="val">{__uiTranslate("LKR ")}{__uiTranslate(Math.round(chA?.gross_revenue_lkr || 0).toLocaleString())}</span>
            </div>
            <div className="ch-metric-row">
              <span className="lbl">{__uiTranslate("Freight Cost:")}</span>
              <span className="val" style={{ color: '#059669', fontWeight: 600 }}>{__uiTranslate("LKR 0 (Zero Freight)")}</span>
            </div>
            <div className="ch-metric-row highlight">
              <span className="lbl">{__uiTranslate("Scenario Net Profit (")}{__uiTranslate(profitMode === 'cash' ? 'Cash' : 'Full Economic')}{__uiTranslate("):")}</span>
              <span className="val" style={{ color: '#059669', fontWeight: 700 }}>{__uiTranslate(" LKR ")}{__uiTranslate(Math.round(chANetProfit).toLocaleString())}
              </span>
            </div>
          </div>

          <button
            type="button"
            className={`btn-select-channel ${channelMode === 'buyer' ? 'selected' : ''}`}
            onClick={(e) => { e.stopPropagation(); setChannelMode('buyer'); }}
          >
            {__uiTranslate(channelMode === 'buyer' ? 'Viewing Active Breakdown' : 'Select Farm-Gate Channel')}
          </button>
        </motion.div>

        {/* Channel B: Dedicated Economic Centre */}
        <motion.div
          whileHover={{ y: -3 }}
          className={`channel-card ${channelMode === 'market' ? 'active-channel' : ''}`}
          onClick={() => setChannelMode('market')}
          role="button"
          tabIndex={0}
        >
          {__uiTranslate(canRecommend && isBRecommended && (
            <div className="recommended-ribbon">
              <Award size={12} />{__uiTranslate(" Recommended Channel ")}</div>
          ))}

          <div className="channel-card-head">
            <div className="channel-badge b">{__uiTranslate("Channel B")}</div>
            <h4>{__uiTranslate("Dedicated Economic Centre")}</h4>
          </div>

          <p className="channel-desc">{__uiTranslate(" Returns use your market quote when entered. Otherwise, the retail forecast is an illustrative proxy for the selling price. ")}</p>

          <div className="channel-metrics">
            <div className="ch-metric-row">
              <span className="lbl">{__uiTranslate(chB?.price_basis === 'user_quote' ? 'Quoted Market Price:' : 'Retail Price Proxy:')}</span>
              <span className="val">{__uiTranslate("LKR ")}{__uiTranslate(Number(chBPrice).toFixed(2))}{__uiTranslate("/kg")}</span>
            </div>
            <div className="ch-metric-row">
              <span className="lbl">{__uiTranslate("Gross Sales:")}</span>
              <span className="val">{__uiTranslate("LKR ")}{__uiTranslate(Math.round(chB?.gross_revenue_nominal_lkr || 0).toLocaleString())}</span>
            </div>
            <div className="ch-metric-row">
              <span className="lbl">{__uiTranslate("Round-Trip Freight:")}</span>
              <span className="val" style={{ color: '#e11d48' }}>{__uiTranslate(" -LKR ")}{__uiTranslate(Math.round(chBFreight).toLocaleString())}
              </span>
            </div>
            <div className="ch-metric-row highlight">
              <span className="lbl">{__uiTranslate("Scenario Net Profit (")}{__uiTranslate(profitMode === 'cash' ? 'Cash' : 'Full Economic')}{__uiTranslate("):")}</span>
              <span className="val" style={{ color: '#047857', fontWeight: 700 }}>{__uiTranslate(" LKR ")}{__uiTranslate(Math.round(chBNetProfit).toLocaleString())}
              </span>
            </div>
          </div>

          <button
            type="button"
            className={`btn-select-channel ${channelMode === 'market' ? 'selected' : ''}`}
            onClick={(e) => { e.stopPropagation(); setChannelMode('market'); }}
          >
            {__uiTranslate(channelMode === 'market' ? 'Viewing Active Breakdown' : 'Select Economic Centre Channel')}
          </button>
        </motion.div>
      </div>

      {__uiTranslate(decision && (
        <div className="decision-banner-callout">
          <CheckCircle2 size={18} color="#059669" />
          <p>{__uiTranslate(decision.recommendation_text || decision.explanation || `Recommendation: ${decision.preferred_channel} provides optimal return.`)}</p>
        </div>
      ))}
    </div>
  );
}
