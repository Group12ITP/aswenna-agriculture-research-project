import {afterEach,describe,it,expect,vi} from 'vitest';
import {watchFieldLocation} from './fieldLocation';
afterEach(()=>vi.useRealTimers());
function setup(){
  vi.useFakeTimers();
  let success, failure;
  const geo={watchPosition:vi.fn((s,f)=>{success=s;failure=f;return 7;}),clearWatch:vi.fn()};
  const result=vi.fn(),error=vi.fn(),progress=vi.fn();
  const cancel=watchFieldLocation(geo,result,error,progress);
  const fix=(accuracy,latitude=8)=>success({coords:{latitude,longitude:80,accuracy}});
  return {geo,result,error,progress,cancel,fix,failure};
}
describe('Field location acquisition',()=>{
  it('waits for a better fix and stops when it arrives',()=>{
    const s=setup();s.fix(50000);s.fix(12);
    expect(s.progress).toHaveBeenCalledTimes(1);
    expect(s.result).toHaveBeenCalledWith({lat:8,lon:80,accuracy:12});
    expect(s.geo.clearWatch).toHaveBeenCalledWith(7);
    s.fix(5);expect(s.result).toHaveBeenCalledTimes(1);
    expect(s.geo.watchPosition.mock.calls[0][2]).toEqual({enableHighAccuracy:true,maximumAge:0,timeout:20000});
  });
  it('returns the best coarse fix at the deadline',()=>{
    const s=setup();s.fix(50000);s.fix(1000);s.fix(9000);
    vi.advanceTimersByTime(20000);
    expect(s.result.mock.calls[0][0].accuracy).toBe(1000);
    expect(s.geo.clearWatch).toHaveBeenCalledWith(7);
  });
  it('ignores invalid coordinates and accuracy',()=>{
    const s=setup();s.fix(12,NaN);s.fix(12,91);s.fix(-1);s.fix(Infinity);
    vi.advanceTimersByTime(20000);
    expect(s.result).not.toHaveBeenCalled();expect(s.error).toHaveBeenCalledWith({code:3});
  });
  it('cancels callbacks and the deadline when unmounted',()=>{
    const s=setup();s.cancel();s.fix(12);vi.advanceTimersByTime(20000);
    expect(s.result).not.toHaveBeenCalled();expect(s.error).not.toHaveBeenCalled();
    expect(s.geo.clearWatch).toHaveBeenCalledWith(7);
  });
  it('stops immediately on permission denial',()=>{
    const s=setup();s.failure({code:1});s.fix(12);vi.advanceTimersByTime(20000);
    expect(s.error).toHaveBeenCalledTimes(1);expect(s.result).not.toHaveBeenCalled();
  });
});
