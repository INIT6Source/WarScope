# WarScope

**Wardriving analytics. Wireless discovery. One dashboard.**

An [Allow Some Deny All](https://allowsomedenyall.com) project by INIT_6.

WarScope is a proposed WiGLE-powered analytics and visualization dashboard designed to turn wireless discovery uploads into meaningful, shareable reports across devices and wardriving sessions.

## Project status

**Planning / pre-alpha.** The features and architecture below are planned, not implemented. Installation instructions will be added when a working release is available.

## Goals

- Retrieve authenticated WiGLE upload history.
- Map upload filenames to user-defined devices.
- Filter uploads by date range and device.
- Aggregate new Wi-Fi, Bluetooth and cellular discoveries where supported by the API.
- Compare device contributions and daily discovery totals.
- Generate shareable ASDA-style infographics.
- Export reports as PNG, PDF and CSV.
- Support optional route visualization using separately supplied GPS tracks or manually entered waypoints.

## Dashboard concept

The interface will use a dark grid background, mint-green accents, amber daily discovery bars and monospaced statistics.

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

These are historical example values, not live application output. Upload dates are not necessarily capture dates. Device contributions reflect attributed new discoveries, not controlled measurements of radio sensitivity. The meaning and availability of individual API counters, including Bluetooth and GPS, must be validated before implementation.

## Proposed architecture

| Component | Technology |
| --- | --- |
| Backend | Python / FastAPI |
| Frontend | HTML, CSS, JavaScript |
| Data source | WiGLE REST API v2 |
| Analytics | Pandas |
| Charts | Chart.js |
| Mapping | Leaflet / OpenStreetMap |
| Local storage | SQLite |
| Deployment | Docker |

WiGLE credentials will remain server-side, supplied through environment variables or local configuration excluded from version control. The application should respect API rate limits, handle pagination, avoid double-counting uploads and expose timezone and date semantics clearly. Route data will not be inferred from upload counts.

## Development roadmap

- [ ] Validate WiGLE API endpoints, authentication and available upload statistics.
- [ ] Implement upload retrieval, pagination and caching.
- [ ] Implement persistent device mappings.
- [ ] Add date range and device filters.
- [ ] Build analytics and dashboard views.
- [ ] Add infographic generation and report exports.
- [ ] Add optional GPS route visualization.
- [ ] Add tests, Docker packaging and installation documentation.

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
