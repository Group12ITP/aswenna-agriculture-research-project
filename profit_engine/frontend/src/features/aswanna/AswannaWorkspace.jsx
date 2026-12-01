import { useCallback, useEffect, useRef, useState } from 'react';
import { translate as t, useUiLocale } from '../../i18n/locale';
import { ASWANNA_PAGES, tabForAswannaPath } from './navigation.js';

export default function AswannaWorkspace({ activeTab, onNavigateTab }) {
  const { locale: language } = useUiLocale();
  const frame = useRef(null);
  const childPath = useRef(null);
  const [status, setStatus] = useState('loading');
  const [retry, setRetry] = useState(0);
  const page = ASWANNA_PAGES[activeTab] || ASWANNA_PAGES['aswanna-tracker'];
  const officer = activeTab === 'aswanna-call-availability';
  const [initialPath] = useState(page.path);
  const [initialSource] = useState(`/aswanna${initialPath}?lang=${encodeURIComponent(language)}`);
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/aswanna/integration-health', { signal: controller.signal }).then(response => {
      if (!response.ok) throw new Error('offline');
      return response.json();
    }).then(() => setStatus('ready')).catch(error => { if (error.name !== 'AbortError') setStatus('error'); });
    return () => controller.abort();
  }, [retry]);
  const send = useCallback(() => frame.current?.contentWindow?.postMessage({ type: 'aswanna:navigate', path: childPath.current && tabForAswannaPath(childPath.current) === activeTab ? childPath.current : page.path, language }, window.location.origin), [activeTab, language, page.path]);
  useEffect(() => { send(); }, [send, status]);
  useEffect(() => {
    const receive = event => {
      if (event.origin !== window.location.origin || event.source !== frame.current?.contentWindow || event.data?.type !== 'aswanna:route') return;
      const tab = typeof event.data.path === 'string' ? tabForAswannaPath(event.data.path) : null;
      childPath.current = event.data.path;
      if (tab && tab !== activeTab) onNavigateTab(tab);
    };
    window.addEventListener('message', receive);
    return () => window.removeEventListener('message', receive);
  }, [activeTab, onNavigateTab]);
  return <section style={{ padding: '20px clamp(12px, 3vw, 32px)' }}>
    <h1 style={{ margin: '0 0 8px' }}>{t(page.label)}</h1>
    {!officer && <p style={{ color: '#53665c' }}>{t('Aswanna farm records: record actual spending, review receipts, and track your cultivation season.')}</p>}
    {status === 'loading' && <p role="status">{t('Starting farm records…')}</p>}
    {status === 'error' && <div role="alert"><p>{t('Farm records could not start. Check the local service and retry.')}</p><button type="button" onClick={() => { setStatus('loading'); setRetry(n => n + 1); }}>{t('Retry')}</button></div>}
    {status === 'ready' && <iframe ref={frame} title={t(officer ? page.label : 'Aswanna farm records')} src={initialSource}
      onLoad={send} style={{ width: '100%', minHeight: 760, height: 'calc(100vh - 200px)', border: '1px solid #dbe8df', borderRadius: 18, background: '#f8faf9' }} />}
  </section>;
}
