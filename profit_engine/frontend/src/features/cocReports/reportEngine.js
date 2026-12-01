export const COMPONENTS = ['labour', 'machinery', 'material'];
export const METRICS = { yield: 'Average yield (kg)', price: 'Farm-gate price (Rs/kg)', gross: 'Gross income (Rs)', profit_incl: 'Profit including imputed costs (Rs)', profit_excl: 'Profit excluding imputed costs (Rs)', unit_incl: 'Unit cost including imputed costs (Rs/kg)', unit_excl: 'Unit cost excluding imputed costs (Rs/kg)' };
const finite = value => typeof value === 'number' && Number.isFinite(value);
export const formatNumber = value => finite(value) ? value.toLocaleString('en-LK', { minimumFractionDigits: 2, maximumFractionDigits: 2 }) : 'Unavailable';
const sum = values => values.reduce((a, b) => a + (b ?? 0), 0);
export const cleanTitle = value => value.replaceAll('\uFFFD', '—');

export function validateReport(data) {
  const fail = message => { throw new Error(message); };
  if (!data || data.schema_version !== 1 || !Array.isArray(data.records) || !data.records.length || data.records.length > 300) fail('Choose a report input JSON file with schema version 1 and 1–300 tables.');
  if (typeof data.season !== 'string' || !data.season.trim() || data.season.length > 100) fail('Enter a season label of 1–100 characters.');
  if (!finite(data.method?.acre_to_hectare) || data.method.acre_to_hectare <= 0 || data.method.acre_to_hectare > 10) fail('The area conversion factor is invalid.');
  const numeric = value => value === null || finite(value);
  const ids = new Set();
  for (const record of data.records) {
    if (typeof record.id !== 'string' || ids.has(record.id) || !record.id.trim() || typeof record.title !== 'string' || !record.title.trim()) fail('Every table needs a unique ID and title.');
    ids.add(record.id);
    if (!Array.isArray(record.operations) || record.operations.length > 300 || !record.cash_components || !record.reference || !record.reference.incl_components || !record.reference.returns || !Array.isArray(record.input_grid)) fail('A table is missing operations, recorded inputs or published references.');
    for (const key of ['yield_kg_ac', 'price_rs_kg']) if (!numeric(record[key]) || (finite(record[key]) && record[key] < 0)) fail('Yield and price must be nonnegative numbers or blank.');
    for (const key of COMPONENTS) if (!numeric(record.cash_components[key]) || (record.cash_components[key] ?? 0) < 0 || !numeric(record.reference.incl_components[key])) fail('Invalid recorded cost component.');
    for (const key of ['incl_total','cash_total']) if (!numeric(record.reference[key])) fail('Invalid published total.');
    for (const [key, metric] of Object.entries(record.reference.returns)) {
      if (!Object.hasOwn(METRICS,key) || !metric || !numeric(metric.acre) || !numeric(metric.hectare)) fail('Invalid published indicator.');
    }
    const opIds = new Set();
    for (const op of record.operations) {
      if (typeof op.id !== 'string' || opIds.has(op.id) || typeof op.label !== 'string' || typeof op.included !== 'boolean' || !op.components || !numeric(op.source_total)) fail('An operation has invalid fields or a duplicate ID.');
      opIds.add(op.id);
      if (!numeric(op.reported_pct) || (op.reported_pct !== null && (op.reported_pct < 0 || op.reported_pct > 100))) fail('Reporting percentages must be between 0 and 100.');
      for (const key of COMPONENTS) if (!numeric(op.components[key]) || (op.components[key] ?? 0) < 0) fail('Operation costs must be nonnegative numbers or blank.');
    }
    for (const row of record.input_grid) if (!Array.isArray(row.cells) || row.cells.length > 30 || !row.cells.every(c => typeof c === 'string')) fail('Invalid related-information rows.');
  }
  return data;
}

export function calculateRecord(record, factor = 2.471) {
  const included = record.operations.filter(o => o.included);
  const components = Object.fromEntries(COMPONENTS.map(k => [k, sum(included.map(o => o.components[k]))]));
  const complete = included.length > 0 && included.every(o => COMPONENTS.some(k => finite(o.components[k])));
  const incl_total = complete ? sum(Object.values(components)) : null;
  const cash_total = COMPONENTS.every(k => finite(record.cash_components[k])) ? sum(COMPONENTS.map(k => record.cash_components[k])) : null;
  const yieldValue = record.yield_kg_ac;
  const price = record.price_rs_kg;
  const gross = finite(yieldValue) && finite(price) ? yieldValue * price : null;
  const profit = cost => finite(gross) && finite(cost) ? gross - cost : null;
  const unit = cost => finite(cost) && yieldValue > 0 ? cost / yieldValue : null;
  const returns = { yield: yieldValue, price, gross, profit_incl: profit(incl_total), profit_excl: profit(cash_total), unit_incl: unit(incl_total), unit_excl: unit(cash_total) };
  const hectare = Object.fromEntries(['yield', 'gross', 'profit_incl', 'profit_excl'].map(k => [k, finite(returns[k]) ? returns[k] * factor : null]));
  return { components, incl_total, cash_total, returns, hectare };
}

