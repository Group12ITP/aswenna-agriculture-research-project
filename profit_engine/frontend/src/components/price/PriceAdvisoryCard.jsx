import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { usePriceStore } from '../../state/priceStore';

export default function PriceAdvisoryCard() {
  __useUiLocale();
  const result = usePriceStore(s => s.forecastResult);
  const target = usePriceStore(s => s.farmerTargetPrice);
  const forecast = result?.forecast;
  if (!forecast) return null;
  const point = Number(forecast.point_forecast);
  const targetPrice = Number(target);
  const hasTarget = target !== '' && Number.isFinite(targetPrice) && targetPrice > 0;
  const parts = new Intl.DateTimeFormat('en', { timeZone: 'Asia/Colombo', year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date());
  const datePart = type => parts.find(part => part.type === type).value;
  const today = `${datePart('year')}-${datePart('month')}-${datePart('day')}`;
  const stale = forecast.target_date && forecast.target_date < today;
  return (
    <div className="price-advisory-container">
      <div className="advisory-head"><div>
        <h3>{__uiTranslate("Retail Forecast Context")}</h3>
        <p>{__uiTranslate("This series forecasts retail prices. Farm gate and economic centre selling prices can differ.")}</p>
      </div></div>
      <div className="advisory-cards-grid">
        <div className="adv-card neutral">
          <h4>{__uiTranslate("Forecast dates and uncertainty")}</h4>
          <p>{__uiTranslate("Origin: ")}{__uiTranslate(forecast.origin_date || 'Unavailable')}{__uiTranslate(". Target: ")}{__uiTranslate(forecast.target_date || 'Unavailable')}{__uiTranslate(".")}</p>
          <p>{__uiTranslate("Retail point estimate: LKR ")}{__uiTranslate(point.toFixed(2))}{__uiTranslate("/kg. A point estimate is not a guaranteed selling price.")}</p>
          {__uiTranslate(stale && <p role="note">{__uiTranslate("The forecast target date is in the past. Check updated observations before planning a sale.")}</p>)}
        </div>
        {__uiTranslate(hasTarget && <div className="adv-card neutral">
          <h4>{__uiTranslate("Target price comparison")}</h4>
          <p>{__uiTranslate("The retail point estimate is ")}{__uiTranslate(point >= targetPrice ? 'at or above' : 'below')}{__uiTranslate(" your target of LKR ")}{__uiTranslate(targetPrice.toFixed(2))}{__uiTranslate("/kg. This comparison does not establish farm profitability or a farm gate offer.")}</p>
        </div>)}
        <div className="adv-card neutral">
          <h4>{__uiTranslate("Compare actual selling offers")}</h4>
          <p>{__uiTranslate("Use a collector offer and a quoted economic centre selling price alongside transport, handling losses, and cultivation costs in the profit calculator.")}</p>
        </div>
      </div>
    </div>
  );
}
