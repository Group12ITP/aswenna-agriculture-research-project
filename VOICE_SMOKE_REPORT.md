# Voice integration smoke report

Date: 2026-10-27. This checks local integration, not farmer-domain accuracy.

## Installed configuration

- Sinhala: `SinhaSpeech/whisper-small-sinhala-run11`, revision
  `8e79faca831c89a3caf339a1386efa50a87d8081`, converted locally to CTranslate2 INT8.
- English: `dropbox-dash/faster-whisper-large-v3-turbo`.
- Inference: faster-whisper 1.2.1, CPU INT8, four threads, explicit language,
  transcription task, beam size 5, VAD enabled. No hosted transcription API.
- Model downloads are explicit setup steps; request handling uses local files only.

## Public clip results

| Language | Clip duration | WER | CER | Local latency |
| --- | ---: | ---: | ---: | ---: |
| Sinhala | 4.30 s | 33.33% | 11.11% | 5.95 s |
| English | 11.00 s | 0% | 0% | 19.45 s |

Each measurement includes that model's first load in a fresh evaluation process.
Punctuation and case are normalized; CER excludes spaces. These are individual
clip results, not aggregate accuracy estimates or speed guarantees.

Sinhala reference: `කල්‍යාණ මිත්‍ර ආශ්‍රය බෙහෙවින් වර්ණනා කළා.`

Sinhala output: `කල්‍යාණ මිත්‍ර ආශිර බෙහෙවින් වර්ණනා කළා ය.`

The Sinhala clip is OpenSLR52 file `0074a26709`. The chosen fine-tune includes
OpenSLR52 training data, so this sample may overlap training. It is unsuitable
as independent accuracy evidence. Source: [OpenSLR52](https://www.openslr.org/52/),
Google 2016–2018, CC BY-SA 4.0. The English clip is the
[Whisper JFK test audio](https://github.com/openai/whisper/blob/main/tests/jfk.flac).
Local raw results: `.runtime/voice-evaluation-final.json` (ignored by Git).

An earlier generic turbo trial returned the wrong script for the Sinhala clip.
That finding prompted the separate Sinhala model. A service guard now rejects
Sinhala output containing no Sinhala characters; it does not detect all errors.

## Integration verification

- 11 speech API tests passed, including language routing, limits, invalid audio,
  missing local model, no speech, and wrong-script rejection.
- Existing frontend suite: 48 tests passed. Production build passed; existing
  bundle-size warnings remain.
- Real English and Sinhala uploads populated the editable assistant question
  field in the browser. Neither upload automatically submitted a chat request.
- Browser microphone capture, permission handling on real devices, accents,
  agricultural terminology, amounts, and noisy farmer recordings remain unverified.

## Release acceptance still needed

Collect speaker-separated Sinhala and English farmer recordings with reviewed
references. Measure WER/CER and exact recovery of crop, district, acreage, season,
and amounts, plus latency on the deployment machine. Test phone recording over
HTTPS, denied permission, interrupted recording, and noise. Agree acceptance
thresholds with the supervisor before describing the feature as farmer-ready.
Keep editable review before sending even after acceptance.