export function reviewRecord(record, result, factor = 2.471) {
  const issues = [];
  const compare = (field, source, calculated, tolerance, message) => {
    if (!finite(source) || !finite(calculated)) issues.push({ field, source, calculated, difference: null, message: 'Missing value: ' + message });
    else if (Math.abs(source - calculated) > tolerance) issues.push({ field, source, calculated, difference: calculated - source, message });
  };
  const included = record.operations.filter(o => o.included);
  for (const op of included) {
    if (!COMPONENTS.some(k => finite(op.components[k]))) compare(op.id, null, null, 0, 'Operation has no numeric components');
    else compare(op.id + '.total', op.source_total, sum(COMPONENTS.map(k => op.components[k])), 1, 'Operation components versus published row total');
  }
  for (const key of COMPONENTS) compare('incl_' + key, record.reference.incl_components[key], result.components[key], Math.max(1, included.length * 0.5), 'Selected operation sum versus published component subtotal');
  compare('incl_total', record.reference.incl_total, result.incl_total, Math.max(1, included.length * 1.5), 'Selected operation costs versus published cultivation total');
  compare('cash_total', record.reference.cash_total, result.cash_total, 2, 'Recorded cash components versus published cash total');
  for (const [key, published] of Object.entries(record.reference.returns)) {
    compare(key, published.acre, result.returns[key], key.startsWith('unit') ? 0.011 : 1, 'Recalculated indicator versus published value');
    if (finite(published.hectare) && Object.hasOwn(result.hectare, key)) compare(key + '_ha', published.hectare, finite(published.acre) ? published.acre * factor : null, Math.max(2, factor * 0.5 + 0.5), 'Published acre-to-hectare conversion');
  }
  for (const key of Object.keys(METRICS)) if (!Object.hasOwn(record.reference.returns,key)) compare(key,null,result.returns[key],0,'Required published indicator not located');
  if (!finite(record.yield_kg_ac) || record.yield_kg_ac <= 0) compare('yield_policy', record.yield_kg_ac, null, 0, 'Positive yield required for unit cost');
  return issues;
}

export function evaluateReport(data) {
  return data.records.map(record => {
    const result = calculateRecord(record, data.method.acre_to_hectare);
    return { record, result, issues: reviewRecord(record, result, data.method.acre_to_hectare) };
  });
}

const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
export function reportHtml(data) {
  const h = escapeHtml;
  const articles = evaluateReport(data).map(({record:r,result:c,issues}) => {
    const operations = r.operations.map(o => '<tr><td>' + h(o.label) + (o.included ? '' : ' [excluded]') + '</td><td>' + (o.reported_pct ?? '—') + '</td>' + COMPONENTS.map(k => '<td>' + (o.components[k] === null ? '—' : formatNumber(o.components[k])) + '</td>').join('') + '<td>' + (COMPONENTS.some(k=>finite(o.components[k])) ? formatNumber(sum(Object.values(o.components))) : 'Unavailable') + '</td></tr>').join('');
    const totals = [['Including imputed costs',c.components,c.incl_total],['Excluding imputed costs',r.cash_components,c.cash_total]].map(([label,components,total])=>'<tr><th>'+label+'</th><td></td>'+COMPONENTS.map(k=>'<th>'+formatNumber(components[k])+'</th>').join('')+'<th>'+formatNumber(total)+'</th></tr>').join('');
    const inputs = r.input_grid.map(row=>'<tr>'+row.cells.map(cell=>'<td>'+h(cell).replaceAll('\n','<br>')+'</td>').join('')+'</tr>').join('');
    const yields = Object.entries(METRICS).map(([k,label])=>'<tr><td>'+label+'</td><td>'+formatNumber(c.returns[k])+'</td><td>'+(Object.hasOwn(c.hectare,k)?formatNumber(c.hectare[k]):'—')+'</td></tr>').join('');
    return '<article><h2>'+h(cleanTitle(r.title))+'</h2><p>'+h(data.season)+' · Draft · '+issues.length+' review flags</p><table><thead><tr><th>Operation</th><th>Reported %</th><th>Labour</th><th>Machinery</th><th>Material</th><th>Total (Rs/ac)</th></tr></thead><tbody>'+operations+totals+'</tbody></table><h3>Related information — recorded values</h3><table>'+inputs+'</table><h3>Yield and returns — calculated</h3><table><tr><th>Indicator</th><th>Per acre / unit</th><th>Per hectare</th></tr>'+yields+'</table></article>';
  }).join('');
  return '<!doctype html><html lang="en"><meta charset="utf-8"><title>Cost of cultivation draft</title><style>body{font:13px Georgia;color:#173b2a;max-width:1000px;margin:32px auto;padding:20px}h1{font-size:32px}h2{font-size:20px}h3{font-size:14px}article{border-top:2px solid #173b2a;padding-top:16px;margin-top:40px}table{border-collapse:collapse;width:100%;margin:16px 0;font-size:11px}td,th{padding:6px;border-bottom:1px solid #d9e0da;text-align:right;vertical-align:top}td:first-child,th:first-child{text-align:left}p{line-height:1.6}button{padding:10px 16px}@media print{button{display:none}article{break-before:page;border:0;margin:0}body{margin:0;padding:0}table{font-size:9px}td,th{padding:4px}}</style><h1>Cost of cultivation</h1><p>'+h(data.season)+' · Working draft</p><p>Calculated from recorded averages. Operation selection and cash-cost inputs require review. Published reference values are preserved in the saved input file.</p><button onclick="window.print()">Print / Save PDF</button>'+articles+'</html>';
}

export function reviewCsv(data) {
  const quote = value => {
    let text = String(value ?? '');
    if (/^[=+@-]/.test(text) && !finite(value)) text = "'" + text;
    return '"' + text.replaceAll('"','""') + '"';
  };
  return '\uFEFF' + [['Table','Source sheet','Field','Published','Calculated','Difference','Reason'],...evaluateReport(data).flatMap(({record,issues}) => issues.map(i=>[record.id,record.source_sheet,i.field,i.source,i.calculated,i.difference,i.message]))].map(row=>row.map(quote).join(',')).join('\r\n');
}
