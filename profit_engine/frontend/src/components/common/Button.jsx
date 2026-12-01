import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';

export default function Button({
  children,
  variant = 'primary', // 'primary' | 'secondary' | 'ghost' | 'danger'
  size = 'md',        // 'sm' | 'md' | 'lg'
  icon: Icon,
  disabled = false,
  onClick,
  className = '',
  type = 'button',
  title,
  ...props
}) {
  __useUiLocale();
  const baseClass = `btn-${variant}`;
  const sizeClass = `btn-${size}`;

  return (
    <button
      type={type}
      className={`aswenna-btn ${baseClass} ${sizeClass} ${className}`}
      disabled={disabled}
      onClick={onClick}
      title={__uiTranslate(title)}
      {...props}
    >
      {__uiTranslate(Icon && <Icon size={size === 'sm' ? 14 : size === 'lg' ? 20 : 16} />)}
      {__uiTranslate(children)}
    </button>
  );
}
