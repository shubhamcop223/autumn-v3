# Using your department's Word layout in Autumn

Autumn ships an example file: `examples/Autumn_Blank_Layout.docx`.

You can prepare a *de-identified* copy of a departmental report template, preserve its fonts,
letterhead, margins, tables, etc., and replace every patient-specific item and every editable
report section with placeholders. Required placeholders (type exactly):

- `{{PATIENT_NAME}}`
- `{{NM_NUMBER}}`
- `{{CR_NUMBER}}`
- `{{INDICATION}}`
- `{{PROCEDURE}}`
- `{{FINDINGS}}`
- `{{IMPRESSION}}`

Recommended optional placeholders:

- `{{AGE}}`, `{{SEX}}`, `{{SCAN_DATE}}`, `{{SCAN_TYPE}}`, `{{MEASUREMENTS}}`, `{{TEMPLATE}}`

Placeholders can be in ordinary paragraphs or table cells. Keep the section heading paragraphs
`INDICATION`, `PROCEDURE`, `FINDINGS`, `IMPRESSION` unmodified for corrected Word re-import.

In Autumn, open **Template library**, select the corresponding scan template, choose **Browse
Word layout**, select the de-identified tokenized DOCX, and click **Save template**.

Autumn checks for all required placeholders and refuses to export against an unmarked document.
This is intentional: arbitrary existing clinical templates might still contain identifiers,
clinical conclusions or measurements from a previous patient.

Token replacement preserves most paragraph/cell structure but may simplify inline formatting
within a placeholder paragraph. Always inspect the generated Word file before any use.

Word re-import accepts only sections it can clearly identify. If a consultant deletes/renames
headings or changes the layout substantially, reconcile the report manually instead.
