# WarScope

**Wardriving analytics. Wireless discovery. One dashboard.**

An [Allow Some Deny All](https://allowsomedenyall.com) project by INIT_6.

WarScope is a WiGLE-powered analytics and visualization dashboard designed to turn wireless discovery uploads into meaningful, shareable reports across devices and wardriving sessions.

## Project status

**Active development / pre-release — v0.7.8 development milestone.** A working dashboard is being developed and tested privately. This public repository is the project overview; a public downloadable release has not been confirmed.

## Features in development

- Retrieve authenticated WiGLE upload history with automatic pagination, configurable starting offsets and upload counts, and full-history retrieval.
- Consolidate reported device aliases and upload filenames into user-defined physical devices.
- Filter uploads by date range and device.
- Aggregate new Wi-Fi, Bluetooth and cellular discoveries where supported by the API.
- Compare device contributions and daily discovery totals.
- Generate shareable ASDA-style infographics.
- Export reports as PNG, PDF and CSV.
- Compare sessions, record hardware profiles and export device mapping settings.

## Dashboard concept

The dashboard design uses a dark grid background, mint-green accents, amber daily discovery bars and monospaced statistics.

An example wardriving report from December 4–6, 2026:

| Metric | Example |
| --- | ---: |
| New Wi-Fi networks | 11,268 |
| New Bluetooth + GPS (original report label) | 3,720 |
| New cellular networks | 137 |
| Successful uploads | 39 |

### Device breakdown

| Device | New Wi-Fi | Share |
| --- | ---: | ---: |
| Pixel 4a 5G | 4,407 | 39.1% |
| Raspberry Pi / Kismet | 3,314 | 29.4% |
| Pixel 10 Pro XL | 2,691 | 23.9% |
| Pixel 7a | 856 | 7.6% |

### Daily discoveries

| Local upload date (EST) | New Wi-Fi |
| --- | ---: |
| December 4 | 4,584 |
| December 5 | 3,940 |
| December 6 | 2,744 |

Example route: Bloomington, IN → Lafayette, IN → Chicago, IL → Lafayette, IN → Bloomington, IN.

These are historical example values, not live application output. Upload dates are not necessarily capture dates. Device contributions reflect attributed new discoveries, not controlled measurements of radio sensitivity. The meaning and availability of individual API counters, including Bluetooth and GPS, remain subject to live API validation.

## Architecture and privacy

| Component | Technology |
| --- | --- |
| Backend | Python local HTTP server |
| Frontend | HTML, CSS, JavaScript |
| Data source | WiGLE REST API v2 |
| Credential storage | Python Keyring / OS credential store |
| Settings | Browser-local device mappings and hardware profiles |
| Infographic export | Browser-rendered PNG |

WarScope runs on localhost and uses HTTPS for WiGLE requests. Persistent credentials use the operating system credential store; one-time credentials are also supported. No persistent transaction database is required. Windows, macOS and Linux launch support is part of the development build.

## Development milestones

- **v0.7.6:** Filtered dashboard PNG infographic export.
- **v0.7.7:** Cross-platform credential storage using Python Keyring and a dependency manifest.
- **v0.7.8:** Automatic upload-history pagination, configurable offsets and counts, transaction deduplication and repeated-page protection.

## Roadmap

- [x] Authenticated upload retrieval and dashboard analytics.
- [x] Device consolidation and date/device filters.
- [x] Session comparisons, hardware profiles and report exports.
- [x] Cross-platform credential storage and paginated retrieval in development builds.
- [ ] Validate live WiGLE pagination and reconcile discovery counters.
- [ ] Test native credential backends and browser compatibility.
- [ ] Prepare public release and installation documentation.

GPS route visualization is not part of the current feature scope. Missing API counters are treated as unavailable rather than zero. Full-history retrieval may encounter WiGLE rate limits.

## Related projects

- [WarBronco](https://github.com/INIT6Source/WarBronco) — vehicle-based wardriving platform.
- [Allow Some Deny All](https://allowsomedenyall.com) — research, education and project updates.
- [WiGLE API documentation](https://api.wigle.net/swagger) — upstream API reference.

## Support

Support independent development through [Ko-fi](https://ko-fi.com/allowsomedenyall).

## License

See the repository license if present. Licensing is otherwise pending.

WarScope is an independent project and is not affiliated with or endorsed by WiGLE.

**LIVE FAST. ALWAYS BE WARDRIVING.**
