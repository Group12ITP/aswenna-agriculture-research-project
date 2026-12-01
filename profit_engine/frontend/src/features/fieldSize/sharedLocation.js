import { validPoint } from './fieldGeometry';
const pair = /^\s*([+-]?\d+(?:\.\d+)?)\s*,\s*([+-]?\d+(?:\.\d+)?)\s*$/;
function coordinates(value) {
  const match = value?.match(pair);
  if (!match) return null;
  const point = [Number(match[1]), Number(match[2])];
  if (!validPoint(point)) throw new Error('The coordinates are outside the valid latitude and longitude range.');
  return point;
}
export function readSharedLocation(input, { allowCamera = true } = {}) {
  const text = input.trim();
  if (!text || text.length > 10000) throw new Error('Paste latitude, longitude or a map link containing coordinates.');
  const direct = coordinates(text);
  if (direct) return direct;
  if (text.startsWith('geo:')) {
    const url = new URL(text);
    const point = coordinates(url.searchParams.get('q')) || coordinates(url.pathname.split(';')[0]);
    if (point) return point;
  }
  const link = text.match(/https?:\/\/[^\s<>]+/i)?.[0];
  if (!link) throw new Error('Paste coordinates as latitude, longitude, for example 7.123456, 80.123456.');
  const url = new URL(link);
  const host = url.hostname.toLowerCase();
  if (host === 'maps.app.goo.gl' || host === 'goo.gl') throw new Error('This is a shortened map link. Open it in your browser, then copy the full map URL or the pin’s latitude and longitude and paste them here.');
  const google = /^(?:www\.)?google\.(?:com|lk|co\.uk)$/.test(host) || host === 'maps.google.com';
  if (!google && host !== 'maps.apple.com') throw new Error('Use a Google Maps or Apple Maps link, or paste latitude, longitude directly.');
  const keys = host === 'maps.apple.com' ? ['coordinate', 'query', 'q', 'll'] : ['query', 'q', 'll'];
  for (const key of keys) {
    const point = coordinates(url.searchParams.get(key));
    if (point) return point;
  }
  const path = decodeURIComponent(url.pathname);
  // Prefer the selected place coordinates over the map camera centre.
  const place = path.match(/!3d([+-]?[\d.]+)!4d([+-]?[\d.]+)/);
  const camera = path.match(/@([+-]?[\d.]+),([+-]?[\d.]+)/);
  const match = place || (allowCamera && camera);
  if (match) {
    const point = coordinates(match[1] + ',' + match[2]);
    if (point) return point;
  }
  throw new Error('This link does not include readable coordinates. Copy the pin’s latitude and longitude from your phone instead.');
}
