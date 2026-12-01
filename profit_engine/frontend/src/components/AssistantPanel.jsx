import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../i18n/locale';
import React, { useEffect, useRef, useState } from 'react';
import VoiceInput from './VoiceInput';
import AdviserAvatar from './AdviserAvatar';
import AssistantAnswer from './AssistantAnswer';
import useAssistantSpeech from '../hooks/useAssistantSpeech';
import { findLocalVoice } from '../services/assistantSpeech';
import { ArrowUpRight, Leaf, Send, ShieldCheck, Sparkles, Volume2, VolumeX, Mic, SlidersHorizontal, Plus } from 'lucide-react';
import './assistant.css';
import { ensureLanguageCatalog } from '../i18n/locale';
import { tamilAssistant } from '../i18n/tamilAssistant';

const examples = [
  'I am from Kandy. What crops are best suited for me?',
  'How many kg of seed do I need for 2 acres of hybrid maize in the dry zone?',
  'What will my fertilizer cost? Urea 100 kg at LKR 150/kg and TSP 50 kg at LKR 200/kg.',
  'What is the cost of cultivating 1 acre of irrigated paddy in Anuradhapura for Maha?',
];

export default function AssistantPanel() {
  const { locale: uiLocale } = __useUiLocale();
  const [message, setMessage] = useState('');
  const [language, setLanguage] = useState(uiLocale);
  const [mode, setMode] = useState('hybrid');
  const [info, setInfo] = useState(null);
  const [turns, setTurns] = useState([]);
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);
  const [voiceBusy, setVoiceBusy] = useState(false);
  const [voiceState, setVoiceState] = useState('idle');
  const [autoRead, setAutoRead] = useState(true);
  const speech = useAssistantSpeech();
  const { voices, speak } = speech;
  const greeted = useRef(false);
  const responseLanguageChosen = useRef(false);
  useEffect(() => { if (!responseLanguageChosen.current) setLanguage(uiLocale); }, [uiLocale]);
  const welcome = language === 'ta' ? 'வணக்கம்! நான் அஸ்வென்னா. இன்று உங்களுக்கு எப்படி உதவலாம்?' : language === 'si' ? 'ආයුබෝවන්! මම අස්වැන්න. අද ඔබට උදව් කරන්නේ කොහොමද?' : 'Ayubowan! I’m Aswenna, your farming assistant. How can I help you today?';
  useEffect(() => {
    if (!greeted.current && (findLocalVoice(voices, language) || speech.offlineAvailable)) {
      greeted.current = true;
      speak(welcome, language);
    }
  }, [voices, speak, language, speech.offlineAvailable, welcome]);
  const avatarState = voiceState === 'recording' ? 'listening' : busy || voiceState === 'transcribing' || speech.preparing ? 'thinking' : speech.active ? 'speaking' : 'ready';
  const status = voiceState === 'requesting' ? 'Waiting for microphone access' : voiceState === 'transcribing' ? 'Transcribing your audio' : { listening: 'Listening to you', thinking: 'Working on your question', speaking: 'Speaking to you', ready: 'Ready when you are' }[avatarState];
  const requestRef = useRef(null);
  const questionRef = useRef(null);
  const conversationRef = useRef(null);
  useEffect(() => {
    if (turns.length) conversationRef.current?.lastElementChild?.scrollIntoView({ behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'instant' : 'smooth', block: 'start' });
  }, [turns]);
  const resetConversation = () => { speech.stop(); setTurns([]); setMessage(''); setError(''); questionRef.current?.focus(); };
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/agent/info', { signal: controller.signal }).then(response => response.ok ? response.json() : null)
      .then(setInfo).catch(() => {});
    return () => { controller.abort(); requestRef.current?.abort(); };
  }, []);
  const submit = async event => {
    event.preventDefault();
    if (!message.trim() || busy || voiceBusy) return;
    const controller = new AbortController();
    requestRef.current = controller;
    const question = message.trim();
    speech.stop();
    setBusy(true); setError('');
    try {
      const response = await fetch('/api/agent/chat', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: controller.signal,
        body: JSON.stringify({ message: question, language: language === 'ta' ? 'en' : language, mode, history: turns.slice(-6).map(turn => turn.question) }),
      });
      let data;
      try { data = await response.json(); }
      catch { throw new Error('The assistant service is starting or unavailable. Please retry shortly.'); }
      if (!response.ok) throw new Error(typeof data.detail === 'string' ? data.detail : 'The request could not be completed.');
      if (!controller.signal.aborted) {
        setTurns(previous => [...previous, { question, language, ...data }].slice(-10));
        setMessage('');
        if (autoRead) { const text = language === 'ta' ? tamilAssistant(data).presentation.speech_text : data.presentation?.speech_text || data.answer; speech.speak(text, language); }
      }
    } catch (failure) {
      if (!controller.signal.aborted) setError(failure.message);
    } finally {
      if (!controller.signal.aborted) setBusy(false);
    }
  };
  return (
    <section className={`assistant-studio ${turns.length ? 'has-conversation' : 'is-welcome'}`} aria-labelledby="assistant-title">
      <header className="studio-topline"><span><Leaf size={16} />{__uiTranslate(" ASWENNA ")}<span className="studio-divider">{__uiTranslate("/")}</span>{__uiTranslate(" YOUR FARMING COMPANION")}</span><div className="studio-header-actions"><span className="research-badge">{__uiTranslate("Research preview")}</span>{__uiTranslate(turns.length > 0 && <button type="button" className="studio-quiet-button" disabled={busy || voiceBusy} onClick={resetConversation}><Plus size={15} />{__uiTranslate(" New farm")}</button>)}</div></header>
      <div className="studio-layout">
      <aside className="adviser-stage">
        <div className="adviser-label"><span className="status-dot" />{__uiTranslate(" AGRICULTURAL INTELLIGENCE")}</div>
        <AdviserAvatar state={avatarState} />
        <div className={`adviser-status state-${avatarState}`} role="status"><span className="status-dot" />{__uiTranslate(status)}</div>
        <div className={`voice-wave ${avatarState !== 'ready' ? 'active' : ''}`} aria-hidden="true">{__uiTranslate(Array.from({ length: 21 }, (_, i) => <i key={i} style={{ '--i': i, '--bar': `${8 + (i * 17 % 29)}px` }} />))}</div>
        <p className="adviser-caption">{__uiTranslate("A little guidance.")}<br /><strong>{__uiTranslate("A more confident season.")}</strong></p>
        <div className="stage-footnote"><ShieldCheck size={14} />{__uiTranslate(" Voice input stays on your application server")}</div>
      </aside>
      <div className="assistant-workspace">
      <div className="welcome-copy"><span className="studio-eyebrow">{__uiTranslate("GROW WITH CONFIDENCE")}</span><h3 id="assistant-title">{__uiTranslate("Ayubowan")}{uiLocale === 'en' && <span> ආයුබෝවන්!</span>}</h3><h4>{__uiTranslate("How can I help you today?")}</h4><p>{__uiTranslate("Practical answers for your farm. Explore crops, plan your budget and make your next move with confidence.")}</p></div>
      {__uiTranslate(!turns.length && <div className="assistant-suggestions" aria-label={__uiTranslate("Suggested questions")}>
        {__uiTranslate(examples.map((example, index) => <button key={example} type="button" disabled={busy || voiceBusy} onClick={() => { setMessage(example); questionRef.current?.focus(); }}><span>{__uiTranslate(['What can I grow in Kandy?', 'Calculate my seed requirement', 'Plan my fertilizer budget', 'Estimate my cultivation cost'][index])}</span><ArrowUpRight size={16} /></button>))}
      </div>)}
      <div ref={conversationRef} className="assistant-conversation" aria-live="polite" aria-busy={busy}>
        {__uiTranslate(turns.map((turn, index) => <AssistantAnswer key={index} turn={turn} speech={speech} disabled={busy || voiceBusy} onAskFollowup={index === turns.length - 1 ? (text, nextLanguage) => { if (nextLanguage) setLanguage(nextLanguage); setMessage(text); questionRef.current?.focus(); } : undefined} />))}
      </div>
      {__uiTranslate(busy && <div className="assistant-working" role="status"><Sparkles size={17} />{__uiTranslate(" Checking your question and farm details…")}</div>)}
      {__uiTranslate(Object.keys(turns.at(-1)?.farm_context || {}).length > 0 && <div className="farm-context" aria-label={__uiTranslate("Recognized farm details")}><span>{__uiTranslate("Farm details used")}</span>{__uiTranslate(Object.entries(turns.at(-1).farm_context).map(([key, value]) => <span key={key}>{__uiTranslate(key.replaceAll('_', ' '))}{__uiTranslate(": ")}<strong>{__uiTranslate(typeof value === 'number' ? Number(value.toFixed(3)) : typeof value === 'boolean' ? (value ? 'Yes' : 'No') : Array.isArray(value) ? value.join(', ') : String(value))}</strong></span>))}<small>{__uiTranslate("Check these details. Choose “New farm” when changing farms.")}</small></div>)}
      <form onSubmit={submit} className="assistant-composer">
        {uiLocale === 'ta' && <p className="studio-notice" lang="ta">தமிழ் பதில் சுருக்கங்கள் கிடைக்கும். கேள்விகளை இப்போது ஆங்கிலம் அல்லது சிங்களத்தில் கேட்கவும். குரல் உள்ளீடும் இந்த இரு மொழிகளில் கிடைக்கும்.</p>}
        <div className="composer-heading"><span><Sparkles size={15} />{__uiTranslate(language === 'si' ? (turns.length ? 'තවත් ප්‍රශ්නයක් අසන්න' : 'ඔබේ ගොවිපළ ගැන කතා කරමු') : (turns.length ? 'Ask a follow-up' : 'Let’s talk about your farm'))}</span><label className="composer-language"><span className="assistant-sr-only">{__uiTranslate("Response language")}</span><select aria-label={__uiTranslate("Response language")} value={language} disabled={busy || voiceBusy} onChange={event => { responseLanguageChosen.current = true; speech.stop(); void ensureLanguageCatalog(event.target.value); setLanguage(event.target.value); }}><option value="en">{__uiTranslate("English")}</option><option value="si">සිංහල</option><option value="ta">தமிழ்</option></select></label></div>
        <label className="assistant-question"><span className="assistant-sr-only">{__uiTranslate("Your question")}</span>
          <textarea ref={questionRef} rows={3} maxLength={2000} required value={message} disabled={busy || voiceBusy}
            placeholder={__uiTranslate(language === 'si' ? "ඔබේ බෝගය, දිස්ත්‍රික්කය, කන්නය සහ ඉඩම් ප්‍රමාණය සඳහන් කරන්න…" : turns.length ? "Ask a follow-up or correct your farm details…" : "e.g. What will it cost to grow 1 acre of potato in Badulla for Maha?")}
            onChange={event => { const text = event.target.value; if (!responseLanguageChosen.current && /[\u0d80-\u0dff]/.test(text)) setLanguage('si'); setMessage(text); }} />
        </label>
        {__uiTranslate(message.length > 2000 && <p role="alert">{__uiTranslate("Please shorten your question to 2,000 characters before sending.")}</p>)}
        <div className="composer-bottom"><span>{__uiTranslate(message.length)}{__uiTranslate("/2,000 characters")}</span><button className="assistant-send" type="submit" disabled={busy || voiceBusy || !message.trim() || message.length > 2000}>{__uiTranslate(language === 'si' ? (busy ? 'පිළිතුර සකසමින්…' : 'අස්වැන්නගෙන් අසන්න') : (busy ? 'Preparing answer…' : 'Ask Aswenna'))}<Send size={16} /></button></div>
        <div className="composer-tools">
          <details className="composer-disclosure voice-disclosure"><summary><Mic size={15} />{__uiTranslate(" Use voice ")}<span>{__uiTranslate("සිංහල / EN")}</span></summary>        <VoiceInput disabled={busy} onBusyChange={value => { setVoiceBusy(value); if (value) speech.stop(); }} onStateChange={setVoiceState}
          onTranscript={(text, spokenLanguage) => { if (!responseLanguageChosen.current && spokenLanguage) setLanguage(spokenLanguage); setMessage(previous => previous.trim() ? `${previous.trim()} ${text}` : text); }} />
</details>
          <details className="composer-disclosure preferences-disclosure"><summary><SlidersHorizontal size={15} />{__uiTranslate(" Preferences")}</summary><div className="preferences-content">        <div className="assistant-options"><label>{__uiTranslate("Assistant mode ")}<select value={mode} disabled={busy || voiceBusy} onChange={event => setMode(event.target.value)}>
          <option value="hybrid">{__uiTranslate("Local model + grounded templates")}</option>
          <option value="templates">{__uiTranslate("Offline templates — limited question recognition")}</option>
        </select></label></div>
      <div className="speech-toolbar">
        <button type="button" className="studio-quiet-button" disabled={voiceBusy || busy} onClick={() => speech.active ? speech.stop() : speech.speak(welcome, language)}>{__uiTranslate(speech.active ? <VolumeX size={16} /> : <Volume2 size={16} />)}{__uiTranslate(language === 'si' ? (speech.active ? 'හඬ නවත්වන්න' : 'ආයුබෝවන් අසන්න') : (speech.active ? 'Stop voice' : 'Hear welcome'))}</button>
        <label className="auto-read-switch"><input type="checkbox" checked={autoRead} onChange={event => { setAutoRead(event.target.checked); if (!event.target.checked) speech.stop(); }} />{__uiTranslate(language === 'si' ? 'පිළිතුරු හඬින් කියවන්න' : 'Read answers aloud')}</label>
      </div>
</div></details>
          {__uiTranslate(speech.active && <button type="button" className="studio-quiet-button stop-speaking" onClick={speech.stop}><VolumeX size={15} />{__uiTranslate(" Stop voice")}</button>)}
        </div>
      </form>
      {__uiTranslate(speech.notice && <p className="studio-notice" role="status">{__uiTranslate(speech.notice)}</p>)}
      {__uiTranslate(!findLocalVoice(speech.voices, language) && <p className="voice-availability">{__uiTranslate(speech.offlineAvailable ? (language === 'si' ? 'නොබැඳි සිංහල හඬ සූදානම්. මෙම කෘත්‍රිම හඬට අන්තර්ජාල සේවාවක් අවශ්‍ය නැත.' : 'Offline server voice is available when a matching device voice is missing.') : (language === 'si' ? 'සිංහල හඬ සූදානම්දැයි පරීක්ෂා කරමින්. පෙළ පිළිතුරු ලබාගත හැක.' : 'Checking offline speech availability. Text answers remain available.'))}</p>)}
      {__uiTranslate(error && <p className="studio-error" role="alert">{__uiTranslate(error)}</p>)}
      <details className="assistant-research-details"><summary>{__uiTranslate("About this research assistant")}</summary><p>{__uiTranslate("Supported questions use explicit farm details from your last six messages. Corrections update the calculation; missing details are confirmed. Start a new conversation when changing farms. Historical evidence does not certify field suitability. Seed references need local confirmation; fertilizer budgets do not prescribe doses.")}</p><p>{__uiTranslate("Questions and tool results are logged locally for research. Chat history is not saved in browser storage. Source calendars are historical transcriptions pending expert review. Read-aloud uses local device voices or an offline eSpeak NG voice on your application server. Voice output is synthetic; Sinhala wording and pronunciation require native review.")}</p>{__uiTranslate(info && <p>{__uiTranslate("Configured: ")}{__uiTranslate(info.backend_configured)}{__uiTranslate(" / ")}{__uiTranslate(info.model_configured)}{__uiTranslate(". Connectivity has not been checked.")}</p>)}</details>
      </div></div>
    </section>
  );
}
