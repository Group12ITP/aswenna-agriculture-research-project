import { Component, lazy, Suspense, useId, useState } from 'react';
import { RotateCcw } from 'lucide-react';
import { translate as t } from '../../i18n/locale';
import { EARTH_RADIUS } from '../fieldSize/fieldGeometry';
import { plotColors } from './PlanningMap';

const degrees = Math.PI / 180;
const display = value => value.toLocaleString('en-LK', { maximumFractionDigits: 2 });
const floorColor = '#b3c996';
const FieldDiorama = lazy(() => import('./FieldDiorama'));

class DioramaBoundary extends Component {
  state = { failed: false };

  static getDerivedStateFromError() { return { failed: true }; }

  render() { return this.state.failed ? this.props.fallback : this.props.children; }
}

export function fieldModelDimensions(ring) {
  const [lon0, lat0] = ring[0];
  const local = points => points.map(([lon, lat]) => [
    (lon - lon0) * degrees * EARTH_RADIUS * Math.cos(lat0 * degrees),
    (lat0 - lat) * degrees * EARTH_RADIUS,
  ]);
  const points = local(ring);
  const minX = Math.min(...points.map(point => point[0]));
  const maxX = Math.max(...points.map(point => point[0]));
  const minY = Math.min(...points.map(point => point[1]));
  const maxY = Math.max(...points.map(point => point[1]));
  const width = maxX - minX;
  const depth = maxY - minY;
  return { points, local, width, depth, minX, maxX, minY, maxY, scale: Math.max(width, depth) / 0.3 };
}

