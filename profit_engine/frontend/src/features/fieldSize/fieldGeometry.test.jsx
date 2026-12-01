import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { describe,it,expect,vi } from 'vitest';
import { measureField,distanceMetres,fieldGeoJSON,readFieldGeoJSON,boundaryReducer,initialBoundary,EARTH_RADIUS,SQ_METRES_PER_ACRE } from './fieldGeometry';
import FieldSizePage from './FieldSizePage';
vi.mock('./FieldMap',()=>({default:()=> <div>Interactive map</div>}));
const degrees=m=>m/EARTH_RADIUS*180/Math.PI;
const rectangular=(width=100,height=SQ_METRES_PER_ACRE/100,lat=8,lon=80)=>{
  const dLat=degrees(height),dLon=degrees(width)/Math.cos(lat*Math.PI/180);
  return [[lat,lon],[lat,lon+dLon],[lat+dLat,lon+dLon],[lat+dLat,lon]];
};
describe('Field geodesic measurements',()=>{
  it('measures a one-acre field in Sri Lanka in all displayed units',()=>{
    const result=measureField(rectangular());
    expect(result.acres).toBeCloseTo(1,4);
    expect(result.squareMetres).toBeCloseTo(SQ_METRES_PER_ACRE,0);
    expect(result.hectares).toBeCloseTo(0.40468564224,4);
    expect(result.perches).toBeCloseTo(160,2);
    expect(result.perimeterMetres).toBeCloseTo(280.937,1);
    expect(result.eastWestMetres).toBeCloseTo(100,1);
    expect(result.northSouthMetres).toBeCloseTo(40.46856,3);
  });
  it('does not change the area when corner order is reversed',()=>{
    expect(measureField(rectangular().reverse()).squareMetres).toBeCloseTo(measureField(rectangular()).squareMetres,5);
  });
  it('measures an irregular concave outline instead of its bounding rectangle',()=>{
    const rectangle=rectangular(100,100,0,80);const d=degrees(50);
    const concave=[[0,80],[0,80+2*d],[d,80+2*d],[d,80+d],[2*d,80+d],[2*d,80]];
    expect(measureField(concave).squareMetres/measureField(rectangle).squareMetres).toBeCloseTo(.75,4);
  });
  it('reports every closed side including the last-to-first side',()=>{
    const result=measureField(rectangular());
    expect(result.sides).toHaveLength(4);
    expect(result.sides[3]).toMatchObject({from:4,to:1});
    expect(distanceMetres([8,80],[8,80])).toBe(0);
  });
  it.each([[],[[8,80]],[[8,80],[8.1,80.1]]])('requires a field boundary, not a location pin: %j',points=>{
    expect(measureField(points).error).toMatch(/at least three/);
  });
  it('rejects crossing boundaries and non-adjacent touches',()=>{
    const r=rectangular();expect(measureField([r[0],r[2],r[1],r[3]]).error).toMatch(/crosses/);
  });
  it('rejects duplicate, invalid and zero-area points',()=>{
    const r=rectangular();expect(measureField([r[0],r[1],r[2],r[0]]).error).toMatch(/overlap/);
    expect(measureField([[91,80],[8,80],[8,81]]).error).toBeTruthy();
    expect(measureField([[8,80],[8,80.001],[8,80.002]]).error).toMatch(/no measurable/);
    expect(measureField([[8,NaN],[8,80],[8,81]]).error).toBeTruthy();
  });
  it('round-trips longitude-first GeoJSON without changing the boundary',()=>{
    const points=rectangular(),exported=fieldGeoJSON(points,'Test field');
    expect(exported.geometry.coordinates[0][0]).toEqual([80,8]);
    expect(exported.geometry.coordinates[0].at(-1)).toEqual([80,8]);
    expect(exported.properties.measurement_type).toBe('estimated_horizontal_area');
    expect(readFieldGeoJSON(JSON.parse(JSON.stringify(exported)))).toEqual({points,name:'Test field'});
  });
  it('rejects holes, unclosed rings and invalid imported boundaries',()=>{
    const exported=fieldGeoJSON(rectangular());
    exported.geometry.coordinates.push(exported.geometry.coordinates[0]);expect(()=>readFieldGeoJSON(exported)).toThrow(/without holes/);
    expect(()=>readFieldGeoJSON({type:'Point',coordinates:[80,8]})).toThrow();
    const open=fieldGeoJSON(rectangular());open.geometry.coordinates[0].pop();expect(()=>readFieldGeoJSON(open)).toThrow(/closed/);
    expect(()=>readFieldGeoJSON(null)).toThrow();
  });
});
describe('Boundary editing history',()=>{
  const add=(state,point)=>boundaryReducer(state,{type:'add',point});
  it('supports add, close, move, delete, undo and redo',()=>{
    let state=initialBoundary;for(const point of rectangular())state=add(state,point);
    expect(state.closed).toBe(false);
    state=boundaryReducer(state,{type:'finish'});expect(state.closed).toBe(true);
    const closed=state;
    expect(add(state,[8.1,80.1])).toBe(state);
    state=boundaryReducer(state,{type:'remove',index:1});expect(state.points).toHaveLength(3);
    state=boundaryReducer(state,{type:'undo'});expect(state.points).toEqual(closed.points);
    state=boundaryReducer(state,{type:'redo'});expect(state.points).toHaveLength(3);
    state=boundaryReducer(state,{type:'remove',index:1});expect(state.closed).toBe(false);
  });
  it('preserves history when clearing and discards redo on a new edit',()=>{
    const original=rectangular().reduce(add,initialBoundary);
    let state=boundaryReducer(original,{type:'clear'});expect(state.points).toEqual([]);
    state=boundaryReducer(state,{type:'undo'});expect(state.points).toEqual(original.points);
    state=boundaryReducer(state,{type:'move',index:0,point:[8.0001,80]});expect(state.future).toEqual([]);
    expect(original.points[0]).toEqual([8,80]);
  });
  it('cannot finish an invalid outline or add invalid coordinates',()=>{
    expect(boundaryReducer(initialBoundary,{type:'finish'})).toBe(initialBoundary);
    expect(add(initialBoundary,[NaN,80])).toBe(initialBoundary);
  });
});
describe('Standalone field-size screen',()=>{
  it('offers measurement tools without writing journey acreage or requesting GPS on mount',()=>{
    const output=renderToStaticMarkup(<FieldSizePage/>);
    expect(output).toContain('Find My Field Size');expect(output).toContain('Use my location');
    expect(output).toContain('Your journey acreage will not change');expect(output).toContain('No coordinates are saved automatically');
    expect(output).toContain('Finish boundary');expect(output).toContain('Import boundary');
    expect(output).not.toContain('Use this acreage');
  });
});
