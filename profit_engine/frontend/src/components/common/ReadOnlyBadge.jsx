import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { Lock } from 'lucide-react';

export default function ReadOnlyBadge({
  label,
  value,
  subtext = 'Live Market Data',
  tooltip = 'Provided by live market data. Cannot be edited.',
  icon: CustomIcon
}) {
  __useUiLocale();
  return (
    <div className="readonly-market-badge" title={__uiTranslate(tooltip)}>
      <div className="badge-lock-icon">
        {__uiTranslate(CustomIcon ? <CustomIcon size={14} /> : <Lock size={14} />)}
      </div>
      <div className="badge-content">
        <span className="badge-label">{__uiTranslate(label)}</span>
        <span className="badge-value">{__uiTranslate(value)}</span>
      </div>
      <span className="badge-tag">{__uiTranslate("Locked")}</span>
    </div>
  );
}
