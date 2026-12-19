# Third-party credits and licence scope

The [MIT licence](LICENSE) covers original WinterSense source code and its accompanying documentation to the extent the project author can license them. Forecasts, place data, dependencies, fonts, icons, development tools and service access keep their own terms.

## Data included in this repository

- [Open-Meteo](https://open-meteo.com/) supplied the forecast and geocoding API responses. The recorded inputs are adapted under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).
- The air-quality snapshots contain modified [Copernicus Atmosphere Monitoring Service Global](https://doi.org/10.24381/04a0b097) information from 2026. Credit also to [CAMS ENSEMBLE](https://confluence.ecmwf.int/spaces/CKB/pages/202173092/CAMS+Regional+European+air+quality+analysis+and+forecast+data+documentation) as requested by Open-Meteo. The Indian forecasts use CAMS Global.
- The city catalogue is adapted from [GeoNames](https://www.geonames.org/) via Open-Meteo. See [data provenance](docs/DATA.md) for collection dates, field changes and transformations. Keep these credits and indicate further changes when redistributing the data.
- The [live API terms](https://open-meteo.com/en/terms) apply separately. Review them before offering a commercial service.

## Software and assets

| Component | Upstream terms |
|---|---|
| React, React DOM, Vite and Prettier | MIT |
| Lucide React | ISC and MIT for applicable icons |
| Manrope variable font via Fontsource | SIL Open Font License 1.1 |
| Pydantic, pytest and Ruff | MIT |
| HTTPX | BSD 3-Clause |
| Boto3, botocore, s3transfer and AWS CRT | Apache-2.0 |

This table highlights the main components. The dependency lists in [the frontend lockfile](frontend/package-lock.json), [backend requirements](backend/requirements.txt), [development requirements](requirements-dev.txt) and [optional cloud requirements](infrastructure/cloud-requirements.txt) identify the packages. Preserve upstream licence and copyright notices with any redistributed builds.

AWS SAM CLI (Apache-2.0), Docker, Playwright, Chromium, cfn-lint and Amazon DynamoDB Local were used for development or testing. They are obtained independently. The demo runs AWS SAM CLI locally. No endorsement is implied.
