import React, { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { apiFetch } from '../utils/api.js';
import { useAuth } from '../utils/auth.jsx';

const DAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'];
const ROUTE = '/api/call-availability/self';

export default function OfficerCallAvailability() {
  const { user } = useAuth();
  const { t, i18n } = useTranslation();
  const [data, setData] = useState(null);
  const [hours, setHours] = useState([]);
  const [busy, setBusy] = useState(false);
  const [feedback, setFeedback] = useState('');
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    if (user?.role !== 'officer') return undefined;
    const abort = new AbortController();
    apiFetch(ROUTE, { signal: abort.signal }).then(result => {
      setData(result);
      setHours(result.hours);
      setFeedback('');
    }).catch(error => {
      if (error.name !== 'AbortError') setFeedback('loadError');
    });
    return () => abort.abort();
  }, [user?._id, user?.role, retry]);

  function updatePeriod(day, changes) {
    setHours(previous => previous.map(period => period.day === day ? { ...period, ...changes } : period));
  }

  async function save(nextHours, unavailableUntil, updateSchedule) {
    setBusy(true);
    setFeedback('');
    try {
      const result = await apiFetch(ROUTE, {
        method: 'PUT',
        body: JSON.stringify({ hours: nextHours, unavailableUntil, revision: data.revision, clientRequestId: crypto.randomUUID() }),
      });
      setData(result);
      if (updateSchedule) setHours(result.hours);
      setFeedback('saved');
    } catch (error) {
      setFeedback(error.status === 409 ? 'conflict' : error.status === 422 ? 'invalidHours' : 'saveError');
    } finally {
      setBusy(false);
    }
  }

  const label = (key) => t(`callAvailability.${key}`);
  const button = 'rounded-control border px-3 py-2 text-sm disabled:opacity-50';
  const override = data?.unavailableUntil && new Date(data.unavailableUntil) > new Date()
    ? new Intl.DateTimeFormat(i18n.resolvedLanguage, { timeZone: 'Asia/Colombo', dateStyle: 'medium', timeStyle: 'short' })
      .format(new Date(data.unavailableUntil))
    : '';

  if (user?.role !== 'officer') return <p role="alert" className="p-6">{label('accessDenied')}</p>;

  const reload = () => { setData(null); setFeedback(''); setRetry(value => value + 1); };

  return (
    <section className="mx-auto max-w-2xl space-y-5 p-6">
      <h1 className="text-2xl font-semibold">{label('title')}</h1>
      <p>{label('instructions')}</p>
      {feedback && <p role={feedback === 'saved' ? 'status' : 'alert'}>{label(feedback)}</p>}
      {['loadError', 'conflict'].includes(feedback) && <button type="button" className={button} onClick={reload}>{label('reload')}</button>}
      {!data && !feedback && <p role="status">{label('loading')}</p>}
      {data && <>
        <fieldset disabled={busy || feedback === 'conflict'} className="space-y-2 rounded-control border p-4">
          <legend className="px-2 font-semibold">{label('override')}</legend>
          <p>{override ? t('callAvailability.overrideUntil', { time: override }) : label('noOverride')}</p>
          <div className="flex flex-wrap gap-2">
            <button type="button" className={button} onClick={() => save(data.hours, new Date(Date.now() + 30 * 60000).toISOString(), false)}>{label('pause30')}</button>
            <button type="button" className={button} onClick={() => save(data.hours, new Date(Date.now() + 60 * 60000).toISOString(), false)}>{label('pause60')}</button>
            <button type="button" className={button} disabled={!override} onClick={() => save(data.hours, null, false)}>{label('clearOverride')}</button>
          </div>
        </fieldset>
        <form onSubmit={event => { event.preventDefault(); save(hours, data.unavailableUntil, true); }}>
          <fieldset disabled={busy || feedback === 'conflict'} className="space-y-3 rounded-control border p-4">
            <legend className="px-2 font-semibold">{label('weeklyHours')}</legend>
            {DAYS.map(day => {
              const period = hours.find(item => item.day === day);
              const dayLabel = label(`days.${day}`);
              return (
                <div key={day} className="grid grid-cols-[minmax(7rem,1fr)_auto_auto] items-center gap-2">
                  <label className="flex gap-2">
                    <input type="checkbox" checked={Boolean(period)} onChange={event => setHours(
                      event.target.checked ? [...hours, { day, start: '08:30', end: '16:00' }] : hours.filter(item => item.day !== day)
                    )} />
                    {dayLabel}
                  </label>
                  {period && ['start', 'end'].map(key => <input key={key} type="time" required
                    aria-label={t(`callAvailability.${key}`, { day: dayLabel })} value={period[key]}
                    className="rounded-control border px-1 py-2" onChange={event => updatePeriod(day, { [key]: event.target.value })} />)}
                </div>
              );
            })}
            <button className={button} type="submit">{label('save')}</button>
          </fieldset>
        </form>
      </>}
    </section>
  );
}
