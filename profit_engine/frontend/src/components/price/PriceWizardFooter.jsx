import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { ArrowLeft, ArrowRight, TrendingUp } from 'lucide-react';
import { usePriceStore } from '../../state/priceStore';

export default function PriceWizardFooter() {
  __useUiLocale();
  const currentStep = usePriceStore(s => s.currentStep);
  const nextStep = usePriceStore(s => s.nextStep);
  const prevStep = usePriceStore(s => s.prevStep);

  const isLastStep = currentStep === 3;

  return (
    <footer className="wizard-sticky-footer">
      <div className="footer-content-wrap">
        <div>
          {__uiTranslate(currentStep > 1 ? (
            <button
              type="button"
              className="wizard-btn-back"
              onClick={prevStep}
            >
              <ArrowLeft size={16} />
              <span>{__uiTranslate("Back")}</span>
            </button>
          ) : (
            <span style={{ fontSize: '13px', color: '#64748b', fontWeight: 500 }}>{__uiTranslate(" Step 1 of 3 ")}</span>
          ))}
        </div>

        <div className="footer-right-actions">
          <button
            type="button"
            className={`wizard-btn-next ${isLastStep ? 'btn-finish' : ''}`}
            onClick={nextStep}
          >
            {__uiTranslate(isLastStep ? (
              <>
                <span>{__uiTranslate("Generate Forecast & Charts")}</span>
                <TrendingUp size={16} />
              </>
            ) : (
              <>
                <span>{__uiTranslate("Next Step")}</span>
                <ArrowRight size={16} />
              </>
            ))}
          </button>
        </div>
      </div>
    </footer>
  );
}
