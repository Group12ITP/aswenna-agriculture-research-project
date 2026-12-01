# COC report generator — first prototype

This isolated prototype imports prepared seasonal averages from the supplied 2025 Yala workbook and generates a searchable, printable draft in the current report structure. It does not change original workbooks, training CSVs or prediction code.

## Open the draft

Open output/2025-yala/report.html in a browser. Search by crop or location. Expand a table's review section to compare published values with calculated values. The Print / Save PDF button uses the browser print dialog; final print pagination still needs review.

## Import a workbook

Requires Python 3 and openpyxl. From this directory:

    python generate_report.py --workbook "../data/raw_surveys/2025 Yala/COC 2025 Yala.xlsx" --season "2025 Yala" --output "output/2025-yala"

The import profile currently targets this workbook layout. Other seasons require layout verification; historical workbooks are not interchangeable with this importer.

## Change recorded values and recalculate

Make a copy of output/2025-yala/inputs.json. Edit recorded values in that copy:

- records[].operations[].components: recorded per-acre labour, machinery and material costs.
- records[].operations[].reported_pct: recorded reporting percentage (0 to 100).
- records[].operations[].included: whether the operation enters the budget.
- records[].cash_components: recorded cash labour, machinery and material subtotals. These are required inputs in this first version because the latest workbook does not provide detailed owned-input valuations.
- records[].yield_kg_ac and price_rs_kg: prepared seasonal averages.
- input_grid: preserved input/variety rows for display; retain units and row relationships.
- season: reporting period label.

Leave reference and source_grid intact: they preserve the imported publication for comparison. review_status and method.inclusion_confirmed are reserved metadata, not approval controls.

    python generate_report.py --data "my-season-inputs.json" --output "output/my-season"

A data-based run does not overwrite its input file. Values in the related-information grid are preserved for presentation; changing the grid alone does not recalculate labour or fertilizer costs. Use the named calculation inputs above. Editing is currently through JSON, not an entry form.

## Outputs

- inputs.json: imported records with original grids, source cells, source-file hash, recorded inputs and published reference results (created on workbook import).
- report.html: draft operations, related information, calculated yield/returns, review details and search/print controls.
- calculated.json: machine-readable calculated outputs and differences.
- review.csv: table, source sheet, field, published value, calculated value, difference and reason.

## Calculation policy

Row totals sum component costs. Included operation components sum into the cultivation budget. Cash costs sum the separately recorded cash subtotals. Gross income is yield multiplied by price; profits subtract the corresponding calculated costs. Unit costs divide by positive yield. Area conversion uses 2.471 hectares-to-acre multiplier for per-area values, matching a checked historical workbook formula. Price per kg and unit cost per kg are not area converted.

Operation inclusion is provisional: rows with a parenthesized reporting percentage are excluded initially. A parenthesized operation name with an ordinary percentage remains included. Confirm each selection before publishing. The source percentage is not applied as an extra cost weight.

Empty component cells within a cost-bearing operation are treated as structural blanks. An included operation with all three components absent makes its overall cultivation total and dependent indicators unavailable until explicitly resolved (enter a numeric zero when appropriate). Missing cash subtotals and zero-yield unit costs also remain unavailable. Parenthesized numeric annotations are parsed as positive source amounts, not negative values. Negative signs remain negative.

Whole-island rows are imported as existing aggregates; this prototype does not reconstruct national survey weighting. Historical formula examples guided the rules; they do not establish current statistical aggregation from individual farmer records.

Differences are review flags, not automatic declarations of source errors. They may reflect rounding, estimator choices, source defects or import issues. Source values are never silently overwritten. The draft always remains labelled as a draft.

## Verification

    python -m unittest discover -s . -p "test_report.py" -v

The tests cover numeric annotations, all 38 table imports, seed-data retention, shifted columns, parenthesized main practices, alternative inclusion, input changes, preserved references, zero/missing values, known source discrepancies and deterministic report generation.

Current limitation: an automated browser preview could not be completed in this environment. Browser search and print controls are implemented but require manual visual/interaction review. No final publication PDF has been produced.

## Next development step

Confirm the initial paddy tables and operation inclusion rules, then add an entry/editing screen over this schema. Normalize the preserved input grid into separate input, labour, variety and holding-size records with explicit units and validation. Add source-to-PDF reconciliation and visual print verification before publication use.
