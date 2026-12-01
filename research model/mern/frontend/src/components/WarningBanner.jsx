import React, { useState } from 'react';
import { useT } from '../i18n/LanguageContext';

export default function WarningBanner({ warnings = [] }) {
  if (!warnings || warnings.length === 0) return null;

  const { t } = useT();
  const [isExpanded, setIsExpanded] = useState(false);

  const categorized = warnings.map((msg, index) => {
    const lower = msg.toLowerCase();
    const isExperimental = lower.includes('experimental');
    const isDanger = lower.includes('fallback');

    let typeClass = 'warning';
    let icon = (
      <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z" />
      </svg>
    );

    if (
      isExperimental ||
      msg.startsWith('Wage rate: no prior wage history') ||
      msg.startsWith('Wage based on')
    ) {
      typeClass = 'info';
      icon = (
        <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
      );
    } else if (isDanger) {
      typeClass = 'danger';
      icon = (
        <svg width="18" height="18" fill="none" stroke="currentColor" viewBox="0 0 24 24">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
        </svg>
      );
    }

    const isAlwaysVisible = isExperimental || isDanger;

    return { msg, index, typeClass, icon, isAlwaysVisible };
  });

  const alwaysVisibleList = categorized.filter((item) => item.isAlwaysVisible);
  const collapsibleList = categorized.filter((item) => !item.isAlwaysVisible);

  return (
    <div className="notices-container">
      {/* Always visible notices (experimental crop or danger-level) */}
      {alwaysVisibleList.map((item) => (
        <div key={item.index} className={`notice-card ${item.typeClass}`}>
          {item.icon}
          <span>{item.msg}</span>
        </div>
      ))}

      {/* Compact collapsible Notices panel for lower-severity notices */}
      {collapsibleList.length > 0 && (
        <div className="notices-panel">
          <button
            type="button"
            className="notices-panel-toggle"
            onClick={() => setIsExpanded((prev) => !prev)}
            aria-expanded={isExpanded}
          >
            <div className="notices-panel-title">
              <svg width="16" height="16" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth="2" d="M13 16h-1v-4h-1m1-4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
              <span>{t('warn.notices')}</span>
              <span className="notices-count-badge">
                {collapsibleList.length} {collapsibleList.length === 1 ? t('warn.notice_singular') : t('warn.notice_plural')}
              </span>
            </div>
            <span className="notices-panel-arrow">
              {isExpanded ? '▲' : '▼'}
            </span>
          </button>

          {isExpanded && (
            <div className="notices-panel-content">
              {collapsibleList.map((item) => (
                <div key={item.index} className={`notice-card ${item.typeClass}`}>
                  {item.icon}
                  <span>{item.msg}</span>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
