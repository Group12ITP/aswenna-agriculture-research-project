import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { 
  TrendingUp, 
  TrendingDown, 
  Minus, 
  Activity, 
  Store, 
  ShieldCheck 
} from 'lucide-react';
import { usePriceStore } from '../../state/priceStore';

export default function PriceKpiCards() {
  __useUiLocale();
  const forecastResult = usePriceStore(s => s.forecastResult);
  const selectedHorizon = usePriceStore(s => s.selectedHorizon);

  const forecast = forecastResult?.forecast;
  if (!forecast) return null;

  const pointForecast = forecast.point_forecast || 0;
  const lastPrice = forecast.last_observed_price || pointForecast;
  const unit = forecast.unit || 'kg';

  const delta = pointForecast - lastPrice;
  const deltaPct = lastPrice > 0 ? (delta / lastPrice) * 100 : 0;

  const isUp = deltaPct > 2;
  const isDown = deltaPct < -2;

  const interval = forecast.interval_80;
  const lo = interval?.lo;
  const hi = interval?.hi;

  return (
    <div className="price-kpi-grid">
      {/* 1. Point Price Forecast */}
      <div className="price-kpi-card highlight">
        <div className="kpi-card-head">
          <div className="kpi-icon-pill green">
            {__uiTranslate(isUp ? <TrendingUp size={16} /> : isDown ? <TrendingDown size={16} /> : <Minus size={16} />)}
          </div>
          <span className="kpi-label">{__uiTranslate("Point Price Forecast")}</span>
          <span className={`kpi-trend-pill ${isUp ? 'bullish' : isDown ? 'bearish' : 'neutral'}`}>
            {__uiTranslate(isUp ? `+${deltaPct.toFixed(1)}%` : isDown ? `${deltaPct.toFixed(1)}%` : '0.0%')}
          </span>
        </div>
        <div className="kpi-card-val">{__uiTranslate(" LKR ")}{__uiTranslate(pointForecast.toFixed(2))}
          <span className="kpi-unit">{__uiTranslate("/")}{__uiTranslate(unit)}</span>
        </div>
        <div className="kpi-card-sub">{__uiTranslate(" Retail Price Estimate (")}{__uiTranslate(selectedHorizon)}{__uiTranslate("W Horizon) ")}</div>
      </div>

      {/* 2. 80% Conformal Range */}
      <div className="price-kpi-card">
        <div className="kpi-card-head">
          <div className="kpi-icon-pill blue">
            <Activity size={16} />
          </div>
          <span className="kpi-label">{__uiTranslate("80% Conformal Interval")}</span>
          <span className="kpi-metric-tag blue">{__uiTranslate("80% Confidence")}</span>
        </div>
        <div className="kpi-card-val range">
          {__uiTranslate(Number.isFinite(lo) && Number.isFinite(hi) ? `LKR ${lo.toFixed(1)} – ${hi.toFixed(1)}` : 'Unavailable')}
        </div>
        <div className="kpi-card-sub">{__uiTranslate(" Model prediction interval when calibrated ")}</div>
      </div>

      {/* 3. Last Observed Price */}
      <div className="price-kpi-card">
        <div className="kpi-card-head">
          <div className="kpi-icon-pill amber">
            <Store size={16} />
          </div>
          <span className="kpi-label">{__uiTranslate("Last Observed Bulletin")}</span>
          <span className="kpi-metric-tag amber">{__uiTranslate("Origin Wk ")}{__uiTranslate(forecast.origin_week)}</span>
        </div>
        <div className="kpi-card-val">{__uiTranslate(" LKR ")}{__uiTranslate(lastPrice.toFixed(2))}
          <span className="kpi-unit">{__uiTranslate("/")}{__uiTranslate(unit)}</span>
        </div>
        <div className="kpi-card-sub">{__uiTranslate(" Recorded on ")}{__uiTranslate(forecast.origin_date || 'Latest Bulletin')}
        </div>
      </div>

      {/* 4. Active ML Champion Model */}
      <div className="price-kpi-card">
        <div className="kpi-card-head">
          <div className="kpi-icon-pill purple">
            <ShieldCheck size={16} />
          </div>
          <span className="kpi-label">{__uiTranslate("Active ML Engine")}</span>
          <span className="kpi-metric-tag green">{__uiTranslate("Auto-Tuned")}</span>
        </div>
        <div className="kpi-card-val model-title">
          {__uiTranslate(forecast.model_used || 'AutoARIMA')}
        </div>
        <div className="kpi-card-sub">{__uiTranslate(" Target Date: ")}{__uiTranslate(forecast.target_date)}{__uiTranslate(" (Week ")}{__uiTranslate(forecast.target_week)}{__uiTranslate(") ")}</div>
      </div>
    </div>
  );
}
