import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import React, { useSyncExternalStore } from 'react';
import { clearSavedPlans, getPlanStorageStatus, subscribePlanStorage } from '../../services/savedPlans';

export default function PlanStorageControls() {
  __useUiLocale();
  const status = useSyncExternalStore(subscribePlanStorage, getPlanStorageStatus, () => 'ready');
  const message = status === 'unavailable' ? 'Auto-save unavailable; inputs remain in this session'
    : status === 'cleared' ? 'Saved plans cleared; future edits will save again'
    : status === 'saved' ? 'Plan inputs saved on this browser' : 'Plan inputs auto-save on this browser';
  return (
    <div style={{ display: 'flex', flexWrap: 'wrap', alignItems: 'center', gap: 8, fontSize: 12 }}>
      <span role="status">{__uiTranslate(message)}</span>
      <button type="button" onClick={() => clearSavedPlans()}
        title={__uiTranslate("Remove saved journey and calculator inputs. Current session remains open.")}
        style={{ cursor: 'pointer', padding: '5px 8px', borderRadius: 6 }}>{__uiTranslate(" Clear saved plans ")}</button>
    </div>
  );
}
