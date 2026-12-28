# Italian regional environmental coverage matrix

Generated 2026-12-28 by `scripts/regional_matrix.py`.
This is a coverage/status matrix, not a claim of complete regional source
availability. National-only cells are explicitly distinguished from
acquired regional sources.

## Domain status by region / autonomous province

| Entity | Portal probe | air_quality | rivers_lakes | groundwater | drinking_water | soil_contamination | industrial_emissions | wastewater | pfas | pesticides | contaminated_sites |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Lombardia | 200 | national_source_only | acquired_historical_measurements | acquired_measurements | acquired_measurements | national_source_only | acquired_facility_register | not_assessed | not_assessed | not_assessed | national_source_only |
| Piemonte | 200 | national_source_only | verified_endpoint_license_unresolved | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Veneto | 200 | national_source_only | acquired_classification_and_measurements | acquired_classification | blocked_or_unverified_national | national_source_only | blocked_national_source | acquired_wastewater_register | acquired_measurements | acquired_measurements | national_source_only |
| Trentino-Alto Adige/Südtirol | 200 | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Friuli-Venezia Giulia | 200 | acquired_measurements | acquired_measurements | acquired_measurements | blocked_or_unverified_national | national_source_only | acquired_facility_register | not_assessed | not_assessed | not_assessed | national_source_only |
| Liguria | request_failed | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Emilia-Romagna | 200 | national_source_only | blocked_source_url_404 | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Toscana | 200 | acquired_measurements | blocked_source_url_404 | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Umbria | 200 | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Lazio | 200 | acquired_station_metadata | acquired_classification | acquired_classification | acquired_measurements | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Marche | request_failed | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Abruzzo | request_failed | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Molise | 200 | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Campania | 200 | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Puglia | request_failed | acquired_measurements | lead_only | not_assessed | acquired_measurements | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Basilicata | 200 | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Calabria | 200 | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Sicilia | request_failed | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Sardegna | 200 | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Valle d'Aosta/Vallée d'Aoste | request_failed | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Bolzano/Bozen | 200 | national_source_only | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |
| Trento | 200 | acquired_measurements | lead_only | not_assessed | blocked_or_unverified_national | national_source_only | blocked_national_source | not_assessed | not_assessed | not_assessed | national_source_only |

## Regional water leads and evidence

