# Source inventory

Generated 2026-12-26 by `scripts/source_inventory.py`.

This is a bounded HTTP landing-page probe, not a claim that every linked file is
accessible, complete or reusable. `reachable` means a page answered without HTTP
error within the probe budget. Exact acquisition results are in `reports/phase1-status.md`
and `edh status`; unresolved entries remain explicit.

| Dataset | Domain | Catalogue route | Probe outcome | HTTP | Verified/candidate page |
|---|---|---|---|---:|---|
| `eea-air-quality-portal` | air | discovered | reachable | 200 | https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d |
| `eea-waterbase-emissions` | water | discovered | no_verified_candidate_url |  |  |
| `wise-wfd` | water | discovered | http_502 | 502 | https://water.europa.eu/freshwater/europe-freshwater/water-framework-directive |
| `wise-bathing-water` | water | discovered | http_502 | 502 | https://water.europa.eu/freshwater/europe-freshwater/bathing-water-directive |
| `eea-urban-wastewater` | water | discovered | http_502 | 502 | https://water.europa.eu/freshwater/europe-freshwater/urban-waste-water-treatment-directive |
| `eea-contaminated-sites` | soil | discovered | http_404 | 404 | https://www.eea.europa.eu/en/topics/in-depth/contaminated-sites |
| `ispra-sintai` | water | discovered | reachable | 200 | https://www.sintai.isprambiente.it/ |
| `ispra-sin` | soil | discovered | reachable | 200 | https://www.isprambiente.gov.it/it/attivita/suolo-e-territorio/siti-contaminati |
| `ispra-atmospheric-inventory` | air | discovered | request_failed |  | https://www.sinanet.isprambiente.it/it/sia-ispra/inventaria |
| `ispra-environmental-indicators` | cross-domain | discovered | request_failed |  | https://annuario.isprambiente.it/ |
| `ispra-waste-registry` | soil | discovered | reachable | 200 | https://www.catasto-rifiuti.isprambiente.it/ |
| `snpa-soil-consumption` | soil | discovered | reachable | 200 | https://www.snpambiente.it/ |
| `ispra-land-cover` | soil | discovered | http_404 | 404 | https://www.isprambiente.gov.it/it/attivita/cartografia-e-informazione-geografica |
| `ispra-pesticides-in-water` | water | discovered | reachable | 200 | https://www.isprambiente.gov.it/it/attivita/acqua |
| `ispra-pfas` | water | discovered | no_verified_candidate_url |  |  |
| `ispra-national-environmental-information` | cross-domain | discovered | request_failed |  | https://www.sinanet.isprambiente.it/ |
| `ispra-geographic-services` | cross-domain | discovered | reachable | 200 | https://catalogosgi.isprambiente.it/geoportal2/catalog/main/home.page |
| `cams-european-air-quality-reanalyses` | air | discovered | http_404 | 404 | https://ads.atmosphere.copernicus.eu/datasets/cams-european-air-quality-reanalyses?tab=overview |
| `cams-european-air-quality-forecasts` | air | discovered | http_404 | 404 | https://ads.atmosphere.copernicus.eu/datasets/cams-european-air-quality-forecasts?tab=overview |
| `sentinel-5p-atmosphere` | air | discovered | reachable | 200 | https://dataspace.copernicus.eu/data-collections/copernicus-sentinel-missions/sentinel-5p |
| `copernicus-corine` | soil | discovered | reachable | 200 | https://land.copernicus.eu/en/products/corine-land-cover |
| `copernicus-urban-atlas` | soil | discovered | reachable | 200 | https://land.copernicus.eu/en/products/urban-atlas |
| `copernicus-high-resolution-layers` | soil | discovered | reachable | 200 | https://land.copernicus.eu/en/products/high-resolution-layer-imperviousness |
| `copernicus-imperviousness` | soil | discovered | reachable | 200 | https://land.copernicus.eu/en/products/high-resolution-layer-imperviousness |
| `jrc-lucas-soil` | soil | discovered | reachable | 200 | https://joint-research-centre.ec.europa.eu/temporary-unavailability-services_en |
| `jrc-lucas-topsoil` | soil | discovered | reachable | 200 | https://joint-research-centre.ec.europa.eu/temporary-unavailability-services_en |
| `jrc-esdac` | soil | discovered | reachable | 200 | https://joint-research-centre.ec.europa.eu/temporary-unavailability-services_en |
| `jrc-heavy-metals-soil` | soil | discovered | reachable | 200 | https://joint-research-centre.ec.europa.eu/temporary-unavailability-services_en |
| `ec-nitrate-vulnerable-zones` | cross-domain | discovered | reachable | 200 | https://environment.ec.europa.eu/topics/water/nitrates_en |
| `efsa-pesticides-eu` | food | discovered | reachable | 200 | https://zenodo.org/communities/efsa-kj/records |
| `efsa-chemical-contaminants` | food | discovered | http_429 | 429 | https://www.efsa.europa.eu/en/data/data-standards |
| `efsa-heavy-metals` | food | discovered | http_429 | 429 | https://www.efsa.europa.eu/en/data/data-standards |
| `iss-antea` | water | discovered | reachable | 200 | https://www.iss.it/ |
| `health-drinking-water` | water | discovered | reachable | 200 | https://www.salute.gov.it/portale/acquaDestinataConsumoUmano/homeAcquaDestinataConsumoUmano.jsp |
| `health-bathing-water` | water | discovered | reachable | 200 | https://www.salute.gov.it/portale/acqua/homeAcqua.jsp |
| `health-recalls` | food | discovered | reachable | 200 | https://www.salute.gov.it/portale/controlli/homeControlli.jsp |
| `grins-aqclim` | air | discovered | reachable | 200 | https://www.snpambiente.it/ |
| `openaq-observations` | air | discovered | reachable | 200 | https://openaq.org/ |
| `inemar-emissions` | air | discovered | request_failed |  | https://www.inemar.eu/ |
| `istat-boundaries` | cross-domain | discovered | reachable | 200 | https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2/ |
| `official-hydrography` | water | discovered | http_403 | 403 | https://sgi.isprambiente.it/ |
| `eea-air-quality-it-2024-01` | air | verified_api | reachable | 200 | https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d |
| `arpa-veneto-limeco` | water | verified_headers | reachable | 200 | https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/corsi-dacqua/limeco-livello-di-inquinamento-espresso-dai-macrodescrittori-per-lo-stato-ecologico-dei-corsi-dacqua |
| `arpa-lazio-fiumi-2021-2023` | water | verified_headers | reachable | 200 | https://dati.lazio.it/dataset/stato-ecologico-e-stato-chimico-dei-corpi-idrici-di-acque-fluviali |
| `arpa-lombardia-acque-superficiali` | water | verified_api | reachable | 200 | https://www.dati.lombardia.it/Ambiente/Dato-analitico-puntuale-relativo-a-ciascun-punto-d/ixjj-e763 |
| `arpa-piemonte-classificazione-acqua` | water | documented | reachable | 200 | https://webgis.arpa.piemonte.it/ags/rest/services/acqua/Classificazione_ambientale_CI_PdGPO/MapServer/2 |
| `efsa-pesticides-it` | food | verified_headers | reachable | 200 | https://zenodo.org/records/20035740 |
| `eea-air-quality` | air | verified_api | reachable | 200 | https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d |
| `eea-waterbase-quality-icm` | water | documented | reachable | 200 | https://www.eea.europa.eu/en/datahub/datahubitem-view/fbf3717c-cd7b-4785-933a-d0cf510542e1 |
| `eea-industrial-reporting` | industrial | documented | reachable | 200 | https://www.eea.europa.eu/en/datahub/datahubitem-view/9405f714-8015-4b5b-a63c-280b82861b3d |
| `ispra-mosaico` | soil | verified_wfs | reachable | 200 | https://mosaicositicontaminati.isprambiente.it/ |
| `wise-drinking-water-legacy-it` | water | documented | http_503 | 503 | https://rod.eionet.europa.eu/obligations/171/deliveries |
| `wise-drinking-water-recast-it` | water | discovered | no_verified_candidate_url |  |  |
| `arpa-veneto-fiumi-pesticidi` | water | verified_headers | reachable | 200 | https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/corsi-dacqua/fiumi-concentrazione-di-pesticidi |
| `arpa-veneto-laghi-pesticidi` | water | verified_headers | reachable | 200 | https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/laghi/laghi-concentrazione-di-pesticidi |
| `arpa-veneto-acque-sotterranee-qualita-chimica-2025` | water | verified_headers | reachable | 200 | https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/acque-sotterranee/acque-sotterranee-qualita-chimica |
| `arpa-veneto-pfas-acque-prelevate` | water | verified_headers | reachable | 200 | https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/concentrazione-di-sostanze-perfluoroalchiliche-pfas-nelle-acque-prelevate-da-arpav |
| `arpa-veneto-depuratori-acque-reflue-urbane` | water | verified_headers | reachable | 200 | https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/elenco-depuratori-pubblici |
| `arpa-lazio-rete-monitoraggio-aria-2024` | air | verified_headers | reachable | 200 | https://dati.lazio.it/dataset/rete-di-monitoraggio-della-qualita-dell-aria |
| `arpa-lazio-laghi-2021-2023` | water | verified_headers | reachable | 200 | https://dati.lazio.it/dataset/stato-ecologico-e-stato-chimico-dei-corpi-idrici-lacustri |
| `arpa-lazio-marino-costieri-2021-2023` | water | verified_headers | reachable | 200 | https://dati.lazio.it/dataset/stato-ecologico-e-stato-chimico-dei-corpi-idrici-marino-costieri |
| `arpa-lazio-acque-transizione-2021-2023` | water | verified_headers | reachable | 200 | https://dati.lazio.it/dataset/stato-ecologico-e-stato-chimico-dei-corpi-idrici-delle-acque-di-transizione |
| `arpa-lazio-radioattivita-acque-potabili-2024` | water | verified_headers | reachable | 200 | https://dati.lazio.it/dataset/radioattivita-acque-potabili |
| `arpa-lazio-acque-sotterranee-2021-2023` | water | verified_headers | reachable | 200 | https://dati.lazio.it/dataset/stato-chimico-acque-sotterranee |

## Outcome counts

- `http_403`: 1
- `http_404`: 4
- `http_429`: 2
- `http_502`: 3
- `http_503`: 1
- `no_verified_candidate_url`: 3
- `reachable`: 46
- `request_failed`: 4
