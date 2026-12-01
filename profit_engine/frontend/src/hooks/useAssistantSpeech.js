import { useCallback, useEffect, useRef, useState } from 'react';
import { findLocalVoice, speechChunks, speechText } from '../services/assistantSpeech';

export default function useAssistantSpeech() {
  const [voices, setVoices] = useState([]);
  const [speaking, setSpeaking] = useState(false);
  const [preparing, setPreparing] = useState(false);
  const [offlineAvailable, setOfflineAvailable] = useState(null);
  const [notice, setNotice] = useState('');
  const generation = useRef(0);
  const utterance = useRef(null);
  const audio = useRef(null);
  const audioUrl = useRef(null);
  const request = useRef(null);
  const supported = typeof window !== 'undefined' && 'speechSynthesis' in window;
  const clearAudio = useCallback(() => {
    request.current?.abort(); request.current = null;
    if (audio.current) {
      audio.current.onended = null; audio.current.onerror = null; audio.current.onplaying = null;
      audio.current.pause(); audio.current.src = ''; audio.current = null;
    }
    if (audioUrl.current) { URL.revokeObjectURL(audioUrl.current); audioUrl.current = null; }
  }, []);
  const stop = useCallback(() => {
    generation.current += 1;
    if (supported) window.speechSynthesis.cancel();
    clearAudio(); utterance.current = null;
    setPreparing(false); setSpeaking(false);
  }, [supported, clearAudio]);
  useEffect(() => {
    const controller = new AbortController();
    fetch('/api/speech/tts-info', { signal: controller.signal })
      .then(response => response.ok ? response.json() : null)
      .then(info => { if (!controller.signal.aborted) setOfflineAvailable(info?.installed === true); })
      .catch(() => { if (!controller.signal.aborted) setOfflineAvailable(false); });
    const refresh = () => setVoices(window.speechSynthesis.getVoices());
    if (supported) { refresh(); window.speechSynthesis.addEventListener('voiceschanged', refresh); }
    return () => {
      controller.abort(); generation.current += 1; clearAudio();
      if (supported) {
        window.speechSynthesis.cancel();
        window.speechSynthesis.removeEventListener('voiceschanged', refresh);
      }
    };
  }, [supported, clearAudio]);
  const speak = useCallback((text, language = 'en') => {
    stop(); setNotice('');
    const chunks = speechChunks(speechText(text, language));
    if (!chunks.length) return;
    const voice = supported && findLocalVoice(window.speechSynthesis.getVoices(), language);
    const id = generation.current;
    const fail = () => {
      if (id !== generation.current) return;
      clearAudio(); setPreparing(false); setSpeaking(false);
      setNotice(language === 'si'
        ? 'හඬ ආරම්භ කළ නොහැකි විය. සවන් දෙන්න බොත්තම නැවත ඔබන්න. පෙළ පිළිතුර ලබාගත හැක.'
        : 'Audio could not start. Use a Listen button to try again. Text remains available.');
    };
    const nextServer = async index => {
      if (id !== generation.current) return;
      if (index >= chunks.length) { clearAudio(); setSpeaking(false); setPreparing(false); return; }
      if (offlineAvailable === false) {
        setSpeaking(false); setPreparing(false);
        setNotice(language === 'si' ? 'මෙම උපාංගයේ සිංහල හඬක් හෝ සේවාදායකයේ නොබැඳි හඬක් සූදානම් නැත. පෙළ පිළිතුර කියවිය හැක.' : 'A matching local voice and offline server voice are unavailable. Text remains available.');
        return;
      }
      clearAudio(); setSpeaking(false); setPreparing(true);
      const controller = new AbortController(); request.current = controller;
      try {
        const response = await fetch('/api/speech/synthesize', {
          method: 'POST', headers: { 'Content-Type': 'application/json' }, signal: controller.signal,
          body: JSON.stringify({ text: chunks[index], language }),
        });
        if (!response.ok) throw new Error('Offline speech unavailable');
        const blob = await response.blob();
        if (id !== generation.current) return;
        audioUrl.current = URL.createObjectURL(blob);
        const item = new Audio(audioUrl.current); audio.current = item;
        item.onplaying = () => { if (id === generation.current) { setPreparing(false); setSpeaking(true); } };
        item.onended = () => { if (id === generation.current) nextServer(index + 1); };
        item.onerror = fail;
        await item.play();
      } catch (error) { if (error.name !== 'AbortError') fail(); }
    };
    const nextNative = index => {
      if (id !== generation.current) return;
      if (index >= chunks.length) { setSpeaking(false); return; }
      const item = new SpeechSynthesisUtterance(chunks[index]); utterance.current = item;
      item.voice = voice; item.lang = voice.lang; item.rate = 0.94;
      item.onstart = () => { if (id === generation.current) { setPreparing(false); setSpeaking(true); } };
      item.onend = () => nextNative(index + 1);
      item.onerror = () => { if (id === generation.current) nextServer(index); };
      setPreparing(true); window.speechSynthesis.speak(item);
    };
    if (voice) nextNative(0); else nextServer(0);
  }, [stop, supported, offlineAvailable, clearAudio]);
  return { speaking, preparing, active: speaking || preparing, notice, speak, stop, voices,
    supported: supported || offlineAvailable === true, offlineAvailable };
}
