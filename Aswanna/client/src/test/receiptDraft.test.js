import { describe, it, expect } from 'vitest';
import { buildReceiptExpense } from '../lib/receiptDraft.js';
const input = { item: { totalAmount: '1250', category: 'fertilizer', entryDate: '2026-10-30', description: 'Urea' }, cycleId: 'cycle', activityCode: 'confirmed-code', clientRequestId: 'same-on-retry' };
describe('Receipt expense confirmation', () => {
  it('includes the required activity code, preserves receipt date and reuses the request id', () => {
    const first = buildReceiptExpense(input);
    expect(first.activityCode).toBe('confirmed-code');
    expect(first.entryDate).toBe('2026-10-30');
    expect(first.inputs[0].cost).toBe(1250);
    expect(buildReceiptExpense(input)).toEqual(first);
  });
  it.each(['', '0', '-1', '12.50', 'NaN', 'Infinity'])('rejects invalid stored money: %s', totalAmount => {
    expect(() => buildReceiptExpense({ ...input, item: { ...input.item, totalAmount } })).toThrow();
  });
  it('does not bypass activity code validation', () => expect(() => buildReceiptExpense({ ...input, activityCode: '' })).toThrow());
  it('rejects calendar-invalid dates', () => expect(() => buildReceiptExpense({ ...input, item: { ...input.item, entryDate: '2026-02-30' } })).toThrow());
});
