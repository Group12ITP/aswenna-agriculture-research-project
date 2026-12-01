import fs from 'node:fs';
const base = 'Aswanna/client/src/i18n/locales/';
const entries = {
  activityCode: ['Activity code (required)', 'ක්‍රියාකාරකම් කේතය (අනිවාර්යයි)', 'செயல்பாட்டுக் குறியீடு (அவசியம்)'],
  chooseActivity: ['Choose an activity', 'ක්‍රියාකාරකමක් තෝරන්න', 'செயல்பாட்டைத் தெரிவுசெய்யவும்'],
  noActivities: ['Activity codes are unavailable. Import the confirmed activity list before saving. No codes are invented by the scanner.', 'ක්‍රියාකාරකම් කේත නොමැත. සුරැකීමට පෙර තහවුරු කළ ක්‍රියාකාරකම් ලැයිස්තුව ඇතුළත් කරන්න. කියවනය මඟින් කේත නිර්මාණය නොකරයි.', 'செயல்பாட்டுக் குறியீடுகள் இல்லை. சேமிப்பதற்கு முன் உறுதிசெய்யப்பட்ட பட்டியலை இறக்குமதி செய்யவும். ஸ்கேனர் குறியீடுகளை உருவாக்காது.'],
  selectImage: ['Select receipt image', 'රිසිට්පත් රූපය තෝරන්න', 'ரசீது படத்தைத் தெரிவுசெய்யவும்'],
  preview: ['Selected receipt preview', 'තෝරාගත් රිසිට්පතේ පෙරදසුන', 'தேர்ந்தெடுத்த ரசீதின் முன்னோட்டம்'],
  reviewTitle: ['Review Scanned Receipt Details', 'කියවූ රිසිට්පතේ විස්තර පරීක්ෂා කරන්න', 'ஸ்கேன் செய்த ரசீது விவரங்களைச் சரிபார்க்கவும்'],
  vendorItem: ['Vendor / Item', 'වෙළෙන්දා / අයිතමය', 'விற்பனையாளர் / பொருள்'],
  receiptDate: ['Date', 'දිනය', 'தேதி'],
  categoryLabel: ['Category', 'කාණ්ඩය', 'வகை'],
  amountLabel: ['Amount (LKR)', 'මුදල (රුපියල්)', 'தொகை (ரூபாய்)'],
  fullForm: ['Edit in Full Form', 'සම්පූර්ණ පෝරමයේ සංස්කරණය කරන්න', 'முழுப் படிவத்தில் திருத்தவும்'],
  saveExpense: ['Save Expense', 'වියදම සුරකින්න', 'செலவைச் சேமிக்கவும்'],
  saving: ['Saving...', 'සුරකිමින්...', 'சேமிக்கிறது...'],
  accepted: ['Accepted', 'පිළිගත්තා', 'ஏற்கப்பட்டது'],
};
const mainTamil = JSON.parse(fs.readFileSync('profit_engine/frontend/src/i18n/ta.json', 'utf8'));
const en = JSON.parse(fs.readFileSync(base + 'en.json', 'utf8'));
const mapTamil = value => typeof value === 'string' ? (typeof mainTamil[value] === 'string' ? mainTamil[value] : value)
  : Array.isArray(value) ? value.map(mapTamil) : Object.fromEntries(Object.entries(value).map(([key, child]) => [key, mapTamil(child)]));
const ta = mapTamil(en);
for (const [index, language] of ['en', 'si', 'ta'].entries()) {
  const data = language === 'ta' ? ta : JSON.parse(fs.readFileSync(base + language + '.json', 'utf8'));
  data.billScan ||= {};
  for (const [key, values] of Object.entries(entries)) data.billScan[key] = values[index];
  fs.writeFileSync(base + language + '.json', JSON.stringify(data, null, 2) + '\n');
}
const file = 'Aswanna/client/src/pages/BillScanPage.jsx';
let text = fs.readFileSync(file, 'utf8');
text = text.replace('title="Review Scanned Receipt Details"', 'title={t(\'billScan.reviewTitle\')}');
for (const [key, values] of Object.entries(entries)) {
  text = text.replaceAll(`>\n                    ${values[0]}\n`, `>\n                    {t('billScan.${key}')}\n`);
}
text = text.replace("'Accepted' : t(", "t('billScan.accepted') : t(")
  .replace("saveMutation.isPending ? 'Saving...' : 'Save Expense'", "saveMutation.isPending ? t('billScan.saving') : t('billScan.saveExpense')")
  .replace('                  Edit in Full Form\n', "                  {t('billScan.fullForm')}\n");
fs.writeFileSync(file, text);
console.log('Added receipt-review translations; other unmatched Tamil strings retain the English fallback.');
