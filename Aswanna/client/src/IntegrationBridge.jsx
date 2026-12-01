import { useEffect } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useTranslation } from 'react-i18next';
import { integrated, officerWorkspace } from './integration.js';

export default function IntegrationBridge() {
  const location = useLocation();
  const navigate = useNavigate();
  const { i18n } = useTranslation();
  useEffect(() => {
    if (!integrated || window.parent === window) return;
    const receive = event => {
      if (event.origin !== window.location.origin || event.source !== window.parent || event.data?.type !== 'aswanna:navigate') return;
      const { path, language } = event.data;
      if (['en', 'si', 'ta'].includes(language)) i18n.changeLanguage(language);
      if (!officerWorkspace && typeof path === 'string' && /^\/(tracker(?:\/[^?#]*)?|setup|prediction|recommendation|alerts)$/.test(path) && path !== location.pathname) navigate(path);
    };
    window.addEventListener('message', receive);
    window.parent.postMessage({ type: 'aswanna:route', path: location.pathname }, window.location.origin);
    return () => window.removeEventListener('message', receive);
  }, [location.pathname, navigate, i18n]);
  return null;
}
