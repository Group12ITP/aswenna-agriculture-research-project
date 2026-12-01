import { describe, expect, it } from 'vitest';
import { findLocalVoice, speechChunks, speechText } from '../assistantSpeech';

describe('assistant read-aloud privacy and language routing', () => {
  const remoteSi = { lang: 'si-LK', localService: false };
  const localEn = { lang: 'en-US', localService: true };
  const localSi = { lang: 'si_LK', localService: true };
  it('never substitutes English or a remote service for missing Sinhala', () => {
    expect(findLocalVoice([remoteSi, localEn], 'si')).toBeNull();
  });
  it('selects a local voice matching the requested language', () => {
    expect(findLocalVoice([remoteSi, localEn, localSi], 'si')).toBe(localSi);
    expect(findLocalVoice([remoteSi, localEn, localSi], 'en')).toBe(localEn);
    expect(findLocalVoice([], 'en')).toBeNull();
  });
  it('retains every word and amount across long answer playback chunks', () => {
    const answer = `The estimated cost is LKR 125,430. ${'Review the acreage and district. '.repeat(30)} Sinhala: ආයුබෝවන්`;
    const chunks = speechChunks(answer);
    expect(chunks.length).toBeGreaterThan(1);
    expect(chunks.every(chunk => chunk.length <= 220)).toBe(true);
    expect(chunks.join(' ')).toBe(answer.trim().replace(/\s+/g, ' '));
    expect(speechChunks('')).toEqual([]);
  });
  it('keeps offline speech requests bounded even with a long unbroken token', () => {
    const text = 'a'.repeat(1000);
    const chunks = speechChunks(text);
    expect(chunks.every(chunk => chunk.length <= 220)).toBe(true);
    expect(chunks.join('')).toBe(text);
  });
  it('reads Sinhala rupees and cents without changing monetary values', () => {
    expect(speechText('මුළු වියදම රු 25,000.50. පරාසය 80%.', 'si'))
      .toBe('මුළු වියදම රුපියල් 25000 ශත 50. පරාසය සියයට 80.');
    expect(speechText('රු 10.00', 'si')).toBe('රුපියල් 10');
    expect(speechText('Rs 25,000.50', 'en')).toBe('Rs 25,000.50');
  });
  it('reads Tamil rupees and cents without substituting another currency', () => {
    expect(speechText('ரூ 25,000.50', 'ta')).toBe('ரூபாய் 25000 சதம் 50');
    expect(speechText('Rs 10.00', 'ta')).toBe('ரூபாய் 10');
  });
});
