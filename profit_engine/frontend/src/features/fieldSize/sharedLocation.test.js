import {describe,it,expect} from 'vitest';
import {readSharedLocation} from './sharedLocation';
describe('Shared phone location',()=>{
  it.each([
    ['7.123456, 80.123456',[7.123456,80.123456]],
    ['-7.1, -80.2',[-7.1,-80.2]],
    ['geo:7.1,80.2',[7.1,80.2]],
    ['geo:0,0?q=7.1,80.2',[7.1,80.2]],
    ['https://www.google.com/maps/search/?api=1&query=7.1%2C80.2',[7.1,80.2]],
    ['My field https://maps.google.com/?q=7.1,80.2',[7.1,80.2]],
    ['https://maps.apple.com/?ll=7.1,80.2',[7.1,80.2]],
    ['https://www.google.com/maps/@7.1,80.2,18z',[7.1,80.2]],
    ['https://www.google.com/maps/place/Field/@8,81,17z/data=!3d7.1!4d80.2',[7.1,80.2]],
  ])('reads %s',(input,expected)=>expect(readSharedLocation(input)).toEqual(expected));
  it.each(['91,80','7,181','7,NaN','https://example.com/?q=7,80','https://google.com.example.org/?q=7,80','https://www.google.com/maps/place/Colombo',''])('rejects unreadable or invalid input %s',input=>expect(()=>readSharedLocation(input)).toThrow());
  it('explains how to use a shortened link',()=>expect(()=>readSharedLocation('https://maps.app.goo.gl/example')).toThrow('shortened map link'));
});
