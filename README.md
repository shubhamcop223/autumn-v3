# Autumn v4 — development upgrade

Start with [DEPLOYMENT.md](DEPLOYMENT.md) for Windows installer building, shared browser accounts, HTTPS/VPN deployment, AI configuration, branded reports and DICOM network commands.

This is source code, not a prebuilt Windows EXE. Build the installer on Windows with `packaging/build-windows.ps1`, or run the supplied GitHub Actions workflow after saving this project in your repository. No Windows build was executed in this Linux workspace.

The shared browser server is `server_cli.py`; the original local desktop preview is `main.py`. They are separate workflows with separate default data directories. Do not expose the original unauthenticated mobile preview online.

Implemented: individual hashed-password accounts/roles, shared visit/report workflow, stale-edit checks, review/approval/export permissions, opt-in AI vision transcription and indication drafts, multiframe DICOM image previews, DIMSE network utilities and branded Word headers/signatory-name rows/footer.

Pending: original logo file; Windows build/install validation; department-owned AI API account and live validation; IT-managed HTTPS/VPN and PACS settings; institutional/clinical review before real patient use.

Validation in the Linux workspace: seven pytest tests passed; original self_test.py passed; desktop constructed all nine pages offscreen; live Waitress health/authentication-page checks passed. DICOM tests used local synthetic peers; AI tests used a mock provider. These results do not establish clinical validity.
