import { matchesLocalized, translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../../i18n/locale';
import React, { useState, useMemo } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Search, Check, Sparkles, BookOpen, AlertCircle, ArrowRight, Calendar, Sprout } from 'lucide-react';
import { useJourneyStore } from '../state/journeyStore.js';
import { CROPS_METADATA } from '../../../data/cropsData.js';

// Crops with full verified Department of Agriculture crop calendars
const CROPS_WITH_CALENDARS = new Set([
  'Big Onion',
  'Black Gram',
  'Green Chilli',
  'Cowpea',
  'Kurakkan',
  'Green Gram',
  'Groundnut',
  'Maize',
  'Paddy',
  'Potato',
  'Red Onion',
  'Gingelly',
  'Soybean'
]);

export default function Stage01Choose({ onNext }) {
  __useUiLocale();
  const selectedCrop = useJourneyStore(s => s.selectedCrop);
  const setCrop = useJourneyStore(s => s.setCrop);
  const whereAmIToday = useJourneyStore(s => s.whereAmIToday);

  const [searchQuery, setSearchQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [showAlreadyPlantedModal, setShowAlreadyPlantedModal] = useState(false);
  const [customPlantingDate, setCustomPlantingDate] = useState(() => {
    const d = new Date();
    d.setDate(d.getDate() - 14);
    return d.toISOString().split('T')[0];
  });

  // Only include crops that have official Department of Agriculture guides
  const cropList = useMemo(() => {
    return Object.entries(CROPS_METADATA)
      .filter(([name]) => CROPS_WITH_CALENDARS.has(name))
      .map(([name, data]) => ({
        name,
        ...data,
        hasCalendar: true
      }));
  }, []);

  // Compute categories that exist within guided crops
  const availableCategories = useMemo(() => {
    const cats = new Set(cropList.map(c => c.category).filter(Boolean));
    return ['All', ...Array.from(cats)];
  }, [cropList]);

  const filteredCrops = useMemo(() => {
    return cropList.filter(c => {
      const matchesSearch = matchesLocalized(searchQuery, c.name, c.sinhala) ||
        (c.sinhala && c.sinhala.includes(searchQuery));
      const matchesCategory = selectedCategory === 'All' || c.category === selectedCategory;
      return matchesSearch && matchesCategory;
    });
  }, [cropList, searchQuery, selectedCategory]);

  const handleSelectCrop = (cropName) => {
    setCrop(cropName);
  };

  const handleAlreadyPlantedSubmit = (e) => {
    e.preventDefault();
    if (!customPlantingDate) return;
    setShowAlreadyPlantedModal(false);
    whereAmIToday(new Date(), customPlantingDate);
  };

  return (
    <div className="stage-page-layout">
      {/* Stage Header */}
      <div className="stage-header-block">
        <div className="stage-badge-pill">{__uiTranslate("Stage 1 of 11")}</div>
        <h1 className="stage-main-title">{__uiTranslate("What Should I Grow?")}</h1>
        <p className="stage-subtitle">{__uiTranslate(" Choose from 13 Department of Agriculture commercial crops with validated DOA crop calendars and complete agronomic guides. ")}</p>

        {/* Why This Matters Tip Box */}
        <div className="why-matters-callout" role="note">
          <div className="callout-icon-wrap">
            <Sparkles size={18} className="text-emerald-400" />
          </div>
          <div className="callout-body">
            <strong>{__uiTranslate("Why this matters:")}</strong>{__uiTranslate(" Choosing a crop with a validated DOA calendar gives you exact fertilizer dates, pest alerts, and reference yields tailored to your district's monsoon cycles. ")}</div>
        </div>
      </div>

      {/* Filter and "Already Planted" Jump Bar */}
      <div className="stage-action-bar">
        {/* Search */}
        <div className="stage-search-box">
          <Search size={16} className="search-icon" />
          <input
            type="text"
            placeholder={__uiTranslate("Search by English or Sinhala (e.g., Red Onion, රතු ළූණු, වී)...")}
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className="stage-search-input"
            aria-label={__uiTranslate("Search crops")}
          />
        </div>

        {/* "I've Already Planted" Quick Entry */}
        <button
          type="button"
          className="already-planted-btn"
          onClick={() => setShowAlreadyPlantedModal(true)}
          title={__uiTranslate("Jump directly to your active crop stage based on when you planted")}
        >
          <Calendar size={16} />
          <span>{__uiTranslate("I've Already Planted")}</span>
        </button>
      </div>

      {/* Category Tabs */}
      <div className="category-chips-row" role="tablist" aria-label={__uiTranslate("Crop Categories")}>
        {__uiTranslate(availableCategories.map(cat => (
          <button
            key={cat}
            type="button"
            role="tab"
            aria-selected={selectedCategory === cat}
            className={`category-chip-btn ${selectedCategory === cat ? 'active' : ''}`}
            onClick={() => setSelectedCategory(cat)}
          >
            {__uiTranslate(cat)}
          </button>
        )))}
      </div>

      {/* Crop Cards Grid */}
      <div className="crop-cards-grid" role="radiogroup" aria-label={__uiTranslate("Available Crops")}>
        {__uiTranslate(filteredCrops.map(crop => {
          const isSelected = selectedCrop === crop.name;

          return (
            <motion.div
              key={crop.name}
              whileHover={{ y: -4, transition: { duration: 0.15 } }}
              whileTap={{ scale: 0.98 }}
              className={`crop-selection-card ${isSelected ? 'selected' : ''}`}
              onClick={() => handleSelectCrop(crop.name)}
              role="radio"
              aria-checked={isSelected}
              tabIndex={0}
              onKeyDown={(e) => {
                if (e.key === 'Enter' || e.key === ' ') {
                  e.preventDefault();
                  handleSelectCrop(crop.name);
                }
              }}
            >
              {/* Card Badges */}
              <div className="crop-card-top-badges">
                <span className="calendar-badge guide-available">
                  <BookOpen size={11} />
                  <span>{__uiTranslate("DOA Guide")}</span>
                </span>

                {__uiTranslate(isSelected && (
                  <div className="selected-check-badge">
                    <Check size={14} />
                  </div>
                ))}
              </div>

              {/* Seed-to-Plant Icon / Glyph */}
              <div className="crop-card-icon-wrap" style={{ backgroundColor: crop.bg || '#064e3b' }}>
                <span className="crop-card-emoji">{__uiTranslate(crop.icon || '🌱')}</span>
                {__uiTranslate(isSelected && (
                  <motion.div
                    className="seed-growth-halo"
                    initial={{ scale: 0.6, opacity: 0 }}
                    animate={{ scale: 1.15, opacity: 1 }}
                    transition={{ type: 'spring', damping: 15 }}
                  />
                ))}
              </div>

              {/* Crop Titles */}
              <div className="crop-card-meta">
                <h3 className="crop-card-name">{__uiTranslate(crop.name)}</h3>
                <span className="crop-card-sinhala">{__uiTranslate(crop.sinhala)}</span>
              </div>

              {/* Agronomic Summary */}
              <div className="crop-card-footer">
                <span className="crop-card-cat">{__uiTranslate(crop.category)}</span>
                <span className="crop-card-season">{__uiTranslate(crop.season || 'Maha & Yala')}</span>
              </div>
            </motion.div>
          );
        }))}
      </div>

      {/* Selected Crop Summary & Next Button Footer */}
      <div className="stage-bottom-action-panel">
        <div className="selection-status-snippet">
          <span className="status-label">{__uiTranslate("Selected Crop:")}</span>
          <strong className="status-value">{__uiTranslate(selectedCrop)}</strong>
          <span className="guide-status-tag verified">
            <Check size={12} />
            <span>{__uiTranslate("Full DOA Crop Calendar Guide Active")}</span>
          </span>
        </div>

        <button
          type="button"
          onClick={onNext}
          className="stage-next-btn"
          aria-label={__uiTranslate("Proceed to Stage 2: Locate Field")}
        >
          <span>{__uiTranslate("Next: Locate Field")}</span>
          <ArrowRight size={18} />
        </button>
      </div>

      {/* "I've Already Planted" Modal */}
      <AnimatePresence>
        {__uiTranslate(showAlreadyPlantedModal && (
          <div className="modal-backdrop-overlay" onClick={() => setShowAlreadyPlantedModal(false)}>
            <motion.div
              className="already-planted-modal"
              initial={{ scale: 0.9, opacity: 0 }}
              animate={{ scale: 1, opacity: 1 }}
              exit={{ scale: 0.9, opacity: 0 }}
              onClick={(e) => e.stopPropagation()}
            >
              <h3 className="modal-title">{__uiTranslate("When Did You Plant?")}</h3>
              <p className="modal-desc">{__uiTranslate(" Select the date you planted your ")}{__uiTranslate(selectedCrop)}{__uiTranslate(". The journey will automatically calculate your crop age and jump straight to your active stage! ")}</p>

              <form onSubmit={handleAlreadyPlantedSubmit}>
                <div className="modal-input-group">
                  <label htmlFor="planting-date-input" className="modal-input-label">{__uiTranslate(" Planting Date ")}</label>
                  <input
                    id="planting-date-input"
                    type="date"
                    value={customPlantingDate}
                    onChange={(e) => setCustomPlantingDate(e.target.value)}
                    max={new Date().toISOString().split('T')[0]}
                    className="modal-date-input"
                    required
                  />
                </div>

                <div className="modal-action-row">
                  <button
                    type="button"
                    onClick={() => setShowAlreadyPlantedModal(false)}
                    className="modal-cancel-btn"
                  >{__uiTranslate(" Cancel ")}</button>
                  <button type="submit" className="modal-confirm-btn">
                    <span>{__uiTranslate("Jump to Today's Stage")}</span>
                    <ArrowRight size={16} />
                  </button>
                </div>
              </form>
            </motion.div>
          </div>
        ))}
      </AnimatePresence>
    </div>
  );
}
