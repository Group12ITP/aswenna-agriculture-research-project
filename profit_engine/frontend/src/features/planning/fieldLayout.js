import { area } from '@turf/area';
import { SQ_METRES_PER_ACRE } from '../fieldSize/fieldGeometry';

// Cut against a vertical line. Disconnected pieces share zero-area edges on
// the cut line, so their fill and area still match the original outline.
function clip(ring, longitude, keepLeft) {
  const inside = point => keepLeft ? point[0] <= longitude : point[0] >= longitude;
  const output = [];
  let previous = ring.at(-1);
  for (const point of ring) {
    if (inside(point) !== inside(previous)) {
      const fraction = (longitude - previous[0]) / (point[0] - previous[0]);
      output.push([longitude, previous[1] + fraction * (point[1] - previous[1])]);
    }
    if (inside(point)) output.push(point);
    previous = point;
  }
  return output;
}

function polygon(ring) {
  return { type: 'Polygon', coordinates: [[...ring, ring[0]]] };
}

export function layoutPlots(field, plots) {
  const ring = field.geometry.coordinates[0].slice(0, -1);
  const longitudes = ring.map(point => point[0]);
  const west = Math.min(...longitudes);
  const east = Math.max(...longitudes);
  const fullArea = area(field);
  let used = 0;
  let previousCut = west;
  return plots.map((plot, index) => {
    used += plot.area_acres * SQ_METRES_PER_ACRE;
    let low = previousCut, high = east;
    for (let step = 0; step < 32; step++) {
      const mid = (low + high) / 2;
      const portion = clip(ring, mid, true);
      if ((portion.length >= 3 ? area(polygon(portion)) : 0) < used) low = mid;
      else high = mid;
    }
    const right = index === plots.length - 1 && Math.abs(fullArea - used) < 1 ? east : (low + high) / 2;
    const slice = clip(clip(ring, previousCut, false), right, true);
    previousCut = right;
    return { ...plot, geometry: polygon(slice) };
  });
}
