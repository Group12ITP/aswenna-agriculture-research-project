import { CATEGORY_TAGS } from '../../../shared/categoryMap.js';
import { costSheetSchema } from '../../../shared/formSchemas/costSheet.js';
import { validateDate, validateIntegerRupees } from '../../../shared/validation/validators.js';
const costRules = costSheetSchema.find(field => field.key === 'inputs.cost').rules;

export function buildReceiptExpense({ item, cycleId, activityCode, clientRequestId }) {
  if (!cycleId || !activityCode || !clientRequestId) throw new Error('Choose an active cycle and activity code before saving.');
  const cost = Number(item?.totalAmount);
  if (!validateIntegerRupees(cost, { ...costRules, required: true }).isValid || cost <= 0) throw new Error('Enter a positive whole-rupee amount within the expense limits.');
  if (!CATEGORY_TAGS.includes(item?.category)) throw new Error('Choose a supported expense category.');
  if (!item?.entryDate || !validateDate(item.entryDate).isValid) throw new Error('Choose a valid receipt date.');
  return { cycleId, activityCode, entryDate: item.entryDate, dayStatus: 'worked', clientRequestId,
    inputs: [{ categoryTag: item.category, inputType: item.description || 'Scanned bill', quantity: 1, unit: 'unit', cost }] };
}
