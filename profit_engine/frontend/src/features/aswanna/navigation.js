export const ASWANNA_PAGES = {
  'aswanna-call-availability': { label: 'Call availability', path: '/call-availability' },
  'aswanna-tracker': { label: 'Farm Expense Tracker', path: '/tracker' },
  'aswanna-records': { label: 'Expense Records', path: '/tracker/records' },
  'aswanna-receipts': { label: 'Receipt Scanner', path: '/tracker/bill-scan' },
  'aswanna-sales': { label: 'Harvest & Sales Records', path: '/tracker/harvest-sales' },
  'aswanna-budget': { label: 'Budget & Spending Alerts', path: '/prediction' },
  'aswanna-calendar': { label: 'Farm Activity Calendar', path: '/tracker/calendar' },
  'aswanna-summary': { label: 'Season Financial Summary', path: '/tracker/summary' },
  'aswanna-notes': { label: 'Farm Notes', path: '/tracker/notes' },
  'aswanna-recommendation': { label: 'Crop Budget Comparison', path: '/recommendation' },
  'aswanna-setup': { label: 'Farm Records Setup', path: '/setup' },
};
export function tabForAswannaPath(path) {
  const found = Object.entries(ASWANNA_PAGES).find(([, page]) => page.path === path);
  if (found) return found[0];
  if (path.startsWith('/setup')) return 'aswanna-setup';
  if (/^\/tracker\/(add|edit\/)/.test(path)) return 'aswanna-records';
  if (path === '/alerts') return 'aswanna-budget';
  return null;
}
