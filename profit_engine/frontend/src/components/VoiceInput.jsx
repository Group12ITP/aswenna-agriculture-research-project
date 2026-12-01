import { translate as __uiTranslate, useUiLocale as __useUiLocale } from '../i18n/locale';
import React, { useEffect, useRef, useState } from 'react';
import { Mic, Square, Upload } from 'lucide-react';

export default function VoiceInput({ disabled, onTranscript, onBusyChange, onStateChange }) {
  __useUiLocale();
  const [language, setLanguage] = useState('si');
  const [state, setState] = useState('idle');
  const [error, setError] = useState('');
  const [note, setNote] = useState('');
  const [info, setInfo] = useState(null);
  const [readyLanguage, setReadyLanguage] = useState(null);
  const [elapsed, setElapsed] = useState(0);
  const active = useRef({ recorder: null, stream: null, timer: null, request: null, mounted: true });
  useEffect(() => {
    const session = active.current;
    session.mounted = true;
    const controller = new AbortController();
    fetch('/api/speech/info', { signal: controller.signal }).then(response => response.ok ? response.json() : null)
      .then(setInfo).catch(() => {});
    return () => {
      session.mounted = false;
      controller.abort(); session.request?.abort();
      clearTimeout(session.timer);
      if (session.recorder?.state === 'recording') session.recorder.stop();
      session.stream?.getTracks().forEach(track => track.stop());
    };
  }, []);
  useEffect(() => {
    if (!info?.dependencies_installed || !info.models?.[language]?.installed) return;
    const controller = new AbortController();
    fetch(`/api/speech/warmup?language=${language}`, { method: 'POST', signal: controller.signal })
      .catch(() => {}).finally(() => { if (!controller.signal.aborted) setReadyLanguage(language); });
    return () => controller.abort();
  }, [language, info]);
  useEffect(() => {
    if (state !== 'transcribing') return;
    const timer = setInterval(() => setElapsed(value => value + 1), 1000);
    return () => clearInterval(timer);
  }, [state]);
  const changeState = next => {
    if (!active.current.mounted) return;
    if (next === 'transcribing') setElapsed(0);
    setState(next); onBusyChange(next !== 'idle'); onStateChange?.(next);
  };
  const transcribe = async blob => {
    if (!active.current.mounted) return;
    if (!blob.size || blob.size > 10 * 1024 * 1024) {
      setError('Choose a non-empty recording under 10 MB.'); changeState('idle'); return;
    }
    changeState('transcribing'); setError(''); setNote('');
    const request = new AbortController(); active.current.request = request;
    try {
      const response = await fetch(`/api/speech/transcribe?language=${language}`, {
        method: 'POST', headers: { 'Content-Type': blob.type || 'application/octet-stream' },
        body: blob, signal: request.signal,
      });
      const result = await response.json();
      if (!response.ok) throw new Error(typeof result.detail === 'string' ? result.detail : 'Transcription failed.');
      if (!request.signal.aborted && active.current.mounted) {
        onTranscript(result.text, language);
        setNote('Transcript added to your question. Check crop names, district, acreage, and amounts before sending.');
      }
    } catch (failure) {
      if (!request.signal.aborted && active.current.mounted) setError(failure.message);
    } finally { changeState('idle'); }
  };
  const stop = () => {
    clearTimeout(active.current.timer);
    if (active.current.recorder?.state === 'recording') active.current.recorder.stop();
    active.current.stream?.getTracks().forEach(track => track.stop());
  };
  const start = async () => {
    setError(''); setNote(''); changeState('requesting');
    try {
      if (!navigator.mediaDevices?.getUserMedia || typeof MediaRecorder === 'undefined') {
        throw new Error('Microphone recording is unavailable in this browser. Upload a recording or type instead.');
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      if (!active.current.mounted) { stream.getTracks().forEach(track => track.stop()); return; }
      active.current.stream = stream;
      const mimeType = ['audio/webm;codecs=opus', 'audio/ogg;codecs=opus', 'audio/mp4']
        .find(type => MediaRecorder.isTypeSupported(type));
      const recorder = new MediaRecorder(stream, mimeType ? { mimeType } : undefined);
      active.current.recorder = recorder;
      const chunks = [];
      let failed = false;
      recorder.ondataavailable = event => { if (event.data.size) chunks.push(event.data); };
      recorder.onerror = () => {
        failed = true;
        clearTimeout(active.current.timer);
        stream.getTracks().forEach(track => track.stop());
        if (active.current.mounted) {
          setError('Recording was interrupted. Upload audio or try recording again.');
          changeState('idle');
        }
      };
      recorder.onstop = () => {
        stream.getTracks().forEach(track => track.stop());
        if (!failed) transcribe(new Blob(chunks, { type: recorder.mimeType || 'application/octet-stream' }));
      };
      recorder.start(); changeState('recording');
      // Leave a small encoding margin below the server's decoded 60-second cap.
      active.current.timer = setTimeout(stop, 59000);
    } catch (failure) {
      active.current.stream?.getTracks().forEach(track => track.stop());
      if (active.current.mounted) {
        setError(failure.name === 'NotAllowedError' ? 'Microphone permission was not granted. Upload a recording or type instead.' : failure.message);
        changeState('idle');
      }
    }
  };
  const unavailable = info && (!(info.models?.[language]?.installed ?? info.model_installed) || !info.dependencies_installed);
  const preparing = info?.dependencies_installed && info.models?.[language]?.installed && readyLanguage !== language;
  return (
    <fieldset className={`voice-input voice-${state}`}>
      <legend><Mic size={14} />{__uiTranslate(" Speak naturally")}</legend>
      <p className="voice-description">{__uiTranslate("Sinhala or English. Review your transcript before sending.")}</p>
      {__uiTranslate(unavailable && <p role="note">{__uiTranslate("Local speech setup is incomplete. Text input remains available.")}</p>)}
      <div className="voice-controls"><label>{__uiTranslate("Spoken language ")}<select value={language} disabled={disabled || state !== 'idle'} onChange={event => setLanguage(event.target.value)}>
        <option value="si">{__uiTranslate("සිංහල (Sinhala)")}</option><option value="en">{__uiTranslate("English")}</option>
      </select></label>
      <div className="voice-actions">
        {__uiTranslate(state === 'recording'
          ? <button className="record-button recording" type="button" onClick={stop}><Square size={14} />{__uiTranslate("Stop & Transcribe")}</button>
          : <button className="record-button" type="button" disabled={disabled || state !== 'idle' || unavailable} onClick={start}><Mic size={16} />{__uiTranslate("Record Voice")}</button>)}
        <label className="voice-upload" aria-disabled={disabled || state !== 'idle' || unavailable}><Upload size={15} /><span>{__uiTranslate("Upload audio")}</span>
          <input type="file" accept="audio/*" disabled={disabled || state !== 'idle' || unavailable}
            aria-label={__uiTranslate("Upload audio up to 60 seconds")}
            onChange={event => { const file = event.target.files?.[0]; if (file) transcribe(file); event.target.value = ''; }} />
        </label>
      </div></div>
      <p role="status">{__uiTranslate(state === 'recording' ? 'Recording… Stops automatically before 60 seconds.' : state === 'transcribing' ? `Recognising your speech… ${elapsed}s` : state === 'requesting' ? 'Waiting for microphone access…' : note || (preparing ? 'Preparing voice input while you get ready…' : ''))}</p>
      {__uiTranslate(error && <p role="alert">{__uiTranslate(error)}</p>)}
    </fieldset>
  );
}
