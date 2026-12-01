import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React from 'react';
import PlanStorageControls from './PlanStorageControls';
import { Bell } from 'lucide-react';
import LanguageSwitcher from '../../i18n/LanguageSwitcher';

export default function Topbar({ isCalculating, apiOnline, lastUpdated, reportMode = false, workspaceNote = null }) {
  __useUiLocale();
  return (
    <header className="aswenna-topbar">
      <div className="topbar-subtitle">
        {workspaceNote ? <span>{__uiTranslate(workspaceNote)}</span> : __uiTranslate(reportMode ? <span>{__uiTranslate("Report workspace · save drafts when ready")}</span> : <PlanStorageControls />)}
      </div>

      <div className="topbar-right-actions">
        <LanguageSwitcher />
        <div hidden={reportMode} style={reportMode ? { display: 'none' } : undefined} className={apiOnline ? "status-pill-online" : "status-pill-offline"}>
          <span className="status-pulse-dot" />
          <span>{__uiTranslate(isCalculating ? "Computing ML..." : (apiOnline ? "ML API Online" : "ML API Offline"))}</span>
          <span style={{ opacity: 0.65, fontSize: '11px', marginLeft: 4 }}>{__uiTranslate(" Last updated: ")}{__uiTranslate(lastUpdated)}
          </span>
        </div>

        <button
          type="button"
          style={{ background: 'none', border: 'none', color: '#64748b', cursor: 'pointer', padding: 4 }}
          title={__uiTranslate("Notifications")}
        >
          <Bell size={18} />
        </button>

        <div className="topbar-avatar" title={__uiTranslate("Farmer Profile")}>
          <span style={{ fontWeight: 700, fontSize: 13 }}>{__uiTranslate("SL")}</span>
        </div>
      </div>
    </header>
  );
}
