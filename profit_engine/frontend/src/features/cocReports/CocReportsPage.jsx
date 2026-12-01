import { matchesLocalized, translate as __uiTranslate, useUiLocale as __useUiLocale } from '../../i18n/locale';
import { useMemo, useRef, useState } from 'react';
import { FileText, Download, Upload, Save, Search, Plus, Trash2, CheckCircle2, AlertTriangle } from 'lucide-react';
import sample from './sample2025.json';
import { COMPONENTS, METRICS, cleanTitle, evaluateReport, formatNumber, reportHtml, reviewCsv, validateReport } from './reportEngine';
import './reports.css';

const STORAGE = 'aswenna.coc-report.v1';
const clone = value => JSON.parse(JSON.stringify(value));
const shortTitle = record => cleanTitle(record.title).replace(/^Table\s+[\d.]+\s*:\s*Cost of cultivation per acre of\s*/i, '');
function loadInitial() {
  try {
    const saved = localStorage.getItem(STORAGE);
    if (saved) return { data: validateReport(JSON.parse(saved)), message: 'Loaded the draft saved in this browser.' };
  } catch { return { data: clone(sample), message: 'The saved draft could not be loaded. The original sample is open; its saved copy has not been overwritten.' }; }
  return { data: clone(sample), message: '2025 Yala sample loaded. Changes remain in this tab until you save or download them.' };
}
function download(name, content, mime) {
  const url = URL.createObjectURL(new Blob([content], { type: mime }));
  const link = document.createElement('a'); link.href = url; link.download = name; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function NumericInput({ label, value, onChange, max, compact = false }) {
  __useUiLocale();
  return <input className={compact ? 'cr-number compact' : 'cr-number'} aria-label={__uiTranslate(label)} type="number" min="0" max={max} step="any" placeholder={__uiTranslate("Blank")} value={value ?? ''} onChange={event => {
    const next = event.target.value === '' ? null : Number(event.target.value);
    if (next === null || (Number.isFinite(next) && next >= 0 && (max === undefined || next <= max))) onChange(next);
  }} />;
}
function Results({ result }) {
  __useUiLocale();
  return <div className="cr-table-scroll"><table className="cr-table"><thead><tr><th>{__uiTranslate("Yield and returns")}</th><th>{__uiTranslate("Per acre / unit")}</th><th>{__uiTranslate("Per hectare")}</th></tr></thead><tbody>{__uiTranslate(Object.entries(METRICS).map(([key,label])=><tr key={key}><td>{__uiTranslate(label)}</td><td>{__uiTranslate(formatNumber(result.returns[key]))}</td><td>{__uiTranslate(Object.hasOwn(result.hectare,key) ? formatNumber(result.hectare[key]) : '—')}</td></tr>))}</tbody></table></div>;
}

export default function CocReportsPage() {
  __useUiLocale();
  const [initial] = useState(loadInitial);
  const [data, setData] = useState(initial.data);
  const [selected, setSelected] = useState(initial.data.records[0].id);
  const [query, setQuery] = useState('');
  const [tab, setTab] = useState('operations');
  const [notice, setNotice] = useState(initial.message);
  const [error, setError] = useState('');
  const [dirty, setDirty] = useState(false);
  const [pendingImport, setPendingImport] = useState(null);
  const upload = useRef(null);
  const evaluated = useMemo(() => evaluateReport(data), [data]);
  const current = evaluated.find(item => item.record.id === selected) ?? evaluated[0];
  const { record, result, issues } = current;
  const totalFlags = evaluated.reduce((sum,item)=>sum+item.issues.length,0);
  const visible = evaluated.filter(item => matchesLocalized(query, cleanTitle(item.record.title)));
  const updateData = updater => { setData(updater); setDirty(true); setError(''); };
  const editRecord = updater => updateData(previous=>({...previous,records:previous.records.map(r=>r.id===record.id ? updater(r) : r)}));
  const editOperation = (id, updater) => editRecord(r=>({...r,operations:r.operations.map(op=>op.id===id?updater(op):op)}));
  function exportFile(kind) {
    try {
      validateReport(data);
      if (kind === 'json') download('coc-report-inputs.json',JSON.stringify(data,null,2),'application/json');
      if (kind === 'html') download('coc-report-draft.html',reportHtml(data),'text/html;charset=utf-8');
      if (kind === 'csv') download('coc-report-review.csv',reviewCsv(data),'text/csv;charset=utf-8');
      setNotice(kind==='html' ? 'Report downloaded. Open it in your browser to print or save a PDF.' : 'Download prepared. Your edits remain open.'); setError('');
    } catch (err) { setError(err.message); }
  }
  function save() {
    try { validateReport(data); localStorage.setItem(STORAGE,JSON.stringify(data)); setDirty(false); setNotice('Draft saved in this browser. Download the input file to keep a portable copy.'); setError(''); }
    catch (err) { setError('Could not save: '+err.message+' Download the inputs to keep a copy.'); }
  }
  async function importFile(event) {
    const file = event.target.files?.[0]; event.target.value = '';
    if (!file) return;
    try {
      if (file.size > 8 * 1024 * 1024) throw new Error('Choose a JSON file smaller than 8 MB.');
      const parsed = validateReport(JSON.parse(await file.text()));
      if (dirty) { setPendingImport(parsed); return; }
      applyImport(parsed);
    } catch (err) { setError('Import failed: '+err.message); }
  }
  function applyImport(parsed) {
    setData(parsed); setSelected(parsed.records[0].id); setQuery(''); setDirty(true); setPendingImport(null); setError(''); setNotice('Input file loaded and recalculated. Save this browser draft when ready.');
  }
  return <section className="cr-page">
    <div className="cr-heading"><div><span className="cr-eyebrow">{__uiTranslate("SEASONAL PUBLICATIONS")}</span><h1><FileText size={29}/>{__uiTranslate(" Cultivation reports")}</h1><p>{__uiTranslate("Turn recorded seasonal averages into a reviewed report.")}</p></div><span className="cr-draft">{__uiTranslate("Working draft")}</span></div>
    <div className="cr-toolbar"><div className="cr-season"><label htmlFor="cr-season">{__uiTranslate("Reporting season")}</label><input id="cr-season" maxLength={100} value={data.season} onChange={e=>updateData(p=>({...p,season:e.target.value}))}/></div><div className="cr-actions">
      <button onClick={()=>upload.current.click()}><Upload size={16}/>{__uiTranslate(" Import inputs")}</button><input ref={upload} type="file" accept=".json,application/json" hidden onChange={importFile}/>
      <button onClick={save}><Save size={16}/>{__uiTranslate(" Save draft")}</button><button onClick={()=>exportFile('json')}><Download size={16}/>{__uiTranslate(" Inputs")}</button><button className="primary" onClick={()=>exportFile('html')}><FileText size={16}/>{__uiTranslate(" Download report")}</button>
    </div></div>
    {__uiTranslate(error && <div className="cr-notice error" role="alert">{__uiTranslate(error)}</div>)}
    <div className="cr-notice" role="status">{__uiTranslate(dirty ? 'Unsaved changes · ' : '')}{__uiTranslate(notice)}</div>
    {__uiTranslate(pendingImport && <div className="cr-notice warning"><p>{__uiTranslate("You have unsaved edits. Importing will replace the open report.")}</p><button onClick={()=>applyImport(pendingImport)}>{__uiTranslate("Replace with imported inputs")}</button><button onClick={()=>setPendingImport(null)}>{__uiTranslate("Keep current report")}</button></div>)}
    <div className="cr-summary"><div><strong>{__uiTranslate(data.records.length)}</strong><span>{__uiTranslate("Report tables")}</span></div><div><strong>{__uiTranslate(data.records.reduce((n,r)=>n+r.operations.length,0))}</strong><span>{__uiTranslate("Recorded operations")}</span></div><div><strong>{__uiTranslate(totalFlags)}</strong><span>{__uiTranslate("Differences to review")}</span></div><div><strong>{__uiTranslate("Rs / acre")}</strong><span>{__uiTranslate("Primary reporting basis")}</span></div></div>
    <div className="cr-workspace"><aside className="cr-picker"><label className="cr-search"><Search size={17}/><input aria-label={__uiTranslate("Search report tables")} placeholder={__uiTranslate("Find crop or location")} value={query} onChange={e=>setQuery(e.target.value)}/></label><p className="cr-list-label">{__uiTranslate(visible.length)}{__uiTranslate(" TABLES")}</p><div className="cr-record-list">{__uiTranslate(visible.map(item=><button key={item.record.id} className={item.record.id===record.id?'selected':''} onClick={()=>setSelected(item.record.id)}><span className="cr-record-id">{__uiTranslate(item.record.id)}</span><span>{__uiTranslate(shortTitle(item.record))}<small>{__uiTranslate(item.issues.length ? item.issues.length+' review flags' : 'No numeric differences')}</small></span>{__uiTranslate(item.issues.length ? <AlertTriangle size={14}/> : <CheckCircle2 size={14}/>)}</button>))}{__uiTranslate(!visible.length && <p className="cr-empty">{__uiTranslate("No matching tables. Try another crop or location.")}</p>)}</div></aside>
    <div className="cr-editor"><div className="cr-editor-heading"><div><span className="cr-eyebrow">{__uiTranslate("TABLE ")}{__uiTranslate(record.id)}</span><h2>{__uiTranslate(shortTitle(record))}</h2><p>{__uiTranslate("Source: ")}{__uiTranslate(data.source_file)}{__uiTranslate(" · ")}{__uiTranslate(record.source_sheet)}</p></div><span className="cr-flag-count">{__uiTranslate(issues.length)}{__uiTranslate(" flags")}</span></div>
    <div className="cr-tabs" role="tablist" aria-label={__uiTranslate("Report sections")}>{__uiTranslate([['operations','Operations'],['inputs','Recorded inputs'],['review','Review differences'],['preview','Report preview']].map(([key,label])=><button key={key} role="tab" id={'cr-tab-'+key} aria-controls="cr-panel" aria-selected={tab===key} onClick={()=>setTab(key)}>{__uiTranslate(label)}</button>))}</div>
    <div id="cr-panel" role="tabpanel" aria-labelledby={'cr-tab-'+tab}>
    {__uiTranslate(tab==='operations' && <><div className="cr-section-heading"><div><h3>{__uiTranslate("Operation costs")}</h3><p>{__uiTranslate("Select the practices that contribute to the budget. Costs are recorded averages per acre.")}</p></div><button onClick={()=>editRecord(r=>({...r,operations:[...r.operations,{id:'manual-'+crypto.randomUUID(),label:'New operation',reported_pct:null,components:{labour:null,machinery:null,material:null},included:true,inclusion_basis:'manual entry',source_total:null,source_row:null}]}))}><Plus size={16}/>{__uiTranslate(" Add row")}</button></div>
    <div className="cr-assumption">{__uiTranslate("Initial selections follow the main displayed practices. Confirm alternatives before using the totals.")}</div>
    <div className="cr-table-scroll"><table className="cr-table cr-operations"><thead><tr><th>{__uiTranslate("Include")}</th><th>{__uiTranslate("Operation")}</th><th>{__uiTranslate("Reported %")}</th>{__uiTranslate(COMPONENTS.map(k=><th key={k}>{__uiTranslate(k)}</th>))}<th>{__uiTranslate("Total")}</th><th><span className="cr-sr">{__uiTranslate("Remove")}</span></th></tr></thead><tbody>{__uiTranslate(record.operations.map(op=><tr key={op.id} className={op.included?'':'excluded'}><td><input type="checkbox" aria-label={__uiTranslate('Include '+op.label)} checked={op.included} onChange={e=>editOperation(op.id,o=>({...o,included:e.target.checked,inclusion_basis:'user selection'}))}/></td><td><input className="cr-operation-label" aria-label={__uiTranslate('Operation name '+op.id)} value={op.label} onChange={e=>editOperation(op.id,o=>({...o,label:e.target.value}))}/></td><td><NumericInput compact label={__uiTranslate('Reporting percentage '+op.id)} max={100} value={op.reported_pct} onChange={v=>editOperation(op.id,o=>({...o,reported_pct:v}))}/></td>{__uiTranslate(COMPONENTS.map(k=><td key={k}><NumericInput compact label={__uiTranslate(k+' '+op.id)} value={op.components[k]} onChange={v=>editOperation(op.id,o=>({...o,components:{...o.components,[k]:v}}))}/></td>))}<td className="cr-total">{__uiTranslate(COMPONENTS.some(k=>op.components[k]!==null)?formatNumber(COMPONENTS.reduce((s,k)=>s+(op.components[k]??0),0)):'Unavailable')}</td><td>{__uiTranslate(op.source_row===null && <button className="cr-icon-button" aria-label={__uiTranslate('Remove '+op.label)} onClick={()=>editRecord(r=>({...r,operations:r.operations.filter(o=>o.id!==op.id)}))}><Trash2 size={15}/></button>)}</td></tr>))}</tbody><tfoot><tr><th colSpan={3}>{__uiTranslate("Including imputed costs")}</th>{__uiTranslate(COMPONENTS.map(k=><td key={k}>{__uiTranslate(formatNumber(result.components[k]))}</td>))}<td>{__uiTranslate(formatNumber(result.incl_total))}</td><td/></tr></tfoot></table></div>
    <div className="cr-section-heading"><div><h3>{__uiTranslate("Cash costs and harvest")}</h3><p>{__uiTranslate("Record cash subtotals separately. Blank means unavailable; enter 0 for a confirmed zero.")}</p></div></div><div className="cr-fields">{__uiTranslate(COMPONENTS.map(k=><label key={k}>{__uiTranslate("Cash ")}{__uiTranslate(k)}{__uiTranslate(" (Rs/ac)")}<NumericInput label={__uiTranslate('Cash '+k)} value={record.cash_components[k]} onChange={v=>editRecord(r=>({...r,cash_components:{...r.cash_components,[k]:v}}))}/></label>))}<label>{__uiTranslate("Average yield (kg/ac)")}<NumericInput label={__uiTranslate("Average yield")} value={record.yield_kg_ac} onChange={v=>editRecord(r=>({...r,yield_kg_ac:v}))}/></label><label>{__uiTranslate("Farm-gate price (Rs/kg)")}<NumericInput label={__uiTranslate("Farm-gate price")} value={record.price_rs_kg} onChange={v=>editRecord(r=>({...r,price_rs_kg:v}))}/></label></div><Results result={result}/></>)}
    {__uiTranslate(tab==='inputs' && <><div className="cr-section-heading"><div><h3>{__uiTranslate("Related information")}</h3><p>{__uiTranslate("Edit recorded quantities, units, variety shares and holding-size statistics below.")}</p></div></div><div className="cr-assumption">{__uiTranslate("These values appear in the report. Operation cost averages and cash subtotals are entered separately in Operations.")}</div><div className="cr-table-scroll"><table className="cr-table cr-input-grid"><thead><tr><th>{__uiTranslate("Source row")}</th><th colSpan={record.input_grid[0]?.cells.length??1}>{__uiTranslate("Recorded cells in their original order")}</th></tr></thead><tbody>{__uiTranslate(record.input_grid.map((row,i)=><tr key={row.row}><th>{__uiTranslate(row.row)}</th>{__uiTranslate(row.cells.map((value,j)=><td key={j}><textarea rows={Math.min(4,Math.max(1,value.split('\n').length))} aria-label={__uiTranslate('Related input row '+row.row+' column '+(j+1))} value={value} onChange={e=>editRecord(r=>({...r,input_grid:r.input_grid.map((existing,index)=>index===i?{...existing,cells:existing.cells.map((c,k)=>k===j?e.target.value:c)}:existing)}))}/></td>))}</tr>))}</tbody></table></div></>)}
    {__uiTranslate(tab==='review' && <><div className="cr-section-heading"><div><h3>{__uiTranslate("Published values and current calculations")}</h3><p>{__uiTranslate("Differences can reflect rounding, source inconsistencies, selected practices or your edits.")}</p></div><button onClick={()=>exportFile('csv')}><Download size={16}/>{__uiTranslate(" All review flags")}</button></div><div className="cr-table-scroll"><table className="cr-table"><thead><tr><th>{__uiTranslate("Field")}</th><th>{__uiTranslate("Published")}</th><th>{__uiTranslate("Calculated")}</th><th>{__uiTranslate("Difference")}</th><th>{__uiTranslate("Reason")}</th></tr></thead><tbody>{__uiTranslate(issues.map((issue,i)=><tr key={issue.field+'-'+i}><td>{__uiTranslate(issue.field)}</td><td>{__uiTranslate(formatNumber(issue.source))}</td><td>{__uiTranslate(formatNumber(issue.calculated))}</td><td>{__uiTranslate(formatNumber(issue.difference))}</td><td>{__uiTranslate(issue.message)}</td></tr>))}</tbody></table>{__uiTranslate(!issues.length && <p className="cr-empty">{__uiTranslate("No numeric differences under the current rules. Confirm the selected practices before publication.")}</p>)}</div><p className="cr-footnote">{__uiTranslate("Published references remain unchanged when you edit recorded values.")}</p></>)}
    {__uiTranslate(tab==='preview' && <div className="cr-paper"><p className="cr-paper-season">{__uiTranslate(data.season)}{__uiTranslate(" · WORKING DRAFT")}</p><h2>{__uiTranslate(cleanTitle(record.title))}</h2><div className="cr-table-scroll"><table className="cr-table"><thead><tr><th>{__uiTranslate("Operation")}</th><th>{__uiTranslate("Reported %")}</th>{__uiTranslate(COMPONENTS.map(k=><th key={k}>{__uiTranslate(k)}</th>))}<th>{__uiTranslate("Total (Rs/ac)")}</th></tr></thead><tbody>{__uiTranslate(record.operations.map(op=><tr key={op.id} className={op.included?'':'excluded'}><td>{__uiTranslate(op.label)}{__uiTranslate(!op.included?' [excluded]':'')}</td><td>{__uiTranslate(op.reported_pct??'—')}</td>{__uiTranslate(COMPONENTS.map(k=><td key={k}>{__uiTranslate(op.components[k]===null?'—':formatNumber(op.components[k]))}</td>))}<td>{__uiTranslate(COMPONENTS.some(k=>op.components[k]!==null)?formatNumber(COMPONENTS.reduce((s,k)=>s+(op.components[k]??0),0)):'Unavailable')}</td></tr>))}</tbody><tfoot>{__uiTranslate([['Including imputed costs',result.components,result.incl_total],['Excluding imputed costs',record.cash_components,result.cash_total]].map(([label,components,total])=><tr key={label}><th colSpan={2}>{__uiTranslate(label)}</th>{__uiTranslate(COMPONENTS.map(k=><td key={k}>{__uiTranslate(formatNumber(components[k]))}</td>))}<td>{__uiTranslate(formatNumber(total))}</td></tr>))}</tfoot></table></div><h3>{__uiTranslate("Related information")}</h3><div className="cr-table-scroll"><table className="cr-table cr-source-grid"><tbody>{__uiTranslate(record.input_grid.map(row=><tr key={row.row}>{__uiTranslate(row.cells.map((cell,i)=><td key={i}>{__uiTranslate(cell)}</td>))}</tr>))}</tbody></table></div><Results result={result}/></div>)}
    </div></div></div><p className="cr-footnote">{__uiTranslate("Drafts stay in this browser when saved. Imported files are processed locally. Download inputs to transfer a report between devices.")}</p>
  </section>;
}
