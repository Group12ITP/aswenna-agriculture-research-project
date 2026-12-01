import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';

export default function Card({
  children,
  className = '',
  elevation = 'base', // 'none' | 'base' | 'hover' | 'glass'
  onClick,
  style = {},
  ...props
}) {
  __useUiLocale();
  const elevClass = `card-elev-${elevation}`;

  return (
    <div
      className={`aswenna-card ${elevClass} ${className}`}
      onClick={onClick}
      style={style}
      {...props}
    >
      {__uiTranslate(children)}
    </div>
  );
}
