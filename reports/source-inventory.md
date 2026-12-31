# Source inventory

Generated 2026-12-28 by `scripts/source_inventory.py`.

This is a bounded HTTP landing-page probe, not a claim that every linked file is
accessible, complete or reusable. `reachable` means a page answered without HTTP
error within the probe budget. Exact acquisition results are in `reports/phase1-status.md`
and `edh status`; unresolved entries remain explicit.

| Dataset | Domain | Catalogue route | Probe outcome | HTTP | Verified/candidate page |
|---|---|---|---|---:|---|
| `comune-firenze-controlli-rumore-2013` | cross-domain | verified_headers | reachable | 200 | https://dati.toscana.it/dataset/controlli-del-rumore-per-tipo-di-sorgente-controllata-anno-2013 |
| `comune-firenze-superamenti-rumore-2013` | cross-domain | verified_headers | reachable | 200 | https://dati.toscana.it/dataset/controlli-del-rumore-con-almeno-un-superamento-dei-limiti-per-sorgente-controllata-anno-2013 |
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
| `grins-aqclim-station-registry` | air | verified_headers | reachable | 200 | https://zenodo.org/records/17605148 |
| `grins-aqclim-lau-metadata` | cross-domain | verified_headers | reachable | 200 | https://zenodo.org/records/17605148 |
| `grins-aqclim-2013-2014` | air | verified_headers | reachable | 200 | https://zenodo.org/records/17605148 |
| `grins-aqclim-2015-2016` | air | verified_headers | reachable | 200 | https://zenodo.org/records/17605148 |
| `grins-aqclim-2017-2018` | air | verified_headers | reachable | 200 | https://zenodo.org/records/17605148 |
| `grins-aqclim-2019-2020` | air | verified_headers | reachable | 200 | https://zenodo.org/records/17605148 |
| `grins-aqclim-2021-2022` | air | verified_headers | reachable | 200 | https://zenodo.org/records/17605148 |
| `grins-aqclim-2023` | air | verified_headers | reachable | 200 | https://zenodo.org/records/17605148 |
| `ispra-emissioni-pol-nfr-2026` | air | verified_headers | reachable | 200 | https://emissioni.sina.isprambiente.it/serie-storiche-emissioni-nazionali-inquinanti-atmosferici/ |
| `ispra-emissioni-ghg-crt-2026` | air | verified_headers | reachable | 200 | https://emissioni.sina.isprambiente.it/serie-storiche-delle-emissioni-ghg-in-atmosfera/ |
| `ispra-consumo-suolo-2026-dati-principali` | soil | verified_headers | reachable | 200 | https://www.isprambiente.gov.it/it/attivita/suolo-e-territorio/suolo/il-consumo-di-suolo/i-dati-sul-consumo-di-suolo |
| `ispra-catasto-rifiuti-urbani-comunale-2024` | industrial | verified_headers | reachable | 200 | https://www.catasto-rifiuti.isprambiente.it/index.php?pg=downloadComune |
| `istat-limiti-amministrativi-2026-generalizzati` | cross-domain | verified_headers | reachable | 200 | https://www.istat.it/notizia/confini-delle-unita-amministrative-a-fini-statistici-al-1-gennaio-2018-2/ |
| `efsa-chemical-contaminants-it-2019` | food | verified_headers | reachable | 200 | https://zenodo.org/records/24262120 |
| `efsa-chemical-contaminants-it-2020` | food | verified_headers | reachable | 200 | https://zenodo.org/records/24262120 |
| `efsa-chemical-contaminants-it-2020-rev` | food | verified_headers | reachable | 200 | https://zenodo.org/records/24262120 |
| `efsa-chemical-contaminants-it-2021` | food | verified_headers | reachable | 200 | https://zenodo.org/records/24262120 |
| `efsa-chemical-contaminants-it-2022` | food | verified_headers | reachable | 200 | https://zenodo.org/records/24262120 |
| `efsa-chemical-contaminants-it-2023` | food | verified_headers | reachable | 200 | https://zenodo.org/records/24262120 |
| `efsa-chemical-contaminants-it-2024` | food | verified_headers | reachable | 200 | https://zenodo.org/records/24262120 |
| `efsa-pesticides-it` | food | verified_headers | reachable | 200 | https://zenodo.org/records/20035740 |
| `eea-air-quality` | air | verified_api | reachable | 200 | https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d |
| `eea-waterbase-quality-icm` | water | documented | reachable | 200 | https://www.eea.europa.eu/en/datahub/datahubitem-view/fbf3717c-cd7b-4785-933a-d0cf510542e1 |
| `eea-industrial-reporting` | industrial | documented | reachable | 200 | https://www.eea.europa.eu/en/datahub/datahubitem-view/9405f714-8015-4b5b-a63c-280b82861b3d |
| `ispra-mosaico` | soil | verified_wfs | reachable | 200 | https://mosaicositicontaminati.isprambiente.it/ |
| `wise-drinking-water-legacy-it` | water | documented | http_503 | 503 | https://rod.eionet.europa.eu/obligations/171/deliveries |
| `wise-drinking-water-recast-it` | water | discovered | no_verified_candidate_url |  |  |
| `arpa-toscana-qualita-aria-2025-02` | air | verified_headers | reachable | 200 | https://dati.toscana.it/dataset/dati-qualita-dell-aria-febbraio-2025 |
| `arpa-toscana-qualita-aria-2025-03` | air | verified_headers | reachable | 200 | https://dati.toscana.it/dataset/dati-qualita-dell-aria-marzo-2025 |
| `arpa-toscana-qualita-aria-2025-04` | air | verified_headers | reachable | 200 | https://dati.toscana.it/dataset/dati-qualita-dell-aria-aprile-2025 |
| `arpa-toscana-qualita-aria-2025-05` | air | verified_headers | reachable | 200 | https://dati.toscana.it/dataset/qualita-aria-mese-di-maggio-2025 |
| `arpa-toscana-qualita-aria-2025-06` | air | verified_headers | reachable | 200 | https://dati.toscana.it/dataset/qualita-dell-aria-mese-di-giugno-2025 |
| `arpa-lombardia-acque-potabili-campionamenti` | water | verified_headers | reachable | 200 | https://www.dati.lombardia.it/Sanit-/Qualit-delle-acque-destinate-al-consumo-umano-camp/9sn6-a9kr |
| `arpa-puglia-qualita-aria-2023-01` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-02` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-03` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-04` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-05` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-06` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-07` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-08` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-09` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-10` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-11` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-qualita-aria-2023-12` | air | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 |
| `arpa-puglia-balneazione-classificazione-2024` | water | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/classificazione-delle-acque-di-balneazione-per-la-stagione-balneare-qualita-2024 |
| `arpa-puglia-aree-balneazione` | water | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/aree-balneazione |
| `arpa-puglia-radon` | cross-domain | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/rilevazioni-gas-radon |
| `iss-lago-albano-2018-2019` | water | verified_headers | reachable | 200 | https://www.iss.it/-/corpi-acqua-dolce-open-data-albano-2018-2019 |
| `iss-lago-bolsena-2019` | water | verified_headers | request_failed |  | https://www.iss.it/-/corpi-acqua-dolce-open-data-bolsena-2019 |
| `iss-lago-trasimeno-2019` | water | verified_headers | reachable | 200 | https://www.iss.it/-/corpi-acqua-dolce-open-data-trasimeno-2019 |
| `iss-lago-trasimeno-2020` | water | verified_headers | reachable | 200 | https://www.iss.it/-/corpi-acqua-dolce-open-data-trasimeno-2020 |
| `iss-lago-vico-2005-2019` | water | verified_headers | reachable | 200 | https://www.iss.it/-/corpi-acqua-dolce-open-data-vico-2005-2019 |
| `arpa-puglia-acque-potabili-2023` | water | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-controlli-qualita-acque-destinate-al-consumo-umano |
| `arpa-puglia-acque-potabili-2024` | water | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-controlli-qualita-acque-destinate-al-consumo-umano |
| `arpa-puglia-acque-potabili-2025` | water | verified_headers | reachable | 200 | https://dati.puglia.it/v2/dataset/dati-controlli-qualita-acque-destinate-al-consumo-umano |
| `appa-trento-qualita-aria-last` | air | verified_headers | reachable | 200 | https://dati.trentino.it/dataset/qualita-dell-aria-rilevazioni-delle-stazioni-monitoraggio |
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
| `arpa-fvg-aria-no2` | air | verified_headers | reachable | 200 | https://www.dati.friuliveneziagiulia.it/Ambiente/Aria-Biossido-d-Azoto/ke9b-p6z2 |
| `arpa-fvg-aria-pm10` | air | verified_headers | reachable | 200 | https://www.dati.friuliveneziagiulia.it/Ambiente/Aria-Particelle-Sospese-PM10/qp5k-6pvm |
| `arpa-fvg-acque-balneazione` | water | verified_headers | reachable | 200 | https://www.dati.friuliveneziagiulia.it/Ambiente/Acqua-Acque-di-Balneazione/fpj6-y9vk |
| `arpa-fvg-acque-sotterranee` | water | verified_headers | reachable | 200 | https://www.dati.friuliveneziagiulia.it/Ambiente/Acqua-Acque-di-classificazione-Sotterranee/wthn-aebz |
| `arpa-fvg-acque-superficiali-interne` | water | verified_headers | reachable | 200 | https://www.dati.friuliveneziagiulia.it/Ambiente/Acqua-Acque-di-classificazione-Superficiali-intern/q8d6-8b5n |
| `arpa-fvg-acque-marino-costiere-transizione` | water | verified_headers | reachable | 200 | https://www.dati.friuliveneziagiulia.it/Ambiente/Acqua-Acque-di-classificazione-Superficiali-marino/qcsf-bwk5 |
| `arpa-fvg-acque-sedimenti` | water | verified_headers | reachable | 200 | https://www.dati.friuliveneziagiulia.it/Ambiente/Acqua-Acque-di-classificazione-Sedimenti/f68q-kif9 |
| `fvg-impianti-trattamento-rifiuti-2020` | industrial | verified_headers | reachable | 200 | https://www.dati.friuliveneziagiulia.it/Ambiente/Impianti-attivi-trattamento-rifiuti-2020/q58c-v69s |
| `arpa-lombardia-acque-sotterranee-qualita-2013` | water | verified_headers | reachable | 200 | https://www.dati.lombardia.it/Ambiente/QUALITA-ACQUE-SOTTERRANEE/48pe-a97y |
| `arpa-lombardia-acque-sotterranee-analitico` | water | verified_headers | reachable | 200 | https://www.dati.lombardia.it/Ambiente/Dato-analitico-puntuale-relativo-a-ciascun-punto-d/4fvy-q2d2 |
| `arpa-lombardia-catasto-impianti-rifiuti` | industrial | verified_headers | reachable | 200 | https://www.dati.lombardia.it/Ambiente/Catasto-Georeferenziato-impianti-Rifiuti/epn7-g3jz |
| `istat-popolazione-residente-comuni-2019` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=POS&l=it |
| `istat-popolazione-residente-comuni-2020` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=POS&l=it |
| `istat-popolazione-residente-comuni-2021` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=POS&l=it |
| `istat-popolazione-residente-comuni-2022` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=POS&l=it |
| `istat-popolazione-residente-comuni-2023` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=POS&l=it |
| `istat-popolazione-residente-comuni-2024` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=POS&l=it |
| `istat-popolazione-residente-comuni-2025` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=POS&l=it |
| `istat-popolazione-residente-comuni-2026` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=POS&l=it |
| `istat-bilancio-demografico-comuni-2019` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=P02&l=it |
| `istat-bilancio-demografico-comuni-2020` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=P02&l=it |
| `istat-bilancio-demografico-comuni-2021` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=P02&l=it |
| `istat-bilancio-demografico-comuni-2022` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=P02&l=it |
| `istat-bilancio-demografico-comuni-2023` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=P02&l=it |
| `istat-bilancio-demografico-comuni-2024` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=P02&l=it |
| `istat-bilancio-demografico-comuni-2025` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://demo.istat.it/app/?i=P02&l=it |
| `istat-elenco-comuni-italiani` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://www.istat.it/classificazione/codici-dei-comuni-delle-province-e-delle-regioni/ |
| `istat-variazioni-amministrative-comuni-1991-2025` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://www.istat.it/classificazione/codici-dei-comuni-delle-province-e-delle-regioni/ |
| `istat-bilancio-annuale-demografia-comunale-1991-2025` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://www.istat.it/classificazione/codici-dei-comuni-delle-province-e-delle-regioni/ |
| `anpr-archivio-storico-comuni` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://www.anagrafenazionale.interno.it/area-tecnica/archivio-storico-dei-comuni/ |
| `ispra-catasto-rifiuti-urbani-comunale-2023` | industrial | verified_headers | not_probed_acquisition_sprint |  | https://www.catasto-rifiuti.isprambiente.it/index.php?pg=downloadComune |
| `ispra-catasto-rifiuti-urbani-comunale-2022` | industrial | verified_headers | not_probed_acquisition_sprint |  | https://www.catasto-rifiuti.isprambiente.it/index.php?pg=downloadComune |
| `ispra-catasto-rifiuti-urbani-comunale-2021` | industrial | verified_headers | not_probed_acquisition_sprint |  | https://www.catasto-rifiuti.isprambiente.it/index.php?pg=downloadComune |
| `ispra-catasto-rifiuti-urbani-comunale-2020` | industrial | verified_headers | not_probed_acquisition_sprint |  | https://www.catasto-rifiuti.isprambiente.it/index.php?pg=downloadComune |
| `arpat-toscana-qualita-aria-oraria-ar-2008` | air | verified_headers | not_probed_acquisition_sprint |  | https://www.arpat.toscana.it/datiemappe/qualita-dellaria-dati-orari |
| `arpat-toscana-qualita-aria-oraria-fi-2008` | air | verified_headers | not_probed_acquisition_sprint |  | https://www.arpat.toscana.it/datiemappe/qualita-dellaria-dati-orari |
| `arpat-toscana-qualita-aria-oraria-ar-2015` | air | verified_headers | not_probed_acquisition_sprint |  | https://www.arpat.toscana.it/datiemappe/qualita-dellaria-dati-orari |
| `arpat-toscana-qualita-aria-oraria-fi-2024` | air | verified_headers | not_probed_acquisition_sprint |  | https://www.arpat.toscana.it/datiemappe/qualita-dellaria-dati-orari |
| `arpa-puglia-meteo-rrqa-andria-2024` | cross-domain | verified_headers | not_probed_acquisition_sprint |  | https://dati.puglia.it/v2/dataset/dati-meteo-rrqa-2024 |
| `eea-air-quality-it-2023-01` | air | verified_api | not_probed_acquisition_sprint |  | https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d |
| `eurostat-hlth-cd-asdr2-italy` | health | verified_api | not_probed_acquisition_sprint |  | https://ec.europa.eu/eurostat/databrowser/view/hlth_cd_asdr2/default/table |
| `eurostat-hlth-cd-asdr2-italy-regions` | health | verified_api | not_probed_acquisition_sprint |  | https://ec.europa.eu/eurostat/databrowser/view/hlth_cd_asdr2/default/table |
| `dpc-covid19-italia-andamento-nazionale` | health | verified_headers | not_probed_acquisition_sprint |  | https://github.com/pcm-dpc/COVID-19 |
| `arpa-veneto-comuni-zonizzazione-acustica-2024` | industrial | verified_headers | not_probed_acquisition_sprint |  | https://www.arpa.veneto.it/dati-ambientali/open-data/agenti-fisici/comuni-con-piano-di-classificazione-acustica-approvato |
| `appa-trento-radioattivita-gamma-ambientale` | air | verified_api | not_probed_acquisition_sprint |  | https://dati.trentino.it/dataset/radioattivita-nellaria-rateo-di-dose-gamma-ambientale |
| `regione-liguria-amianto-dm101-siti-2023` | industrial | verified_wfs | not_probed_acquisition_sprint |  | https://dati.regione.liguria.it/dataset/ds-275 |
| `eea-wise-wfd-2022-it-status-recovered` | water | documented | not_probed_acquisition_sprint |  | https://water.discomap.eea.europa.eu/arcgis/rest/services/WISE_WFD/WFD2022_SurfaceWaterBody_WM/MapServer/2 |
## Outcome counts

- `http_403`: 1
- `http_404`: 4
- `http_429`: 2
- `http_502`: 3
- `http_503`: 1
- `no_verified_candidate_url`: 3
- `not_probed_acquisition_sprint`: 36 (added 2026-12-31; see stream reports/acquisition evidence)
- `reachable`: 108
- `request_failed`: 5
