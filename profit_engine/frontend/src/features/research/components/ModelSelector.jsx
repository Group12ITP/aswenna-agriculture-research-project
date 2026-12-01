import React from 'react';
import { useT } from '../i18n/LanguageContext';

export default function ModelSelector({ currentModel, modelUsed, modelScope, onSelectModel }) {
  const { t } = useT();

  return (
    <div className="model-status-strip">
      <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
        <span>
          <strong>{t('model.engine_label')}</strong> {modelUsed ? modelUsed.toUpperCase() : 'TREE'} ({modelUsed || currentModel})
        </span>
        <span style={{ color: 'var(--text-dim)' }}>|</span>
        <span>
          <strong>{t('model.scope_label')}</strong> {(modelScope || 'paddy').toUpperCase()}
        </span>
      </div>

      <div className="model-selector-group">
        <span style={{ fontSize: '0.78rem', fontWeight: 600, color: 'var(--text-muted)' }}>
          {t('model.family_label')}
        </span>
        <div className="model-pill-toggle">
          <button
            className={`model-pill-btn ${currentModel === 'tree' ? 'active' : ''}`}
            onClick={() => onSelectModel('tree')}
          >
            {t('model.pill_tree')}
          </button>
          <button
            className={`model-pill-btn ${currentModel === 'dl' ? 'active' : ''}`}
            onClick={() => onSelectModel('dl')}
          >
            {t('model.pill_dl')}
          </button>
          <button
            className={`model-pill-btn ${currentModel === 'ensemble' ? 'active' : ''}`}
            onClick={() => onSelectModel('ensemble')}
          >
            {t('model.pill_ensemble')}
          </button>
        </div>
      </div>
    </div>
  );
}
