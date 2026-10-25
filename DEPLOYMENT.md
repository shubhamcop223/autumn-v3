# Autumn v4 development upgrade

This release adds a shared browser workflow alongside the original local desktop preview. Test with fictional or de-identified data. Existing demonstration labels are intentional: passwords, branding and a disclaimer do not establish clinical validation or institutional approval. Neither AI drafts nor the preview viewer are diagnostic tools.

## 1. Windows EXE and installer

A Windows installer must be built on Windows. This source package does not contain a tested Windows executable.

On Windows 10/11 x64, install Python 3.12 from python.org (include the `py` launcher) and Inno Setup 6 from https://jrsoftware.org/isinfo.php. Extract the source and open PowerShell in its directory:

```powershell
powershell -ExecutionPolicy Bypass -File .\packaging\build-windows.ps1
```

The script creates a local virtual environment, installs dependencies, runs the original core self-test, bundles the desktop, server and DICOM utilities with PyInstaller, and produces `dist\installer\Autumn-Setup-4.0.exe`. The complete `dist\Autumn*` directories are also portable bundles; do not copy only their EXE files. The installer is per-user and uninstallable. It does not delete patient/demo data or configure a network service/firewall. Dependencies require Internet during building; installing the resulting EXE does not require Python.

Alternatively, push this project to your repository and run **Actions → Build Windows installer → Run workflow**. Download the `Autumn-Windows-Installer` artifact. No workflow has been run by this development session. Test installation, launch, upload, Word export, DICOM preview and uninstall on a clean Windows machine before distribution. Code-signing needs your department's signing certificate; unsigned builds may trigger SmartScreen. Build commands and the installer have not been validated on Windows here.

## 2. One server, individual browser logins

Use one always-on department-managed computer/server. All records and attachments stay on its local disk; do not share an SQLite file over SMB, OneDrive or a network drive. Do not run several server processes against the same directory. The current small-deployment server uses one Waitress process, threaded requests, serialized write checks and optimistic report versions/status checks. Larger deployments should migrate to a transactional database and review the application before scaling.

The desktop EXE retains the old local demo role switcher; it is NOT the multi-user client. Residents, consultants and receptionists use the shared browser app instead. Retire `mobile_preview.py`/`RUN_MOBILE_PREVIEW.bat` for network use: these original demo files do not implement the new authentication.

