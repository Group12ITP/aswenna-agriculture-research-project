from pathlib import Path

root = Path(__file__).resolve().parents[1]
report = """# Aswanna presentation sample data

Verified on 30 October 2026 in the integrated, direct-access workspace.

## Requested work and status

| Item | Status | Evidence |
| --- | --- | --- |
| Add sample records for the forms | DONE | Farmer and land setup, active cultivation cycle, expenses, two harvests, two sales and notes are saved. Setup and expense edit forms were inspected in the browser. |
| Provide a receipt to scan | DONE | [Sample receipt PNG](../../demo-assets/Aswanna-Sample-Receipt-12800.png), created by scripts/create_demo_receipt.py. |
| Scan and show the receipt | DONE | Uploaded through Receipt Scanner; vendor, date and amount read correctly. Fertilizer category selected manually, values accepted and saved once. Expense Records showed 9 entries and LKR 80,800. |

## What is in the demo

The fictional farmer is **PH-DEMO Farmer (presentation only)**. Land **DEMO-01** is one irrigated acre in Badulla, with an active tomato/Yala cycle starting 1 August 2026. These choices demonstrate record keeping, not agronomic suitability.

| Measure | Before scanning | After the receipt was saved once |
| --- | ---: | ---: |
| Expense entries | 8 | 9 |
| Recorded cultivation cost | LKR 68,000 | LKR 80,800 |
| Sales income | LKR 108,000 | LKR 108,000 |
| Profit so far | LKR 40,000 | LKR 27,200 |
| Harvested quantity | 750 kg | 750 kg |
| Sold quantity | 700 kg | 700 kg |

The original eight expenses cover machinery, seed, fertilizer, labour, fuel, irrigation and crop protection. The harvests are 400 kg and 350 kg; sales are 400 kg for LKR 60,000 and 300 kg for LKR 48,000. The cycle remains active; this is a partial-season bookkeeping example, not a final season return.

## How to present the forms

1. Open **Farm Records Setup**. The farmer name, district and address are filled. Step 3 shows the demo land, acreage and irrigation. Do not add personal identity information for this demonstration.
2. Open **Expense Records** and choose **Edit** on an existing row to show a populated expense form. The seed-and-trays example has LKR 8,500 and an activity selection. Cancel or navigate away if no edit is intended.
3. Open **Harvest & Sales Records** to show the two harvests and two sales. Open **Farm Activity Calendar** and **Farm Notes** to demonstrate the same season's records.
4. Open **Receipt Scanner**, select the supplied PNG and press **Scan Bill**. Expected shop: PH-DEMO FARM SHOP; date: 29 October 2026; amount: LKR 12,800. Choose placeholder activity **PH-04** and category **Fertilizer**, review the values, then explicitly accept.
5. The supplied receipt has **already been saved once** in this workspace. For another live scan, stop at the review screen unless you intentionally want another expense. Re-scanning a new image draft is not duplicate detection.
6. Open **Season Financial Summary** to show cost LKR 80,800, sales LKR 108,000 and profit so far LKR 27,200. Refresh if an already-open view still shows an older total.

## What the scanner actually did

The receipt contains two fictional fertilizer lines: 2 × LKR 4,000 and 1 × LKR 4,800, totalling **LKR 12,800**. It also shows cash LKR 15,000 and change LKR 2,200.

The browser scan correctly extracted **PH-DEMO FARM SHOP**, **2026-10-29** and **12800**. The category initially remained **Other** with a low-confidence message and `sum_mismatch` warning. The category was changed to **Fertilizer** during review; the amount and date needed no correction. Values were accepted explicitly and the normal Save Expense action was used once. This is a successful reviewed scan, not a claim of fully automatic parsing or perfect line reconciliation.

## Data integrity and assumptions

- All demonstration prices, wages and quantities are fictional. **CONFIRM WITH DoA** before using any as official agricultural data.
- PH-01, PH-02, PH-04, PH-07, PH-08 and PH-10 are explicitly flagged placeholders; see [open-questions.md](open-questions.md). No official activity codes were invented.
- The loader uses the same validated API endpoints as the forms, stable clientRequestId values and server-computed totals. It was run twice and retained eight original expenses, with no duplicate harvests or sales. It does not clear existing collections or run the imported destructive seed script.
- Activity placeholders are inserted only after checking the local MongoDB runtime path, and their writes are audited. Existing confirmed activity codes are not overwritten.
- No NIC, telephone, official government subdivisions, fabricated ML baselines or fabricated accuracy history were added. The real cost-prediction baseline remains separate from demonstration actual expenses.
- An English/Sinhala/Tamil demo-data banner identifies the fictional workspace throughout integrated Aswanna screens.

## Files changed

- `scripts/prepare_aswanna_demo.mjs`: additive, repeatable loader and inspect mode.
- `scripts/create_demo_receipt.py`: reproducible sample receipt generator.
- `scripts/configure_aswanna_demo.mjs`: demo disclosure translations.
- `scripts/check_aswanna_demo.py`: verifies the saved season totals through the API.
- `scripts/write_aswanna_demo_report.py`: generates this report with full captured verification output.
- `demo-assets/Aswanna-Sample-Receipt-12800.png`: receipt for upload or printing.
- `Aswanna/client/src/components/DemoDataNotice.jsx`, `layouts/AppShell.jsx` and `i18n/locales/{en,si,ta}.json`: visible sample-data disclosure.
- `Aswanna/docs/open-questions.md` and this report: placeholder documentation and evidence.

## Validation and full output

Client npm test: **26 suites, 144 tests passed, exit code 0**. Integrated production build: **exit code 0**. Sinhala label/parity check: **exit code 0**. Existing React Router and test translation warnings are retained below. No tests were skipped or validators relaxed.

The npm commands were invoked using the installed npm CLI through Node; they executed the package's npm scripts. API verification after saving confirmed exactly nine expenses and the totals above.
"""
for title, filename in [
    ('Client npm test output (exit 0)', 'aswanna-demo-client-tests.txt'),
    ('Integrated build output (exit 0)', 'aswanna-demo-build.txt'),
    ('Sinhala check output (exit 0)', 'aswanna-demo-sinhala.txt'),
    ('Live API verification after receipt save (exit 0)', 'aswanna-demo-check-after-receipt.txt'),
]:
    output = (root / '.runtime' / filename).read_text(encoding='utf-8', errors='replace')
    report += f'\n### {title}\n\n```text\n{output.rstrip()}\n```\n'
report += """
## Not done, risks and suggested next step

No real farmer data was entered, no season was closed, and no external payment was made. This synthetic printed English receipt does not measure accuracy on handwritten, photographed, Sinhala or Tamil receipts. Line reconciliation and category inference still require review on this example. Previously cached financial summaries may require refreshing after a save.

For the presentation, use the populated forms and scan preview without saving this receipt again. For research evaluation, next collect consented real receipts and measure amount/date/category accuracy and correction time across languages and photo conditions.
"""
(root / 'Aswanna/docs/sample-data-demo.md').write_text(report, encoding='utf-8')
print('Wrote Aswanna/docs/sample-data-demo.md')
