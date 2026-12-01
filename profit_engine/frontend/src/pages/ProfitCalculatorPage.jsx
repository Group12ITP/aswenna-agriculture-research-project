import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../i18n/locale';
import React from 'react';
import { useCalculatorStore } from '../state/calculatorStore';
import { useAdvisoryPredict } from '../hooks/useAdvisoryPredict';
import WizardShell from '../components/wizard/WizardShell';
import ResultsDashboard from '../components/results/ResultsDashboard';

export default function ProfitCalculatorPage() {
  __useUiLocale();
  const isResultView = useCalculatorStore(s => s.isResultView);

  // Initialize prediction lifecycle hook
  const { triggerFetch } = useAdvisoryPredict();

  return (
    <div className="profit-calculator-page">
      {__uiTranslate(isResultView ? (
        <ResultsDashboard triggerFetch={triggerFetch} />
      ) : (
        <WizardShell />
      ))}
    </div>
  );
}
