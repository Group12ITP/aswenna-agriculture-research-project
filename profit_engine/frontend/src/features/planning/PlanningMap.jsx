import { useEffect, useRef } from 'react';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

export const plotColors = ['#487729', '#d28a1a', '#558aaa'];
const NO_PLOTS = [];

export default function PlanningMap({ boundary, plots = NO_PLOTS, route, points, label, view, onPick, onReady }) {
  const node = useRef(null);
  const mapRef = useRef(null);
  const pickRef = useRef(onPick);
  useEffect(() => { pickRef.current = onPick; }, [onPick]);
  useEffect(() => {
    const map = L.map(node.current, { center: [7.9, 80.7], zoom: 7, scrollWheelZoom: false });
    L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
      attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
      maxNativeZoom: 19, maxZoom: 21
    }).addTo(map);
    L.control.scale({ imperial: false }).addTo(map);
    map.on('click', event => pickRef.current?.([event.latlng.lat, event.latlng.lng]));
    const observer = new ResizeObserver(() => map.invalidateSize());
    observer.observe(node.current);
    mapRef.current = map;
    onReady?.(map);
    return () => { observer.disconnect(); map.remove(); };
  }, []);
  useEffect(() => {
    const map = mapRef.current;
    const group = L.featureGroup().addTo(map);
    if (boundary) L.geoJSON(boundary, { style: { color: '#143e2a', fillOpacity: 0.08, weight: 3 } }).addTo(group);
    plots.forEach((plot, i) => L.geoJSON(plot.geometry, {
      style: { stroke: false, fillColor: plotColors[i], fillOpacity: 0.7 }
    }).addTo(group));
    if (route) L.geoJSON(route, { style: { color: '#25634f', weight: 5, className: 'planning-route-line' } }).addTo(group);
    for (const { point, label: caption, active } of points ?? []) {
      const text = document.createElement('span');
      text.textContent = caption;
      L.circleMarker(point, { radius: active ? 11 : 8, color: '#fff', fillColor: active ? '#c97517' : '#195943', fillOpacity: 1, weight: 2,
        interactive: !onPick })
        .bindTooltip(text).addTo(group);
    }
    if (!onPick && group.getBounds().isValid()) map.fitBounds(group.getBounds(), { padding: [28, 28], maxZoom: 19 });
    return () => map.removeLayer(group);
  }, [boundary, plots, route, points, onPick]);
  useEffect(() => {
    if (view) mapRef.current?.setView(view.point, view.zoom);
  }, [view]);
  return <div ref={node} className={'planning-map' + (onPick ? ' is-picking' : '')} role="region" aria-label={label} />;
}
