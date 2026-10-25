AUTUMN v3 — COMPLETE WORKFLOW PREVIEW
====================================

IMPORTANT: FICTIONAL DATA ONLY. This is a local testing prototype, NOT a
hospital-approved clinical system. It has no secure authentication, encryption,
validated AI medical interpretation, or validated Xeleris integration.

HOW TO LAUNCH ON WINDOWS
------------------------
1. Extract Autumn_Complete_Preview_v3.zip to a new folder.
2. Open the extracted folder in VS Code (File > Open Folder).
3. Choose Terminal > New Terminal.
4. Run:
       python -m pip install -r requirements.txt
5. Then run:
       python main.py

Alternative: double-click RUN_AUTUMN.bat after dependencies are installed.

The program creates its own demo_data/ folder with an SQLite demonstration
file, example patients, drafts and copied demonstration attachments. Nothing
is imported from your original Autumn v2/v2.1 folder.

OPEN AUTUMN_USER_GUIDE.docx for full instructions and a test plan.

WHAT IS INCLUDED
----------------
- Fictional patient registration: permanent NM / changing CR, date, scan, history
- Worklist search, scan filters, status filters, follow-up visits
- EC F0/F+10/PCN, DTPA, DMSA and other editable starter templates
- Structured measurement fields, editable findings and impression
- Split function validation, verification checklists, live preview
- Report versions, draft / review / correction / approval simulation
- Editable Word export and cautious section-by-section reimport
- Offline document attachment and selectable-text extraction from PDF/DOCX/TXT
- Read-only DICOM SR numerical candidate explorer (experimental)
- Template editing and placeholder-based custom Word layout
- Fictitious consultant/receptionist role switching and dispatch statuses
- Local SQLite backup

NOT INCLUDED / NOT READY
------------------------
- Secure logins, permissions, institutional clinical deployment
- AI interpretation of documents or clinical findings
- Image OCR for photographed medical reports
- Guaranteed Xeleris 4.0 measurement extraction (depends on DICOM content)
- A packaged Android APK or secure real-time mobile sync
- Automatic mapping of arbitrary original Word documents without placeholders
- Legally valid electronic approvals or hospital dispatch integration

PATIENT PRIVACY
---------------
Please do not enter or upload any real patient details or hospital documents.
Demo roles are only a visual workflow simulator; switching roles requires no
password. The local database is not encrypted and attachments are copied to
demo_data/documents. Institution/IT approval and a security review would be
required before any real use.

SUPPORT / FEEDBACK
------------------
Use FEEDBACK_CHECKLIST.md to send one combined list of changes with screen
names, screenshots and priority. Keep your previous v2 folder untouched.

OPTIONAL MOBILE-SIZED RECEPTIONIST PREVIEW (BROWSER ON SAME COMPUTER)
----------------------------------------------------------------------
Run: python mobile_preview.py
Then open: http://127.0.0.1:8765
This is a local-only responsive web prototype sharing Autumn's fictional demo
database. It is NOT an Android APK and is NOT accessible from a phone.
Do not change the bind address or expose it to your hospital network.
