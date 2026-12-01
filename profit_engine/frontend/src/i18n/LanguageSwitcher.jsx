import React from 'react';
import { Languages } from 'lucide-react';
import { useUiLocale } from './locale';
import './languages.css';
import './layout.css';

export default function LanguageSwitcher() {
  const { locale, setLocale } = useUiLocale();
  const label = { en: 'Interface language', si: 'අතුරුමුහුණතේ භාෂාව', ta: 'இடைமுக மொழி' }[locale];
  const review = { en: '', si: 'භාෂා පරිවර්තන කෙටුම්පත් සඳහා දේශීය සමාලෝචනය අවශ්‍යය.', ta: 'மொழிபெயர்ப்பு வரைவுகளுக்கு உள்ளூர் மொழி மதிப்பாய்வு தேவை.' }[locale];
  return <label className="ui-language-switch" title={label}>
    <Languages size={16} aria-hidden="true" />
    <span className="ui-language-sr">{label}</span>
    <select aria-label={label} data-testid="ui-language-select" value={locale} onChange={event => setLocale(event.target.value)}>
      <option value="en" lang="en">English</option>
      <option value="si" lang="si">සිංහල</option>
      <option value="ta" lang="ta">தமிழ்</option>
    </select>
    {locale !== 'en' && <span className="ui-language-preview" title={review} aria-label={review}>{locale === 'si' ? 'පෙරදසුන' : 'முன்னோட்டம்'}</span>}
  </label>;
}
