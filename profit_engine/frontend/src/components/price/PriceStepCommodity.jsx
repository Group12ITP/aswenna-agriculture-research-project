import { matchesLocalized, translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useMemo, useEffect } from 'react';
import { Search, X, Check, Store, ArrowRight, Sparkles, MapPin, Calendar, Activity } from 'lucide-react';
import { usePriceStore } from '../../state/priceStore';
import { 
  PRICE_COMMODITIES, 
  ALL_COMMODITIES_LIST, 
  COMMODITY_CATEGORIES 
} from '../../data/priceCommoditiesData';

export default function PriceStepCommodity() {
  __useUiLocale();
  const selectedCommodity = usePriceStore(s => s.selectedCommodity);
  const setSelectedCommodity = usePriceStore(s => s.setSelectedCommodity);
  const nextStep = usePriceStore(s => s.nextStep);
  const vegetablesCatalog = usePriceStore(s => s.vegetablesCatalog);
  const fetchVegetablesCatalog = usePriceStore(s => s.fetchVegetablesCatalog);

  const [activeCategory, setActiveCategory] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');

  useEffect(() => {
    if (!vegetablesCatalog || vegetablesCatalog.length === 0) {
      fetchVegetablesCatalog();
    }
  }, [vegetablesCatalog, fetchVegetablesCatalog]);

  // Lookup latest price from live catalog
  const priceLookup = useMemo(() => {
    const map = {};
    if (vegetablesCatalog && Array.isArray(vegetablesCatalog)) {
      vegetablesCatalog.forEach(item => {
        map[item.name] = item.latest_price;
      });
    }
    return map;
  }, [vegetablesCatalog]);

  const filteredCommodities = useMemo(() => {
    return ALL_COMMODITIES_LIST.filter(cName => {
      const meta = PRICE_COMMODITIES[cName] || {};
      const matchesCategory = activeCategory === 'All' || meta.category === activeCategory;
      const q = searchQuery.toLowerCase().trim();
      const matchesSearch = !q ||
        matchesLocalized(q, cName, meta.displayName, meta.sinhala, meta.category) ||
        (meta.displayName && meta.displayName.toLowerCase().includes(q)) ||
        (meta.sinhala && meta.sinhala.includes(q)) ||
        (meta.category && meta.category.toLowerCase().includes(q));
      return matchesCategory && matchesSearch;
    });
  }, [activeCategory, searchQuery]);

  const activeMeta = PRICE_COMMODITIES[selectedCommodity] || {
    displayName: selectedCommodity,
    sinhala: '',
    category: 'Upcountry',
    unit: '1kg',
    icon: '🌱',
    districts: ['Badulla'],
    seasons: 'Maha & Yala',
    volatility: 'Moderate',
    description: 'Selected vegetable variety for market price forecasting.'
  };

  const currentPrice = priceLookup[selectedCommodity];

  return (
    <div className="price-step-card-wrap">
      <div className="price-step-header">
        <div className="price-step-icon-badge">
          <Store size={22} />
        </div>
        <div>
          <h2>{__uiTranslate("Step 1: Select Vegetable Commodity")}</h2>
          <p>{__uiTranslate(" Choose from all 32 CBSL varieties across Upcountry, Lowland, and Leafy Greens calibrated with real historical weekly bulletins. ")}</p>
        </div>
      </div>

      {/* Filter and Search Bar */}
      <div className="price-filter-toolbar">
        <div className="price-cat-tabs">
          {__uiTranslate(COMMODITY_CATEGORIES.map(cat => {
            const count = cat === 'All'
              ? ALL_COMMODITIES_LIST.length
              : ALL_COMMODITIES_LIST.filter(c => PRICE_COMMODITIES[c]?.category === cat).length;

            return (
              <button
                key={cat}
                type="button"
                className={`price-cat-tab-btn ${activeCategory === cat ? 'active' : ''}`}
                onClick={() => setActiveCategory(cat)}
              >
                <span>{__uiTranslate(cat)}</span>
                <span className="price-cat-count">{__uiTranslate("(")}{__uiTranslate(count)}{__uiTranslate(")")}</span>
              </button>
            );
          }))}
        </div>

        <div className="price-search-box">
          <Search size={15} className="price-search-icon" />
          <input
            type="text"
            placeholder={__uiTranslate("Search commodity or සිංහල...")}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          {__uiTranslate(searchQuery && (
            <button
              type="button"
              className="price-search-clear"
              onClick={() => setSearchQuery('')}
            >
              <X size={14} />
            </button>
          ))}
        </div>
      </div>

      {/* Visual Commodity Grid */}
      <div className="price-commodity-grid">
        {__uiTranslate(filteredCommodities.map(cName => {
          const meta = PRICE_COMMODITIES[cName] || {};
          const isSelected = selectedCommodity === cName;
          const livePrice = priceLookup[cName];

          return (
            <div
              key={cName}
              className={`price-commodity-card ${isSelected ? 'selected' : ''}`}
              onClick={() => setSelectedCommodity(cName)}
              role="button"
              tabIndex={0}
              onKeyDown={(e) => e.key === 'Enter' && setSelectedCommodity(cName)}
            >
              {__uiTranslate(isSelected && (
                <div className="price-card-selected-tag">
                  <Check size={12} strokeWidth={3} />
                </div>
              ))}

              <div className="price-commodity-icon-box" style={{ background: meta.bg || '#f1f5f9' }}>
                <span className="price-commodity-emoji">{__uiTranslate(meta.icon || '🌱')}</span>
              </div>

              <div className="price-commodity-info">
                <div className="price-commodity-name-row">
                  <h4 className="price-commodity-title">{__uiTranslate(meta.displayName || cName)}</h4>
                  {__uiTranslate(meta.sinhala && (
                    <span className="price-commodity-sinhala">{__uiTranslate(meta.sinhala)}</span>
                  ))}
                </div>

                <div className="price-commodity-meta-tags">
                  <span className="price-commodity-badge">{__uiTranslate(meta.category)}</span>
                  {__uiTranslate(livePrice !== undefined && (
                    <span className="price-commodity-price-pill">{__uiTranslate(" Rs ")}{__uiTranslate(livePrice.toFixed(0))}{__uiTranslate("/")}{__uiTranslate(meta.unit || 'kg')}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          );
        }))}
      </div>

      {/* Selected Commodity Spotlight Footer */}
      <div className="price-spotlight-bar">
        <div className="price-spotlight-main">
          <div className="price-spotlight-avatar" style={{ background: activeMeta.bg }}>
            <span>{__uiTranslate(activeMeta.icon)}</span>
          </div>
          <div className="price-spotlight-details">
            <div className="price-spotlight-title-row">
              <h3>{__uiTranslate(activeMeta.displayName || selectedCommodity)}</h3>
              {__uiTranslate(activeMeta.sinhala && <span className="spotlight-sinhala">{__uiTranslate(activeMeta.sinhala)}</span>)}
              <span className="spotlight-cat-tag">{__uiTranslate(activeMeta.category)}</span>
              {__uiTranslate(currentPrice && (
                <span className="spotlight-price-tag">{__uiTranslate(" Latest: Rs ")}{__uiTranslate(currentPrice.toFixed(2))}{__uiTranslate(" / ")}{__uiTranslate(activeMeta.unit)}
                </span>
              ))}
            </div>
            <p className="price-spotlight-desc">{__uiTranslate(activeMeta.description)}</p>
            <div className="price-spotlight-attributes">
              <span><MapPin size={12} /> {__uiTranslate(activeMeta.districts.slice(0, 3).join(', '))}</span>
              <span><Calendar size={12} /> {__uiTranslate(activeMeta.seasons)}</span>
              <span><Activity size={12} />{__uiTranslate(" Volatility: ")}{__uiTranslate(activeMeta.volatility)}</span>
            </div>
          </div>
        </div>

        <button
          type="button"
          className="btn-continue-forward"
          onClick={nextStep}
        >
          <span>{__uiTranslate("Continue to Horizon & Model")}</span>
          <ArrowRight size={16} />
        </button>
      </div>
    </div>
  );
}
