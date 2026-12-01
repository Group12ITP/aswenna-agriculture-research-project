// @vitest-environment jsdom
import React, { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach,beforeEach,describe,it,expect,vi } from 'vitest';
vi.hoisted(()=>{SVGSVGElement.prototype.createSVGRect=()=>({});});
import FieldSizePage from './FieldSizePage';
let container,root;
const buttons=label=>[...container.querySelectorAll('button')].find(b=>b.textContent.trim()===label || b.getAttribute('aria-label')===label);
const click=async label=>act(async()=>{buttons(label).click();});
const enter=async (label,value)=>act(async()=>{
  const input=[...container.querySelectorAll('input')].find(e=>e.getAttribute('aria-label')===label);
  Object.getOwnPropertyDescriptor(HTMLInputElement.prototype,'value').set.call(input,value);
  input.dispatchEvent(new Event('input',{bubbles:true}));
});
async function add(lat,lon){await enter('Latitude',String(lat));await enter('Longitude',String(lon));await click('Add corner');}
beforeEach(async()=>{
  globalThis.IS_REACT_ACT_ENVIRONMENT=true;
  vi.stubGlobal('ResizeObserver',class{observe(){}disconnect(){}});
  Object.defineProperty(window,'isSecureContext',{configurable:true,value:true});
  Object.defineProperty(HTMLElement.prototype,'clientWidth',{configurable:true,get:()=>800});
  Object.defineProperty(HTMLElement.prototype,'clientHeight',{configurable:true,get:()=>580});
  container=document.createElement('div');document.body.append(container);root=createRoot(container);
  await act(async()=>root.render(<React.StrictMode><FieldSizePage/></React.StrictMode>));
});
afterEach(async()=>{await act(async()=>root.unmount());container.remove();vi.useRealTimers();vi.unstubAllGlobals();});
describe('Interactive field boundary map',()=>{
  it('initializes satellite tiles and does not request GPS automatically',()=>{
    expect(container.querySelectorAll('.leaflet-container')).toHaveLength(1);
    expect(container.querySelector('img.leaflet-tile').src).toContain('World_Imagery');
    expect(buttons('Finish boundary').disabled).toBe(true);
    expect(buttons('Download boundary').disabled).toBe(true);
  });
  it('adds corners, measures the outline, finishes, undoes and restores it',async()=>{
    await add(8,80);await add(8,80.001);await add(8.001,80.001);await add(8.001,80);
    expect(container.querySelectorAll('.fs-corner-marker')).toHaveLength(4);
    expect(buttons('Finish boundary').disabled).toBe(false);
    expect(container.querySelector('.fs-area-number').textContent).not.toContain('—');
    await click('Finish boundary');expect(buttons('Download boundary').disabled).toBe(false);
    await click('Clear');expect(container.querySelectorAll('.fs-corner-marker')).toHaveLength(0);
    await click('Undo boundary edit');expect(container.querySelectorAll('.fs-corner-marker')).toHaveLength(4);
    expect(buttons('Download boundary').disabled).toBe(false);
  });
  it('switches layers without losing corners',async()=>{
    await add(8,80);await click('Street map');
    expect(container.querySelector('img.leaflet-tile').src).toContain('tile.openstreetmap.org');
    expect(container.querySelectorAll('.fs-corner-marker')).toHaveLength(1);
  });
  it('blocks crossing outlines from finishing or exporting',async()=>{
    await add(8,80);await add(8.001,80.001);await add(8,80.001);await add(8.001,80);
    expect(container.textContent).toContain('crosses or touches itself');
    expect(buttons('Finish boundary').disabled).toBe(true);
    expect(buttons('Download boundary').disabled).toBe(true);
  });
  it('finds the GPS point, shows its uncertainty and still requires a boundary',async()=>{
    const watchPosition=vi.fn(success=>success({coords:{latitude:8,longitude:80,accuracy:12}}));
    Object.defineProperty(navigator,'geolocation',{configurable:true,value:{watchPosition,clearWatch:vi.fn()}});
    await click('Use my location');
    expect(watchPosition).toHaveBeenCalledTimes(1);
    expect(container.textContent).toContain('±12 m');
    expect(buttons('Finish boundary').disabled).toBe(true);
    await click('Add my current position as a corner');
    expect(container.querySelectorAll('.fs-corner-marker')).toHaveLength(1);
  });
  it('does not zoom to a coarse location or allow it as a corner',async()=>{
    vi.useFakeTimers();
    await add(8,80);
    const originalTile=container.querySelector('img.leaflet-tile').src;
    const clearWatch=vi.fn();
    Object.defineProperty(navigator,'geolocation',{configurable:true,value:{watchPosition:vi.fn(success=>{success({coords:{latitude:7,longitude:81,accuracy:50000}});return 42;}),clearWatch}});
    await click('Use my location');
    expect(container.textContent).toContain('Waiting for a better reading');
    await act(async()=>vi.advanceTimersByTime(20000));
    expect(container.textContent).toContain('±50.00 km');
    expect(container.textContent).toContain('The map has not moved');
    expect(container.querySelector('img.leaflet-tile').src).toBe(originalTile);
    expect(buttons('Add my current position as a corner').disabled).toBe(true);
    expect(container.querySelectorAll('.fs-corner-marker')).toHaveLength(1);
    expect(clearWatch).toHaveBeenCalledWith(42);
  });
  it('centres on a shared phone location without adding or changing corners',async()=>{
    await add(8,80);
    await enter('Phone location or map link','7.123456, 80.123456');
    await click('Show shared location');
    expect(container.textContent).toContain('Shared location selected');
    expect(container.querySelectorAll('.fs-corner-marker')).toHaveLength(1);
    expect(container.querySelector('.fs-corner-select').textContent).toContain('8.000000, 80.000000');
    expect(buttons('Finish boundary').disabled).toBe(true);
  });
  it('explains shortened links without changing the outline',async()=>{
    await enter('Phone location or map link','https://maps.app.goo.gl/example');
    await click('Show shared location');
    expect(container.querySelector('[role=alert]').textContent).toContain('shortened map link');
    expect(container.querySelectorAll('.fs-corner-marker')).toHaveLength(0);
  });
  it('recovers from denied GPS access without hiding the map',async()=>{
    Object.defineProperty(navigator,'geolocation',{configurable:true,value:{watchPosition:vi.fn((success,failure)=>failure({code:1})),clearWatch:vi.fn()}});
    await click('Use my location');
    expect(container.querySelector('[role=alert]').textContent).toContain('permission was denied');
    expect(container.querySelector('.leaflet-container')).not.toBeNull();
    expect(buttons('Use my location').disabled).toBe(false);
  });
  it('moves an existing corner through the coordinate editor',async()=>{
    await add(8,80);await add(8,80.001);await add(8.001,80.001);await add(8.001,80);
    await act(async()=>container.querySelector('.fs-corner-select').click());
    await enter('Latitude','8.0001');await click('Move corner');
    expect(container.querySelector('.fs-corner-select').textContent).toContain('8.000100');
    expect(container.querySelectorAll('.fs-corner-marker')).toHaveLength(4);
  });
  it('starts no location request on mount and reports insecure-phone contexts',async()=>{
    const watchPosition=vi.fn();
    Object.defineProperty(navigator,'geolocation',{configurable:true,value:{watchPosition,clearWatch:vi.fn()}});
    Object.defineProperty(window,'isSecureContext',{configurable:true,value:false});
    expect(watchPosition).not.toHaveBeenCalled();await click('Use my location');
    expect(watchPosition).not.toHaveBeenCalled();expect(container.textContent).toContain('needs HTTPS');
  });

});
