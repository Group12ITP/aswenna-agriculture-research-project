# Sinhala and English voice input

## Implementation

The assistant now accepts typed questions and locally transcribed audio. Select
the spoken language, record up to 60 seconds or upload audio, review/edit the
transcript in the existing question box, then press **Ask Assistant**. Spoken
language and answer language are separate choices. Transcription never submits
the question automatically.

Audio is sent to the application server, decoded in memory, and not written to
disk by the transcription endpoint. There is no hosted transcription API call.
If deployed on another machine, “local” means that application server, not the
farmer's phone. Network access is needed between phone and server. Model files
need a one-time download; subsequent recognition uses local files only.
Chat text remains subject to the existing local research turn logger after the
user submits it. The transcription service does not log audio or transcripts.

## Model decision and alternatives

Reviewed against primary sources on 2026-10-27. No farmer-domain accuracy ranking
is claimed; selecting the most accurate model requires matched recordings.

| Option | Finding | Decision |
| --- | --- | --- |
| Whisper large-v3 | Multilingual model; Sinhala is supported, not a Sinhala-only checkpoint. The official HF card lists Apache 2.0. | Quality comparison candidate |
| Whisper large-v3-turbo + faster-whisper | Pruned decoder offers a speed/quality tradeoff. Turbo checkpoint and inference runtime list MIT licenses. CPU INT8 is supported. Our Sinhala smoke clip produced the wrong script. | English baseline; not the Sinhala default |
| SinhaSpeech Whisper-small Sinhala run11 | Sinhala-specific fine-tune; publisher lists Apache 2.0. Its training includes OpenSLR52, so the public smoke clip may overlap training. | Local Sinhala candidate; independent farmer-domain validation still required |
| Web Speech API | Browser/service implementation varies; recognition may transmit audio to a browser vendor service and may not work offline. It is an API, not an open-source ASR model. | Not the default for this requirement |
| Wav2Vec2/XLS-R | Model family and framework, not one turnkey recognizer. The base XLS-R checkpoint requires downstream fine-tuning; a Sinhala fine-tuned checkpoint needs its own quality/license check. | Future matched benchmark candidate |
| Meta MMS-1b-all | Multilingual ASR model card specifies CC BY-NC 4.0. “Free to download” does not make its deployment permissions identical to MIT/Apache models. | Not the unrestricted deployment default |

Primary sources:

