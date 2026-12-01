import React from 'react';
import LeafCheckCard from '../components/LeafCheckCard';
import { translate, useUiLocale } from '../../../i18n/locale';

export default function LeafCheckPage({ simulationHook }) {
  useUiLocale();
  const { params, updateParam } = simulationHook;
  const supported = ['Paddy', 'Manioc', 'Tomato'];
  const crop = supported.includes(params.crop) ? params.crop : 'Paddy';

  return (
    <div className="research-leaf-page">
      <label className="research-crop-picker">{translate('Select Crop')}
        <select aria-label={translate('Leaf crop')} value={crop} onChange={event => updateParam('crop', event.target.value)}>
          {supported.map(value => <option key={value} value={value}>{translate(value)}</option>)}
        </select>
      </label>
      <LeafCheckCard crop={crop} />
    </div>
  );
}
