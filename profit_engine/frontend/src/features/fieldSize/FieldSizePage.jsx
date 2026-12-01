import { useEffect, useMemo, useReducer, useRef, useState } from 'react';
import { MapPin, LocateFixed, Ruler, Undo2, Redo2, Trash2, Check, Download, Upload, Plus, Pencil, Maximize2 } from 'lucide-react';
import { geoCentroid } from 'd3-geo';
import { translate as t, useUiLocale } from '../../i18n/locale';
import districts from '../../data/lk-districts.geo.json';
import FieldMap from './FieldMap';
import { readSharedLocation } from './sharedLocation';
import { FIELD_LOCATION_ACCURACY, watchFieldLocation } from './fieldLocation';
import { boundaryReducer, initialBoundary, measureField, fieldGeoJSON, readFieldGeoJSON, validPoint } from './fieldGeometry';
import './fieldSize.css';

const centres=districts.features.map(feature=>({name:feature.properties.name,point:geoCentroid(feature).reverse()})).sort((a,b)=>a.name.localeCompare(b.name));
const fmt=(value,digits=2)=>Number.isFinite(value)?value.toLocaleString('en-LK',{maximumFractionDigits:digits,minimumFractionDigits:digits}):'—';
function download(name,value) {
  const url=URL.createObjectURL(new Blob([JSON.stringify(value,null,2)],{type:'application/geo+json'}));
  const link=document.createElement('a');link.href=url;link.download=name;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
export default function FieldSizePage({ onSimulate, simulatorField }) {
  useUiLocale();
  const [boundary,dispatch]=useReducer(boundaryReducer,simulatorField,field=> {
    if (!field) return initialBoundary;
    return {...initialBoundary,points:readFieldGeoJSON(field).points,closed:true};
  });
  const [layer,setLayer]=useState('satellite');
  const [view,setView]=useState(()=>boundary.points.length ? {bounds:boundary.points} : null),[gps,setGps]=useState(null),[locating,setLocating]=useState(false);
  const [mapStatus,setMapStatus]=useState({loading:true,error:''});
  const [selected,setSelected]=useState(null),[coordinateDraft,setCoordinateDraft]=useState(null);
  const [name,setName]=useState(simulatorField?.properties.name ?? 'My field'),[error,setError]=useState(''),[notice,setNotice]=useState('');
  const [imported,setImported]=useState(null);
  const [sharedLocation,setSharedLocation]=useState(''),[sharedPoint,setSharedPoint]=useState(null);
  const upload=useRef(null),request=useRef(0),cancelLocation=useRef(null);
  useEffect(()=>()=>{request.current+=1;cancelLocation.current?.();},[]);
  const result=useMemo(()=>measureField(boundary.points),[boundary.points]);
  const selectedPoint=boundary.points[selected];
  const selectionKey=selectedPoint?selected+':'+selectedPoint.join(','):'new';
  const coordinate=coordinateDraft?.key===selectionKey?coordinateDraft.value:selectedPoint?{lat:String(selectedPoint[0]),lon:String(selectedPoint[1])}:{lat:'',lon:''};
  const setCoordinate=value=>setCoordinateDraft({key:selectionKey,value:typeof value==='function'?value(coordinate):value});
  const change=action=>{dispatch(action);setError('');setNotice('');};
  function findMe() {
    if(!navigator.geolocation){setError(t('Location is not supported in this browser. Navigate the map or enter coordinates instead.'));return;}
    if(!window.isSecureContext){setError(t('Location needs HTTPS on your phone. You can still navigate the map or enter coordinates.'));return;}
    cancelLocation.current?.();
    const id=++request.current;setLocating(true);setGps(null);setSharedPoint(null);setError('');
    setNotice(t('Waiting up to 20 seconds for a more accurate device location…'));
    cancelLocation.current=watchFieldLocation(navigator.geolocation,location=>{
      if(request.current!==id)return;
      setGps(location);setLocating(false);setNotice('');
      if(location.accuracy>FIELD_LOCATION_ACCURACY){
        setError(t('Your device returned only an approximate location')+' (±'+fmt(location.accuracy/1000,2)+' km). '+t('This is too coarse to locate your field. The map has not moved. Try again on your phone outdoors, or choose a district and find the field manually.'));
        return;
      }
      setView({center:[location.lat,location.lon],zoom:18});
      setNotice(t('Device location found. Check the blue accuracy circle against landmarks before marking field corners.'));
    },failure=>{
      if(request.current!==id)return;
      setLocating(false);setNotice('');setError(t(failure.code===1?'Location permission was denied. Navigate the map or enter coordinates.':failure.code===3?'Location timed out. Try outside or navigate the map.':'Location could not be determined. Navigate the map or enter coordinates.'));
    },location=>{
      if(request.current!==id)return;
      setNotice(t('Device location is still approximate')+' (±'+fmt(location.accuracy,0)+' m). '+t('Waiting for a better reading…'));
    });
  }

  function useSharedLocation(event) {
    event.preventDefault();
    try {
      const point=readSharedLocation(sharedLocation);
      cancelLocation.current?.();request.current+=1;setLocating(false);setGps(null);
      setSharedPoint(point);setView({center:point,zoom:18});setError('');
      setNotice(t('Shared location selected. Check the purple marker against landmarks, then trace the field boundary. Shared links do not include device accuracy; a location point does not measure the field.'));
    } catch(e) {setError(t(e.message));setNotice('');}
  }
  function applyCoordinate(event) {
    event.preventDefault();
    if(!coordinate.lat.trim()||!coordinate.lon.trim()){setError(t('Enter both latitude and longitude.'));return;}
    const point=[Number(coordinate.lat),Number(coordinate.lon)];
    if(!validPoint(point)){setError(t('Latitude must be −90 to 90; longitude must be −180 to 180.'));return;}
    if(selected!==null && boundary.points[selected])change({type:'move',index:selected,point});
    else if(!boundary.closed)change({type:'add',point});
    else {setError(t('Choose a corner to move, or continue drawing to add one.'));return;}
    setView({center:point,zoom:19});
  }
  function exportBoundary() {
    try {download('field-boundary.geojson',fieldGeoJSON(boundary.points,name));setNotice(t('Boundary downloaded. It includes precise corner coordinates; share it only when you intend to.'));setError('');}
    catch(e){setError(t(e.message));}
  }
  async function importBoundary(event) {
    const file=event.target.files?.[0];event.target.value='';if(!file)return;
    try{
      if(file.size>250000)throw new Error('Choose a GeoJSON file smaller than 250 KB.');
      const field=readFieldGeoJSON(JSON.parse(await file.text()));
      if(boundary.points.length){setImported(field);return;}
      load(field);
    }catch(e){setError(t('Import failed')+': '+t(e.message));}
  }
  function load(field) {change({type:'replace',points:field.points});setName(field.name);setSelected(null);setImported(null);setView({bounds:field.points});setNotice(t('Boundary imported. Review its outline against the map.'));}
  return <section className="fs-page">
    <div className="fs-heading"><div><span className="fs-eyebrow">{t('FIELD MEASUREMENT')}</span><h1><Ruler size={29}/>{t('Find My Field Size')}</h1><p>{t('Outline your field and estimate its area from the map.')}</p></div><span className="fs-standalone">{t('Standalone tool')}</span></div>
    <div className="fs-findbar"><label>{t('Go to a district')}<select defaultValue="" onChange={e=>{const district=centres.find(c=>c.name===e.target.value);if(district)setView({center:district.point,zoom:12});}}><option value="" disabled>{t('Choose a starting area')}</option>{centres.map(c=><option key={c.name} value={c.name}>{t(c.name)}</option>)}</select></label><button className="primary" onClick={findMe} disabled={locating}><LocateFixed size={17}/>{t(locating?'Finding your location…':'Use my location')}</button><p>{t('Zoom in until you can see the field boundary. Tap each corner in order.')}</p></div>
    <details className="fs-phone-location fs-details-card"><summary>{t('Use a location from your phone')}</summary><p>{t('On your phone, open Google Maps, find your position and press and hold the field to drop a pin. Copy its latitude and longitude and send them to your computer, for example through WhatsApp or email. Paste them below. A full Google Maps or Apple Maps link with coordinates also works.')}</p><form className="fs-coordinate-form" onSubmit={useSharedLocation}><label>{t('Phone location or map link')}<input aria-label={t('Phone location or map link')} value={sharedLocation} maxLength={10000} onChange={e=>setSharedLocation(e.target.value)} placeholder="7.123456, 80.123456" required/></label><button type="submit" className="primary">{t('Show shared location')}</button></form><p>{t('For a short maps.app.goo.gl link, open it on your computer and copy the full map URL or the pin coordinates. Nothing is added to your boundary automatically.')}</p></details>
    {(error||notice) && <div className={'fs-message '+(error?'error':'')} role={error?'alert':'status'}>{error||notice}</div>}
    {imported && <div className="fs-message"><p>{t('Importing will replace the open outline. You can undo the replacement.')}</p><button onClick={()=>load(imported)}>{t('Replace outline')}</button><button onClick={()=>setImported(null)}>{t('Keep current outline')}</button></div>}
    <div className="fs-layout"><div className="fs-map-card"><div className="fs-map-toolbar"><div className="fs-layers">{[['satellite','Satellite'],['streets','Street map']].map(([id,label])=><button key={id} aria-pressed={layer===id} className={layer===id?'active':''} onClick={()=>setLayer(id)}>{t(label)}</button>)}</div><div className="fs-map-actions"><button aria-label={t('Undo boundary edit')} title={t('Undo')} disabled={!boundary.past.length} onClick={()=>change({type:'undo'})}><Undo2 size={17}/></button><button aria-label={t('Redo boundary edit')} title={t('Redo')} disabled={!boundary.future.length} onClick={()=>change({type:'redo'})}><Redo2 size={17}/></button><button aria-label={t('Fit field to map')} title={t('Fit field')} disabled={!boundary.points.length} onClick={()=>setView({bounds:boundary.points})}><Maximize2 size={17}/></button></div></div>
      <div className="fs-map-container"><FieldMap points={boundary.points} closed={boundary.closed} layer={layer} view={view} sharedPoint={sharedPoint} gps={gps&&gps.accuracy<=FIELD_LOCATION_ACCURACY?gps:null} invalid={boundary.points.length>=3&&Boolean(result.error)} dispatch={dispatch} onSelect={setSelected} onMapStatus={setMapStatus}/>{mapStatus.loading&&<span className="fs-loading" role="status">{t('Loading map imagery…')}</span>}<div className="fs-map-hint">{t(boundary.closed?'Drag a numbered corner to adjust the outline.':'Tap around the field. Finish the boundary when all corners are marked.')}</div></div>
      {mapStatus.error&&<p className="fs-map-error" role="alert">{t(mapStatus.error)}</p>}
      <div className="fs-map-bottom"><span><i className={boundary.closed?'complete':''}/>{t(boundary.closed?'Boundary finished':'Drawing boundary')} · {boundary.points.length} {t('corners')}</span><div>{boundary.closed?<button onClick={()=>change({type:'draw'})}><Pencil size={15}/>{t('Continue drawing')}</button>:<button className="primary" disabled={Boolean(result.error)} onClick={()=>change({type:'finish'})}><Check size={16}/>{t('Finish boundary')}</button>}<button disabled={!boundary.points.length} onClick={()=>{change({type:'clear'});setSelected(null);}}><Trash2 size={15}/>{t('Clear')}</button></div></div>
      <p className="fs-map-note">{t('Satellite imagery is supplied by Esri and its contributors; street tiles by OpenStreetMap. Imagery age and clarity vary. Map requests are sent to the selected provider.')}</p>
    </div>
    <aside className="fs-results"><div className="fs-area-card"><span className="fs-eyebrow">{t('ESTIMATED FIELD AREA')}</span><div className="fs-area-number">{result.error?'—':fmt(result.acres,3)}<span>{t('acres')}</span></div><span className="fs-result-status">{t(boundary.closed?'Finished outline · estimate':'Live preview · finish to export')}</span><div className="fs-units"><div><strong>{result.error?'—':fmt(result.squareMetres,1)}</strong><span>m²</span></div><div><strong>{result.error?'—':fmt(result.hectares,3)}</strong><span>{t('hectares')}</span></div><div><strong>{result.error?'—':fmt(result.perches,1)}</strong><span>{t('perches')}</span></div></div></div>
      {onSimulate && boundary.closed && !result.error && <button type="button" className="primary" onClick={() => onSimulate(fieldGeoJSON(boundary.points, name))}>{t('Simulate this field')}</button>}
      <div className="fs-details-card"><h2>{t('Field dimensions')}</h2><dl><div><dt>{t('Boundary length')}</dt><dd>{result.error?'—':fmt(result.perimeterMetres,1)+' m'}</dd></div><div><dt>{t('North–south span')}</dt><dd>{result.error?'—':fmt(result.northSouthMetres,1)+' m'}</dd></div><div><dt>{t('East–west span')}</dt><dd>{result.error?'—':fmt(result.eastWestMetres,1)+' m'}</dd></div></dl><p>{t('Spans describe the bounding extent, not rectangular field dimensions. Area follows the full outline.')}</p></div>
      <div className="fs-details-card"><h2>{t('Measurement notes')}</h2><p>{t('This is estimated horizontal area, not a land survey. Trace the cultivated boundary carefully; trees, shadows and older imagery can hide its edges.')}</p>{gps&&<p className="fs-gps-note"><LocateFixed size={15}/>{t('Device reported accuracy')}: ±{Math.round(gps.accuracy)} m. {t('This is location uncertainty, not an area-error guarantee.')}</p>}<p>{t('Your journey acreage will not change. No coordinates are saved automatically.')}</p></div>
    </aside></div>
    {boundary.points.length>=3&&result.error&&<div className="fs-message error" role="alert">{t(result.error)}</div>}
    <div className="fs-lower-grid"><section className="fs-details-card"><div className="fs-section-head"><h2><MapPin size={18}/>{t('Boundary corners')}</h2><button onClick={()=>{setSelected(null);setCoordinate({lat:'',lon:''});}}><Plus size={16}/>{t('New corner')}</button></div><p>{t('Drag corners on the map, or select one below and edit its coordinates.')}</p>
      <form className="fs-coordinate-form" onSubmit={applyCoordinate}><label>{t('Latitude')}<input aria-label={t('Latitude')} type="number" min="-90" max="90" step="any" value={coordinate.lat} onChange={e=>setCoordinate(v=>({...v,lat:e.target.value}))} placeholder="7.123456"/></label><label>{t('Longitude')}<input aria-label={t('Longitude')} type="number" min="-180" max="180" step="any" value={coordinate.lon} onChange={e=>setCoordinate(v=>({...v,lon:e.target.value}))} placeholder="80.123456"/></label><button type="submit">{t(selectedPoint?'Move corner':'Add corner')}</button></form>
      {gps&&gps.accuracy>FIELD_LOCATION_ACCURACY&&<p>{t('Adding a device position as a corner requires reported accuracy of 25 m or better. You can still mark corners manually.')}</p>}
      {gps&&!boundary.closed&&<button disabled={locating||gps.accuracy>FIELD_LOCATION_ACCURACY} onClick={()=>{if(gps.accuracy<=FIELD_LOCATION_ACCURACY)change({type:'add',point:[gps.lat,gps.lon]});}}><LocateFixed size={15}/>{t('Add my current position as a corner')}</button>}
      <div className="fs-corner-list">{boundary.points.map((point,index)=><div key={index} className={selected===index?'selected':''}><button className="fs-corner-select" onClick={()=>setSelected(index)}><b>{index+1}</b><span>{point[0].toFixed(6)}, {point[1].toFixed(6)}</span></button><span className="fs-side-length">{!result.error&&fmt(result.sides[index].metres,1)+' m → '+result.sides[index].to}</span><button aria-label={t('Remove corner')+' '+(index+1)} onClick={()=>{change({type:'remove',index});setSelected(null);}}><Trash2 size={14}/></button></div>)}{!boundary.points.length&&<p className="fs-empty">{t('No corners marked yet. Find the field and tap its boundary, or enter coordinates above.')}</p>}</div>
    </section><section className="fs-details-card"><h2>{t('Keep a copy')}</h2><label className="fs-name-label">{t('Field name')}<input maxLength={100} value={name} onChange={e=>setName(e.target.value)}/></label><p>{t('Download the finished boundary as GeoJSON. Import it here later to remeasure or adjust it.')}</p><div className="fs-export-actions"><button className="primary" disabled={!boundary.closed||Boolean(result.error)} onClick={exportBoundary}><Download size={16}/>{t('Download boundary')}</button><button onClick={()=>upload.current.click()}><Upload size={16}/>{t('Import boundary')}</button><input ref={upload} type="file" accept=".geojson,.json,application/geo+json,application/json" hidden onChange={importBoundary}/></div><p className="fs-privacy-note">{t('The downloaded file contains exact corner coordinates. Keep it private if you do not want to share the field location.')}</p><ol className="fs-help-steps"><li>{t('Find your field using location, district or map navigation.')}</li><li>{t('Mark every corner and bend around the field.')}</li><li>{t('Finish, check the area and adjust points if needed.')}</li></ol></section></div>
  </section>;
}
