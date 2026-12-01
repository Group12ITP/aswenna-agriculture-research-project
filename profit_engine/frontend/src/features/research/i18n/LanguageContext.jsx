// Adapter: the imported pages follow Aswenna's single language preference.
import { useCallback } from 'react';
import { useUiLocale, translateIn } from '../../../i18n/locale';
import en from './en';
import si from './si';

export function useT() {
  const { locale, setLocale } = useUiLocale();
  const t = useCallback((key, varsOrFallback = {}) => {
    if (!key) return '';
    let text = (locale === 'si' ? si[key] : en[key]) ?? en[key];
    if (text == null) text = typeof varsOrFallback === 'string' ? varsOrFallback : key.split('.').slice(1).join('.') || key;
    if (locale === 'ta') text = translateIn(text, 'ta');
    if (typeof text !== 'string') return text;
    if (varsOrFallback && typeof varsOrFallback === 'object')
      return text.replace(/\{(\w+)\}/g, (match, name) => varsOrFallback[name] ?? match);
    return text;
  }, [locale]);
  return { lang: locale, setLang: setLocale, t, isSinhala: locale === 'si' };
}
