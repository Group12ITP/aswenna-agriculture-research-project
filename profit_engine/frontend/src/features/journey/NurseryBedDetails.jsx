import { translate as t, useUiLocale } from '../../i18n/locale';
import { useJourneyStore } from './state/journeyStore.js';
import { getJourneyPlantingDetails } from '../../services/journeyPlanting.js';

export default function NurseryBedDetails() {
  useUiLocale();
  const { calendarData, selectedScenario, acreage } = useJourneyStore();
  const { nursery } = getJourneyPlantingDetails(calendarData, selectedScenario, acreage);
  if (!nursery) return null;
  return <section className="form-section-card" aria-label={t('Nursery bed dimensions')}>
    <h3>{t('Nursery bed dimensions')}</h3>
    <p style={{ fontSize: 22, fontWeight: 700 }}>{nursery.length_m} m × {nursery.width_cm} cm × {nursery.height_cm} cm</p>
    <p>{t('Length × width × height')}</p>
    <p><strong>{nursery.totalBeds?.join('–') ?? '—'} {t('nursery beds')}</strong> · {acreage} {t(acreage === 1 ? 'acre' : 'acres')}</p>
    <p>{nursery.beds_per_acre.join('–')} {t('beds per acre; scaled proportionally to your land area.')}</p>
    <p className="section-subtext">{t('Nursery beds for raising seedlings, separate from field planting spacing.')} {t('Calendar reference year:')} {calendarData.source_year}.</p>
  </section>;
}
