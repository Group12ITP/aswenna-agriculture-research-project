import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../i18n/locale';
import React from 'react';
import AssistantPanel from '../components/AssistantPanel';
import { Sparkles, Calculator, Sprout, BarChart3, ArrowUpRight } from 'lucide-react';

const tools = [
  { tab: 'calculator', title: 'Plan your profit', description: 'Compare income, costs and selling options.', icon: Calculator },
  { tab: 'cost', title: 'Explore cultivation costs', description: 'See your estimate and cost breakdown.', icon: Sprout },
  { tab: 'price', title: 'Explore market prices', description: 'View historical prices and forecasts.', icon: BarChart3 },
];

export default function AdvisoryPage({ onNavigateTab }) {
  __useUiLocale();
  return (
    <div>
      <AssistantPanel />
      <nav className="advisory-tools" aria-label={__uiTranslate("Explore farming tools")}>
        {__uiTranslate(tools.map(({ tab, title, description, icon: Icon }) => (
          <button key={tab} type="button" className="advisory-tool" onClick={() => onNavigateTab?.(tab)}>
            <Icon size={21} /><span><strong>{__uiTranslate(title)}</strong><small>{__uiTranslate(description)}</small></span><ArrowUpRight size={16} />
          </button>
        )))}
      </nav>
    </div>
  );
}
