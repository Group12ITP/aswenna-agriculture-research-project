import fs from 'node:fs';
const labels = {
  en: { title: 'DEMO DATA — presentation examples', description: 'This sample farm uses fictional expenses, sales and quantities. PH activity codes are placeholders, not official DoA codes. Edit the forms to try the features; these figures are not current market prices or farming advice.' },
  si: { title: 'ආදර්ශ දත්ත — ඉදිරිපත් කිරීමේ උදාහරණ', description: 'මෙම ආදර්ශ ගොවිපළේ වියදම්, විකුණුම් සහ ප්‍රමාණ උදාහරණ පමණි. ක්‍රියාකාරකම් කේත නිල කෘෂිකර්ම දෙපාර්තමේන්තු කේත නොවේ. විශේෂාංග අත්හදා බැලීමට පෝරම සංස්කරණය කරන්න. මේවා වත්මන් වෙළඳපොළ මිල හෝ වගා උපදෙස් නොවේ.' },
  ta: { title: 'மாதிரித் தரவு — விளக்கக்காட்சி உதாரணங்கள்', description: 'இந்த மாதிரிப் பண்ணையின் செலவுகள், விற்பனை மற்றும் அளவுகள் கற்பனையானவை. செயல்பாட்டுக் குறியீடுகள் அதிகாரபூர்வ வேளாண்மைத் துறை குறியீடுகள் அல்ல. அம்சங்களை முயற்சிக்க படிவங்களைத் திருத்தவும். இவை தற்போதைய சந்தை விலைகளோ விவசாய ஆலோசனையோ அல்ல.' },
};
for (const [language, value] of Object.entries(labels)) {
  const file = `Aswanna/client/src/i18n/locales/${language}.json`;
  const data = JSON.parse(fs.readFileSync(file, 'utf8'));
  data.demo = value;
  fs.writeFileSync(file, JSON.stringify(data, null, 2) + '\n');
}
