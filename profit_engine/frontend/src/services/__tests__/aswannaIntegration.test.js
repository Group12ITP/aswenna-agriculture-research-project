import { describe, it, expect } from 'vitest';
import { ASWANNA_PAGES, tabForAswannaPath } from '../../features/aswanna/navigation.js';
describe('Aswanna main navigation integration', () => {
  it('maps each imported page to the main navigation', () => {
    for (const [tab, page] of Object.entries(ASWANNA_PAGES)) expect(tabForAswannaPath(page.path)).toBe(tab);
  });
  it('retains the record section while adding or editing an expense', () => {
    expect(tabForAswannaPath('/tracker/add')).toBe('aswanna-records');
    expect(tabForAswannaPath('/tracker/edit/example')).toBe('aswanna-records');
  });
  it('does not expose placeholder pages or reinterpret sign-in as a feature page', () => {
    expect(tabForAswannaPath('/login')).toBeNull();
    expect(tabForAswannaPath('/dashboard')).toBeNull();
  });
});