export default function FieldModel({ field, plots, referenceArea, scaleShape, crop, example = false }) {
  const [rotation, setRotation] = useState(-34);
  const [showOutline, setShowOutline] = useState(false);
  const patternId = useId();
  const metric = fieldModelDimensions(field.geometry.coordinates[0].slice(0, -1));
  const { points, width, depth, minX, maxX, minY, maxY, scale } = metric;
  const units = 4 / Math.max(width, depth);
  const centerPoints = ring => ring.map(([x, y]) => [(x - (minX + maxX) / 2) * units, (y - (minY + maxY) / 2) * units]);
  const scenePlots = plots ? plots.map(plot => ({ crop: plot.crop,
    points: centerPoints(metric.local(plot.geometry.coordinates[0].slice(0, -1))) }))
    : [{ crop, points: centerPoints(points) }];
  const canRender3D = typeof window !== 'undefined' && typeof window.WebGL2RenderingContext !== 'undefined';
  const referenceWidth = Math.sqrt(referenceArea * (scaleShape === 'playing' ? 2 : 1));
  const referenceDepth = referenceArea / referenceWidth;
  const padding = Math.max(width, depth) * 0.25;
  const ref = Number.isFinite(referenceDepth) && referenceArea > 0 ? [
    [maxX + padding, minY], [maxX + padding + referenceWidth, minY],
    [maxX + padding + referenceWidth, minY + referenceDepth], [maxX + padding, minY + referenceDepth],
  ] : [];
  const radians = rotation * degrees;
  const project = ([x, y], height = 0) => [
    x * Math.cos(radians) - y * Math.sin(radians),
    (x * Math.sin(radians) + y * Math.cos(radians)) * 0.56 - height,
  ];
  const slab = Math.max(width, depth) * 0.065;
  const projected = [...points.map(point => project(point, -slab)), ...points.map(point => project(point)), ...ref.map(point => project(point))];
  const minU = Math.min(...projected.map(point => point[0]));
  const minV = Math.min(...projected.map(point => point[1]));
  const spanU = Math.max(...projected.map(point => point[0])) - minU;
  const spanV = Math.max(...projected.map(point => point[1])) - minV;
  const pixels = Math.min(630 / spanU, 260 / spanV);
  const transform = ([x, y], h) => {
    const [u, v] = project([x, y], h);
    return [360 + (u - minU - spanU / 2) * pixels, 170 + (v - minV - spanV / 2) * pixels];
  };
  const face = (vertices, height = 0) => vertices.map(point => transform(point, height).join(',')).join(' ');
  const sides = points.map((point, index) => {
    const next = points[(index + 1) % points.length];
    return { point, next, index, order: (project(point)[1] + project(next)[1]) / 2 };
  }).sort((a, b) => a.order - b.order);
  const fieldBadge = transform([(minX + maxX) / 2, (minY + maxY) / 2], 0);
  const refBadge = ref.length ? transform([maxX + padding + referenceWidth / 2, minY + referenceDepth / 2], 0) : null;
  const outlineView = <>
    <svg viewBox="0 0 720 345" role="img" aria-label={t('Rotatable 3D field preview with a same-scale reference')}>
      <defs><pattern id={patternId} width="9" height="9" patternUnits="userSpaceOnUse" patternTransform="rotate(35)">
        <path d="M 0 0 V 9" stroke="#fff" strokeWidth="2" opacity=".33" />
      </pattern></defs>
      {ref.length > 0 && <polygon points={face(ref)} fill="#f8eed0" stroke="#956b30" strokeDasharray="5 4" strokeWidth="2" />}
      {sides.map(({ point, next, index }) => <polygon key={index}
        points={[transform(point, 0), transform(next, 0), transform(next, -slab), transform(point, -slab)].map(p => p.join(',')).join(' ')}
        fill={index % 2 ? '#806243' : '#91734e'} />)}
      <polygon points={face(points)} fill={floorColor} />
      {plots?.map((plot, index) => <g key={plot.crop} className="field-model-plot">
        <polygon points={face(metric.local(plot.geometry.coordinates[0]))} fill={plotColors[index]} />
        <polygon points={face(metric.local(plot.geometry.coordinates[0]))} fill={`url(#${patternId})`} />
      </g>)}
      <polygon points={face(points)} fill="none" stroke="#244935" strokeWidth="2" />
      <circle cx={fieldBadge[0]} cy={fieldBadge[1]} r="13" fill="#143f30" />
      <text x={fieldBadge[0]} y={fieldBadge[1] + 5} fill="white" textAnchor="middle" fontWeight="700">1</text>
      {refBadge && <><circle cx={refBadge[0]} cy={refBadge[1]} r="13" fill="#f9e7ae" stroke="#956b30" />
        <text x={refBadge[0]} y={refBadge[1] + 5} fill="#523813" textAnchor="middle" fontWeight="700">2</text></>}
    </svg>
    <div className="field-model-controls">
      <label>{t('Rotate field')} · {rotation}°
        <input type="range" min="-180" max="180" value={rotation} onChange={event => setRotation(Number(event.target.value))} />
      </label>
      <button type="button" onClick={() => setRotation(-34)}><RotateCcw size={16} />{t('Reset view')}</button>
    </div>
    <div className="field-size-legend">
      <span><b>1</b> {t(example ? 'Example field' : 'Your field')}</span>{ref.length > 0 && <span><b>2</b> {t('Reference area')} · {display(referenceArea)} m²</span>}
    </div>
  </>;
  return <div className="field-model">
    {canRender3D && <div className="planning-actions field-render-controls">
      <button type="button" aria-pressed={!showOutline} onClick={() => setShowOutline(false)}>{t('Planted model')}</button>
      <button type="button" aria-pressed={showOutline} onClick={() => setShowOutline(true)}>{t('Compare silhouettes')}</button>
    </div>}
    {canRender3D && !showOutline ? <DioramaBoundary fallback={outlineView}>
      <Suspense fallback={outlineView}>
        <FieldDiorama outline={centerPoints(points)} plots={scenePlots} fallback={outlineView} label={t('3D model of the mapped field and its crops')} />
        <p className="planning-note">{t('Drag to turn the model. Plants illustrate the crop types and plot boundaries.')}</p>
      </Suspense>
    </DioramaBoundary> : outlineView}
    <dl className="planning-summary">
      <div><dt>{t('Actual field spans')}</dt><dd>{display(width)} × {display(depth)} m</dd></div>
      <div><dt>{t('Tabletop model spans')}</dt><dd>{display(width / scale * 100)} × {display(depth / scale * 100)} cm</dd></div>
      <div><dt>{t('Model to actual scale')}</dt><dd>1 : {display(scale)}</dd></div>
    </dl>
    <p className="planning-note">{t('The tabletop scale sets the longest field span to 30 cm. Both shapes use the same scale. The raised edge is illustrative.')}</p>
  </div>;
}
