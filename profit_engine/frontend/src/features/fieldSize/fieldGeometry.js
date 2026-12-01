import { area } from '@turf/area';
export const SQ_METRES_PER_ACRE = 4046.8564224;
export const EARTH_RADIUS = 6371008.8;
const radians = n => n * Math.PI / 180;
export const validPoint = p => Array.isArray(p) && p.length === 2 && p.every(Number.isFinite) && Math.abs(p[0]) <= 90 && Math.abs(p[1]) <= 180;
export function distanceMetres(a, b) {
  const lat1 = radians(a[0]), lat2 = radians(b[0]);
  const dLat = lat2-lat1, dLon = radians(b[1]-a[1]);
  const h = Math.sin(dLat/2)**2 + Math.cos(lat1)*Math.cos(lat2)*Math.sin(dLon/2)**2;
  return EARTH_RADIUS*2*Math.atan2(Math.sqrt(Math.max(0,Math.min(1,h))),Math.sqrt(Math.max(0,1-h)));
}
const cross = (a,b,c) => (b[1]-a[1])*(c[0]-a[0])-(b[0]-a[0])*(c[1]-a[1]);
const onSegment = (a,b,p) => p[0]>=Math.min(a[0],b[0])-1e-12 && p[0]<=Math.max(a[0],b[0])+1e-12 && p[1]>=Math.min(a[1],b[1])-1e-12 && p[1]<=Math.max(a[1],b[1])+1e-12;
function intersects(a,b,c,d) {
  const v=[cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)];
  if (((v[0]>0 && v[1]<0)||(v[0]<0 && v[1]>0)) && ((v[2]>0 && v[3]<0)||(v[2]<0 && v[3]>0))) return true;
  return (Math.abs(v[0])<1e-14 && onSegment(a,b,c)) || (Math.abs(v[1])<1e-14 && onSegment(a,b,d)) || (Math.abs(v[2])<1e-14 && onSegment(c,d,a)) || (Math.abs(v[3])<1e-14 && onSegment(c,d,b));
}
export function measureField(points) {
  if (!Array.isArray(points) || points.length<3) return { error:'Mark at least three corners around the field.' };
  if (points.length>300 || points.some(p=>!validPoint(p))) return {error:'Check the corner coordinates. Latitude must be −90 to 90 and longitude −180 to 180.'};
  const lats=points.map(p=>p[0]), lons=points.map(p=>p[1]);
  if (Math.max(...lons)-Math.min(...lons)>180) return {error:'This outline crosses the date line. Measure separate local fields.'};
  for(let i=0;i<points.length;i++) {
    for(let j=i+1;j<points.length;j++) if(distanceMetres(points[i],points[j])<0.05) return {error:'Two corners overlap. Remove or move the duplicate corner.'};
    const next=(i+1)%points.length;
    for(let j=i+1;j<points.length;j++) {
      const end=(j+1)%points.length;
      if(next===j || end===i) continue;
      if(intersects(points[i],points[next],points[j],points[end])) return {error:'The boundary crosses or touches itself. Move the corners into boundary order.'};
    }
  }
  const ring=[...points,points[0]].map(([lat,lon])=>[lon,lat]);
  const squareMetres=area({type:'Polygon',coordinates:[ring]});
  if(!Number.isFinite(squareMetres)||squareMetres<0.01) return {error:'The outline has no measurable area. Spread the corners around the field.'};
  const sides=points.map((p,i)=>({from:i+1,to:(i+1)%points.length+1,metres:distanceMetres(p,points[(i+1)%points.length])}));
  const minLat=Math.min(...lats),maxLat=Math.max(...lats),minLon=Math.min(...lons),maxLon=Math.max(...lons),midLat=(minLat+maxLat)/2,midLon=(minLon+maxLon)/2;
  return {squareMetres,acres:squareMetres/SQ_METRES_PER_ACRE,hectares:squareMetres/10000,perches:squareMetres/SQ_METRES_PER_ACRE*160,
    perimeterMetres:sides.reduce((sum,s)=>sum+s.metres,0),sides,
    northSouthMetres:distanceMetres([minLat,midLon],[maxLat,midLon]),eastWestMetres:distanceMetres([midLat,minLon],[midLat,maxLon])};
}
export function fieldGeoJSON(points, name='My field') {
  const measurement=measureField(points);
  if(measurement.error) throw new Error(measurement.error);
  return {type:'Feature',properties:{name,measurement_type:'estimated_horizontal_area',area_m2:measurement.squareMetres,area_acres:measurement.acres,perimeter_m:measurement.perimeterMetres},geometry:{type:'Polygon',coordinates:[[...points,points[0]].map(([lat,lon])=>[lon,lat])]}};
}
export function readFieldGeoJSON(input) {
  const geometry=input?.type==='Feature'?input.geometry:input;
  if(geometry?.type!=='Polygon'||!Array.isArray(geometry.coordinates)||geometry.coordinates.length!==1) throw new Error('Choose one Polygon without holes. This first version measures one continuous field.');
  const ring=geometry.coordinates[0];
  if(!Array.isArray(ring)||ring.length<4||ring.length>301||ring.some(p=>!Array.isArray(p)||p.length<2||!Number.isFinite(p[0])||!Number.isFinite(p[1]))) throw new Error('Invalid field boundary coordinates.');
  const first=ring[0],last=ring[ring.length-1];
  if(first[0]!==last[0]||first[1]!==last[1]) throw new Error('The GeoJSON polygon ring must be closed.');
  const points=ring.slice(0,-1).map(([lon,lat])=>[lat,lon]);
  const result=measureField(points);if(result.error)throw new Error(result.error);
  return {points,name:typeof input.properties?.name==='string'?input.properties.name.slice(0,100):'Imported field'};
}
export const initialBoundary = {points:[],closed:false,past:[],future:[]};
export function boundaryReducer(state, action) {
  const snapshot = s => ({points:s.points,closed:s.closed});
  if(action.type==='undo') {
    if(!state.past.length)return state;
    return {...state,...state.past.at(-1),past:state.past.slice(0,-1),future:[snapshot(state),...state.future]};
  }
  if(action.type==='redo') {
    if(!state.future.length)return state;
    return {...state,...state.future[0],past:[...state.past,snapshot(state)],future:state.future.slice(1)};
  }
  let next;
  if(action.type==='add' && !state.closed && state.points.length<300 && validPoint(action.point))next={points:[...state.points,action.point],closed:false};
  if(action.type==='move' && validPoint(action.point) && state.points[action.index])next={points:state.points.map((p,i)=>i===action.index?action.point:p),closed:state.closed};
  if(action.type==='remove' && state.points[action.index])next={points:state.points.filter((_,i)=>i!==action.index),closed:state.closed&&state.points.length>3};
  if(action.type==='finish' && !measureField(state.points).error)next={points:state.points,closed:true};
  if(action.type==='draw')next={points:state.points,closed:false};
  if(action.type==='clear')next={points:[],closed:false};
  if(action.type==='replace' && !measureField(action.points).error)next={points:action.points,closed:true};
  return next?{...next,past:[...state.past.slice(-49),snapshot(state)],future:[]}:state;
}
