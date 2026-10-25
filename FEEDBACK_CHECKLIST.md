# Autumn v3 — Consolidated feedback

Please test with **fictional records only**, then send me one message with your comments.

## How to report an issue

**Screen:** Registration / Worklist / Reporting / Templates / Documents / DICOM / Review

**What you tried:** e.g. Selected EC F+10 and entered split function values.

**What happened:** e.g. The procedure preview remained blank.

**What you expected:** e.g. It should show the chosen template procedure.

**Priority:** Critical / Important / Nice to have

**Screenshot (optional):** Add a picture of the window with fictional data.

## Suggested full-workflow test

- [ ] Launch and review all menus; labels and buttons readable
- [ ] Register fictional patient with EC scan and manually entered history
- [ ] Register repeat fictional visit using same NM but different CR and date
- [ ] Find patient by NM and CR; filter scan type and status
- [ ] Open EC F+10 reporting template; adjust detectors and duration
- [ ] Enter two split function values (e.g. 55 and 45) and test validation
- [ ] Verify indication, edit findings, enter a new impression
- [ ] Check report; save draft; close and reopen draft
- [ ] Export editable Word report and inspect layout
- [ ] Make a copy of Word file, edit a FINDINGS sentence, re-import and compare
- [ ] Return corrected report to consultant queue
- [ ] Switch to Consultant (demo) to simulate review and approval
- [ ] Attach a fictional sample DOCX, extract text and select relevant text
- [ ] Visit template library and edit or duplicate a template
- [ ] Inspect a de-identified DICOM SR (only if available)
- [ ] Back up demonstration SQLite database

## Missing / later features you may want to prioritize

- [ ] Better reproduction of your exact existing Word layouts
- [ ] A secure receptionist Android app
- [ ] AI indication drafting from scanned CT/MRI/USG reports
- [ ] Hospital-hosted secure patient data and real user accounts
- [ ] Xeleris DICOM validated renal quantitative extraction
- [ ] Additional nuclear medicine procedures and templates
- [ ] Better consultant approval workflow
- [ ] Print, signature and dispatch registers
