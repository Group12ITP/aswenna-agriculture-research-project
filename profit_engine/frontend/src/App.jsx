import { translate as __uiTranslate, useUiLocale as __useUiLocale } from './i18n/locale';
import React, { useState, useEffect, Suspense, lazy } from 'react';
import './styles/tokens.css';
import './styles/global.css';

import Sidebar from './components/layout/Sidebar';
import Topbar from './components/layout/Topbar';
import Footer from './components/layout/Footer';
import Skeleton from './components/common/Skeleton';
import SplashScreen from './components/layout/SplashScreen';

// Lazy-load page modules for fast initial paint
const HomePage = lazy(() => import('./pages/HomePage'));
const ProfitCalculatorPage = lazy(() => import('./pages/ProfitCalculatorPage'));
const CostEstimatorPage = lazy(() => import('./pages/CostEstimatorPage'));
const PriceForecastPage = lazy(() => import('./pages/PriceForecastPage'));
const ModelRegistryPage = lazy(() => import('./pages/ModelRegistryPage'));
const LogisticsPage = lazy(() => import('./pages/LogisticsPage'));
const AdvisoryPage = lazy(() => import('./pages/AdvisoryPage'));
const CocReportsPage = lazy(() => import('./features/cocReports/CocReportsPage'));
const FieldSizePage = lazy(() => import('./features/fieldSize/FieldSizePage'));
const FieldSimulatorPage = lazy(() => import('./features/planning/FieldSimulatorPage'));
const SharedTruckPage = lazy(() => import('./features/planning/SharedTruckPage'));
const JourneyPage = lazy(() => import('./features/journey/pages/JourneyPage'));
const ResearchWorkspace = lazy(() => import('./features/research/ResearchWorkspace'));
const AswannaWorkspace = lazy(() => import('./features/aswanna/AswannaWorkspace'));

export default function App() {
  __useUiLocale();
  const [showSplash, setShowSplash] = useState(() => {
    if (typeof window !== 'undefined') {
      const params = new URLSearchParams(window.location.search);
      if (params.get('tab') || params.get('nosplash')) return false;
    }
    return true;
  });
  const [activeTab, setActiveTab] = useState(() => {
    if (typeof window !== 'undefined') {
      const t = new URLSearchParams(window.location.search).get('tab');
      if (t) return t;
    }
    return 'home';
  });
  const [apiOnline, setApiOnline] = useState(true);
  const [simulationField, setSimulationField] = useState(null);
  const [metadata, setMetadata] = useState(null);
  const [lastUpdated, setLastUpdated] = useState('Just now');

  useEffect(() => {
    const url = new URL(window.location.href);
    url.searchParams.set('tab', activeTab);
    window.history.replaceState(null, '', url);
  }, [activeTab]);

  useEffect(() => {
    fetch('/health')
      .then(res => res.json())
      .then(() => setApiOnline(true))
      .catch(() => setApiOnline(false));

    fetch('/api/metadata')
      .then(res => res.json())
      .then(data => setMetadata(data))
      .catch(err => console.warn("Metadata API fetch offline fallback:", err));
  }, []);

  return (
    <>
      {__uiTranslate(showSplash && (
        <SplashScreen onFinish={() => setShowSplash(false)} />
      ))}

      {/* When activeTab is 'home', render the dedicated cinematic landing page without dashboard shell */}
      {__uiTranslate(activeTab === 'home' ? (
        <Suspense fallback={
          <div style={{ minHeight: '100vh', background: '#071912', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <div style={{ color: '#10b981', fontFamily: 'Outfit, sans-serif', fontSize: 20, fontWeight: 700 }}>{__uiTranslate(" Aswenna (අස්වැන්න) Loading... ")}</div>
          </div>
        }>
          <HomePage onNavigateTab={setActiveTab} />
        </Suspense>
      ) : (
        <div className="aswenna-layout">
          {/* Sidebar Navigation Shell */}
          <Sidebar
            activeTab={activeTab}
            onSelectTab={setActiveTab}
          />

          {/* Main Content Workspace */}
          <main className="aswenna-main">
            <Topbar
              isCalculating={false}
              reportMode={activeTab === 'reports'}
              workspaceNote={activeTab === 'field-size' ? 'Field measurement · standalone estimate' : activeTab.startsWith('research-') ? 'Save scenarios to keep your input plans on this browser' : null}
              apiOnline={apiOnline}
              lastUpdated={lastUpdated}
            />

            <Suspense fallback={
              <div style={{ padding: '32px' }}>
                <Skeleton height="60px" borderRadius="12px" />
                <Skeleton height="350px" borderRadius="16px" style={{ marginTop: '20px' }} />
              </div>
            }>
              {__uiTranslate(activeTab === 'journey' && (
                <JourneyPage onNavigateTab={setActiveTab} />
              ))}

              {__uiTranslate(activeTab === 'calculator' && (
                <ProfitCalculatorPage />
              ))}

              {__uiTranslate(activeTab === 'cost' && (
                <CostEstimatorPage onNavigateTab={setActiveTab} />
              ))}

              {__uiTranslate(activeTab === 'price' && (
                <PriceForecastPage onNavigateTab={setActiveTab} />
              ))}

              {__uiTranslate(activeTab === 'reports' && <CocReportsPage />)}
              {activeTab === 'field-size' && <FieldSizePage simulatorField={simulationField} onSimulate={field => {
                setSimulationField(field);
                setActiveTab('field-simulator');
              }} />}
              {activeTab === 'field-simulator' && <FieldSimulatorPage field={simulationField} onNavigate={setActiveTab} metadata={metadata} />}
              {activeTab === 'shared-truck' && <SharedTruckPage metadata={metadata} />}
              {activeTab.startsWith('research-') && <ResearchWorkspace activeTab={activeTab} onNavigateTab={setActiveTab} />}
              {activeTab.startsWith('aswanna-') && <AswannaWorkspace key={activeTab === 'aswanna-call-availability' ? 'officer' : 'records'} activeTab={activeTab} onNavigateTab={setActiveTab} />}

              {__uiTranslate(activeTab === 'models' && (
                <ModelRegistryPage />
              ))}

              {__uiTranslate(activeTab === 'logistics' && (
                <LogisticsPage />
              ))}

              {__uiTranslate((activeTab === 'advisory' || activeTab === 'dashboard' || activeTab === 'settings') && (
                <AdvisoryPage onNavigateTab={setActiveTab} />
              ))}
            </Suspense>

            <Footer />
          </main>
        </div>
      ))}
    </>
  );
}
