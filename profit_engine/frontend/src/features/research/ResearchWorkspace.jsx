import React from 'react';
import SimulationPage from './pages/SimulationPage';
import BudgetPage from './pages/BudgetPage';
import LeafCheckPage from './pages/LeafCheckPage';
import ComparePage from './pages/ComparePage';
import InsightsPage from './pages/InsightsPage';
import { useSimulation } from './hooks/useSimulation';
import { useScenarios } from './hooks/useScenarios';
import { ResearchNavigation } from './navigation';
import { useT } from './i18n/LanguageContext';
import { translate } from '../../i18n/locale';
import './research-scoped.css';
import './workspace.css';

const screens = {
  'research-inputs': [SimulationPage, 'sim', 'Input & Labour Planner'],
  'research-budget': [BudgetPage, 'budget', 'Input Budget Check'],
  'research-leaf': [LeafCheckPage, 'leaf', 'Leaf Disease Check'],
  'research-compare': [ComparePage, 'compare', 'Input Plan Comparisons'],
  'research-insights': [InsightsPage, 'insights', 'Input Model Insights'],
};

export default function ResearchWorkspace({ activeTab, onNavigateTab }) {
  const simulationHook = useSimulation({ enabled: activeTab !== 'research-leaf' });
  const scenariosHook = useScenarios();
  const { lang, t } = useT();
  const [Page, titleKey, title] = screens[activeTab] || screens['research-inputs'];
  return (
    <ResearchNavigation.Provider value={onNavigateTab}>
      <section className="research-workspace" lang={lang} data-testid="research-workspace">
        <header className="research-page-heading">
          <div><p className="research-eyebrow">ASWENNA</p>
            <h1>{translate(title)}</h1>
            <p>{t('layout.page_' + titleKey + '_sub')}</p></div>
          {simulationHook.loading && <span role="status" className="research-loading">{t('sim.loading', 'Updating estimate…')}</span>}
        </header>
        {simulationHook.error && activeTab !== 'research-leaf' && (
          <div className="research-service-error" role="alert">
            <span>{simulationHook.error}</span>
            <button type="button" onClick={simulationHook.retry}>{translate('Retry')}</button>
          </div>
        )}
        {lang === 'ta' && <p className="research-language-note">இந்தப் பகுதியில் சில ஆராய்ச்சி விவரங்கள் ஆங்கிலத்தில் உள்ளன. மொழிபெயர்ப்புகள் மதிப்பாய்வில் உள்ளன.</p>}
        {simulationHook.simulationData || activeTab === 'research-leaf' || activeTab === 'research-compare'
          ? <Page simulationHook={simulationHook} scenariosHook={scenariosHook} />
          : !simulationHook.error && <div className="research-initial-loading" role="status">{translate('Loading research models and your first estimate…')}</div>}
      </section>
    </ResearchNavigation.Provider>
  );
}
