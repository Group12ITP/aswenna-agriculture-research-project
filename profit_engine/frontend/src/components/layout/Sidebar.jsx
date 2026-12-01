import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import {
  Home,
  LayoutDashboard,
  Calculator,
  Sprout,
  BarChart3,
  Truck,
  Sparkles,
  Settings,
  BrainCircuit,
  Compass,
  FileText,
  Ruler
} from 'lucide-react';
import aswennaLogoWhite from '../../images/aswenna-logo-white.png';
import { ASWANNA_PAGES } from '../../features/aswanna/navigation.js';

export default function Sidebar({ activeTab, onSelectTab }) {
  __useUiLocale();
  const navItems = [
    { id: 'home', label: 'Home / Launchpad', icon: Home },
    { id: 'field-size', label: 'Find My Field Size', icon: Ruler },
    { id: 'field-simulator', label: 'Field Simulator', icon: LayoutDashboard },
    { id: 'journey', label: 'Farm Journey (Adventure)', icon: Compass },
    { id: 'calculator', label: 'Farmer Profit Calculator', icon: Calculator },
    { id: 'cost', label: 'Cultivation Cost Estimator', icon: Sprout },
    { id: 'price', label: 'Market Prices', icon: BarChart3 },
    { id: 'research-inputs', label: 'Input & Labour Planner', icon: Sprout },
    { id: 'research-budget', label: 'Input Budget Check', icon: Calculator },
    { id: 'research-leaf', label: 'Leaf Disease Check', icon: Sparkles },
    { id: 'research-compare', label: 'Input Plan Comparisons', icon: FileText },
    { id: 'research-insights', label: 'Input Model Insights', icon: BrainCircuit },
    ...Object.entries(ASWANNA_PAGES).map(([id, page]) => ({ id, label: page.label, icon: FileText })),
    { id: 'reports', label: 'Cultivation Reports', icon: FileText },
    { id: 'models', label: 'AI Model Registry', icon: BrainCircuit },
    { id: 'logistics', label: 'Logistics & Centres', icon: Truck },
    { id: 'shared-truck', label: 'Shared Truck Planner', icon: Truck },
    { id: 'advisory', label: 'Advisory & Insights', icon: Sparkles },
    { id: 'settings', label: 'Profile & Settings', icon: Settings }
  ];

  return (
    <aside className="aswenna-sidebar">
      <div 
        className="sidebar-brand-box" 
        onClick={() => onSelectTab('home')}
        style={{ cursor: 'pointer' }}
        title={__uiTranslate("Go to Home")}
      >
        <div className="sidebar-brand-logo-wrap">
          <img
            src={aswennaLogoWhite}
            alt={__uiTranslate("Aswenna (අස්වැන්න)")}
            className="sidebar-brand-white-logo"
          />
        </div>
      </div>

      <nav className="sidebar-nav-list">
        {__uiTranslate(navItems.map((item) => {
          const Icon = item.icon;
          const isActive = activeTab === item.id;
          return (
            <button
              key={item.id}
              type="button"
              className={`nav-item-btn ${isActive ? 'active' : ''}`}
              onClick={() => onSelectTab(item.id)}
            >
              <Icon size={18} />
              <span>{__uiTranslate(item.label)}</span>
            </button>
          );
        }))}
      </nav>

      <div className="sidebar-footer">
        <p>{__uiTranslate("Aswenna Agricultural DSS • v2.1")}</p>
        <p style={{ opacity: 0.6, marginTop: 4 }}>{__uiTranslate("Department of Agriculture & CBSL")}</p>
      </div>
    </aside>
  );
}
