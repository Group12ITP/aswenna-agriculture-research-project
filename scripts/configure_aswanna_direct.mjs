import fs from 'node:fs';
const copy = {
  en: { loading: 'Opening farm records…', unavailable: 'Farm records could not open. Please retry.', retry: 'Retry' },
  si: { loading: 'ගොවි වාර්තා විවෘත කරමින්…', unavailable: 'ගොවි වාර්තා විවෘත කළ නොහැක. නැවත උත්සාහ කරන්න.', retry: 'නැවත උත්සාහ කරන්න' },
  ta: { loading: 'பண்ணைப் பதிவுகள் திறக்கப்படுகின்றன…', unavailable: 'பண்ணைப் பதிவுகளைத் திறக்க முடியவில்லை. மீண்டும் முயலவும்.', retry: 'மீண்டும் முயலவும்' },
};
for (const [language, labels] of Object.entries(copy)) {
  const path = `Aswanna/client/src/i18n/locales/${language}.json`;
  const data = JSON.parse(fs.readFileSync(path, 'utf8'));
  data.workspace = labels;
  fs.writeFileSync(path, JSON.stringify(data, null, 2) + '\n');
}
