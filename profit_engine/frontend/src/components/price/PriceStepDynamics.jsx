import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useMemo } from 'react';
import { 
  BarChart3, 
  Calendar, 
  Target, 
  Info
} from 'lucide-react';
import { usePriceStore } from '../../state/priceStore';
import { PRICE_COMMODITIES } from '../../data/priceCommoditiesData';

export default function PriceStepDynamics() {
  __useUiLocale();
  const selectedCommodity = usePriceStore(s => s.selectedCommodity);
  const farmerTargetPrice = usePriceStore(s => s.farmerTargetPrice);
  const setFarmerTargetPrice = usePriceStore(s => s.setFarmerTargetPrice);
  const forecastResult = usePriceStore(s => s.forecastResult);

  const meta = PRICE_COMMODITIES[selectedCommodity] || {};
  const history = forecastResult?.history?.history || [];

  const stats = useMemo(() => {
    if (!history || history.length === 0) {
      return { min: 200, max: 700, avg: 450, count: 0 };
    }
    const prices = history.map(h => h.price);
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const sum = prices.reduce((a, b) => a + b, 0);
    const avg = sum / prices.length;
    return { min, max, avg, count: prices.length };
  }, [history]);

  const pointForecast = forecastResult?.forecast?.point_forecast;

  return (
    <div className="price-step-card-wrap">
      <div className="price-step-header">
        <div className="price-step-icon-badge">
          <BarChart3 size={22} />
        </div>
        <div>
          <h2>{__uiTranslate("Step 3: Market Arrival Dynamics & Target Price")}</h2>
          <p>{__uiTranslate(" Review seasonal market characteristics and optionally set your farm breakeven selling price to benchmark against our live prediction. ")}</p>
        </div>
      </div>

      <div className="price-dynamics-grid">
        {/* Market Profile Card */}
        <div className="price-dyn-card">
          <div className="price-dyn-head">
            <Calendar size={18} color="#059669" />
            <h3>{__uiTranslate("Seasonal Production & Trading Patterns")}</h3>
          </div>

          <div className="price-dyn-body">
            <div className="dyn-spec-row">
              <span className="label">{__uiTranslate("Cultivation Seasons")}</span>
              <span className="val">{__uiTranslate(meta.seasons || 'Maha & Yala')}</span>
            </div>
            <div className="dyn-spec-row">
              <span className="label">{__uiTranslate("Key Supply Districts")}</span>
              <span className="val">{__uiTranslate(meta.districts ? meta.districts.join(', ') : 'All Agro-Zones')}</span>
            </div>
            <div className="dyn-spec-row">
              <span className="label">{__uiTranslate("Price Volatility Profile")}</span>
              <span className={`val-tag volatility-${(meta.volatility || 'moderate').toLowerCase()}`}>
                {__uiTranslate(meta.volatility || 'Moderate')}{__uiTranslate(" Volatility ")}</span>
            </div>
            <div className="dyn-spec-row">
              <span className="label">{__uiTranslate("52-Week Price Spread")}</span>
              <span className="val">{__uiTranslate("Rs ")}{__uiTranslate(stats.min.toFixed(0))}{__uiTranslate(" – Rs ")}{__uiTranslate(stats.max.toFixed(0))}{__uiTranslate(" / ")}{__uiTranslate(meta.unit || 'kg')}</span>
            </div>
            <p className="dyn-note">
              {__uiTranslate(meta.description)}
            </p>
          </div>
        </div>

        {/* Target Selling Price Card */}
        <div className="price-dyn-card">
          <div className="price-dyn-head">
            <Target size={18} color="#2563eb" />
            <h3>{__uiTranslate("Target Farm-Gate Benchmark (Optional)")}</h3>
          </div>

          <div className="price-dyn-body">
            <p className="dyn-intro">{__uiTranslate(" Enter your target price or production cost per kg. We’ll compare your target with the forecast in the results dashboard. ")}</p>

            <div className="target-input-group">
              <label htmlFor="farmerTargetPrice">{__uiTranslate("Desired Selling Price (Rs / ")}{__uiTranslate(meta.unit || 'kg')}{__uiTranslate(")")}</label>
              <div className="target-input-wrap">
                <span className="currency-prefix">{__uiTranslate("LKR")}</span>
                <input
                  id="farmerTargetPrice"
                  type="number"
                  placeholder={__uiTranslate(`e.g. ${stats.avg.toFixed(0)}`)}
                  value={farmerTargetPrice}
                  onChange={(e) => setFarmerTargetPrice(e.target.value)}
                  min="0"
                />
              </div>
            </div>

            {__uiTranslate(pointForecast && farmerTargetPrice && (
              <div className={`target-comparison-badge ${Number(pointForecast) >= Number(farmerTargetPrice) ? 'favorable' : 'tight'}`}>
                {__uiTranslate(Number(pointForecast) >= Number(farmerTargetPrice) ? (
                  <span>{__uiTranslate("✅ Target achievable: Forecast (Rs ")}{__uiTranslate(pointForecast.toFixed(0))}{__uiTranslate(") exceeds your target!")}</span>
                ) : (
                  <span>{__uiTranslate("⚠️ Tight margin: Forecast (Rs ")}{__uiTranslate(pointForecast.toFixed(0))}{__uiTranslate(") is below your target.")}</span>
                ))}
              </div>
            ))}

            <div className="dyn-tip-box">
              <Info size={14} color="#0284c7" />
              <span>{__uiTranslate(" Tip: Dedicated Economic Centres (Dambulla, Meegoda, Keppetipola) typically trade at a 15–25% spread above farm-gate collector rates. ")}</span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
