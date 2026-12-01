import { useSyncExternalStore } from 'react';
import { overrides } from './overrides';

export const SUPPORTED_LANGUAGES = ['en', 'si', 'ta'];
export const LANGUAGE_STORAGE_KEY = 'aswenna.uiLanguage';
const dictionaries = { si: {}, ta: {} };
const loaders = { si: () => import('./si.json'), ta: () => import('./ta.json') };
const loading = {}, loaded = { en: true };
let revision = 0;
for (const [english, si, ta] of overrides) { dictionaries.si[english] = si; dictionaries.ta[english] = ta; }
const normalize = value => value.replace(/\s+/g, ' ').trim();
const listeners = new Set();
let language = 'en';
try { const saved = localStorage.getItem(LANGUAGE_STORAGE_KEY); if (SUPPORTED_LANGUAGES.includes(saved)) language = saved; } catch { /* Storage can be unavailable. */ }
const escapeRegex = text => text.replace(/[-/\\^$*+?.()|[\]{}]/g, '\\$&');
let templates = [];
function rebuildTemplates() {
templates = [...new Set([...Object.keys(dictionaries.si), ...Object.keys(dictionaries.ta)])].filter(key => /\{\d+\}/.test(key)).map(key => {
  const ids = [...key.matchAll(/\{(\d+)\}/g)].map(match => match[1]);
  const pattern = key.split(/\{\d+\}/).map(escapeRegex).join('(.+?)');
  return { key, ids, pattern: new RegExp('^' + pattern + '$') };
}).sort((a, b) => b.key.replace(/\{\d+\}/g, '').length - a.key.replace(/\{\d+\}/g, '').length);
}
rebuildTemplates();
const aliases = new Map();
for (const [en, si, ta] of overrides) { aliases.set(normalize(si), en); aliases.set(normalize(ta), en); }
const curatedKeys = new Map(overrides.map(([en]) => [en.toLowerCase(), en]));

export function translateIn(value, locale = language) {
  if (Array.isArray(value)) return value.map(item => translateIn(item, locale));
  if (typeof value !== 'string' || locale === 'en' || !dictionaries[locale]) return value;
  const key = normalize(value);
  if (!key) return value;
  const prefix = value.match(/^\s*/)[0], suffix = value.match(/\s*$/)[0];
  const dictionary = dictionaries[locale];
  const curatedKey = curatedKeys.get(key.toLowerCase());
  if (curatedKey) return prefix + dictionary[curatedKey] + suffix;
  const direct = dictionary[key] || dictionary[aliases.get(key)];
  if (direct) return prefix + direct + suffix;
  if (!/[A-Za-z]/.test(key)) return value;
  for (const template of templates) {
    const match = template.pattern.exec(key);
    if (!match || !dictionary[template.key]) continue;
    const values = Object.fromEntries(template.ids.map((id, index) => [id, match[index + 1]]));
    return prefix + dictionary[template.key].replace(/\{(\d+)\}/g, (_, id) => translateIn(values[id], locale)) + suffix;
  }
  return value;
}
export const translate = value => translateIn(value, language);
export function matchesLocalized(query, ...values) {
  const needle = String(query || '').normalize('NFKC').toLowerCase().trim();
  if (!needle) return true;
  return values.filter(value => value != null).some(value => SUPPORTED_LANGUAGES.some(locale =>
    String(translateIn(value, locale)).normalize('NFKC').toLowerCase().includes(needle)));
}
export const getUiLanguage = () => language;
export async function ensureLanguageCatalog(locale) {
  if (loaded[locale] || !loaders[locale]) return;
  if (!loading[locale]) loading[locale] = loaders[locale]().then(module => {
    Object.assign(dictionaries[locale], module.default);
    for (const [en, si, ta] of overrides) dictionaries[locale][en] = locale === 'si' ? si : ta;
    loaded[locale] = true;
    rebuildTemplates();
    revision += 1;
    listeners.forEach(listener => listener());
  }).catch(() => { delete loading[locale]; });
  return loading[locale];
}
function applyDocumentLanguage() {
  if (typeof document === 'undefined') return;
  document.documentElement.lang = language === 'en' ? 'en-LK' : language === 'si' ? 'si-LK' : 'ta-LK';
  document.documentElement.dataset.uiLanguage = language;
}
export function setUiLanguage(next, persist = true) {
  if (!SUPPORTED_LANGUAGES.includes(next)) return false;
  language = next;
  if (persist) { try { localStorage.setItem(LANGUAGE_STORAGE_KEY, next); } catch { /* Usable without persistence. */ } }
  applyDocumentLanguage();
  revision += 1;
  listeners.forEach(listener => listener());
  void ensureLanguageCatalog(next);
  return true;
}
export const subscribeUiLanguage = listener => { listeners.add(listener); return () => listeners.delete(listener); };
export function useUiLocale() {
  const snapshot = useSyncExternalStore(subscribeUiLanguage, () => language + ':' + revision, () => 'en:0');
  const locale = snapshot.split(':')[0];
  return { locale, setLocale: setUiLanguage, t: translate, loading: !loaded[locale] };
}
applyDocumentLanguage();
void ensureLanguageCatalog(language);
if (typeof window !== 'undefined') {
  const sync = event => { if (event.key === LANGUAGE_STORAGE_KEY && SUPPORTED_LANGUAGES.includes(event.newValue)) setUiLanguage(event.newValue, false); };
  window.addEventListener('storage', sync);
  if (import.meta.hot) import.meta.hot.dispose(() => window.removeEventListener('storage', sync));
}
