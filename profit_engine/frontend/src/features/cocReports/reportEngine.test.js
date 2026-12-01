import { describe, it, expect } from 'vitest';
import sample from './sample2025.json';
import reference from './referenceCalculations.json';
import { validateReport, evaluateReport, calculateRecord, reviewRecord, reportHtml, reviewCsv } from './reportEngine';
const clone = () => JSON.parse(JSON.stringify(sample));

describe('COC report workflow', () => {
  it('validates and recalculates all 38 imported tables with Python parity', () => {
    expect(validateReport(sample)).toBe(sample);
    const actual = evaluateReport(sample);
    expect(actual).toHaveLength(38);
    for (const [index,item] of actual.entries()) {
      expect(item.record.id).toBe(reference[index].id);
      expect(item.result).toEqual(reference[index].calculated);
      expect(item.issues.map(issue=>issue.field)).toEqual(reference[index].issues.map(issue=>issue.field));
    }
  });
  it('updates revenue and profit when price changes without rewriting references', () => {
    const data = clone(), record = data.records[0];
    const before = calculateRecord(record);
    record.price_rs_kg += 5;
    const after = calculateRecord(record);
    expect(after.returns.gross-before.returns.gross).toBe(record.yield_kg_ac*5);
    expect(after.returns.profit_incl-before.returns.profit_incl).toBe(record.yield_kg_ac*5);
    expect(record.reference.returns.gross.acre).toBe(275415);
  });
  it('updates the budget when an alternative practice is selected', () => {
    const record = clone().records[1];
    const alternative = record.operations.find(op=>!op.included);
    const before = calculateRecord(record);
    alternative.included = true;
    const after = calculateRecord(record);
    expect(after.incl_total-before.incl_total).toBe(Object.values(alternative.components).reduce((s,n)=>s+(n??0),0));
  });
  it('keeps missing costs and zero-yield unit costs unavailable', () => {
    const record = clone().records[0];
    record.yield_kg_ac = 0;
    record.cash_components.labour = null;
    record.operations[0].components = { labour:null,machinery:null,material:null };
    const result = calculateRecord(record);
    expect(result.returns.gross).toBe(0);
    expect(result.incl_total).toBeNull();
    expect(result.cash_total).toBeNull();
    expect(result.returns.unit_incl).toBeNull();
    record.cash_components.labour=0;
    expect(calculateRecord(record).cash_total).not.toBeNull();
  });
  it('finds known row and area-conversion inconsistencies', () => {
    const results = evaluateReport(sample);
    expect(results[0].issues.find(i=>i.field==='Sheet3-r10.total').difference).toBe(-72);
    expect(results[2].issues.some(i=>i.field==='yield_ha')).toBe(true);
  });
  it('rejects unsupported schemas, duplicate IDs and invalid imported values', () => {
    expect(()=>validateReport({schema_version:2})).toThrow();
    const data=clone(); data.records[1].id=data.records[0].id;
    expect(()=>validateReport(data)).toThrow(/unique/);
    const invalid=clone();invalid.records[0].operations[0].reported_pct=101;
    expect(()=>validateReport(invalid)).toThrow(/percentages/);
    invalid.records[0].operations[0].reported_pct=53;invalid.records[0].cash_components.labour='250';
    expect(()=>validateReport(invalid)).toThrow(/cost/);
  });
  it('rejects incomplete references and related input cells', () => {
    const data=clone();data.records[0].reference.returns.gross=null;
    expect(()=>validateReport(data)).toThrow(/indicator/);
    const other=clone();other.records[0].input_grid[0].cells=[{}];
    expect(()=>validateReport(other)).toThrow(/related/);
  });
  it('preserves recorded seed data omitted from the prediction CSV', () => {
    expect(sample.records[0].input_grid.find(row=>row.row===23).cells.slice(3,5)).toEqual(['74','162']);
  });
  it('produces all tables and escapes editable content in report HTML', () => {
    const data=clone();data.season='<script>alert(1)</script>';
    const output=reportHtml(data);
    expect(output.match(/<article>/g)).toHaveLength(38);
    expect(output).not.toContain('<script>alert(1)</script>');
    expect(output).toContain('&lt;script&gt;');
    expect(output).toContain('Print / Save PDF');
  });
  it('exports review flags and protects spreadsheet formula labels', () => {
    const data=clone();data.records[0].id='=1+1';
    const csv=reviewCsv(data);
    expect(csv).toContain('"\'=1+1"');
    expect(csv).toContain('Sheet3-r10.total');
  });
  it('exposes a missing cash subtotal instead of a healthy zero', () => {
    const record=clone().records[0];record.cash_components.material=null;
    expect(reviewRecord(record,calculateRecord(record)).find(i=>i.field==='cash_total').calculated).toBeNull();
  });
});
