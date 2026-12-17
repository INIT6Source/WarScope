# WarScope v0.7.8

**Wardriving analytics. Wireless discovery. One dashboard.**

A locally hosted wardriving analytics dashboard by Allow Some Deny All / INIT_6. Analyze WiGLE upload history, consolidate device identities and compare collection sessions.

## Release status

v0.7.8 is the current public release. Native keyring and live pagination testing remain outstanding.

## What's new in v0.7.9 (development preview)

The [development repository](https://github.com/INIT6Source/WarScope-Development) includes new multi-device comparison functionality addressing [issue #1](https://github.com/INIT6Source/WarScope/issues/1).

- Distinguish individual WiFi Shuriken units using firmware suffixes and JHewitt rev3 units using upload filenames.
- Switch between consolidated aliases, reported models and individual physical units identified from upload metadata.
- Compare two independently selected devices or models using separate A/B filters and date ranges.
- Compare devices over identical dates to evaluate their discovery contributions during the same session.
- Import WiGLE JSON offline for analysis without a live API request.
- Use synthetic examples and regression tests included in the development repository.

Device identification depends on available upload metadata. Generic or ambiguous filenames may prevent reliable separation of physical units. Discovery contributions are not independent measurements of radio performance, and cross-browser testing remains outstanding.

These features are currently in development; the installation and usage instructions below apply to the public v0.7.8 release. See the [development README](https://github.com/INIT6Source/WarScope-Development/blob/main/README.md) for the latest instructions.

## Requirements and installation

- Python 3 on Windows, macOS or Linux.
- Python Keyring (`python -m pip install -r requirements.txt`).
- An available OS credential backend for persistent credential storage.
- A modern web browser.
- WiGLE API credentials and internet access for synchronization.

Download or clone this repository, or extract the v0.7.8 distribution. Keep the project files together.

## 1. Start WarScope

1. Close any previous WarScope server windows.
2. Run START.bat on Windows or `bash start.sh` on macOS/Linux.
3. Use the browser tab opened automatically by the server.
4. Verify that the dashboard heading displays **v0.7.8**.

Keep the server window open while using the dashboard. The server binds to 127.0.0.1:8765. If the browser does not open, copy the full dashboard URL printed in the server window.

## 2. Connect to WiGLE

1. Obtain your API Name and API Token from your WiGLE account.
2. Enter both in the dashboard and click **Save credentials** if you want to reuse them.
3. Click **Sync WiGLE dashboard** or **Connect & load dashboard**.
4. If credentials are already saved, leave both fields blank when syncing.

Set the starting upload offset (0 = newest) and upload count (default 500; 0 = all available uploads). WarScope automatically retrieves successive WiGLE API pages, deduplicates transactions and detects repeated pages. Full-history retrieval may encounter API rate limits. No manual JSON import is necessary. **Forget credentials** removes saved credentials. **Load demo** and normalized CSV/JSON import are also available.

## 3. Consolidate devices

After syncing, click **Manage / consolidate devices** in the toolbar.

1. Select one or more reported device names.
2. Choose an **Existing destination** or enter a **New device name (optional)**. A new name overrides the destination selection.
3. Click **Consolidate / rename selected devices**.
4. To undo mappings, select the relevant reported names and click **Restore selected original names**.

For example, map Kismet Kismet to Raspberry Pi 4B. Multiple reported aliases can be grouped under one physical device when their identity is confirmed. Future uploads with the same reported name inherit the mapping. Existing filename mappings remain fallback mappings. Original transactions and IDs are unchanged.

Mappings are stored in the browser profile on the localhost origin. Identical reported names cannot distinguish separate physical devices.

## 4. Analyze a session

Set the **Start date**, **End date** and **Device** filters. Results refresh automatically without another WiGLE request. Review Device Breakdown and Daily Discoveries, including matching record counts and discovery contributions.

Date coverage is limited to the loaded transactions. Missing Bluetooth or cellular counters are unavailable, not zero. Upload order and overlap can affect contributions; these are not independent measurements of hardware performance.

## 5. Compare sessions

In **Session Comparison**, enter the two date ranges to compare. Optionally supply miles and hours for each session to calculate normalized metrics. Both ranges use the main device filter. Overlapping ranges are flagged. Empty ranges and missing counts are unavailable.

## 6. Record hardware and session notes

Under **Hardware Profiles**, select a device and record platform, software, radios/chipset, antennas/bands and configuration notes. Click **Save profile**. Profiles describe current configurations rather than historical snapshots.

Under **Session Notes**, enter a report title and notes.

## 7. Export an infographic (PNG)

1. Sync WiGLE or import data (or load demo data).
2. Set the desired start date, end date and device filter.
3. Click **Export infographic (PNG)** in the main toolbar.
4. Save the resulting PNG using your browser's download workflow.

The infographic is rendered locally at 1,200 pixels wide with height adjusted to the content. It includes filtered discovery totals, mapped device contributions and daily discoveries. Demo exports are labeled. Credentials, raw uploads, session notes and comparison data are excluded. No external image service or additional Python dependencies are required. Browser image rendering still requires runtime verification.

## 8. Export and back up

- **Export CSV**: dashboard data using mapped device names.
- **Export comparison CSV**: session comparison.
- **Export report (text)**: text report.
- **Print / PDF**: browser print dialog.
- **Export settings**: device mappings and hardware profiles only.
- **Restore settings**: replaces mappings and profiles from a backup.
- **Export raw JSON (optional)**: WiGLE response for troubleshooting; may contain private account data.

Back up settings before switching browser profiles or clearing site data. Credentials and transactions are not included in settings exports.

## Troubleshooting stale interfaces

Starting with v0.7.5, WarScope generates a unique versioned dashboard URL on each launch, includes a build fingerprint, disables HTTP caching and checks the server version. It opens the browser only after successfully binding the server port.

Always launch via START.bat or start.sh rather than an old bookmark or by opening index.html directly. If an older interface appears, close old server windows, restart and use the newly printed URL. Try a hard refresh or another browser profile if necessary. Back up settings first where possible.

## Security and limitations

Saved credentials use Python Keyring and the operating system credential store. Both API name and token are stored under service `WarScope.WiGLE`, account `credentials`. Existing DPAPI credentials must be re-entered; remove the legacy credential file manually after migration. Linux may require a configured and unlocked keyring. One-time credentials remain supported. WiGLE requests use HTTPS Basic authentication. The local server validates Host and POST Origin, disables automatic proxy discovery and supplies security headers. Inline scripts and styles are permitted by its CSP. Never commit credentials, settings containing private information, or raw account data.

WiGLE remains the source of truth; no persistent transaction database is maintained. Field mapping uses discovered, btDiscovered, genDiscovered, transid, firstTime (lastupdt fallback), and brand/model (filename fallback). Date semantics, cellular interpretation and status values remain provisional; records are not filtered by status.

The current interface still includes a legacy round-trip route/waypoints section; it is not GPS-derived routing and is slated for removal. Live discovery count reconciliation, native keyring and live pagination testing and comprehensive cross-browser testing remain outstanding.

## Revision history

- v0.7.9 (development preview): individual device identification, model grouping, independent A/B device filters and offline WiGLE JSON import.

- v0.7.8: automatic WiGLE pagination, configurable offsets and upload counts, full-history retrieval and deduplication.
- v0.7.7: cross-platform Keyring credential storage, dependency manifest and macOS/Linux launcher.

- v0.7.6: local PNG infographic export for the filtered dashboard.
- v0.7.5: cache-resistant startup, build fingerprint and server/interface version checks.
- v0.7.4: visible version and startup improvements.
- v0.7.3: reported device aliases rather than individual upload filenames.
- v0.7.2: automatic filter refresh, device management and analytics improvements.

WarScope is an independent Allow Some Deny All project and is not affiliated with WiGLE.

Support development: https://ko-fi.com/allowsomedenyall

**LIVE FAST. ALWAYS BE WARDRIVING.**