- [Whisper Sinhala language token](https://github.com/openai/whisper/blob/main/whisper/tokenizer.py)
- [OpenAI large-v3 model card](https://huggingface.co/openai/whisper-large-v3)
- [Sinhala-fine-tuned model card](https://huggingface.co/SinhaSpeech/whisper-small-sinhala-run11)
- [OpenAI large-v3-turbo model card](https://huggingface.co/openai/whisper-large-v3-turbo)
- [faster-whisper runtime, CPU INT8 and VAD](https://github.com/SYSTRAN/faster-whisper)
- [Converted turbo checkpoint](https://huggingface.co/dropbox-dash/faster-whisper-large-v3-turbo)
- [Web Speech implementation limits](https://developer.mozilla.org/en-US/docs/Web/API/SpeechRecognition)
- [XLS-R base model card](https://huggingface.co/facebook/wav2vec2-xls-r-300m)
- [MMS model card and license](https://huggingface.co/facebook/mms-1b-all)

## Setup

The project uses an isolated environment inheriting existing research dependencies:

```powershell
python -m venv --system-site-packages .venv-voice
.\.venv-voice\Scripts\python.exe -m pip install -r requirements-voice.txt
.\.venv-voice\Scripts\python.exe scripts/setup_voice.py --model turbo
.\.venv-voice\Scripts\python.exe scripts/setup_voice.py --model sinhala-small
$env:LLM_MODEL='qwen2.5:3b'
.\.venv-voice\Scripts\python.exe -m uvicorn prediction_api:app --host 127.0.0.1 --port 8000
```

This inherits the current machine's working research environment; it is not a
fully locked clean-machine installation. The speech runtime is an optional
dependency so typed input remains usable without the model. Runtime files and
the voice environment are ignored by Git. Keep upstream license notices when
redistributing runtime/model files.

For a large-v3 comparison, run `scripts/setup_voice.py --model large-v3`, then
set `ASR_MODEL_PATH` to its `.runtime/whisper-large-v3` folder before starting the
backend. The optional large-v3 comparison overrides the English/general model. The service caches models per language path; each is loaded only when requested.
English uses `.runtime/whisper-large-v3-turbo`; Sinhala uses the converted
`.runtime/whisper-small-sinhala` model. Set `ASR_SINHALA_MODEL_PATH` to override
the Sinhala model independently. Runtime defaults are `ASR_DEVICE=auto`, GPU INT8/FP16 when compatible libraries are present, otherwise CPU INT8, and four CPU threads.
GPU use requires a compatible CTranslate2/CUDA setup and must be measured alongside
the local language model. No speed or memory fit is guaranteed for a given GPU.

The current machine's optional GPU setup and measured latency are recorded in
`ENGINE_ALIGNMENT_REPORT.md`. Install `requirements-voice-gpu.txt` in the voice
environment for the tested NVIDIA runtime; CPU remains available without it.
The UI preloads the selected local model and shows elapsed recognition time.
Audio responses include per-stage timings. GPU runtime failures fall back to CPU.

## API and limits

- `GET /api/speech/info`: model/dependency presence and supported languages.
  File presence is not a successful inference test.
- `POST /api/speech/transcribe?language=si` (or `en`): raw audio request body;
  returns editable `text`, language, duration, engine, model and `review_required`.
- Supports WebM, Ogg, WAV, MP4, MP3 and FLAC; maximum upload 10 MB, duration 60 seconds.
- Rejects empty/undecodable/long audio and no-speech recordings. VAD reduces
  non-speech processing but cannot guarantee hallucination-free recognition.
- Concurrent inference is limited to one transcription; a busy service returns 429.
- Microphone recording normally requires HTTPS or localhost and browser permission.
  Unsupported browsers can upload audio or keep using text. Permission denial
  does not disable typed questions.

## Interactive adviser and spoken answers

The Advisory assistant has a responsive dark interface and an original procedural
3D robot adviser built with the existing Three.js/React Three Fiber dependencies.
No external avatar asset or paid avatar service is required. The adviser reacts
to recording, transcription, answer generation, and speech playback. Reduced
motion follows the device preference; unavailable WebGL falls back to a static
symbol while the form remains usable.

An English “Ayubowan! … How can I help?” greeting is attempted on arrival when
a local English voice is available. Browsers may block audio before interaction;
**Hear welcome** retries from a user gesture. **Read answers aloud** defaults on,
can be turned off, and each response has **Listen to answer** / **Stop voice**.
Starting recording or sending a new question cancels playback. Leaving the panel
also cancels it. Text transcripts are still reviewed before sending.

Speech output first uses a matching local device voice. When that voice is
missing or fails, the application can synthesize Sinhala/English WAV audio with
offline eSpeak NG on its own server. Install `requirements-tts.txt` in the API
environment. Audio is generated in memory; no external speech provider or paid
TTS API is used, and English never substitutes for the requested Sinhala voice.
The voice is synthetic and requires native listening evaluation.

Sinhala text responses now use templates over the existing validated tool facts,
with a number-preservation check and an English/සිංහල switch per answer.
See [SINHALA_RESPONSES.md](SINHALA_RESPONSES.md) for supported question types,
setup, endpoints, privacy, source-language exceptions and review requirements.
Verification: 51 frontend tests and production build passed. Browser testing
confirmed a real cost answer, speech-start state after interaction, cancellation,
and narrow/desktop layouts. Initial autoplay was blocked in the preview browser.
An audio-start event confirms browser playback began; Sinhala pronunciation and
farmer-device audio quality still require listening tests.

## Accuracy evaluation before farmer release

Use paired Sinhala/English recordings with human reference transcripts. Include
crop and district names, Maha/Yala, acreage, irrigation, and monetary amounts;
test code switching, accents, low-cost phone microphones, wind and machinery noise.
Separate tuning speakers from test speakers. Record WER, CER, latency, failed
transcriptions, and exact recovery of those decision-critical fields. A fluent
transcript can still contain a wrong number, so retain the review-before-send step.

Create a UTF-8 CSV with `audio,language,reference` columns (language `si` or `en`),
then run `.venv-voice/Scripts/python.exe scripts/evaluate_voice.py path/to/samples.csv`.
Relative audio paths resolve beside the CSV. The output includes individual WER,
CER, transcript, and latency; the first sample includes model loading time. Keep
speaker-separated test data and report denominators rather than extrapolating
from the included two-clip smoke check.

Public smoke samples are not an agricultural evaluation set. The Sinhala sample
is from [OpenSLR SLR52](https://www.openslr.org/52/), Google 2016–2018, CC BY-SA 4.0;
retain its attribution and source metadata if redistributing it. The English
sample is the [Whisper repository's JFK test clip](https://github.com/openai/whisper/blob/main/tests/jfk.flac).

The completed two-clip results and browser checks are recorded in
[VOICE_SMOKE_REPORT.md](VOICE_SMOKE_REPORT.md). Sinhala had word errors even on
the public smoke sample; the current selection is a pilot configuration.

The cost agent integration milestone remains complete, but voice readiness adds
speech-specific acceptance checks and human Sinhala transcript review. Voice UI
availability alone does not establish farmer-ready recognition quality.
