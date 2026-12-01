import { describe, expect, it } from 'vitest';
import { tamilAssistant } from '../../i18n/tamilAssistant';

describe('Tamil assistant display over unchanged tool facts', () => {
  it('retains the purchase total and the non-prescription warning', () => {
    const turn = { tool_calls: [{ name: 'fertilizer_purchase_budget' }], facts: [{ total_lkr: 25000, items: [{ product: 'UREA', quantity_kg: 100, price_lkr_kg: 150, subtotal_lkr: 15000 }] }] };
    const result = tamilAssistant(turn);
    expect(result.presentation.headline).toContain('25,000.00');
    expect(result.presentation.points[0]).toContain('15,000.00');
    expect(result.presentation.note).toContain('பரிந்துரை அல்ல');
    expect(result.presentation.speech_text).toContain('25,000.00');
    expect(turn.facts[0].total_lkr).toBe(25000);
  });
  it('does not turn historical plan references into future profit', () => {
    const turn = { tool_calls: [{ name: 'optimize_land_budget' }], facts: [{ area_acres: 1, budget_lkr: 500000, budget_basis: 'cash', plans: {} }] };
    const result = tamilAssistant(turn);
    expect(result.presentation.summary).toContain('500,000.00');
    expect(result.presentation.note).toContain('எதிர்கால இலாபம் அல்ல');
    expect(result.presentation.note).toContain('இரண்டு வருடப் பதிவுகளே');
  });
  it('retains the input-dose boundary and asks for missing farm details', () => {
    expect(tamilAssistant({ tool_calls: [{ name: 'explain_limits' }], answer_status: 'no_evidence' }).presentation.note).toContain('பரிந்துரைக்கவோ முடியாது');
    const result = tamilAssistant({ tool_calls: [{ name: 'estimate_cost' }], answer_status: 'needs_details', farm_context: { crop: 'Potato' } });
    expect(result.presentation.kind).toBe('question');
    expect(result.presentation.headline).toContain('மாவட்டம்');
  });
});