Source installation:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server_cli.py user reception1 receptionist
.\.venv\Scripts\python.exe server_cli.py user resident1 resident
.\.venv\Scripts\python.exe server_cli.py user consultant1 consultant
.\.venv\Scripts\python.exe server_cli.py serve --local-http
```

The last command is a loopback-only test, listening at port 8080. For an installed bundle use `Server\AutumnServer.exe` in place of `python server_cli.py`, e.g. `AutumnServer.exe user resident1 resident`. Password prompts do not echo input. Use a different long passphrase (at least 14 characters) for every person; there are no default credentials. Do not send passwords in a shared document. `user NAME ROLE` resets a password/role and revokes that user's sessions; `disable NAME` disables access; `users` lists names/roles/status only. Account management is deliberately restricted to the server administrator's OS session. The admin role registers patients but does not inherit clinical approval permissions.

Default shared data directory: `~/Autumn/server`; supply `--data-dir C:\AutumnData` BEFORE the subcommand to choose another directory. Keep that directory private to the service OS account and administrators. Desktop data defaults to `%LOCALAPPDATA%\Autumn\desktop` on Windows. There is no automatic migration from an existing demo_data folder; preserve it and import/migrate separately after backing up. Do not run old desktop clients against the live server data directory.

Permissions:

| Role | Actions |
|---|---|
| Receptionist | Register visits, attach documents, request AI drafts, export approved reports, record printing/dispatch |
| Resident | View records, edit drafts, upload, request AI drafts, submit for review, DICOM preview |
| Consultant | Resident actions, correct reports under review, return for changes, approve after verification |
| Admin | Register and view; OS administrator manages all accounts using the CLI |

All active clinical users currently see the shared departmental worklist. Fine-grained assignment/access policies are not implemented. Sessions expire after 30 minutes, cookies are HTTP-only/SameSite, mutations require CSRF tokens, failed sign-ins are rate-limited and activity is recorded in the audit table. Failed sign-in source limits use the actual direct peer; when behind a proxy this is a shared proxy limit, so configure additional proxy-level login throttling. Do not blindly trust user-supplied forwarded headers.

## 3. LAN and Internet browser access

For production networking, have IT assign a domain and trusted HTTPS certificate and install a reverse proxy (e.g. Caddy/IIS/nginx) on the server. Start `server_cli.py serve` WITHOUT `--local-http`; secure cookies are on by default. Keep Waitress on loopback. For example, a Caddy site block is:

```text
autumn.your-department-domain.example {
    reverse_proxy 127.0.0.1:8080
}
```

Replace the example domain with one your department controls. The proxy handles TLS/certificate renewal. Staff open that HTTPS domain from their browsers; nothing is installed on their PCs. On a private LAN use your institution's internal DNS and trusted internal certificate. For off-site users, the preferred route is the hospital VPN plus the same HTTPS domain. Restrict proxy access to approved LAN/VPN clients. Do not forward port 8080 or an unencrypted HTTP service to the public Internet. If IT chooses public access, it needs a separate security review, MFA/identity integration, monitoring and hardened deployment; these are not supplied here.

Run the server under a restricted service account using your IT-approved Windows service manager or scheduled startup task. Processes do not survive machine restarts unless you register them. Secure the data directory with NTFS permissions, use full-disk encryption, maintain encrypted backups of the database AND documents, test restoration, and retain session.key securely. Stop the server before file-copy backups or use SQLite's backup API plus a coordinated attachment snapshot. Keep OS and dependencies patched. This prototype is not an assertion of compliance with hospital policy or privacy law.

## 4. DICOM reader and viewer

Desktop: **DICOM explorer → Choose DICOM file**; frame selector appears under the preview. Browser: **DICOM viewer → upload file**, inspect identifiers, frame number and optional window center/width. Supports uncompressed monochrome/color pixels, multiframe preview and coded SR measurement discovery. It applies modality/VOI transforms and MONOCHROME1 inversion. It does not provide calibrated diagnostic display, cine, series synchronization, 3D reconstruction, fusion or validated Xeleris extraction. JPEG/JPEG2000 and other compressed transfers may need tested `pylibjpeg` plugins or conversion on the source PACS. An unsupported codec is reported rather than silently displaying incorrect data.

Browser DICOM uploads are private to the uploading account, stored under `dicom_previews`, and not automatically linked to visits. Verify patient identifiers manually. Admins must establish retention/cleanup; only delete expired preview records/files when no longer in use. Received DICOM files are likewise not automatically matched to a patient visit.

## 5. Connect to a local DICOM network

Ask PACS/medical physics/IT for: PACS host/IP, port, called AE title, supported SOP classes and transfer syntaxes, permission for C-FIND/C-GET/C-STORE, and a local AE title/IP/port for Autumn. AE titles are case sensitive, at most 16 characters. Register Autumn on PACS and restrict firewalls to the two approved endpoints. AE titles are identifiers, not passwords.

Commands below run from the project directory using the virtual-environment Python; on Windows packaged builds replace `python dicom_network.py` with `DICOM\AutumnDICOM.exe`. Example addresses are placeholders to replace with approved settings.

```text
python dicom_network.py --ae AUTUMN echo 10.0.0.20 104 PACS_AE
python dicom_network.py --ae AUTUMN find 10.0.0.20 104 PACS_AE --patient-id FICTIONAL001
python dicom_network.py --ae AUTUMN get 10.0.0.20 104 PACS_AE --study-uid 1.2.REPLACE_WITH_ACTUAL_UID --output C:\AutumnIncoming
python dicom_network.py --ae AUTUMN send 10.0.0.20 104 PACS_AE C:\Demo\image.dcm
python dicom_network.py --ae AUTUMN receive --bind 10.0.0.30 --port 11112 --output C:\AutumnIncoming --allow-ip 10.0.0.20 --allow-ae PACS_AE
```

Use a real numerical StudyInstanceUID returned by `find` for `get`. Test C-ECHO first, then a fictional study. `find` is Study Root C-FIND; `get` uses Study Root C-GET with storage role negotiation, not C-MOVE. Some PACS only support C-MOVE; in that case configure the PACS console to push to Autumn's allowlisted receiver. C-GET negotiates a bounded set of common storage contexts; unsupported SOP classes need explicit integration work. The receiver writes files by SOPInstanceUID without overwriting existing files. Duplicate instance errors are reported to the sender. It does not automatically import or merge a patient. Open received files in the viewer after checking identity. The receiver accepts only configured source IPs/calling AE titles, but these checks do not replace a firewall or encryption.

Typical failures: association refused → check called/calling AE and PACS registration; timeout → routing/firewall/port; query succeeds but transfer fails → storage SOP/transfer syntax or C-GET permissions; no pixel data → may be an SR rather than an image. Consult PACS logs and verify expected file counts.

## 6. DICOM over the Internet

Do NOT expose plain DIMSE ports 104/11112 publicly. These utilities do not implement DICOM TLS or Internet authentication. Have IT establish a site-to-site or client hospital VPN, firewall access to approved peers and route the private PACS addresses through it. Then use the same commands with the VPN-reachable private IPs. An alternative is an institution-managed DICOMweb gateway with HTTPS/OIDC, but DICOMweb integration is not implemented in this release. Browser HTTPS and DICOM DIMSE are separate connections; hosting the browser app does not by itself make PACS reachable.

## 7. Department-funded AI account

Create a NEW department-owned provider organization/project with billing paid by the department. ChatGPT subscriptions and API billing are separate. A personal ChatGPT login does not supply this application's access. This implementation uses OpenAI's vision-capable API; alternative providers require adapter work. Set a project budget/usage alerts, access policy, retention policy and an approved model before use.

On the server only, configure these environment variables using your service manager/secret store:

- `AUTUMN_AI_ENABLED=1`
- `AUTUMN_AI_API_KEY`: department project API key (never put it in source code, browser pages, ZIPs or chat)
- `AUTUMN_AI_MODEL=gpt-4.1-mini` (or an approved compatible vision/chat model)

Restart the server after configuring these values. Require IT/data-governance approval and appropriate agreements before sending real patient records to an external provider. The app remains AI-disabled without the key and explicit enable flag.

Receptionist attaches a photographed report (clear JPG/PNG) or text-based PDF/DOCX/TXT to the visit and explicitly confirms external processing. The app transcribes and proposes a short indication, displaying BOTH extracted text and summary. It does not interpret USG/MRI image pixels or automatically enter findings. Scanned PDF OCR is not implemented; upload its pages as clear photographs. A resident compares the draft with the source, copies reviewed text into Indication and checks verification. Unreadable text, laterality and numerical values need special review. Document text is treated as untrusted data in the AI prompt. External calls have timeouts; errors do not save a draft into the report. Live AI service access has not been tested without department credentials.

## 8. Report logo, address and signatures

Word exports now include:

- All India Institute of Medical Sciences, Bhopal
- Saket Nagar, Pipalia Pende Khan, Bhopal, Madhya Pradesh 462020, India (address supplied by you)
- A spaced reporting-team row: Dr. Shreya / Dr. Anitha, Dr. Suruchi Jain, Dr. Deepa Singh
- Footer: “This report is intended for clinical correlation only and is not valid for medico-legal purposes or use in a court of law.”

The footer wording is proposed, not legally vetted. Obtain institutional review; a disclaimer cannot determine legal admissibility. Printed names are not signatures and do not imply these doctors reviewed or signed a report. Prototype/demo markings remain in place pending clinical validation.

The inline logo was not available as a downloadable file in this session. Place your authorized original PNG at `assets/aiims-bhopal.png` BEFORE building, or set `AUTUMN_LOGO` to its absolute path on the machine exporting reports. The app omits the logo if absent; it does not substitute another institute's logo. Report identity/disclaimer can be overridden with `AUTUMN_ADDRESS` and `AUTUMN_DISCLAIMER`. Custom Word layouts receive the branding as well as the standard layout; check pagination against your approved letterhead.

## Validation

Run `python self_test.py` and `python -m pytest -q` (install pytest for development). Tests cover original Word roundtrip/approval locks, authentication/CSRF/session revocation/rate limits, role restrictions, shared draft/review/approval/export and stale saves, branded Word structure, multiframe DICOM rendering/access and mocked AI response parsing. Local DIMSE and application startup are exercised during development. This is not evidence of connectivity to your PACS, successful Windows installation, live provider access or clinical accuracy. Verify those on the target systems with IT and designated clinical reviewers.
