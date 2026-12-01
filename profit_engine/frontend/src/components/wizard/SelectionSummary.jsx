import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { useCalculatorStore } from '../../state/calculatorStore';
import { Sprout, MapPin, Calendar, Layers, Truck, Store, Leaf } from 'lucide-react';
import { CROPS_METADATA } from '../../data/cropsData';

export default function SelectionSummary() {
  __useUiLocale();
  const selectedCrop = useCalculatorStore(s => s.selectedCrop);
  const selectedDistrict = useCalculatorStore(s => s.selectedDistrict);
  const selectedSeason = useCalculatorStore(s => s.selectedSeason);
  const selectedIrrigation = useCalculatorStore(s => s.selectedIrrigation);
  const acreage = useCalculatorStore(s => s.acreage);
  const selectedVehicleId = useCalculatorStore(s => s.selectedVehicleId);
  const selectedCentreName = useCalculatorStore(s => s.selectedCentreName);
  const enableLeafy = useCalculatorStore(s => s.enableLeafy);
  const selectedLeafyName = useCalculatorStore(s => s.selectedLeafyName);
  const leafyPerches = useCalculatorStore(s => s.leafyPerches);
  const currentStep = useCalculatorStore(s => s.currentStep);
  const setStep = useCalculatorStore(s => s.setStep);

  const cropMeta = CROPS_METADATA[selectedCrop] || {};

  return (
    <div className="selection-summary-bar">
      <div className="summary-title-col">
        <span className="summary-lbl">{__uiTranslate("Active Selection")}</span>
      </div>

      <div className="summary-chips-wrap">
        {/* Crop Chip */}
        <button
          type="button"
          className={`summary-chip ${currentStep === 1 ? 'chip-active' : ''}`}
          onClick={() => setStep(1)}
          title={__uiTranslate("Click to change Crop")}
        >
          <span className="chip-icon">{__uiTranslate(cropMeta.icon || '🌱')}</span>
          <span className="chip-val">{__uiTranslate(selectedCrop)}</span>
        </button>

        {/* District Chip */}
        {__uiTranslate(currentStep >= 2 && (
          <button
            type="button"
            className={`summary-chip ${currentStep === 2 ? 'chip-active' : ''}`}
            onClick={() => setStep(2)}
            title={__uiTranslate("Click to change District")}
          >
            <MapPin size={12} className="chip-icon" />
            <span className="chip-val">{__uiTranslate(selectedDistrict)}</span>
          </button>
        ))}

        {/* Conditions Chip */}
        {__uiTranslate(currentStep >= 3 && (
          <button
            type="button"
            className={`summary-chip ${currentStep === 3 ? 'chip-active' : ''}`}
            onClick={() => setStep(3)}
            title={__uiTranslate("Click to change Conditions")}
          >
            <Calendar size={12} className="chip-icon" />
            <span className="chip-val">{__uiTranslate(selectedSeason)}{__uiTranslate(" • ")}{__uiTranslate(selectedIrrigation)}</span>
          </button>
        ))}

        {/* Acreage Chip */}
        {__uiTranslate(currentStep >= 4 && (
          <button
            type="button"
            className={`summary-chip ${currentStep === 4 ? 'chip-active' : ''}`}
            onClick={() => setStep(4)}
            title={__uiTranslate("Click to change Acreage")}
          >
            <Layers size={12} className="chip-icon" />
            <span className="chip-val">{__uiTranslate(acreage)}{__uiTranslate(" ac")}</span>
          </button>
        ))}

        {/* Vehicle Chip */}
        {__uiTranslate(currentStep >= 5 && (
          <button
            type="button"
            className={`summary-chip ${currentStep === 5 ? 'chip-active' : ''}`}
            onClick={() => setStep(5)}
            title={__uiTranslate("Click to change Vehicle")}
          >
            <Truck size={12} className="chip-icon" />
            <span className="chip-val">{__uiTranslate(selectedVehicleId.replace(/_/g, ' ').toUpperCase())}</span>
          </button>
        ))}

        {/* Centre Chip */}
        {__uiTranslate(currentStep >= 6 && (
          <button
            type="button"
            className={`summary-chip ${currentStep === 6 ? 'chip-active' : ''}`}
            onClick={() => setStep(6)}
            title={__uiTranslate("Click to change Economic Centre")}
          >
            <Store size={12} className="chip-icon" />
            <span className="chip-val">{__uiTranslate(selectedCentreName.replace(' Economic Centre', '').replace(' Dedicated', ''))}</span>
          </button>
        ))}

        {/* Leafy Chip */}
        {__uiTranslate(currentStep >= 7 && (
          <button
            type="button"
            className={`summary-chip ${currentStep === 7 ? 'chip-active' : ''}`}
            onClick={() => setStep(7)}
            title={__uiTranslate("Click to change Leafy Greens")}
          >
            <Leaf size={12} className="chip-icon" />
            <span className="chip-val">{__uiTranslate(enableLeafy ? `${selectedLeafyName} (${leafyPerches}p)` : 'No Side Crop')}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
