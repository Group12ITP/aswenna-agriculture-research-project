import React from 'react';
import { useT } from '../i18n/LanguageContext';

export default function OptimizationFeedback({ pricing, workingDays }) {
  const { t } = useT();
  const labourItem = pricing?.labour;
  const workingDaysDisplay = workingDays != null && workingDays !== '' ? workingDays : 'n/a';

  if (!labourItem?.workers_needed) {
    return null;
  }

  return (
    <div className="optimization-card">
      <div className="feedback-items-list">
        <div className="feedback-item positive">
          <svg fill="none" stroke="currentColor" viewBox="0 0 24 24">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M5 13l4 4L19 7" />
          </svg>
          <span>
            {t('opt.workforce_feedback', {
              workers: labourItem.workers_needed,
              labourDays: labourItem.labour_days,
              workingDays: workingDaysDisplay,
            })}
          </span>
        </div>
      </div>
    </div>
  );
}

