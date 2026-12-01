# Cultivation Reports

Open the dashboard's Cultivation Reports item, or use ?tab=reports on the frontend URL.

The page loads a copy of the prepared 2025 Yala input data from the Python report-generator prototype. It does not call the prediction API. Calculations happen locally using the same rules as that prototype.

## Workflow

1. Select a crop/location table or search the table list.
2. In Operations, edit recorded averages, reporting percentages and practice selections. Record cash subtotals and yield/price separately. Included rows with no numeric costs block the total until resolved; use an explicit numeric zero for a confirmed zero.
3. Recorded inputs preserves the imported input/variety grid. Editing its quantities does not implicitly change operation cost averages. This section currently retains the source's cell structure, including multiline entries.
4. Review differences compares current calculations with immutable published references. Flags are discrepancies to investigate, not automatic declarations of source errors. Reports remain drafts.
5. Report preview shows the selected table. Download report exports all tables as a standalone HTML document with a Print / Save PDF control. Final publication pagination should be checked in the intended browser.
6. Save draft explicitly stores this report in this browser. Inputs downloads portable schema-version-1 JSON that can be imported again, including by the Python generator. The saved report uses a separate storage key from farmer plans. Import inputs supports this JSON format, not arbitrary Excel files; use the Python importer for the latest workbook first.

Uploaded JSON is size-limited and validated before replacing the report. When unsaved edits exist, import requires an explicit replacement choice. Invalid JSON leaves the current report open. Storage failures are reported and users can download inputs instead.

The seed and original source grids remain unchanged in the repository. Draft storage is local, with no server persistence or multiuser approval workflow. Changing the season label does not clear historical values: import prepared inputs for the new season. Whole-island values are existing prepared aggregates; the page does not rebuild sampling weights.

## Verification

reportEngine.test.js compares all 38 tables against referenceCalculations.json from the Python engine, checks input changes, missing/zero values, selected practices, source preservation, import validation and safe HTML/CSV export. These fixtures are used only by tests; referenceCalculations.json is not imported by the page.

Run the existing frontend test/build scripts. Browser verification covered price edits, search, discrepancy review, explicit saving/reload, JSON import and report download. The initial sample contains 526 operation rows and 43 flags in 14 tables.
