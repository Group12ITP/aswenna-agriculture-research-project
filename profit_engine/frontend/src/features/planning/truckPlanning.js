const cents = amount => Math.round(amount * 100);

function orders(items) {
  if (items.length < 2) return [items];
  return items.flatMap(item => orders(items.filter(other => other !== item)).map(rest => [item, ...rest]));
}

// Search all groupings of up to six pickups, with up to three growers per truck.
export function planTruckTrips({ loads, distances, capacity, costPerKm, fee, maxPickupKm }) {
  const depot = loads.length;
  const solo = loads.map((load, index) => {
    const trips = Math.ceil(load.kg / capacity);
    const km = (distances[depot][index] + distances[index][depot]) / 1000 * trips;
    return { picks: [index], order: [index], start: load.start, end: load.end, kg: load.kg,
      km, trips, cost: cents(km * costPerKm + trips * fee) };
  });
  const options = [...solo];
  for (let mask = 1; mask < (1 << loads.length); mask++) {
    const picks = loads.map((_, index) => index).filter(index => mask & (1 << index));
    if (picks.length < 2 || picks.length > 3) continue;
    const kg = picks.reduce((sum, index) => sum + loads[index].kg, 0);
    if (kg > capacity) continue;
    const start = picks.map(index => loads[index].start).sort().at(-1);
    const end = picks.map(index => loads[index].end).sort()[0];
    if (start > end) continue;
    if (picks.some(a => picks.some(b => distances[a][b] > maxPickupKm * 1000))) continue;
    const routes = orders(picks).map(order => {
      const loop = [depot, ...order, depot];
      const km = loop.slice(1).reduce((sum, next, index) => sum + distances[loop[index]][next], 0) / 1000;
      return { order, km };
    }).sort((a, b) => a.km - b.km);
    const { order, km } = routes[0];
    const cost = cents(km * costPerKm + fee);
    if (cost < picks.reduce((sum, index) => sum + solo[index].cost, 0)) {
      options.push({ picks, order, start, end, kg, km, trips: 1, cost });
    }
  }
  function best(remaining) {
    if (!remaining.length) return { cost: 0, trips: 0, groups: [] };
    let winner;
    for (const group of options) {
      if (!group.picks.includes(remaining[0]) || group.picks.some(index => !remaining.includes(index))) continue;
      const rest = best(remaining.filter(index => !group.picks.includes(index)));
      const candidate = { cost: group.cost + rest.cost, trips: group.trips + rest.trips, groups: [group, ...rest.groups] };
      if (!winner || candidate.cost < winner.cost || (candidate.cost === winner.cost && candidate.trips < winner.trips)) winner = candidate;
    }
    return winner;
  }
  const plan = best(loads.map((_, index) => index));
  for (const group of plan.groups) {
    const separate = group.picks.reduce((sum, index) => sum + solo[index].cost, 0);
    let accumulated = 0;
    let baseline = 0;
    group.shares = group.picks.map(index => {
      baseline += solo[index].cost;
      const rounded = separate ? Math.round(group.cost * baseline / separate) : 0;
      const share = rounded - accumulated;
      accumulated = rounded;
      return { index, share, solo: solo[index].cost };
    });
  }
  return { ...plan, soloCost: solo.reduce((sum, item) => sum + item.cost, 0),
    soloTrips: solo.reduce((sum, item) => sum + item.trips, 0) };
}

export const truckDemoPoints = [[6.870, 80.910], [6.870, 80.921], [6.881, 80.927], [6.930, 80.914]];
// OSRM driving table captured for the fictional pickup pins above, in metres.
export const truckDemoDistances = [
  [0, 6716.4, 8615.9, 11441.1], [6716.4, 0, 1899.5, 10527.6],
  [8615.9, 1899.5, 0, 10743.8], [11112.5, 10199, 10415.2, 0],
];

const ROUTING_HOST = 'https://router.project-osrm.org';
async function routing(service, points, query, signal) {
  const coords = points.map(([lat, lon]) => lon.toFixed(5) + ',' + lat.toFixed(5)).join(';');
  const response = await fetch(ROUTING_HOST + '/' + service + '/v1/driving/' + coords + '?' + query, { signal });
  if (!response.ok) throw new Error('Road routing is unavailable. Try again or load the demonstration.');
  const data = await response.json();
  if (data.code !== 'Ok') throw new Error('Road routing could not find a route for these locations.');
  return data;
}

export async function roadDistances(points, signal) {
  const data = await routing('table', points, 'annotations=distance', signal);
  if (data.distances?.length !== points.length || data.distances.some(row =>
    row.length !== points.length || row.some(value => !Number.isFinite(value) || value < 0))) {
    throw new Error('Some pickup points cannot be reached by road.');
  }
  if ([...(data.sources || []), ...(data.destinations || [])].some(row => row.distance > 500)) {
    throw new Error('Move the pins closer to roads suitable for pickup.');
  }
  return data.distances;
}

export async function roadGeometry(points, signal) {
  const data = await routing('route', points, 'overview=full&geometries=geojson', signal);
  return data.routes?.[0]?.geometry ?? null;
}
