import { matchesLocalized, translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useState, useMemo } from 'react';
import { Search, X, Check, Filter } from 'lucide-react';
import { CROPS_METADATA, CROP_CATEGORIES } from '../../data/cropsData';
import { CROP_DISTRICTS_MAP } from '../../data/cropDistricts';

export const ALL_COST_CROPS = [
  'Tomato', 'Paddy', 'Big Onion', 'Potato', 'Cabbage', 'Carrot', 'Brinjal',
  'Green Chilli', 'Capsicum', 'Bitter Gourd', 'Pumpkin', 'Pole Bean', 'Black Gram',
  'Cowpea', 'Gingelly', 'Green Gram', 'Groundnut', 'Kurakkan', 'Maize',
  'Manioc', 'Red Onion', 'Soybean', 'Sweet Potato'
];

export default function CostCropSelector({ selectedCrop, onSelectCrop }) {
  __useUiLocale();
  const [activeCategory, setActiveCategory] = useState('All');
  const [searchQuery, setSearchQuery] = useState('');

  const filteredCrops = useMemo(() => {
    return ALL_COST_CROPS.filter(cropName => {
      const meta = CROPS_METADATA[cropName] || {};
      const matchesCategory = activeCategory === 'All' || meta.category === activeCategory;
      const q = searchQuery.toLowerCase().trim();
      const matchesSearch = !q || 
        matchesLocalized(q, cropName, meta.sinhala, meta.category) || 
        (meta.sinhala && meta.sinhala.includes(q)) ||
        (meta.category && meta.category.toLowerCase().includes(q));
      return matchesCategory && matchesSearch;
    });
  }, [activeCategory, searchQuery]);

  return (
    <div className="cost-crop-card">
      <div className="cost-crop-filter-bar">
        <div className="cost-cat-pills">
          {__uiTranslate(CROP_CATEGORIES.map(cat => {
            const count = cat === 'All' 
              ? ALL_COST_CROPS.length 
              : ALL_COST_CROPS.filter(c => CROPS_METADATA[c]?.category === cat).length;
            if (count === 0 && cat !== 'All') return null;
            return (
              <button
                key={cat}
                type="button"
                className={`cost-cat-pill-btn ${activeCategory === cat ? 'active' : ''}`}
                onClick={() => setActiveCategory(cat)}
              >
                <span>{__uiTranslate(cat)}</span>
                <span style={{ fontSize: '11px', opacity: 0.8 }}>{__uiTranslate("(")}{__uiTranslate(count)}{__uiTranslate(")")}</span>
              </button>
            );
          }))}
        </div>

        <div className="cost-crop-search-box">
          <Search size={14} className="cost-crop-search-icon" />
          <input
            type="text"
            placeholder={__uiTranslate("Search crops or සිංහල...")}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
          />
          {__uiTranslate(searchQuery && (
            <button 
              type="button" 
              className="cost-crop-clear-btn"
              onClick={() => setSearchQuery('')}
            >
              <X size={13} />
            </button>
          ))}
        </div>
      </div>

      <div className="cost-crops-grid">
        {__uiTranslate(filteredCrops.map(cropName => {
          const meta = CROPS_METADATA[cropName] || {
            icon: '🌱',
            sinhala: '',
            category: 'Vegetables',
            bg: '#f1f5f9',
            color: '#059669',
            typicalYieldKgAc: 5000
          };
          const isSelected = selectedCrop === cropName;
          const validDistricts = CROP_DISTRICTS_MAP[cropName] || ['Badulla'];

          return (
            <button
              key={cropName}
              type="button"
              className={`crop-card-item ${isSelected ? 'selected' : ''}`}
              onClick={() => onSelectCrop(cropName)}
            >
              <div 
                className="crop-avatar-circle"
                style={{ 
                  background: meta.bg || '#f1f5f9', 
                  border: isSelected ? '1px solid #10b981' : '1px solid transparent' 
                }}
              >
                {__uiTranslate(meta.icon || '🌱')}
              </div>

              <div className="crop-info-meta">
                <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', gap: 4 }}>
                  <span className="crop-name-title">{__uiTranslate(cropName)}</span>
                  {__uiTranslate(isSelected && <Check size={14} color="#059669" style={{ flexShrink: 0 }} />)}
                </div>
                <div className="crop-sinhala-subtitle">{__uiTranslate(meta.sinhala || cropName)}</div>
                <div style={{ display: 'flex', gap: 4, flexWrap: 'wrap', marginTop: 2 }}>
                  <span className="crop-tag-pill">{__uiTranslate(meta.category)}</span>
                  <span style={{ fontSize: '9.5px', color: '#64748b', background: '#f1f5f9', padding: '1px 5px', borderRadius: 4 }}>
                    {__uiTranslate(validDistricts.length)} {__uiTranslate(validDistricts.length === 1 ? 'dist' : 'dists')}
                  </span>
                </div>
              </div>
            </button>
          );
        }))}
      </div>

      {__uiTranslate(filteredCrops.length === 0 && (
        <div style={{ padding: '32px 16px', textAlign: 'center', color: '#64748b', fontSize: '13px' }}>{__uiTranslate(" No crops matching “")}{__uiTranslate(searchQuery)}{__uiTranslate("” in category ")}{__uiTranslate(activeCategory)}{__uiTranslate(". ")}</div>
      ))}
    </div>
  );
}
