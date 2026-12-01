# Frontend languages

The header selector supports English, Sinhala and Tamil, including the home page.
The choice is remembered in this browser. Switching updates the visible page
without resetting the calculator, journey or selected farm.

## Scope

Navigation, buttons, labels, placeholders, crop and district names, calculation
results, price screens, journey stages, logistics, model registry and report
editing use shared display translations. Crop search accepts English, Sinhala
and Tamil names. Model inputs, codes, IDs and numeric results keep their original
values. Research source documents and exported source tables remain original
evidence; localization does not rewrite them.

The assistant follows the interface language by default and also has an answer
selector. Tamil summaries are formatted from structured tool facts in the browser.
The original English answer remains available through its language button.
Unknown/free-form answers retain the original instead of inventing Tamil advice.
This does NOT add Tamil question understanding or transcription: the existing
question/voice pipeline supports Sinhala and English. Offline eSpeak NG read-aloud
now accepts Tamil in addition to Sinhala and English.

## Translation quality

Sinhala and Tamil are marked as a preview. Core terminology has curated
translations; larger static catalogs are drafts requiring review by native
agricultural officers before field deployment. They are not agronomic validation.
No paid translation API or online translation call runs when changing language.

Catalog auditing checks numeric literals, currencies and interpolation
placeholders. Entries failing fidelity checks retain English; translation-review.json
lists them for human review. Technical codes and scientific names may remain English.

Development drafts were generated locally using Meta M2M100-418M (MIT) and then
replaced using NLLB-200-distilled-600M, with curated overrides taking priority.
NLLB is a **CC-BY-NC 4.0 research model**, not a permissively licensed production
translation service. Its use and generated research assets require license review
before commercial distribution. Neither model is a frontend/runtime dependency.
Model weights stay in ignored .runtime folders.

Model cards:
- https://huggingface.co/facebook/m2m100_418M
- https://huggingface.co/facebook/nllb-200-distilled-600M

## Maintaining translations

All display-language code is under profit_engine/frontend/src/i18n:

- locale.js: preference, subscriptions, lazy catalogs, templates and native search.
- overrides.js: curated terminology; highest priority at runtime.
- si.json and ta.json: static, lazy-loaded draft catalogs.
- tamilAssistant.js: structured Tamil assistant presentation.
- LanguageSwitcher.jsx and languages.css: accessible control and script layout.

From profit_engine/frontend, run npm run i18n:check, npm test and npm run build.
After generating drafts, run node scripts/finalize_translations.mjs there, inspect
the review list and rerun checks. Finalization preserves English for unsafe
entries; it does not replace semantic review.

To extract new UI copy, run node scripts/localize_frontend.mjs --write from the
frontend directory, then python scripts/extract_backend_ui_copy.py from the
repository root. Review the diff before generating drafts. Translation helpers
under scripts are development utilities, not startup requirements.
