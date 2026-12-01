import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';

export default function Footer() {
  __useUiLocale();
  return (
    <footer style={{
      padding: '20px 32px',
      borderTop: '1px solid #e2e8f0',
      display: 'flex',
      justifyContent: 'space-between',
      alignItems: 'center',
      fontSize: '12px',
      color: '#94a3b8'
    }}>
      <div>
        <strong>{__uiTranslate("Aswenna")}</strong>{__uiTranslate(" | Agricultural Decision Support System ")}</div>
      <div>{__uiTranslate(" Data • Analytics • Better Farming ")}</div>
    </footer>
  );
}
