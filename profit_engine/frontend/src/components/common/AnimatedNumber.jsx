import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import { useCountUp } from '../../hooks/useCountUp';

export default function AnimatedNumber({
  value,
  prefix = '',
  suffix = '',
  decimals = 0,
  duration = 800,
  className = ''
}) {
  __useUiLocale();
  const animatedVal = useCountUp(typeof value === 'number' ? value : 0, duration);

  const displayString = Number(animatedVal).toLocaleString('en-US', {
    minimumFractionDigits: decimals,
    maximumFractionDigits: decimals
  });

  return (
    <span className={`animated-num ${className}`}>
      {__uiTranslate(prefix)}{__uiTranslate(displayString)}{__uiTranslate(suffix)}
    </span>
  );
}
