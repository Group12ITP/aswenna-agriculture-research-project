import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../i18n/locale';
import React, { useState, useEffect, useRef } from 'react';
import { translateIn, ensureLanguageCatalog } from '../i18n/locale';
import { tamilAssistant } from '../i18n/tamilAssistant';
import { AudioLines, Leaf, BookOpen, ChevronDown } from 'lucide-react';
import ResourcePlans from './ResourcePlans';

function Explanation({ text, language }) {
  __useUiLocale();
  const __uiTranslate = value => translateIn(value, language);
  const blocks = [];
  let bullets = [];
  const flush = () => { if (bullets.length) { blocks.push(<ul key={blocks.length}>{__uiTranslate(bullets.map((line, i) => <li key={i}>{__uiTranslate(line)}</li>))}</ul>); bullets = []; } };
  for (const line of text.split('\n').map(value => value.trim()).filter(Boolean)) {
    if (/^[•*-]\s/.test(line)) bullets.push(line.replace(/^[•*-]\s/, ''));
    else { flush(); blocks.push(<p key={blocks.length}>{__uiTranslate(line)}</p>); }
  }
  flush();
  return <div className="answer-explanation">{__uiTranslate(blocks)}</div>;
}

export default function AssistantAnswer({ turn, speech, disabled, onAskFollowup }) {
  const { locale: uiLocale } = __useUiLocale();
  const [displayLanguage, setDisplayLanguage] = useState(turn.language || 'en');
  const lastUiLocale = useRef(uiLocale);
  useEffect(() => {
    if (lastUiLocale.current !== uiLocale) { speech.stop(); setDisplayLanguage(uiLocale); lastUiLocale.current = uiLocale; }
  }, [uiLocale, speech.stop]);
  const __uiTranslate = value => translateIn(value, displayLanguage);
  const translated = displayLanguage === 'ta' ? tamilAssistant(turn) : turn.translations?.[displayLanguage];
  const view = translated?.presentation || turn.presentation || { headline: turn.answer.split('\n').find(Boolean), points: [] };
  const answer = translated?.answer || turn.answer;
  const t = (en, si) => displayLanguage === 'si' ? si : en;
  const shortSpeech = [view.headline, view.summary, view.note, view.next_step].filter(Boolean).map(__uiTranslate).join(' ');
  const listen = text => speech.active ? speech.stop() : speech.speak(text.split('\n').map(__uiTranslate).join('\n'), displayLanguage);
  const resources = turn.tool_calls?.[0]?.name === 'optimize_land_budget' ? turn.facts?.[0] : null;
  return <article className="assistant-turn" lang={displayLanguage === 'si' ? 'si-LK' : displayLanguage === 'ta' ? 'ta-LK' : 'en'}>
    <div className="user-question"><span>{__uiTranslate(t('YOU ASKED', 'ඔබ විමසුවේ'))}</span><h4>{turn.question}</h4></div>
    <div className="answer-heading"><span><Leaf size={15} />{__uiTranslate(" ASWENNA")}</span><div className="answer-actions">{turn.translations && <div className="answer-languages" role="group" aria-label={__uiTranslate('Answer language')}>{[['en', 'English'], ['si', 'සිංහල'], ['ta', 'தமிழ்']].map(([code, label]) => <button key={code} type="button" className="studio-quiet-button answer-language-toggle" aria-pressed={displayLanguage === code} disabled={disabled} onClick={() => { speech.stop(); void ensureLanguageCatalog(code); setDisplayLanguage(code); }}>{label}</button>)}</div>}<button type="button" className="studio-quiet-button" disabled={disabled} onClick={() => listen(shortSpeech || view.headline)}><AudioLines size={15} />{__uiTranslate(speech.active ? t('Stop voice', 'හඬ නවත්වන්න') : t('Listen to short answer', 'කෙටි පිළිතුර අසන්න'))}</button></div></div>
    <div className={`answer-result result-${view.kind || 'answer'}`}>
      <span className="answer-kicker">{__uiTranslate(view.kind === 'question' ? t('A QUICK QUESTION', 'තවත් කෙටි විස්තරයක්') : view.kind === 'unavailable' ? t('WHAT I CAN CONFIRM', 'තහවුරු කළ හැකි දේ') : t('YOUR SHORT ANSWER', 'ඔබේ කෙටි පිළිතුර'))}</span>
      <h4>{__uiTranslate(view.headline)}</h4>
      {__uiTranslate(view.summary && <p className="answer-subtitle">{__uiTranslate(view.summary)}</p>)}
    </div>
    {__uiTranslate(resources?.plans && <ResourcePlans data={resources} language={displayLanguage} cropLabels={view.crop_labels} />)}
    {__uiTranslate(!resources?.plans && view.points?.length > 0 && <ul className="answer-key-points">{__uiTranslate(view.points.map((point, i) => <li key={i}>{__uiTranslate(point)}</li>))}</ul>)}
    {__uiTranslate(view.note && <p className="answer-important">{__uiTranslate(view.note)}</p>)}
    {__uiTranslate(view.next_step && <div className="answer-next-step"><span>{__uiTranslate(t('NEXT STEP', 'ඊළඟ පියවර'))}</span><p>{__uiTranslate(view.next_step)}</p></div>)}
    {__uiTranslate(turn.tool_calls?.[0]?.name === 'estimate_cost' && turn.facts?.[0]?.status === 'success' && onAskFollowup && <button className="assistant-optimize" type="button" disabled={disabled} onClick={() => onAskFollowup(t('How can I optimize this cost? Compare other crops and separate crop plots using the same cash budget.', 'මෙම වියදම අඩු කරන්නේ කොහොමද? එකම අයවැය තුළ වෙනත් බෝග සහ වෙන වෙනම ඉඩම් කොටස් සසඳන්න.'), displayLanguage)}><Leaf size={16} />{__uiTranslate(t('Compare ways to use this budget', 'මෙම අයවැයට වගා විකල්ප සසඳන්න'))}</button>)}
    <details className="answer-disclosure"><summary>{__uiTranslate(t('More explanation', 'වැඩි විස්තර'))} <ChevronDown size={14} /></summary><Explanation text={answer} language={displayLanguage} /><button className="studio-quiet-button" type="button" disabled={disabled} onClick={() => listen(answer)}><AudioLines size={14} />{__uiTranslate(speech.active ? t('Stop voice', 'හඬ නවත්වන්න') : t('Listen to full explanation', 'සම්පූර්ණ විස්තරය අසන්න'))}</button></details>
    <details className="answer-disclosure answer-evidence"><summary><span><BookOpen size={14} />{__uiTranslate(t('Sources & calculation details', 'මූලාශ්‍ර සහ ගණනය කිරීම්'))}{__uiTranslate(turn.sources?.length ? ` (${turn.sources.length})` : '')}</span><ChevronDown size={14} /></summary>
      {__uiTranslate(turn.sources?.length > 0 && <div className="knowledge-sources">{__uiTranslate(turn.sources.map(source => <a key={source.id} href={source.id === 'doa-crop-details' ? 'https://www.apiweb.doa.gov.lk/docs/crop-details' : `/api/agent/sources/${source.id}`} target="_blank" rel="noreferrer">{__uiTranslate(source.title)}{__uiTranslate(" · ")}{__uiTranslate(source.retrieved_at?.slice(0, 10) || source.year || 'Year unavailable')}<small>{__uiTranslate(source.sheet || source.path)}</small></a>))}</div>)}
      <p className="answer-check-note">{__uiTranslate(turn.validation?.method === 'source_bound_calculation' ? 'Uses recorded source values and calculations. Source review does not certify field suitability.' : 'Numbers checked against the tools used to prepare this answer.')}</p>
      {displayLanguage !== 'en' && <p className="answer-check-note">{displayLanguage === 'ta' ? 'தமிழ் உரையையும் உச்சரிப்பையும் விவசாயிகளுக்குப் பயன்படுத்தும் முன் தாய்மொழி பேசுபவர்கள் மதிப்பாய்வு செய்ய வேண்டும்.' : 'සිංහල පෙළ සහ උච්චාරණය ගොවීන් සඳහා නිකුත් කිරීමට පෙර දේශීය සමාලෝචනයක් අවශ්‍යය.'}</p>}
      <p className="answer-check-note">{__uiTranslate("Tools: ")}{__uiTranslate(turn.tool_calls?.map(call => call.name).join(', ') || 'Clarification only')}</p>
    </details>
  </article>;
}
