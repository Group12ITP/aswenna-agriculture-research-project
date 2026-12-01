// Never send answer text to a browser vendor's remote voice service.
export function findLocalVoice(voices, language) {
  return voices.find(voice => voice.localService === true &&
    voice.lang.toLowerCase().split(/[-_]/)[0] === language) || null;
}

export function speechChunks(text) {
  const words = text.replace(/[#*`]/g, '').split(/\s+/).filter(Boolean);
  const chunks = [];
  let current = '';
  for (const word of words.flatMap(value => value.match(/.{1,220}/gu) || [])) {
    if (current && current.length + word.length > 220) { chunks.push(current); current = ''; }
    current += `${current ? ' ' : ''}${word}`;
  }
  if (current) chunks.push(current);
  return chunks;
}

export function speechText(text, language) {
  const clean = String(text || '').replace(/\[NEEDS NATIVE REVIEW\]/g, '').replace(/https?:\/\/\S+/g, '');
  if (language === 'ta') return clean.replace(/(?:Rs|ரூ\.?)\s*([\d,]+)(?:\.(\d{2}))?/g, (_, rupees, cents) =>
    'ரூபாய் ' + rupees.replaceAll(',', '') + (cents && cents !== '00' ? ' சதம் ' + Number(cents) : ''))
    .replace(/(\d+(?:\.\d+)?)%/g, 'சதவீதம் $1');
  if (language !== 'si') return clean;
  return clean.replace(/රු\s*([\d,]+)(?:\.(\d{2}))?/g, (_, rupees, cents) =>
    `රුපියල් ${rupees.replaceAll(',', '')}${cents && cents !== '00' ? ` ශත ${Number(cents)}` : ''}`)
    .replace(/(\d+(?:\.\d+)?)%/g, 'සියයට $1').replace(/කි\.ග්‍රෑ\./g, 'කිලෝග්‍රෑම්');
}