| Entity | Agency | Rivers/lakes status | Portal | Ref | Notes |
|---|---|---|---|---|---|
| Lombardia | ARPA Lombardia | acquired_historical_measurements | https://www.dati.lombardia.it | arpa-lombardia-acque-superficiali | Acquired series ends 2016; historical measurements only, no current WFD classification. |
| Piemonte | ARPA Piemonte | verified_endpoint_license_unresolved | https://www.dati.piemonte.it | arpa-piemonte-classificazione-acqua | ArcGIS classification endpoint returns 596 features; explicit licence unresolved; not acquired. |
| Veneto | ARPA Veneto (ARPAV) | acquired_classification_and_measurements | https://www.arpa.veneto.it | arpa-veneto-limeco, arpa-veneto-fiumi-pesticidi, arpa-veneto-laghi-pesticidi | LIMeco indicator plus 2010–2025 river and lake pesticide series; LIMeco is not full ecological status. |
| Trentino-Alto Adige/Südtirol | APPA Trento and APPA Bolzano | lead_only | https://www.appa.tn.it | - | AcquePulite lists two provincial agencies and PDF/CSV reports; not independently verified. |
| Friuli-Venezia Giulia | ARPA FVG | acquired_measurements | https://www.arpa.fvg.it | arpa-fvg-acque-superficiali-interne | Inland surface-water classification monitoring data; plus bathing-water and sediment datasets outside this cell taxonomy. |
| Liguria | ARPAL | lead_only | https://www.arpalge.net | - | AcquePulite reports PDF reports and no structured API; not verified. |
| Emilia-Romagna | ARPAE | blocked_source_url_404 | https://dati.arpae.it | - | Cited dataset URL returns 404; local adapter snapshot absent and stale according to upstream README. |
| Toscana | ARPAT | blocked_source_url_404 | https://dati.toscana.it | - | Four cited basin CSV URLs return 404; update needed before acquisition. |
| Umbria | ARPA Umbria | lead_only | https://www.arpa.umbria.it | - | AcquePulite reports CSV availability; exact endpoint not recorded or verified. |
| Lazio | ARPA Lazio | acquired_classification | https://dati.lazio.it | arpa-lazio-fiumi-2021-2023, arpa-lazio-laghi-2021-2023, arpa-lazio-marino-costieri-2021-2023, arpa-lazio-acque-transizione-2021-2023 | Provisional 2021–2023 WFD river, lake, coastal and transitional classifications. |
| Marche | ARPAM | lead_only | https://www.arpam.marche.it | - | AcquePulite reports CSV data from monitoring section; not verified. |
| Abruzzo | ARTA Abruzzo | lead_only | https://www.arta.abruzzo.it | - | AcquePulite reports PDF reports; not verified. |
| Molise | ARPAM Molise | lead_only | https://www.arpamolise.it | - | AcquePulite reports limited online PDF data; not verified. |
| Campania | ARPAC | lead_only | https://www.arpacampania.it | - | AcquePulite reports some CSV data; not verified. |
| Puglia | ARPA Puglia | lead_only | https://www.arpa.puglia.it | - | AcquePulite reports regional open-data portal; not verified. |
| Basilicata | ARPAB | lead_only | https://www.arpab.it | - | AcquePulite reports PDF reports; not verified. |
| Calabria | ARPACAL | lead_only | https://www.arpacal.it | - | AcquePulite reports limited online data; not verified. |
| Sicilia | ARPA Sicilia | lead_only | https://www.arpa.sicilia.it | - | AcquePulite reports some regional open-data; not verified. |
| Sardegna | ARPAS | lead_only | https://www.sardegnaambiente.it | - | AcquePulite reports Sardegna Ambiente/WMS; not verified. |
| Valle d'Aosta/Vallée d'Aoste | ARPA VdA | lead_only | https://Arpa.Vda.It | - | AcquePulite reports CSV availability; not verified. |
| Bolzano/Bozen | APPA Bolzano | lead_only | https://www.provincia.bz.it/agenzia-ambiente/ | - | Autonomous province checked separately from Trentino-Alto Adige region; not independently verified. |
| Trento | APPA Trento | lead_only | https://www.appa.provincia.tn.it/ | - | Autonomous province checked separately from Trentino-Alto Adige region; not independently verified. |

## Acquired or verified regional sources

