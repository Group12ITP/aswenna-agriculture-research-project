import { useEffect, useMemo, useRef, useState } from 'react';
import { ArrowLeft, ArrowRight, Check, Crosshair, Link, MapPin, Truck } from 'lucide-react';
import { translate as t, useUiLocale } from '../../i18n/locale';
import { SRI_LANKA_DISTRICTS } from '../../data/cropDistricts';
import { readSharedLocation } from '../fieldSize/sharedLocation';
import PlanningMap from './PlanningMap';
import PlanningSteps from './PlanningSteps';
import { planTruckTrips, roadDistances, roadGeometry, truckDemoDistances, truckDemoPoints } from './truckPlanning';
import demoRoute from './truckDemoRoute.json';
import './planning.css';

const demoMarket = 'Keppetipola Economic Centre (demo pin)';
const dateFromToday = offset => new Date(Date.now() + offset * 86400000).toISOString().slice(0, 10);
const blankLoad = { name: '', kg: '', start: '', end: '', pin: null };
const format = amount => amount.toLocaleString('en-LK', { maximumFractionDigits: 2 });
const money = cents => 'Rs. ' + format(cents / 100);
const fallbackVehicle = { vehicle_id: 'dimo_batta_ht2', vehicle_name: 'DIMO Batta HT2', payload_kg: 1000, km_per_l_avg: 17, fuel_type: 'Diesel' };
const shortMapLink = /https:\/\/(?:maps\.app\.goo\.gl\/|goo\.gl\/maps\/)[A-Za-z0-9_-]{1,80}(?=$|[?\s#])/i;

function RoutePreview({ result, group }) {
  const marketIndex = result.loads.length;
  const routePoints = group ? [result.points[marketIndex], ...group.order.map(index => result.points[index]), result.points[marketIndex]] : null;
  const routeKey = routePoints && JSON.stringify(routePoints);
  const [route, setRoute] = useState(null);
  useEffect(() => {
    if (!routeKey || !result.live) return;
    const controller = new AbortController();
    roadGeometry(JSON.parse(routeKey), controller.signal).then(geometry => {
      if (!controller.signal.aborted) setRoute({ key: routeKey, geometry });
    }).catch(() => {
      if (!controller.signal.aborted) setRoute({ key: routeKey, geometry: null });
    });
    return () => controller.abort();
  }, [routeKey, result.live]);
  const pins = useMemo(() => result.points.map((point, index) => ({
    point, label: result.loads[index]?.name ?? result.market,
  })), [result]);
  const geometry = !result.live && group?.order.join(',') === '2,1,0' ? demoRoute
    : routeKey && route?.key === routeKey ? route.geometry : null;
  return <>
    <PlanningMap points={pins} route={geometry} label={t('Pickup and destination map')} />
    <p>{geometry ? t('Road route preview. Cost distances use the road distance between each pair of stops.') : t('Pickup pins and market destination')}</p>
    {group && <ol className="planning-route-stops">
      {[result.market, ...group.order.map(index => result.loads[index].name), result.market].map((label, index) =>
        <li key={index} style={{ '--stop-delay': index * 95 + 'ms' }}><span>{index + 1}</span>{label}</li>)}
    </ol>}
  </>;
}

export default function SharedTruckPage({ metadata }) {
  useUiLocale();
  const [loads, setLoads] = useState([{ ...blankLoad }, { ...blankLoad }]);
  const [market, setMarket] = useState('');
  const [marketPin, setMarketPin] = useState(null);
  const [vehicleId, setVehicleId] = useState('dimo_batta_ht2');
  const [fuel, setFuel] = useState('');
  const [radius, setRadius] = useState('10');
  const [permission, setPermission] = useState(false);
  const [demo, setDemo] = useState(false);
  const [job, setJob] = useState(null);
  const [result, setResult] = useState(null);
  const [error, setError] = useState('');
  const [groupIndex, setGroupIndex] = useState(0);
  const [step, setStep] = useState(0);
  const [pinTarget, setPinTarget] = useState('market');
  const [mapView, setMapView] = useState(null);
  const [locationLink, setLocationLink] = useState('');
  const [openingLink, setOpeningLink] = useState(false);
  const linkRequest = useRef(null);
  const pickerMap = useRef(null);
  const vehicles = metadata?.vehicles?.length ? metadata.vehicles : [fallbackVehicle];
  const vehicle = vehicles.find(row => row.vehicle_id === vehicleId) ?? vehicles[0];
  const busy = Boolean(job && !result && !error);
  const pinsReady = Boolean(marketPin && loads.every(load => load.pin));
  const pinOptions = [{ id: 'market', label: t('Market destination'), point: marketPin },
    ...loads.map((load, index) => ({ id: index, label: load.name.trim() || t('Pickup') + ' ' + (index + 1), point: load.pin }))];

  useEffect(() => () => linkRequest.current?.abort(), []);

  useEffect(() => {
    if (!job) return;
    const controller = new AbortController();
    const timeout = setTimeout(() => {
      controller.abort();
      setError('Road routing took too long. Try again or load the demonstration.');
    }, 15000);
    async function compare() {
      try {
        const distances = job.live ? await roadDistances(job.points, controller.signal) : truckDemoDistances;
        if (!controller.signal.aborted) {
          setResult({ ...job, plan: planTruckTrips({ ...job, distances }) });
          setStep(current => current === 1 ? 2 : current);
        }
      } catch (failure) {
        if (!controller.signal.aborted) setError(failure.message);
      } finally {
        clearTimeout(timeout);
      }
    }
    void compare();
    return () => { clearTimeout(timeout); controller.abort(); };
  }, [job]);

  function clearResult() {
    cancelLink();
    setJob(null);
    setResult(null);
    setError('');
    setGroupIndex(0);
  }
  function cancelLink() {
    linkRequest.current?.abort();
    linkRequest.current = null;
    setOpeningLink(false);
  }
  function loadDemo() {
    clearResult();
    setLoads(['Farm A', 'Farm B', 'Farm C'].map((name, index) => ({
      name, kg: [280, 260, 310][index], start: dateFromToday(index + 2),
      end: dateFromToday(index + 6), pin: truckDemoPoints[index],
    })));
    setMarket(demoMarket);
    setMarketPin(truckDemoPoints[3]);
    setPinTarget('market');
    setMapView({ point: truckDemoPoints[3], zoom: 12 });
    setVehicleId('dimo_batta_ht2');
    setFuel('315');
    setRadius('10');
    setPermission(false);
    setDemo(true);
    setStep(1);
  }
  function changeLoad(index, key, value) {
    clearResult();
    setLoads(previous => previous.map((row, i) => i === index ? { ...row, [key]: value } : row));
  }
  function placePin(point, centreMap = false) {
    if (point[0] < 5.8 || point[0] > 10 || point[1] < 79.5 || point[1] > 82) {
      setError('Place the pin in Sri Lanka.');
      return;
    }
    clearResult();
    setLocationLink('');
    if (centreMap) setMapView({ point, zoom: 16 });
    setDemo(false);
    setPermission(false);
    if (pinTarget === 'market') setMarketPin(point);
    else setLoads(previous => previous.map((load, index) => index === pinTarget ? { ...load, pin: point } : load));
    const next = pinOptions.find(option => option.id !== pinTarget && !option.point);
    if (next) setPinTarget(next.id);
  }
  async function pinFromLink(event) {
    event.preventDefault();
    if (linkRequest.current) return;
    setError('');
    const controller = new AbortController();
    linkRequest.current = controller;
    try {
      const shortUrl = locationLink.match(shortMapLink)?.[0];
      let url = locationLink;
      if (shortUrl) {
        setOpeningLink(true);
        const response = await fetch('/api/planning/map-link', {
          method: 'POST', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ url: shortUrl }), signal: controller.signal,
        });
        if (!response.ok) throw new Error('Could not open the short link. Paste the full Google Maps or Apple Maps link.');
        ({ url } = await response.json());
      }
      if (!controller.signal.aborted) placePin(readSharedLocation(url, { allowCamera: false }), true);
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure instanceof TypeError
        ? 'Could not open this link. Try a full map link to a dropped pin.' : failure.message);
    } finally {
      if (linkRequest.current === controller) { linkRequest.current = null; setOpeningLink(false); }
    }
  }
  function chooseStop(option) {
    cancelLink();
    setLocationLink('');
    setError('');
    setPinTarget(option.id);
    if (option.point) setMapView({ point: option.point, zoom: 15 });
  }
  function continueFromMap() {
    cancelLink();
    const map = pickerMap.current;
    if (map) {
      const centre = map.getCenter();
      setMapView({ point: [centre.lat, centre.lng], zoom: map.getZoom() });
    }
    setError('');
    setStep(1);
  }
  function removePickup(index) {
    clearResult();
    setDemo(false);
    setPermission(false);
    setPinTarget('market');
    setLoads(rows => rows.filter((_, i) => i !== index));
  }
  function submit(event) {
    event.preventDefault();
    if (busy) return;
    clearResult();
    const points = [...loads.map(row => row.pin), marketPin];
    if (!pinsReady) { setStep(0); return setError('Place a pin for the market and every pickup.'); }
    if (loads.some(row => row.start > row.end)) return setError('Each harvest window must end on or after its start date.');
    if (!market.trim() || loads.some(row => !row.name.trim())) return setError('Enter a market name and a label for each grower.');
    if (!demo && !permission) return setError('Confirm that the pickup and market pins can be sent to the routing provider.');
    const capacity = Number(vehicle.payload_kg);
    const costPerKm = Number(fuel) / Number(vehicle.km_per_l_avg) + 8;
    if (!(capacity > 0 && Number.isFinite(costPerKm))) return setError('Choose a truck with valid capacity and fuel economy.');
    setJob({
      loads: loads.map(row => ({ name: row.name.trim(), kg: Number(row.kg), start: row.start, end: row.end })),
      capacity, costPerKm, fee: 600, maxPickupKm: Number(radius), points, market: market.trim(), live: !demo,
    });
  }
  const plan = result?.plan;
  return <div className="planning-page">
    <header className="planning-hero planning-truck-hero"><div><div className="planning-hero-icon"><Truck size={25} /></div><h1>{t('Shared Truck Planner')}</h1>
      <p>{t('Find growers who can share a market trip and compare costs before agreeing to a pickup.')}</p></div>
      <button type="button" onClick={loadDemo}>{t('Load three-farm demo')}</button>
    </header>
    <PlanningSteps steps={['Pin the locations', 'Loads and dates', 'Compare trips']} current={step}
      onStep={index => { cancelLink(); setStep(index); }} canVisit={index => index === 0 || (index === 1 && pinsReady) || (index === 2 && plan)} />
    <div className="planning-stage" key={step}>
    {step === 0 && <section className="planning-card">
      <div className="planning-card-heading"><h2>{t('Pin the market and pickups')}</h2>
        <label>{t('Go to a district')}<select defaultValue="" onChange={event => {
          const district = SRI_LANKA_DISTRICTS.find(item => item.name === event.target.value);
          if (district) setMapView({ point: [district.lat, district.lon], zoom: 13 });
        }}>
          <option value="" disabled>{t('Choose a starting area')}</option>
          {SRI_LANKA_DISTRICTS.map(item => <option key={item.id} value={item.name}>{t(item.name)}</option>)}
        </select></label>
      </div>
      <p>{t('Choose a stop below, then tap its location on the map. You can also move the map and use its centre.')}</p>
      <div className="planning-location-grid">
        <div className="planning-pin-list">
          {pinOptions.map(option => <div key={option.id} className="planning-pin-row">
            <button type="button" aria-pressed={pinTarget === option.id} onClick={() => chooseStop(option)}>
              {option.point ? <Check size={17} /> : <MapPin size={17} />}{option.label}
              <span>{t(option.point ? 'Pinned' : 'Set pin')}</span>
            </button>
            {option.id !== 'market' && loads.length > 2 && <button type="button" onClick={() => removePickup(option.id)}
              aria-label={t('Remove pickup') + ' ' + (option.id + 1)}>×</button>}
          </div>)}
          <button type="button" disabled={loads.length >= 6} onClick={() => {
            clearResult(); setDemo(false); setPermission(false);
            setPinTarget(loads.length);
            setLoads(rows => [...rows, { ...blankLoad }]);
          }}>{t('Add pickup')}</button>
        </div>
        <div>
          <form className="planning-location-link" onSubmit={pinFromLink}>
            <label>{t('Paste a map link for the selected stop')}
              <input required maxLength={10000} value={locationLink} disabled={openingLink}
                placeholder={t('Google Maps or Apple Maps link')} onChange={event => setLocationLink(event.target.value)} />
            </label>
            <button type="submit" disabled={openingLink || !locationLink.trim()}><Link size={17} />
              {t(openingLink ? 'Opening link…' : 'Pin from link')}
            </button>
          </form>
          <div className="planning-pin-map">
            <PlanningMap view={mapView} onPick={point => {
              if (pickerMap.current?.getZoom() >= 13) placePin(point);
              else setError('Zoom in to the stop before placing a pin.');
            }} onReady={map => { pickerMap.current = map; }}
              points={pinOptions.filter(option => option.point).map(option => ({ ...option, active: pinTarget === option.id }))}
              label={t('Map for choosing pickup and market locations')} />
            <div className="planning-crosshair" aria-hidden="true"><Crosshair size={25} /></div>
          </div>
          <div className="planning-actions">
            <button type="button" onClick={() => {
              const centre = pickerMap.current?.getCenter();
              if (centre && pickerMap.current.getZoom() >= 13) placePin([centre.lat, centre.lng]);
              else setError('Zoom in to the stop before placing a pin.');
            }}><Crosshair size={17} />{t('Use map centre')}</button>
            <span role="status">{t('Pinning')} · {pinOptions.find(option => option.id === pinTarget)?.label}</span>
          </div>
        </div>
      </div>
      {error && <p role="alert" className="planning-alert">{t(error)}</p>}
      <div className="planning-stage-footer">
        <button type="button" data-primary disabled={!pinsReady} onClick={continueFromMap}>
          {t('Continue to loads and dates')}<ArrowRight size={17} />
        </button>
      </div>
    </section>}
    {step === 1 && <section className="planning-card"><h2>{t('Pickups going to the same market')}</h2>
      {demo && <p className="planning-alert">{t('Demo pickups use stored road distances. The growers and loads are examples.')}</p>}
      <form onSubmit={submit}>
        <div className="planning-form">
          <label>{t('Market destination')}<input required maxLength="100" list="truck-markets" value={market} onChange={event => { clearResult(); setMarket(event.target.value); }} /></label>
          <datalist id="truck-markets">{metadata?.economic_centres?.map(row => <option key={row.economic_centre_id} value={row.economic_centre_name} />)}</datalist>
          <label>{t('Vehicle')}<select value={vehicle.vehicle_id} onChange={event => { clearResult(); setVehicleId(event.target.value); }}>
            {vehicles.map(row => <option value={row.vehicle_id} key={row.vehicle_id}>{row.vehicle_name} · {row.payload_kg} kg</option>)}
          </select></label>
          <label>{t('Fuel price (LKR/litre)')}<input required type="number" min="1" max="5000" step="0.01" value={fuel} onChange={event => { clearResult(); setFuel(event.target.value); }} /></label>
          <label>{t('Maximum road distance between pickups (km)')}<input required type="number" min="1" max="100" value={radius} onChange={event => { clearResult(); setRadius(event.target.value); }} /></label>
        </div>
        {loads.map((load, index) => <fieldset key={index}><legend>{t('Pickup')} {index + 1}</legend>
          <div className="planning-form">
            {[
              ['Grower label', 'name', { maxLength: 60 }],
              ['Load (kg)', 'kg', { type: 'number', min: 1, max: 20000 }],
              ['Available from', 'start', { type: 'date' }],
              ['Available until', 'end', { type: 'date' }],
            ].map(([label, key, props]) => <label key={key}>{t(label)}
              <input required {...props} value={load[key]} onChange={event => changeLoad(index, key, event.target.value)} /></label>)}
          </div>
        </fieldset>)}
        {!demo && <label className="planning-consent"><input type="checkbox" checked={permission} onChange={event => { clearResult(); setPermission(event.target.checked); }} />
          {t('I have permission to send these pickup and market pins to OSRM for road distances.')}</label>}
        <div className="planning-stage-footer">
          <button type="button" onClick={() => setStep(0)}><ArrowLeft size={17} />{t('Back to locations')}</button>
          <button type="submit" data-primary disabled={busy}>{t(busy ? 'Checking routes…' : 'Compare delivery plans')}<ArrowRight size={17} /></button>
        </div>
        {busy && <div className="planning-loading" role="status"><span />{t('Matching dates, loads and road routes')}</div>}
        <p>{t('Estimate includes fuel, Rs. 8/km for wear and Rs. 600 per trip. Trips start and end at the selected market.')}</p>
        {error && <p role="alert" className="planning-alert">{t(error)}</p>}
      </form>
    </section>}
    {step === 2 && plan && <div className="planning-grid" aria-live="polite">
      <section className="planning-card"><h2>{t('Delivery comparison')}</h2>
        <dl className="planning-summary">
          <div><dt>{t('Separate trips')}</dt><dd>{plan.soloTrips} · {money(plan.soloCost)}</dd></div>
          <div><dt>{t('Planned trips')}</dt><dd>{plan.trips} · {money(plan.cost)}</dd></div>
          <div><dt>{t('Estimated savings')}</dt><dd>{money(plan.soloCost - plan.cost)}</dd></div>
        </dl>
        {plan.trips === plan.soloTrips && <p>{t('No cheaper shared group fits the dates, road distance and truck capacity.')}</p>}
        <div className="planning-actions">{plan.groups.map((group, index) => <button type="button" key={index}
          aria-pressed={groupIndex === index} onClick={() => setGroupIndex(index)}>{t('Pickup plan')} {index + 1}</button>)}</div>
        {plan.groups.map((group, index) => <div key={index}>
          <h3>{t('Pickup plan')} {index + 1} · {format(group.kg)} kg · {format(group.km)} km</h3>
          <p>{group.start} – {group.end}</p>
          <div className="planning-scroll"><table className="planning-table"><thead><tr>
            <th>{t('Grower')}</th><th>{t('Separate cost')}</th><th>{t('Planned share')}</th><th>{t('Savings')}</th>
          </tr></thead><tbody>{group.shares.map(share => <tr key={share.index}>
            <th scope="row">{result.loads[share.index].name}</th><td>{money(share.solo)}</td>
            <td>{money(share.share)}</td><td>{money(share.solo - share.share)}</td>
          </tr>)}</tbody></table></div>
        </div>)}
        <p>{t('Shares are proportional to what each grower would pay to travel separately. Confirm the vehicle and pickup date as a group.')}</p>
      </section>
      <section className="planning-card"><h2>{t('Pickup map')}</h2>
        <RoutePreview result={result} group={plan.groups[groupIndex]} />
      </section>
    </div>}
    </div>
  </div>;
}
