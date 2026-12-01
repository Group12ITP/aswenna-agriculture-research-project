import React, { useEffect, useState } from 'react';
import { translate as t } from '../../../i18n/locale';

function useReference(route, params, enabled) {
  const url = enabled ? '/api/doa/' + route + '?' + new URLSearchParams(params) : null;
  const [response, setResponse] = useState(null);
  useEffect(() => {
    if (!url) return;
    const controller = new AbortController();
    async function load() {
      try {
        const result = await fetch(url, { signal: controller.signal });
        if (!result.ok) throw new Error('DOA reference unavailable');
        const data = await result.json();
        if (!controller.signal.aborted) setResponse({ url, data });
      } catch {
        if (!controller.signal.aborted) setResponse({ url, failed: true });
      }
    }
    void load();
    return () => controller.abort();
  }, [url]);
  return url && response?.url === url ? response : null;
}

function ReferenceSource({ source }) {
  if (!source) return null;
  return <small>
    <a href={source.documentation} target="_blank" rel="noreferrer">{t('Department of Agriculture source')}</a>
    {' · '}{t(source.stale ? 'Previously retrieved' : 'Retrieved')}{' '}
    <time dateTime={source.retrieved_at}>{source.retrieved_at.slice(0, 10)}</time>
  </small>;
}

function ReferenceNotice({ response, empty }) {
  if (!response) return <p role="status">{t('Loading DOA reference…')}</p>;
  if (response.failed) return <p>{t('DOA reference is temporarily unavailable. The crop calendar is still available.')}</p>;
  return <p>{t(empty)}</p>;
}

const varietyKey = value => value?.toLowerCase().replace(/[^a-z0-9]/g, '');

export function DoaVarietyReference({ crop, activeVariety }) {
  const [open, setOpen] = useState(false);
  const response = useReference('varieties', { crop }, open && Boolean(crop));
  const data = response?.data;
  const matches = data?.varieties.filter(row => varietyKey(row.name) === varietyKey(activeVariety));
  const selected = matches?.length === 1 ? matches[0] : null;
  return <details onToggle={event => setOpen(event.currentTarget.open)} className="form-section-card">
    <summary className="section-title">{t('DOA variety reference')}</summary>
    {open && (data?.varieties.length ? <>
      {selected && <p><strong>{selected.name}</strong>
        {selected.bearing_days != null && <> · {t('Bearing period')} {selected.bearing_days} {t('days')}</>}
        {selected.seed_requirement && <> · {t('Published seed requirement')} {selected.seed_requirement}</>}
        {selected.maturity && <> · {t('Published maturity')} {selected.maturity}</>}
      </p>}
      <VarietyPicker key={data.crop.code} varieties={data.varieties} />
      <p className="section-subtext">{t('These are variety references. Check the planting method and local conditions before using a published rate.')}</p>
      <ReferenceSource source={data.source} />
    </> : <ReferenceNotice response={response} empty="No matching DOA variety records were found." />)}
  </details>;
}

function VarietyPicker({ varieties }) {
  const [code, setCode] = useState(varieties[0].code);
  const selected = varieties.find(row => row.code === code) ?? varieties[0];
  return <>
    <label>{t('Browse published varieties')}{' '}
      <select value={selected.code} onChange={event => setCode(event.target.value)}>
        {varieties.map(row => <option key={row.code} value={row.code}>{row.name}</option>)}
      </select>
    </label>
    <output aria-live="polite">
      {selected.maturity && <> · {t('Published maturity')} {selected.maturity}</>}
      {selected.bearing_days != null && <> · {t('Bearing period')} {selected.bearing_days} {t('days')}</>}
      {selected.seed_requirement && <> · {t('Published seed requirement')} {selected.seed_requirement}</>}
      {selected.maturity == null && selected.bearing_days == null && selected.seed_requirement == null
        && <>{' · '}{t('Planting details are unavailable for this variety.')}</>}
    </output>
  </>;
}

export function DoaPlanningReference({ crop, district, season, plantingDate }) {
  const [open, setOpen] = useState(false);
  const year = Number(plantingDate?.slice(0, 4));
  const planning = useReference('planning', { district, season, year }, open && district && year >= 1900 && year <= 2100);
  const [showHistory, setShowHistory] = useState(false);
  const history = useReference('cultivation-history', { crop, district }, open && showHistory && crop && district);
  return <details onToggle={event => setOpen(event.currentTarget.open)} className="form-section-card">
    <summary className="section-title">{t('DOA season and district records')}</summary>
    {open && <>
      {planning?.data ? <>
        {planning.data.district && <p>{planning.data.district.name} · {t('District code')} {planning.data.district.code}
          <br /><ReferenceSource source={planning.data.district_source} />
        </p>}
        {planning.data.season
          ? <p>{planning.data.season.name} · {planning.data.season.start} – {planning.data.season.end}
            <br /><ReferenceSource source={planning.data.season_source} />
          </p>
          : <p>{t('No matching official season dates are available.')}</p>}
      </> : <ReferenceNotice response={planning} empty="No matching official season dates are available." />}
      {crop && district && <button type="button" className="stage-back-btn" aria-expanded={showHistory}
        onClick={() => setShowHistory(value => !value)}>{t('District cultivation records')}</button>}
      {showHistory && (history?.data?.years.length ? <>
        <p>{t('Years with published records')} · {history.data.years.join(', ')}</p>
        <ReferenceSource source={history.data.source} />
      </> : <ReferenceNotice response={history} empty="No district cultivation records were found for this crop." />)}
    </>}
  </details>;
}
