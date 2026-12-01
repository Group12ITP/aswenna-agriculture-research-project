import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { Sprout, BarChart3, Truck, ShieldCheck, Heart } from 'lucide-react';
import aswennaLogoWhite from '../../images/aswenna-logo-white.png';

export default function HomeFooter({ onNavigateTab }) {
  __useUiLocale();
  return (
    <footer className="home-footer-root">
      <div className="home-footer-inner">
        <div className="home-footer-top">
          {/* Brand Info */}
          <div style={{ maxWidth: '380px' }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 10, marginBottom: 12 }}>
              <img 
                src={aswennaLogoWhite} 
                alt={__uiTranslate("Aswenna Logo")} 
                style={{ height: 36, width: 'auto' }} 
              />
              <span style={{ fontFamily: 'var(--font-heading, "Outfit")', fontSize: 20, fontWeight: 800, color: '#ffffff' }}>{__uiTranslate(" Aswenna ")}<span style={{ fontSize: 13, color: '#10b981' }}>{__uiTranslate("අස්වැන්න")}</span>
              </span>
            </div>
            <p style={{ margin: 0, fontSize: 13, lineHeight: 1.6, color: '#94a3b8' }}>{__uiTranslate(" Sri Lanka Agricultural Decision Support System. Multi-engine platform integrating agronomic cost estimation, wholesale price forecasting, and Dedicated Economic Centre transport logistics. ")}</p>
          </div>

          {/* Platform Navigation */}
          <div>
            <h4 style={{ color: '#ffffff', fontSize: 13.5, fontWeight: 700, margin: '0 0 14px' }}>{__uiTranslate(" AI Platform Engines ")}</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, fontSize: 13 }}>
              <button 
                type="button" 
                onClick={() => onNavigateTab('calculator')} 
                style={{ background: 'none', border: 'none', color: '#94a3b8', textAlign: 'left', cursor: 'pointer', padding: 0 }}
              >{__uiTranslate(" Farmer Profit Calculator ")}</button>
              <button 
                type="button" 
                onClick={() => onNavigateTab('cost')} 
                style={{ background: 'none', border: 'none', color: '#94a3b8', textAlign: 'left', cursor: 'pointer', padding: 0 }}
              >{__uiTranslate(" DOA Cultivation Cost Estimator ")}</button>
              <button 
                type="button" 
                onClick={() => onNavigateTab('price')} 
                style={{ background: 'none', border: 'none', color: '#94a3b8', textAlign: 'left', cursor: 'pointer', padding: 0 }}
              >{__uiTranslate(" CBSL Market Price Forecaster ")}</button>
              <button 
                type="button" 
                onClick={() => onNavigateTab('models')} 
                style={{ background: 'none', border: 'none', color: '#94a3b8', textAlign: 'left', cursor: 'pointer', padding: 0 }}
              >{__uiTranslate(" AI Model Registry (71 Models) ")}</button>
              <button 
                type="button" 
                onClick={() => onNavigateTab('logistics')} 
                style={{ background: 'none', border: 'none', color: '#94a3b8', textAlign: 'left', cursor: 'pointer', padding: 0 }}
              >{__uiTranslate(" Economic Centres & Logistics ")}</button>
            </div>
          </div>

          {/* Research & Data Sources */}
          <div>
            <h4 style={{ color: '#ffffff', fontSize: 13.5, fontWeight: 700, margin: '0 0 14px' }}>{__uiTranslate(" Official Data Sources ")}</h4>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8, fontSize: 12.5, color: '#94a3b8' }}>
              <span>{__uiTranslate("• Department of Agriculture (DOA) Socio-Economic Records")}</span>
              <span>{__uiTranslate("• Central Bank of Sri Lanka (CBSL) Weekly Price Bulletins")}</span>
              <span>{__uiTranslate("• Department of Census and Statistics (DCS)")}</span>
              <span>{__uiTranslate("• Hector Kobbekaduwa Agrarian Research Institute (HARTI)")}</span>
            </div>
          </div>
        </div>

        {/* Bottom Bar with Disclaimer */}
        <div className="home-footer-bottom">
          <div>{__uiTranslate(" © ")}{__uiTranslate(new Date().getFullYear())}{__uiTranslate(" Aswenna Project (අස්වැන්න) • All Rights Reserved. ")}</div>
          <div style={{ color: '#64748b', fontSize: 11.5, maxWidth: '600px', textAlign: 'right' }}>{__uiTranslate(" Disclaimer: Estimates are advisory and based on historical data and ML forecasts. Actual yields and market prices may vary due to extreme weather or macro-economic shifts. ")}</div>
        </div>
      </div>
    </footer>
  );
}
