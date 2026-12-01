# Sinhala text and offline read-aloud

Added 2026-10-28. This is implemented language support, pending native and
agricultural review; it is not a claim of validated Sinhala language quality.

## Farmer flow

- Select **සිංහල** in the visible response-language selector beside the question.
- Sinhala typed text or a Sinhala transcript selects Sinhala automatically until
  the user explicitly chooses a response language. An explicit choice takes priority.
- Supported answers are rendered in Sinhala, with the same underlying facts.
- **කෙටි පිළිතුර අසන්න** reads the concise answer and its qualification.
- **English / සිංහල** on an answer switches its text without another inference call.
- **පිළිතුරු හඬින් කියවන්න** controls automatic reading. Starting a new question,
  recording, changing language, stopping audio or leaving the screen cancels playback.

## Text generation

`agent/sinhala_responses.py` renders Sinhala templates for shared-engine cost
estimates, seed quantities, fertilizer purchase arithmetic, historical fertilizer
spending, district crop records, dated market-price results, benchmark classes,
historical comparisons and separate-plot land/budget plans. Core missing-detail,
no-evidence and chemical/dose boundaries are retained. Crop and district names
reuse the existing normalization catalog.

The public route keeps the validated English answer and its concise presentation,
then builds the Sinhala variant from the same tool outputs. Numeric tokens in the
Sinhala answer must match numbers in the validated English response/presentation;
new numeric claims cause Sinhala verification to fail. Facts and cost calculations
are not translated or recomputed by a language model. Sources remain linked.

This is not a general-purpose English-to-Sinhala translator. Original calendar
passages remain explicitly identified English source excerpts until reviewed
translations exist. Unsupported free-form outputs say that a Sinhala template
is unavailable and preserve the English version via the language toggle.
Keyword recognition supports some Sinhala farm wording; this does not establish
understanding of arbitrary Sinhala, inflections, speech errors or code switching.

## Offline voice

Install into the same environment that runs the API:

```powershell
.venv-voice\Scripts\python.exe -m pip install -r requirements-tts.txt
```

`espeakng-loader==0.2.4` bundles eSpeak NG and its voice data on supported desktop
platforms. The eSpeak NG engine supports Sinhala (`si`) and English (`en`). The
project environment now has the package installed. eSpeak NG is open-source and
uses the GPL; consult its license when redistributing a bundled application.
The generated voice is synthetic, not a natural neural voice or a cloned adviser.

The browser first uses a matching local device voice. If none exists, or local
playback fails, it requests WAV audio from the application's offline server.
There is no remote browser-vendor or paid TTS fallback. No text is sent to an
external speech provider; WAV output is generated in memory and is not saved by
the API. Manually generated research samples are separate artifacts.

- `GET /api/speech/tts-info` reports package availability and engine metadata.
- `POST /api/speech/synthesize` accepts bounded text and `si`/`en` only.
- Native synthesis is serialized; concurrent requests receive 429. Output duration
  is bounded, failure is explicit, SSML is not enabled, and audio is returned with
  `Cache-Control: no-store`.
- Playback uses bounded sequential chunks, cancels in-flight requests and releases
  audio object URLs. Browser autoplay rules still apply; a Listen button retries
  after interaction. Currency and percent notation are expanded for speech without
  changing rupee/cents values.

### Sources

- [eSpeak NG languages](https://github.com/espeak-ng/espeak-ng/blob/master/docs/languages.md)
- [eSpeak NG native API](https://github.com/espeak-ng/espeak-ng/blob/master/src/include/espeak-ng/speak_lib.h)
- [Bundled runtime package](https://pypi.org/project/espeakng-loader/)

## Verification and remaining review

Tests cover Sinhala number preservation, purchase totals and dose boundaries,
bilingual public API output, context recognition, WAV headers/non-silent PCM,
input bounds, concurrent synthesis, explicit failures, voice-language matching,
chunk limits and rupees/cents normalization. Native synthesis passing these
checks does not establish intelligibility, pronunciation quality, speaker
preference or farmer-device accessibility. Those need listening tests with native
Sinhala speakers, including crop names, large amounts, decimal prices and noisy
farm environments. Existing ASR evaluation gates remain separate.
