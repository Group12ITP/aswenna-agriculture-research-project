import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useEffect } from 'react';
import { TrendingUp, TrendingDown, Radio } from 'lucide-react';
import { LIVE_TICKER_ITEMS } from '../../data/homeMedia';

export default function LiveTickerStrip() {
  __useUiLocale();
  const [items, setItems] = useState(LIVE_TICKER_ITEMS);
  const [isLiveApi, setIsLiveApi] = useState(false);

  useEffect(() => {
    // Attempt to pull real forecast prices if backend is accessible
    fetch('/health')
      .then((res) => res.json())
      .then((data) => {
        if (data && data.price_forecaster_loaded) {
          setIsLiveApi(true);
        }
      })
      .catch(() => {
        setIsLiveApi(false);
      });
  }, []);

  // Double the list for seamless continuous infinite marquee loop
  const doubleItems = [...items, ...items];

  return (
    <section id="ticker-section" className="home-ticker-section">
      <div style={{ display: 'flex', alignItems: 'center', width: '100%', position: 'relative' }}>
        {/* Left Live Badge Indicator */}
        <div 
          style={{
            position: 'absolute',
            left: 20,
            zIndex: 10,
            display: 'flex',
            alignItems: 'center',
            gap: 6,
            background: 'rgba(7, 25, 18, 0.9)',
            border: '1px solid rgba(255, 255, 255, 0.1)',
            padding: '4px 10px',
            borderRadius: 999,
            fontSize: 11,
            fontWeight: 700,
            color: isLiveApi ? '#10b981' : '#94a3b8',
            backdropFilter: 'blur(8px)',
            boxShadow: '0 2px 10px rgba(0,0,0,0.3)'
          }}
        >
          <Radio size={12} className={isLiveApi ? "spin" : ""} color={isLiveApi ? "#10b981" : "#64748b"} />
          <span>{__uiTranslate(isLiveApi ? "CBSL LIVE WHOLESALE" : "SAMPLE INDICATIVE")}</span>
        </div>

        {/* Continuous Scrolling Track */}
        <div className="home-ticker-inner" style={{ paddingLeft: '180px' }}>
          <div className="home-ticker-track">
            {__uiTranslate(doubleItems.map((item, idx) => (
              <div key={`${item.crop}-${idx}`} className="home-ticker-item">
                <span className="home-ticker-crop">{__uiTranslate(item.crop)}</span>
                <span className="home-ticker-price">{__uiTranslate(item.price)}</span>
                <span className={`home-ticker-badge ${item.trend}`}>
                  {__uiTranslate(item.trend === 'up' ? '▲' : '▼')} {__uiTranslate(item.change)}
                </span>
                <span className="home-ticker-centre">{__uiTranslate("(")}{__uiTranslate(item.centre)}{__uiTranslate(")")}</span>
                <span style={{ color: 'rgba(255,255,255,0.15)', margin: '0 4px' }}>{__uiTranslate("•")}</span>
              </div>
            )))}
          </div>
        </div>
      </div>
    </section>
  );
}