| Entity | Domain | Status | Dataset refs | Notes |
|---|---|---|---|---|
| Lombardia | rivers_lakes | acquired_historical_measurements | arpa-lombardia-acque-superficiali | Acquired series ends 2016; historical measurements only, no current WFD classification. |
| Lombardia | groundwater | acquired_measurements | arpa-lombardia-acque-sotterranee-qualita-2013, arpa-lombardia-acque-sotterranee-analitico | Historical 2013 analytical values and long-format groundwater analytical data; not current status. |
| Lombardia | drinking_water | acquired_measurements | arpa-lombardia-acque-potabili-campionamenti | Regional drinking-water control sampling summary (23,648 rows); not raw analytical results for all parameters. |
| Lombardia | industrial_emissions | acquired_facility_register | arpa-lombardia-catasto-impianti-rifiuti | Georeferenced waste-facility register; not emission measurements. |
| Piemonte | rivers_lakes | verified_endpoint_license_unresolved | arpa-piemonte-classificazione-acqua | ArcGIS classification endpoint returns 596 features; explicit licence unresolved; not acquired. |
| Veneto | rivers_lakes | acquired_classification_and_measurements | arpa-veneto-limeco, arpa-veneto-fiumi-pesticidi, arpa-veneto-laghi-pesticidi | LIMeco indicator plus 2010–2025 river and lake pesticide series; LIMeco is not full ecological status. |
| Veneto | groundwater | acquired_classification | arpa-veneto-acque-sotterranee-qualita-chimica-2025 | 2025 chemical-quality release; preserve ARPAV classes and exceedance parameters. |
| Veneto | wastewater | acquired_wastewater_register | arpa-veneto-depuratori-acque-reflue-urbane | January 2024 public treatment-plant register under CC BY 3.0; not treatment performance. |
| Veneto | pfas | acquired_measurements | arpa-veneto-pfas-acque-prelevate | 2013–2026 water-sample PFAS ODS; mixed matrices, compounds, units and qualifiers. |
| Veneto | pesticides | acquired_measurements | arpa-veneto-fiumi-pesticidi, arpa-veneto-laghi-pesticidi | River/lake pesticide series 2010–2025; river file includes 47,151 all-empty rows. |
| Friuli-Venezia Giulia | air_quality | acquired_measurements | arpa-fvg-aria-no2, arpa-fvg-aria-pm10 | NO2 maximum hourly averages and PM10 daily averages; other pollutants not yet acquired. |
| Friuli-Venezia Giulia | rivers_lakes | acquired_measurements | arpa-fvg-acque-superficiali-interne | Inland surface-water classification monitoring data; plus bathing-water and sediment datasets outside this cell taxonomy. |
| Friuli-Venezia Giulia | groundwater | acquired_measurements | arpa-fvg-acque-sotterranee | Groundwater classification monitoring data in long format. |
| Friuli-Venezia Giulia | industrial_emissions | acquired_facility_register | fvg-impianti-trattamento-rifiuti-2020 | 2020 active waste-treatment facility census; not emission measurements. |
| Toscana | air_quality | acquired_measurements | arpa-toscana-qualita-aria-2025-02, arpa-toscana-qualita-aria-2025-03, arpa-toscana-qualita-aria-2025-04, arpa-toscana-qualita-aria-2025-05, arpa-toscana-qualita-aria-2025-06 | Five monthly 2025 air-quality files from dati.toscana.it; ARPAT-hosted water CSVs still resolve to HTTP 404. |
| Lazio | air_quality | acquired_station_metadata | arpa-lazio-rete-monitoraggio-aria-2024 | 54-station registry only; no pollutant concentration time series acquired. |
| Lazio | rivers_lakes | acquired_classification | arpa-lazio-fiumi-2021-2023, arpa-lazio-laghi-2021-2023, arpa-lazio-marino-costieri-2021-2023, arpa-lazio-acque-transizione-2021-2023 | Provisional 2021–2023 WFD river, lake, coastal and transitional classifications. |
| Lazio | groundwater | acquired_classification | arpa-lazio-acque-sotterranee-2021-2023 | Provisional 2021–2023 groundwater chemical status; 209 rows incl. 13 all-null rows, labels include ND. |
| Lazio | drinking_water | acquired_measurements | arpa-lazio-radioattivita-acque-potabili-2024 | 2024 radioactivity in drinking water; Latin-1 profiling fallback and qualifier fields require review. |
| Puglia | air_quality | acquired_measurements | arpa-puglia-qualita-aria-2023-01, arpa-puglia-qualita-aria-2023-02, arpa-puglia-qualita-aria-2023-03, arpa-puglia-qualita-aria-2023-04, arpa-puglia-qualita-aria-2023-05, arpa-puglia-qualita-aria-2023-06, arpa-puglia-qualita-aria-2023-07, arpa-puglia-qualita-aria-2023-08, arpa-puglia-qualita-aria-2023-09, arpa-puglia-qualita-aria-2023-10, arpa-puglia-qualita-aria-2023-11, arpa-puglia-qualita-aria-2023-12 | Twelve monthly 2023 air-quality files; duplicate rows retained and documented. |
| Puglia | drinking_water | acquired_measurements | arpa-puglia-acque-potabili-2023, arpa-puglia-acque-potabili-2024, arpa-puglia-acque-potabili-2025 | 2023 analytical results plus 2024–2025 control/compliance records; other Puglia domains not acquired. |
| Trento | air_quality | acquired_measurements | appa-trento-qualita-aria-last | Rolling latest-bulletin CSV snapshot; not a historical archive. |

## National context cells

- `air_quality`: national bounded EEA E1a extract plus GRINS derived daily statistics 2013–2023; regional measurements include FVG NO2/PM10, Puglia 2023 monthly files, Toscana 2025 monthly files and an APPA Trentino rolling bulletin; Lazio has station metadata only.
- `contaminated_sites` / `soil_contamination`: national ISPRA MOSAICO remediation-procedure layer acquired; procedures are not confirmed contamination and territorial coverage is non-homogeneous.
- `industrial_emissions`: EEA industrial reporting is documented but EEA endpoints returned 403/503; regional sources are waste-facility registers only, not facility emission measurements. ISPRA POL/GHG inventories are national aggregates.
- `drinking_water`: legacy WISE drinking-water endpoint returned 503 and recast Italian reporting is unverified; Puglia 2023–2025 controls, Lombardia control sampling summary and Lazio 2024 radioactivity measurements are acquired; other regions are not assessed.
- `groundwater`, `wastewater`, `pfas`, `pesticides`: only regional sources listed above are acquired; other regions remain not assessed in this pass.
