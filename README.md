# WarScope v0.7.10

A locally hosted wardriving analytics dashboard by Allow Some Deny All / INIT_6. Compare WiGLE uploads by physical device, reported model or a name you choose.

[Download WarScope for Windows, macOS or Linux](https://github.com/INIT6Source/WarScope/archive/refs/heads/main.zip)

## What changed since v0.7.8

- Compare individual devices or group uploads by model. Choose devices separately for each side of a session comparison.
- Import saved WiGLE JSON offline. Try the [sample uploads](examples/device-comparison.json) to explore the comparison tools.
- Preview matching uploads and save rules to group future imports automatically. Settings backups now include these rules.

To upgrade, stop the old server and extract the full ZIP into a fresh folder. Keep `devices.js` and `vendor/` alongside `server.py`. Back up your settings before switching versions.

## Requirements and installation

- Python 3.9 or newer on Windows, macOS or Linux ([python.org](https://www.python.org/downloads/); on Windows, tick **Add python.exe to PATH** or use the `py` launcher it installs).
- A modern web browser.
- WiGLE API credentials and internet access for synchronization.

Nothing else is installed: there is no `pip install` step and no virtual environment. Python Keyring, its pure-Python dependencies and certifi (root certificates, used only when a Python has none of its own, as python.org's macOS Python doesn't until its "Install Certificates" step) are bundled in `vendor/` (see [vendor/README.md](vendor/README.md)), and everything else is in Python's standard library. Saved credentials go to the macOS Keychain or the Windows Credential Manager.

Download or clone this repository, or extract the v0.7.10 distribution. Keep the project files together, including `vendor/` and `devices.js`. The same folder works on Windows and macOS.

## 1. Start WarScope

1. Close any previous WarScope server windows.
2. On Windows, double-click `START.bat`. On macOS or Linux, open Terminal in the WarScope folder and run `bash start.sh`. Each finds a Python 3.9 or newer (Windows: `py -3`, then `python`, then `python3`; macOS/Linux: `python3`, then `python`) and starts the server.
3. Use the browser tab opened automatically by the server.
4. Verify that the dashboard heading displays **v0.7.10**.

Keep the server window open while using the dashboard; close it (or press Ctrl+C) to stop WarScope. The server binds to 127.0.0.1:8765. If that port is taken or reserved, it uses 127.0.0.1:18765 instead, and says so. To choose a port yourself, set `WARSCOPE_PORT` (for example `set WARSCOPE_PORT=9000` in Command Prompt before `START.bat`, or `WARSCOPE_PORT=9000 bash start.sh`). Device mappings and profiles are stored per address, so they appear only on the port where they were saved. If the browser does not open, copy the full dashboard URL printed in the server window.

On Linux, one-time credentials work without additional packages; persistent storage requires a compatible system keyring backend.

### Try the new comparison offline

1. Open **Import upload data / WiGLE** and choose [examples/device-comparison.json](examples/device-comparison.json). The eight synthetic uploads total **440** new Wi-Fi networks. You do not need a WiGLE account.
2. Choose **Group by → Individual devices**. The two Shurikens have 150 and 90 discoveries, the two JHewitt units have 120 and 60, and two M5Atom uploads share one label with 20.
3. In **Session Comparison**, set both ranges to December 10–11, 2026. Choose the Shuriken ending in `D22B37` for A and the one ending in `C90427` for B. Expect **150** versus **90**, a **40% decrease**.
4. Switch to **Device type**. The two Shurikens now total 240 and the two JHewitt units total 180. The M5Atom group still totals 20.

## 2. Connect to WiGLE

1. Obtain your API Name and API Token from your WiGLE account.
2. Enter both in the dashboard and click **Save credentials** if you want to reuse them.
3. Click **Sync WiGLE dashboard** or **Connect & load dashboard**.
4. If credentials are already saved, leave both fields blank when syncing.

Set the starting upload offset (0 = newest) and upload count (default 500; 0 = all available uploads). WarScope automatically retrieves successive WiGLE API pages, deduplicates transactions and detects repeated pages. Full-history retrieval may encounter API rate limits. No manual JSON import is necessary. **Forget credentials** removes saved credentials. **Load demo** and normalized CSV/JSON import are also available.

## 3. Identify and manage devices

Use **Group by** to change how the same uploads are counted. Switching views clears the device filters and keeps the dates. It does not change saved names or make another API request.

| View | How it groups uploads |
|---|---|
| **Devices & aliases** | Applies your saved names. A unit-specific alias takes priority over a previous model or filename mapping. Unmapped units use their individual codes. |
| **Individual devices** | Shows separate units even after you consolidate them. Matching IDs share a label across uploads. |
| **Device type** | Combines units under the brand and model reported by WiGLE. |

### Where the IDs come from

- **WiFi-Shuriken** uses the ID after the firmware version in `osRelease`, such as `0.2-2BTEST000001`. A trailing version and ID in parentheses on the model also works. A firmware upgrade alone does not change the unit. WarScope hashes the extracted hardware ID using SHA-256 and displays a shortened, uppercase hexadecimal digest rather than the original ID. Consequently, the displayed Shuriken code will not match the hardware ID shown in WiGLE. This is a persistent pseudonymous identifier, not a guarantee of anonymity.
- **JHewitt rev3** uses the part between the date and `__wd3-` in a filename such as `2026-12-10_JWTEST000001__wd3-826.csv`. The date and sequence number can change.
- **Missing IDs** leave uploads grouped by reported name, with the filename as a fallback. For instance, two M5Atom uploads with the same name and no ID cannot tell you how many physical units were used. Reused IDs will group together. WarScope cannot recover metadata WiGLE did not return.

You can reimport a WarScope raw WiGLE JSON export locally. For normalized CSV or JSON, keep the usual `id,date,device,wifi,bluetooth,cellular` fields and include `osRelease` or `uploadName` to enable identification. A regular dashboard CSV contains the selected display labels. Keep the original WiGLE data to regroup later.

### Rename or consolidate

1. Choose **Manage / consolidate devices**. Use **Show device ID** to match a short code to your hardware.
2. Check a single unit or a whole group. Choose an **Existing destination** or enter a **New device name**.
3. Click **Consolidate / rename selected devices**. Switch to **Devices & aliases** to see the change.
4. To undo an assignment, select the entry and click **Restore selected original names**. Any earlier model or filename mapping still applies until you remove that mapping too.

For example, rename two Shurikens to `Driver side` and `Passenger side`, or group several Kismet names under `Raspberry Pi 4B`. Mappings persist in the current browser profile on the same localhost origin. Original transaction IDs and filenames stay intact.

### Group uploads automatically

In Manage devices, enter a substring, wildcard (`*-*-AtomWigler`), or JavaScript regex. Matching is case-insensitive and checks original reported names, types, filenames and unit display labels. Preview matches, select them in bulk, and consolidate manually, or choose a destination and save an automatic rule. Rules apply to future imports without rewriting original uploads. Manual aliases take precedence; conflicting rule targets leave the device unconsolidated. Disable, edit or delete rules to change their effect. Demo rules are temporary. Settings exports use version 2; version 1 backups can still be restored (with no rules).

## 4. Analyze a session

Set the **Start date**, **End date** and **Device** filters. Results refresh automatically without another WiGLE request. Review Device Breakdown and Daily Discoveries, including matching record counts and discovery contributions.

Date coverage is limited to the loaded transactions. Missing Bluetooth or cellular counters are unavailable, not zero. Upload order and overlap can affect contributions; these are not independent measurements of hardware performance.

## 5. Compare sessions

In **Session Comparison**, select a date range for each side. **Use dashboard filter** follows the device selected at the top. Choose a different device for A or B to override that filter. For a side-by-side equipment comparison, use identical dates and select two units or two models. A range overlap notice is expected in that case.

Optionally enter miles and hours to see discoveries per mile and per hour. Empty ranges and missing counts are unavailable. The comparison CSV includes the grouping and the two effective device selections.

## 6. Record hardware and session notes

Under **Hardware Profiles**, select a device and record platform, software, radios/chipset, antennas/bands and configuration notes. Click **Save profile**. Profiles stay attached to saved display names across views. They describe the current configuration.

Under **Session Notes**, enter a report title and notes.

## 7. Export an infographic (PNG)

1. Sync WiGLE or import data (or load demo data).
2. Set the desired start date, end date and device filter.
3. Click **Export infographic (PNG)** in the main toolbar.
4. Save the resulting PNG using your browser's download workflow.

The infographic is rendered locally at 1,200 pixels wide with height adjusted to the content. It includes filtered discovery totals, device contributions in the selected view and daily discoveries. Demo exports are labeled. Credentials, raw uploads, session notes and comparison data are excluded. No external image service or additional Python dependencies are required. Browser image rendering still requires runtime verification.

## 8. Export and back up

- **Export CSV**: dashboard data with labels from the selected view.
- **Export comparison CSV**: session comparison.
- **Export report (text)**: text report.
- **Print / PDF**: browser print dialog.
- **Export settings**: device mappings and hardware profiles only.
- **Restore settings**: replaces mappings and profiles from a backup.
- **Export raw JSON (optional)**: WiGLE response for troubleshooting; may contain private account data.

WarScope shows a short code in place of each recognized ID. Treat those codes as persistent labels. The raw JSON can contain full IDs, filenames and private account information. Before sharing a report or settings backup, check custom names, earlier filename mappings and notes for sensitive details.

Back up settings before switching browser profiles or clearing site data. Credentials and transactions are not included in settings exports.

## Troubleshooting stale interfaces

Starting with v0.7.5, WarScope generates a unique versioned dashboard URL on each launch, includes a build fingerprint, disables HTTP caching and checks the server version. It opens the browser only after successfully binding the server port.

Always launch via START.bat or start.sh rather than an old bookmark or by opening index.html directly. If an older interface appears, close old server windows, restart and use the newly printed URL. Try a hard refresh or another browser profile if necessary. Back up settings first where possible.

## Security and limitations

Saved credentials use Python Keyring and the operating system credential store. Both API name and token are stored under service `WarScope.WiGLE`, account `credentials`. Existing DPAPI credentials must be re-entered; remove the legacy credential file manually after migration. Linux may require a configured and unlocked keyring. One-time credentials remain supported. WiGLE requests use HTTPS Basic authentication. The local server validates Host and POST Origin, disables automatic proxy discovery and supplies security headers. Inline scripts and styles are permitted by its CSP. Never commit credentials, settings containing private information, or raw account data.

WiGLE remains the source of truth; no persistent transaction database is maintained. Field mapping uses discovered, btDiscovered, genDiscovered, transid, firstTime (lastupdt fallback), and brand/model, fileName and osRelease for device identification. Date semantics, cellular interpretation and status values remain provisional; records are not filtered by status.

The current interface still includes a legacy round-trip route/waypoints section; it is not GPS-derived routing and is slated for removal. Live discovery count reconciliation, native keyring and live pagination testing and comprehensive cross-browser testing remain outstanding.

## Revision history

- **v0.7.10** adds pattern matching, bulk selection, automatic consolidation rules and version 2 settings backups. Version 1 backups remain supported.
- **v0.7.9** adds individual device identification, model grouping and independent comparison filters for [WarScope issue #1](https://github.com/INIT6Source/WarScope/issues/1).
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
