import { afterEach, describe, expect, it, vi } from 'vitest';
import { getUiLanguage, setUiLanguage, subscribeUiLanguage, translateIn, matchesLocalized, LANGUAGE_STORAGE_KEY } from '../../i18n/locale';

afterEach(() => { setUiLanguage('en', false); vi.unstubAllGlobals(); });
describe('whole-app language preferences and display-only translation', () => {
  it('switches navigation and crop labels to both local languages', () => {
    expect(translateIn('Cultivation Cost Estimator', 'si')).toBe('වගා වියදම් ඇස්තමේන්තුව');
    expect(translateIn('Cultivation Cost Estimator', 'ta')).toBe('சாகுபடிச் செலவுக் கணிப்பான்');
    expect(translateIn('Potato', 'ta')).toBe('உருளைக்கிழங்கு');
    expect(translateIn('Badulla', 'si')).toBe('බදුල්ල');
    expect(translateIn('YOUR FARMING COMPANION', 'ta')).toBe('உங்கள் விவசாயத் துணை');
    expect(translateIn('BASAL DRESSING', 'si')).toBe('මූලික පොහොර යෙදීම');
  });
  it('preserves dynamic values and meaningful whitespace', () => {
    expect(translateIn('Stage 3 of 11', 'ta')).toBe('கட்டம் 3 / 11');
    expect(translateIn(' Back ', 'si')).toBe(' ආපසු ');
    expect(translateIn(531684.69, 'ta')).toBe(531684.69);
    expect(translateIn('531,684.69', 'si')).toBe('531,684.69');
  });
  it('does not translate payload objects or mutate canonical inputs', () => {
    const input = Object.freeze({ crop: 'Potato', district: 'Badulla', season: 'Maha', acreage: 2 });
    expect(translateIn(input, 'ta')).toBe(input);
    expect(input.crop).toBe('Potato');
    expect(translateIn(['Potato', 'Badulla', 2], 'si')).toEqual(['අල', 'බදුල්ල', 2]);
  });
  it('searches localized names without changing canonical crop/district values', () => {
    expect(matchesLocalized('உருளை', 'Potato')).toBe(true);
    expect(matchesLocalized('අල', 'Potato')).toBe(true);
    expect(matchesLocalized('பதுளை', 'Badulla')).toBe(true);
    expect(matchesLocalized('POTATO', 'Potato')).toBe(true);
    expect(matchesLocalized('தக்காளி', 'Potato')).toBe(false);
  });
  it('persists only the preference and notifies without remounting a form', () => {
    const storage = { setItem: vi.fn() };
    vi.stubGlobal('localStorage', storage);
    const change = vi.fn(), unsubscribe = subscribeUiLanguage(change);
    expect(setUiLanguage('ta')).toBe(true);
    expect(getUiLanguage()).toBe('ta');
    expect(storage.setItem).toHaveBeenCalledWith(LANGUAGE_STORAGE_KEY, 'ta');
    expect(change).toHaveBeenCalledTimes(1);
    unsubscribe();
    setUiLanguage('si', false);
    expect(change).toHaveBeenCalledTimes(1);
  });
  it('ignores invalid languages and works when storage is denied', () => {
    vi.stubGlobal('localStorage', { setItem: () => { throw new Error('disabled'); } });
    expect(setUiLanguage('fr')).toBe(false);
    expect(getUiLanguage()).toBe('en');
    expect(() => setUiLanguage('si')).not.toThrow();
    expect(getUiLanguage()).toBe('si');
    expect(translateIn('Unregistered original source phrase', 'ta')).toBe('Unregistered original source phrase');
  });
});
