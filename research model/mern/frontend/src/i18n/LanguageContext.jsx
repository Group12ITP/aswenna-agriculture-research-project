import React, { createContext, useContext, useState, useEffect, useCallback } from 'react';
import en from './en';
import si from './si';

const translations = { en, si };

const LanguageContext = createContext({
  lang: 'en',
  setLang: () => {},
  t: (key) => key,
  isSinhala: false,
});

export function LanguageProvider({ children }) {
  const [lang, setLangState] = useState(() => {
    try {
      const saved = localStorage.getItem('aswanna_lang');
      if (saved === 'en' || saved === 'si') return saved;
    } catch {
      // LocalStorage not available or blocked
    }
    return 'en';
  });

  const setLang = useCallback((newLang) => {
    if (newLang === 'en' || newLang === 'si') {
      setLangState(newLang);
      try {
        localStorage.setItem('aswanna_lang', newLang);
      } catch {
        // Ignored if storage fails
      }
    }
  }, []);

  const t = useCallback(
    (key, varsOrFallback = {}) => {
      if (!key) return '';
      const dict = translations[lang] || translations.en;
      let text = dict[key];
      if (text === undefined || text === null) {
        text = translations.en[key];
      }

      // If still missing, fall back to string fallback argument or raw value (strip namespace prefix)
      if (text === undefined || text === null) {
        if (typeof varsOrFallback === 'string' && varsOrFallback.trim().length > 0) {
          return varsOrFallback;
        }
        if (key.includes('.')) {
          return key.slice(key.indexOf('.') + 1);
        }
        return key;
      }

      if (typeof text !== 'string') {
        return text;
      }

      if (varsOrFallback && typeof varsOrFallback === 'object' && Object.keys(varsOrFallback).length > 0) {
        return text.replace(/\{(\w+)\}/g, (match, param) => {
          return varsOrFallback[param] !== undefined && varsOrFallback[param] !== null
            ? varsOrFallback[param]
            : match;
        });
      }

      return text;
    },
    [lang]
  );

  useEffect(() => {
    try {
      document.documentElement.lang = lang;
      const titleKey = 'app.document_title';
      const localizedTitle = t(titleKey);
      if (localizedTitle && localizedTitle !== titleKey) {
        document.title = localizedTitle;
      }
    } catch {
      // Document modification safeguard
    }
  }, [lang, t]);

  const value = {
    lang,
    setLang,
    t,
    isSinhala: lang === 'si',
  };

  return <LanguageContext.Provider value={value}>{children}</LanguageContext.Provider>;
}

export function useT() {
  return useContext(LanguageContext);
}
