# EDH — Shortlist di esperti verificata (candidati, non contattati)

> **Stato e limiti.** Data di verifica delle fonti ufficiali pubbliche:
> **2026-12-31**. Questa è una shortlist di **candidati**: **nessuno è stato
> contattato**, non esiste alcuna disponibilità, adesione o endorsement, e non è
> stato promesso né concordato alcun compenso, contratto o rimborso. I contatti
> sono esclusivamente pubblici e verificati. Ogni email/PEC pubblica riportata è
> accompagnata da un URL ufficiale di verifica (profilo o pagina/record del
> publisher) nella colonna di verifica; nessuna email è dedotta o indovinata.
> La verifica è stata limitata da rate limit web e alcune pagine sono state lette
> tramite contenuto ufficiale indicizzato; per alcuni enti l'URL di verifica è una
> pagina istituzionale o di progetto (non una pagina di contatto dedicata) e non
> è stato inventato. Le persone e gli enti sono candidati, non consulenti né
> approvatori. **Nessun parere legale è fornito dagli agenti**: privacy, licenze,
> pubblicazione e metodo restano decisioni umane.
>
> **Regola operativa:** dove versione, scope, campo o licenza possono essere
> documentati dal produttore, chiedere prima il chiarimento al produttore
> (publisher clarification first); l'interpretazione scientifica o legale viene
> dopo. Ogni contatto deve essere approvato dal owner del progetto; gli agenti
> non inviano email/PEC, non contattano nessuno e non registrano approvazioni.
> Le **21 bozze di outreach personalizzate** pronte per la revisione del owner
> sono in `docs/consultation/outreach/` (indice `outreach/README.md`). Il file
> `expert-question-matrix.yaml` mappa gli ID domanda e gli ID `OD-01`…`OD-22`
> ai relativi file `outreach/*.md`; non contiene corpi email generici.

## Come usare la shortlist

1. **Distinguere i ruoli.** Per dataset, metadati e licenze contattare prima
   l'**ufficio istituzionale** del produttore/titolare (organisational office) e
   usare i nominativi solo come alternativa per domande circoscritte alla loro
   unità. Per domande scientifiche o di inquadramento legale, i ricercatori e i
   giuristi accademici sono candidati individuali con contatto pubblico
   verificato. I giuristi **non sono titolari dei dataset** e non sostituiscono
   il parere legale del progetto.
2. **Scegliere il canale.** Email e PEC sono elencate solo se pubblicate
   ufficialmente. Per enti con URP/protocollo, usare il canale indicato dal owner;
   le PEC non vanno usate senza approvazione umana. Non inviare dati grezzi,
   righe, geometrie o campioni non autorizzati: indicare dataset, release,
   campo/DOMANDA e il dossier pertinente.
3. **Chiedere risposte verificabili.** Per ogni ticket: autorità, riferimento
   esatto/versione, ambito effettivo, referente/ruolo, disposizione datata
   (`approved`/`rejected`/`needs_evidence`), definizioni ed esclusioni, incertezza
   e limiti richiesti, casi di test positivi e negativi, usi ammessi ed eventuali
   condizioni che richiedono un altro revisore. Le risposte del produttore non
   autorizzano automaticamente ridistribuzione o interpretazione.
4. **Usare i tier.** **Tier 1** = contatto prioritario, da fare per primo dopo
   approvazione; **Tier 2** = follow-up specialistico dopo il primo riscontro o
   per domanda circoscritta; **Tier 3** = collaborazione futura.
   La numerazione `Q#` (1–22) corrisponde all'ordine di
   `decisions/methodology.yaml` e alla mappa di copertura in fondo.

## Tier 1 — Contatti prioritari

| ID | Contatto e ruolo | Perché contattare / cosa può ragionevolmente rispondere | Q# | Canale preferito | Email/PEC pubblici | Profilo / URL di verifica |
|---|---|---|---|---|---|---|
| C01 | **EEA WISE Freshwater / EEA SDI** — ufficio WISE e SDI | Produttore/gestore europeo WISE; documenta campi/codici WISE WFD 2022, derivazione without-uPBT, v1.7 vs v1.9, hydrography/geopackage, monitoring sites, coverage e dipendenza WISE recuperata. | 5, 9, 22 | Ufficio (email) | `wise@eea.europa.eu`; `sdi@eea.europa.eu` | https://water.europa.eu/freshwater/resources/metadata/wfd-dashboards/surface-waters-chemical-status ; https://sdi.eea.europa.eu/catalogue/srv/api/records/effd82dc-31cb-4bb6-8d8b-572322c124a2 |
| C02 | **EEA Air Quality team / Eionet SDI** — ufficio aria e service desk | Chiarisce filtri summary/download, copertura, semantica di `-9999` e negativi, codici inquinante, unità, validity/verification flag e dipendenza sprint EEA air 2023. | 3, 7, 9 | Ufficio (email) | `sdi@eea.europa.eu`; `ServiceDesk@eea.europa.eu` | https://www.eea.europa.eu/en/datahub/datahubitem-view/778ef9f5-6293-4846-badd-56a29c70880d ; https://sdi.eea.europa.eu/catalogue/datahub/api/records/fe809728-9cec-41c0-a9be-3a8f04600974/formatters/xsl-view?approved=true&language=eng&output=pdf ; https://dd.eionet.europa.eu/vocabulary/aq/pollutant/view |
| C03 | **EFSA Data Collection / IDATA** — ufficio | Chiarisce dizionario SSD2, qualifier VAL/LOQ, campi `resVal`/`resValRec`/`resLOQ`, copertura della distribuzione 2024 vs pagina 2011–2024, sampling frame e licenza MTX. | 1, 2, 9, 22 | Ufficio (email) | `data.collection@efsa.europa.eu` | https://zenodo.org/records/20035740 ; https://www.efsa.europa.eu/en/call/annual-call-continuous-collection-chemical-contaminants-occurrence-data-food-and-feed-2026 |
| C07 | **ISPRA Catasto Nazionale Rifiuti / Centro Nazionale dei rifiuti e dell'economia circolare** — ufficio | Definisce unità di reporting, notazione referral, denominatore percentuale, token mancanti e vintage del CSV comunale 2024. | 15, 16, 21 | Ufficio (email) | `catasto-rifiuti@isprambiente.it` | https://www.catasto-rifiuti.isprambiente.it/index.php?a=1&advice=si&pg= ; https://www.catasto-rifiuti.isprambiente.it/index.php?pg=metodoru |
| C08 | **ISPRA MOSAICO / Dipartimento per il Servizio Geologico d'Italia** — ufficio | Chiarisce classi e stati dei procedimenti, copertura non omogenea, ruoli comunali, date 1970-01-01 e applicabilità del notice ISPRA al layer WFS. | 4, 8, 21 | Ufficio (email) | `mosaico@isprambiente.it` | https://isprambiente.gov.it/it/attivita/suolo-e-territorio/siti-contaminati/anagrafe-dei-siti-da-bonificare ; https://www.dati.gov.it/node/view-dataset/dataset?id=6cb01abf-ffd6-42c5-b8d2-493071bc9e90 |
| C09 | **ISPRA URP / protocollo / affari legali** — canali istituzionali | Canale formale per notice/licenza, accesso agli atti, disclosure e instradamento agli uffici tecnici; non fornisce parere legale al progetto. | 8, 15, 21 | Ufficio (email/PEC secondo indicazione owner) | `urp@isprambiente.it`; `urp.ispra@ispra.legalmail.it`; `protocollo.ispra@ispra.legalmail.it`; `aff_legali.ispra@ispra.legalmail.it` | https://www.isprambiente.gov.it/it/servizi-del-sito/urp ; https://www.isprambiente.gov.it/it/trasparenza-valutazione-e-merito/organizzazione/posta-elettronica-certificata-pec |
| C11 | **ARPA Veneto DRQA / U.O. Qualità delle Acque e tutela della Risorsa Idrica** — ufficio acque | Chiarisce LIMeco, classi WFD/ND/provvisorie, qualifier pesticide/PFAS, unità/matrici, registro depuratori e licenza CC BY 3.0. | 5, 10, 12, 22 | Ufficio (email) | `orac@arpa.veneto.it`; `drqa@arpa.veneto.it` | https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/concentrazione-di-sostanze-perfluoroalchiliche-pfas-nelle-acque-prelevate-da-arpav ; https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/corsi-dacqua/fiumi-concentrazione-di-pesticidi ; https://www.arpa.veneto.it/arpav/contatti |
| C14 | **ARPA Lombardia URP / PEC** — ufficio | Instrada ai referenti e chiarisce campi segno/normalizzazione/limiti del dataset 2016, duplicati Socrata e serie storiche; nessun contatto dedicato acque verificato. | 6, 13 | Ufficio (email/PEC) | `urp@arpalombardia.it`; `arpa@pec.regione.lombardia.it`; tel. `02696661` | https://www.arpalombardia.it/contatti/contatti-e-sedi/ ; https://www.dati.lombardia.it/Ambiente/Dato-analitico-puntuale-relativo-a-ciascun-punto-d/ixjj-e763 |
| C16 | **ARPA FVG URP / PEC** — ufficio | Chiarisce duplicati Socrata, formato lungo e ambito dei dati ambientali; instrada ai referenti acqua/aria. | 13 | Ufficio (email/PEC) | `urp@arpa.fvg.it`; `arpa@certregione.fvg.it` | https://arpa.fvg.it/contatti/sedi-e-contatti |
| C19 | **ARPA Lazio — Dipartimento Stato dell'Ambiente / Servizio Qualità dell'Aria e Monitoraggio Agenti Fisici / Unità Centro Regionale Qualità Aria** — ufficio | Chiarisce registro 54 stazioni e copertura attiva 2024, campi radioattività (MAR, incertezza, disuguaglianze, contesto), privacy e precisione geografica. | 5, 11, 21 | Ufficio tramite contatti CKAN pubblicati | `giada.marchegiani@arpalazio.gov.it`; `giorgio.evangelisti@arpalazio.gov.it` | https://dati.lazio.it/dataset/rete-di-monitoraggio-della-qualita-dell-aria ; https://dati.lazio.it/dataset/radioattivita-acque-potabili ; https://www.arpalazio.it/ambiente/aria/sistema-di-monitoraggio |
| C20 | **ARPA Puglia UOS Sistemi Informativi / Direzione Scientifica Centro Regionale Aria** — ufficio | Spiega duplicati degli export aria 2023, chiave stabile, unità/statistica temporale e formato; instrada al Centro Regionale Mare. | 13, 14, 20 | Ufficio (email) | `sistemi.informativi@arpa.puglia.it`; `info@arpa.puglia.it`; tel. `080 5460355` | https://dati.puglia.it/v2/dataset/dati-qualita-aria-2023 ; https://dati.puglia.it/ckan/dataset/0d7d9f2a-2621-491d-a1b7-8019590f94d1/resource/ec0dec7c-3164-4d04-862d-002a1cdc806d/download/linea-guida-interoperabilita-arpap-api-qualitaaria-ita.pdf ; https://arpapuglia.portaleamministrazionetrasparente.it/pagina65_telefono-e-posta-elettronica.html |
| C21 | **ARPA Puglia Centro Regionale Mare** — ufficio | Chiarisce stagione, finestra di valutazione, data di pubblicazione, versione geometria e ID area non abbinato per la balneazione. | 20 | Ufficio (email) | `crm@arpa.puglia.it` | https://dati.puglia.it/v2/dataset/aree-balneazione ; https://arpapuglia.portaleamministrazionetrasparente.it/pagina65_telefono-e-posta-elettronica.html |
| C22 | **Regione Puglia — open data / acqua e salute** — ufficio | Titolare/gestore del portale e dei dati acqua/salute: chiarisce metadati, date, versione, ambito e vincoli di pubblicazione/privacy. | 20, 21 | Ufficio (email) | `opendata@regione.puglia.it`; `acquaesalute@regione.puglia.it` | https://dati.puglia.it/v2/dataset/classificazione-delle-acque-di-balneazione-per-la-stagione-balneare-qualita-2024/risorsa/20b0381b-7356-4fd3-b369-e5a659dd56bb ; https://dati.puglia.it/v2/dataset/dati-controlli-qualita-acque-destinate-al-consumo-umano |
| C23 | **GRINS / Fondazione GRINS Spoke 0 WP0.2** — ufficio | Ufficio del prodotto GRINS AQCLIM: chiarisce release, variabili AQ/CL, unità, convenzioni temporali, token non-valore, flag di imputazione, LAU e storia stazioni. | 17, 18, 21 | Ufficio (email) | `info@grins.it` | https://grins.it/spoke/spoke-0/wp-02 ; https://zenodo.org/records/17605148 |
| C24 | **Alessandro Fassò** — professore ordinario, Economia, Università di Bergamo; GRINS WP0.2/AQCLIM project manager | Referente scientifico/statistico per GRINS, statistica ambientale, supporto variabili, incertezza, duplicati e trattamento di dati censurati. | 1, 3, 6, 10, 13, 17, 18 | Individuale (email) | `alessandro.fasso@unibg.it` | https://www.unibg.it/ugov/person/3901 ; https://aisberg.unibg.it/cris/rp/rp00967 |
| C25 | **Alessandro Fusta Moro** — Dipartimento di Ingegneria e Scienze Applicate, Università di Bergamo; primo autore e corresponding author del data descriptor GRINS AQCLIM (DOI 10.1038/s41597-026-07712-3); ruolo di data manager da confermare | Referente tecnico GRINS AQCLIM per metadati, struttura, variabili e documentazione della release. | 17, 18 | Individuale (email) | `alessandro.fustamoro@unibg.it` | https://www.nature.com/articles/s41597-026-07712-3 ; https://grins.it/newsroom/workshop-grins-i-dati-ambientali-nellecosistema-digitale-amelia |
| C26 | **ISTAT SITUAS / contatto metadati geoportale** — ufficio | Autorità statistica per confini, codici e vintage; chiarisce data di riferimento, split/merge, relazioni ammesse, ricostruzione codici e limiti dei crosswalk. | 9, 15, 16, 18 | Ufficio (email); portale SITUAS | `geoportal.note@istat.it` | https://situas.istat.it/web/ ; https://www.istat.it/classificazione/codici-dei-comuni-delle-province-e-delle-regioni/ ; https://geodati.gov.it/geoportale/visualizzazione-metadati/scheda-metadati?metadataid=istat%3A000021%3A20230411%3A123418 |
| C30 | **ARPA Piemonte** — URP, PEC e Geoportale | Chiarisce licenza e metadati dei servizi ArcGIS di classificazione acque, incluso il conflitto CC BY 4.0 vs CC BY-SA 4.0; ambito e periodo del layer. | 5, 8, 21 | Ufficio (email/PEC) | `urp@arpa.piemonte.it`; `protocollo@pec.arpa.piemonte.it`; `webgis@arpa.piemonte.it` | https://www.arpa.piemonte.it/note-legali ; https://arpa.piemonte.gov.it/arpa-comunica ; https://webgis.arpa.piemonte.it/w-metadoc/_Licenze/licenzaCCBY4.0_Geoportale_Arpa_Piemonte.pdf |
| C31 | **Regione Piemonte — IGR/Geoportale** — ufficio | Titolare regionale per metadati, proprietà e licenza del dataset di classificazione acque; raccordo con ARPA Piemonte. | 5, 8, 21 | Ufficio (email) | `info-geoportale@regione.piemonte.it`; `tutela.acque@regione.piemonte.it`; `urp@regione.piemonte.it` | https://igr.piemonte.it/copyright_crediti |
| C38 | **Stefano Polesello** — ricercatore senior, chimica analitica, CNR-IRSA Brugherio | Specialista PFAS/pesticidi/EQS e LC-MS/MS; chiarisce qualifier, `< LOQ`, `<10`, `(-)`, unità, somme e comparabilità; identità vs comparabilità. | 5, 6, 9, 10, 22 | Individuale (email), in coppia con C39 per PFAS | `polesello@irsa.cnr.it` | https://www.cnr.it/en/research-projects/project/26281/life-phoenix-dta-ad-301 ; http://www-old.irsa.cnr.it/ShPerso_en.php?id=57 ; https://www.irsa.cnr.it/2024/11/05/stefano-polesello-protagonista-della-serie-podcast-ehi-erica-parliamo-di-pfas/ |
| C39 | **Sara M. Valsecchi** — ricercatrice senior, CNR-IRSA Brugherio | Specialista PFAS (analisi, occorrenza, EQS); chiarisce qualifier, unità, matrici, censoring e comparabilità. | 6, 10, 22 | Individuale (email), in coppia con C38 | `valsecchi@irsa.cnr.it` | http://www-old.irsa.cnr.it/index.php/ita/component/k2/item/99-personale-sede-di-brugherio |

**Note sui Tier 1.** Per EEA, i nominativi Fernanda Néry e Jorgen Olsen sono
autori/updater di documenti EEA ma non hanno email personale verificata; route
via ufficio C01. Ragnhildur G Finnbjörnsdóttir è referente metadati aria senza
email personale verificata; route via ufficio C02. Per ISTAT, Tiziana Clary
(SITUAS) non ha email personale verificata: route via ufficio C26. Per CNR-IRSA,
C38 e C39 sono una coppia scientifica Tier 1: contattare C39 per PFAS e C38 per
pesticidi/EQS/qualifier, oppure entrambi nella stessa richiesta scoped.

## Tier 2 — Follow-up specialistico

| ID | Contatto e ruolo | Perché contattare / cosa può ragionevolmente rispondere | Q# | Canale preferito | Email/PEC pubblici | Profilo / URL di verifica |
|---|---|---|---|---|---|---|
| C04 | **Fabrizio Abbinante** — Head of Integrated Data Unit (IDATA), EFSA | Alternativa nominativa all'ufficio C03 per domande circoscritte a IDATA e gestione dati integrata. | 1, 2, 9, 22 | Individuale (email), solo domanda scoped | `Fabrizio.Abbinante@efsa.europa.eu` | https://www.efsa.europa.eu/en/people/operationalmanagement |
| C05 | **Mary Gilsenan** — Head of Feed & Contaminants Unit, EFSA | Alternativa nominativa all'ufficio C03 per contaminanti e dati EFSA, solo domanda circoscritta. | 1, 2, 22 | Individuale (email), solo domanda scoped | `Mary.Gilsenan@efsa.europa.eu` | https://www.efsa.europa.eu/en/people/operationalmanagement |
| C06 | **Manuela Tiramani** — Head of Pesticides Peer Review Unit, EFSA | Alternativa nominativa all'ufficio C03 per pesticidi e documentazione EFSA, solo domanda circoscritta. | 1, 2, 22 | Individuale (email), solo domanda scoped | `Manuela.Tiramani@efsa.europa.eu` | https://www.efsa.europa.eu/en/people/operationalmanagement |
| C10 | **ISPRA idrografia / RNDT** — contatto metadati INSPIRE e SINAnet | Riferimento tecnico-metadati per idrografia nazionale, associazione con stazioni, metadati INSPIRE/RNDT e licenza CC BY 4.0 dei metadati 1:250k. | 5, 9 | Ufficio/contatto INSPIRE (email) | `francesca.piva@isprambiente.it`; `sinaservice@isprambiente.it` | https://inspire-geoportal.ec.europa.eu/srv/api/records/ispra_rm:001Idrografia250N_SVD |
| C12 | **Monica Cestaro** — referente GeoPortale acque/reflue (SIRAV), ARPA Veneto | Alternativa di ufficio per chiarimenti circoscritti su registro depuratori, identificativi SIRAV e ambito gennaio 2024. | 12 | Individuale (email), alternativa a C11 | `monica.cestaro@arpa.veneto.it` | https://gaia.arpa.veneto.it/layers/sirav:geonode:v_depuratori ; https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/elenco-depuratori-pubblici |
| C13 | **ARPA Veneto URP / PEC** — canali istituzionali | Canale formale per protocollo/instradamento e conferma dei canali di richiesta. | 5, 10, 12 | Ufficio (email/PEC) | `urp@arpa.veneto.it`; `urp@pec.arpav.it`; `protocollo@pec.arpav.it` | https://www.arpa.veneto.it/arpav/contatti |
| C15 | **Guido Lanzani** — Responsabile U.O.C. Aria e Supporto Political Decision Maker, ARPA Lombardia | Alternativa nominativa per contesto aria/duplicati Lombardia, attivabile solo tramite URP/PEC C14; nessuna email personale verificata. | 13 | Ufficio tramite C14 | Nessuna email personale verificata | https://www.arpalombardia.it/chi-siamo/lagenzia/organigramma/ |
| C17 | **Antonella Zanello** — Responsabile SOS Qualità acque interne, ARPA FVG | Referente tecnica per acque interne FVG, long-format, parametri, unità e qualifier; alternativa a C16 per domanda circoscritta. | 13 | Individuale (email), alternativa a C16 | `antonella.zanello@arpa.fvg.it` | https://arpa.fvg.it/temi/temi/acqua |
| C18 | **Regione Friuli Venezia Giulia — risorse idriche / PEC** — ufficio regionale | Titolarità/ambito regionale dei dati idrici e instradamento ai referenti (contact point data.europa.eu). | 13 | Ufficio (email/PEC) | `risorseidriche@regione.fvg.it`; `regione.friuliveneziagiulia@certregione.fvg.it` | https://data.europa.eu/data/datasets/arpa_fvg-wthn-aebz |
| C27 | **ANPR / Ministero dell'Interno — Direzione Centrale per i Servizi Demografici Ufficio III** — ufficio e supporto PA | Follow-up specialistico su archivio ANPR e identificativi comunali storici, dopo ISTAT/ISPRA; non per richieste massive o dati personali. | 15 | Ufficio (email) | `segreteriaservizidemografici@interno.it`; `assistenza.anpr.enti@sogei.it` | https://www.anagrafenazionale.interno.it/area-tecnica/archivio-storico-dei-comuni/ ; https://www.anagrafenazionale.interno.it/area-tecnica/accesso-ai-dati/ ; https://dait.interno.gov.it/servizi-demografici/documentazione/assistenza-tecnica-anpr-e-aire |
| C28 | **ARPAT Toscana** — PEC e contatto web/CKAN | Chiarisce ruolo ARPAT rispetto ai sensori municipali, serie validate e licenza esatta per artefatto. | 19 | Ufficio (email/PEC) | `arpat.protocollo@postacert.toscana.it`; `web@arpat.toscana.it` | https://www.arpat.toscana.it/note-legali/ ; https://www.arpat.toscana.it/datiemappe/qualita-dellaria-dati-orari/ |
| C29 | **Comune di Monsummano Terme** — ufficio comunale, PEC e centralino | Editore/gestore delle risorse municipali: chiarisce chi pubblica/opera i sensori, statistica, fuso orario, periodo previsto, giugno parziale e licenza esatta. | 19 | Ufficio (email/PEC) | `info@comune.monsummano-terme.pt.it`; `comune.monsummano@postacert.toscana.it`; tel. `0572 9590` | https://dati.toscana.it/organization/comune-di-monsummano-terme ; https://www.comune.monsummano-terme.pt.it/ |
| C33 | **ISS CeNSIA — ufficio e canali istituzionali** — CeNSIA, PEC e DPO | Ufficio ISS per definizioni normative su acqua potabile/PFAS, disclosure e privacy dei dati sanitari; instrada a C34/C35. | 5, 10, 21 | Ufficio (email/PEC) | `censia@iss.it`; `protocollo.centrale@pec.iss.it`; `responsabile.protezionedati@iss.it` | https://www.iss.it/centro-nazionale-sicurezza-delle-acque-censia ; https://www.iss.it/acqua-contatti ; https://www.iss.it/contatti |
| C34 | **Luca Lucentini** — Direttore CeNSIA, ISS | Follow-up specialistico ISS su acqua potabile, PFAS, D.Lgs 102/2025 e gruppo nazionale PFAS; dopo ARPA/CNR-IRSA o su richiesta di C33. | 5, 10, 21 | Individuale (email) | `luca.lucentini@iss.it` | https://www.iss.it/centro-nazionale-sicurezza-delle-acque-censia ; https://www.iss.it/acqua-contatti |
| C35 | **Francesco Bochicchio** — Direttore Centro Nazionale Protezione Radiazioni e Fisica Computazionale, ISS; WHO CC | Follow-up specialistico su radioprotezione, radon, acqua potabile e campi di incertezza/qualità delle misure radiologiche. | 11 | Individuale (email) o segreteria | `francesco.bochicchio@iss.it`; `prora.segreteria@iss.it` | https://www.iss.it/web/iss-en/radiation-protection-and-computational-physics ; https://www.iss.it/centro-nazionale-per-la-protezione-dalle-radiazioni-e-fisica-computazionale |
| C36 | **CAS — Chemical Abstracts Service** — supporto licenze | Chiarimento su licenza di visualizzazione/ricerca pubblica dei CAS RN; non è autorità di identità chimica per il progetto. | 22 | Ufficio (email) | `help@cas.org` | https://www.cas.org/training/documentation/chemical-substances/cas-rn-verified-partner-program ; https://web.cas.org/marketing/legal/Info-Use-Policy-7.12.2024.pdf |
| C37 | **ISPRA aria — uffici VAL-CLO/VAL-ATM / emissioni** — ufficio | Follow-up nazionale per contesto di reporting aria e distinzione tra qualità aria, impianti ed emissioni; Silvia Brini (VAL-CLO) e Daniela Romano (VAL-ATM) in organigramma senza email personale verificata. | 3, 7 | Ufficio (email/pagina contatti) | `emissioni@isprambiente.it` | https://www.isprambiente.gov.it/it/amministrazione-trasparente/organizzazione/articolazione-degli-uffici/articolazione-dipartimenti/dipartimento-per-la-valutazione-i-controlli-e-la-sostenibilita-ambientale ; https://emissioni.sina.isprambiente.it/contatti/ |
| C40 | **Sebastian Birk** — PD Dr, scientist, Aquatic Ecology, University of Duisburg-Essen | Primo follow-up scientifico per comparabilità ecologica WFD, intercalibration, stato/potenziale e ND/provvisorio, dopo EEA/regioni. | 5, 9 | Individuale (email) | `sebastian.birk@uni-due.de` | https://uni-due.de/aquatic_ecology/staff/sebastian.birk.php ; https://doi.org/10.1038/s41559-020-1216-4 |
| C41 | **Gianluca Botter** — professore ordinario ICAR/02 Idrologia, Università di Padova | Follow-up idrologico per idrografia/stazioni WISE, topologia di rete fluviale e priorità acqua. | 5, 9 | Individuale (email) | `gianluca.botter@unipd.it` | http://dicea.unipd.it/en/gianluca-botter ; https://unipd.it/erc-botter-dynet |
| C42 | **Marco Petitta** — professore ordinario di Idrogeologia, Sapienza Università di Roma | Follow-up per acque sotterranee, idrogeochimica, trasporto contaminanti e contesto contaminanti. | 5, 10 | Canale non disponibile: verificare ufficio/ateneo | Nessuna email ufficiale trovata | https://corsidilaurea.uniroma1.it/docente/69f80b2392199d8d8201cfb9603f8b3a3e7ad41f74316d3151e72d2f6 ; https://orcid.org/0000-0003-1137-6137 |
| C43 | **Angela Boggero** — ricercatrice permanente, CNR-IRSA Verbania Pallanza | Follow-up per laghi, limnologia, classificazione WFD lacustre e contesto ISS. | 5 | Canale non disponibile: verificare ufficio CNR-IRSA | Nessuna email ufficiale trovata | http://vb.irsa.cnr.it/people/researcher/boggero |
| C44 | **Raffaella Balestrini** — Primo Ricercatore, CNR-IRSA Brugherio | Follow-up per idrochimica, nutrienti e condizioni di riferimento WFD. | 5, 6 | Individuale (email) | `balestrini@irsa.cnr.it` | https://www-test.ba.irsa.cnr.it/user/raffaella.balestrini ; https://cnr.it/en/research-projects/project/28489 |
| C45 | **Maria Cristina Collivignarelli** — professoressa associata DICAr, Università di Pavia | Follow-up per trattamento acque reflue, contaminanti emergenti, fanghi e acqua potabile; campi del registro depuratori. | 12 | Canale non disponibile: verificare ufficio/ateneo | Nessuna email ufficiale trovata | https://demse.unipv.it/persone/maria-cristina-collivignarelli ; https://dicar.dip.unipv.it/en/node/261 ; https://unipv.unifind.cineca.it/v1/dataservice/files/ugovcv/COLLIVIGNARELLI_MARIA%20CRISTINA_it_83386.pdf |
| C46 | **Maria Antonia Brovelli** — professoressa ordinaria GIS/Earth Observation, Politecnico di Milano (GIS-GEOLab) | Follow-up GIS per idrografia, stazioni, contesto territoriale, CRS, precisione e limiti di overlay. | 9, 18 | Canale non disponibile: verificare ufficio/ateneo | Nessuna email ufficiale trovata | https://gisgeolab.polimi.it/pages/team.html ; https://onlineservices.polimi.it/manifesti/manifesti/controller/ricerche/Cv.do?evn_downloadcv=evento&id_cv=494297&jaf_currentWFID=main |
| C47 | **Giovanni Lonati** — professore associato DICA, Politecnico di Milano | Follow-up scientifico aria per copertura, flag, sentinelle, PM10 Pianura Padana e sensori municipali. | 3, 7, 19 | Individuale (email) | `giovanni.lonati@polimi.it` | https://onlineservices.polimi.it/manifesti/manifesti/controller/ricerche/RicercaPerDocentiPublic.do?evn_PRODOTTI=evento&k_doc=92488&lang=IT ; https://www.dica.polimi.it/it/il-dipartimento/persone/ |
| C48 | **Luca Ferrero** — professore associato DISAT, Università di Milano-Bicocca | Follow-up per chimica dell'atmosfera, aerosol, PM, sensori low-cost e validazione. | 7, 19 | Individuale (email) | `luca.ferrero@unimib.it` | https://www.unimib.it/luca-ferrero ; https://www.disat.unimib.it/it/dipartimento/staff |
| C49 | **Manuela Antonelli** — professoressa associata DICA, Politecnico di Milano | Follow-up per trattamento acque, adsorbimento PFAS, microinquinanti e statistica di dati censurati. | 6, 10 | Individuale (email) | `manuela.antonelli@polimi.it` | https://onlineservices.polimi.it/manifesti/manifesti/controller/ricerche/RicercaPerDocentiPublic.do?evn_PRODOTTI=evento&k_doc=257506&lang=EN ; https://www.dica.polimi.it/en/progetto-ricerca/life22-env-it-life-cascade/ |
| C50 | **Andrea Speltini** — professore associato Chimica Analitica, Università di Pavia | Follow-up per validazione metodi analitici, PFAS, contaminanti emergenti, alimenti/ambiente, neonicotinoidi, qualifier e identità. | 1, 10, 22 | Individuale (email) | `andrea.speltini@unipv.it` | https://traces.unipv.it/persone/andrea-speltini/ ; https://farmacia.cdl.unipv.it/sites/cdl13/files/2024-06/CV%20Speltini.pdf |
| C56 | **Roberto Caso** — professore ordinario Diritto privato comparato, Università di Trento; Trento LawTech/Open Science Committee | Follow-up legale per diritti su database, licenze, open access, privacy; non titolare dei dataset. | 8, 12, 21, 22 | Individuale (email) | `roberto.caso@unitn.it` | https://webapps.unitn.it/du/it/Persona/PER0000633/Curriculum |
| C57 | **Giusella Finocchiaro** — professoressa ordinaria Diritto privato, Università di Bologna | Follow-up legale per privacy, GDPR, AI, proprietà intellettuale, diritti della personalità; non titolare dei dataset. | 8, 9, 11, 21, 22 | Individuale (email) | `giusella.finocchiaro@unibo.it` | https://unibo.it/sitoweb/giusella.finocchiaro |
| C58 | **Simone Calzolaio** — professore associato Diritto costituzionale, Università di Macerata | Follow-up legale per trasparenza, privacy, open data, dati sanitari e dati da sensori. | 9, 19, 21 | Individuale (email) | `simone.calzolaio@unimc.it` | https://docenti.unimc.it/simone.calzolaio |
| C59 | **Nicola Brutti** — professore associato Diritto privato comparato, Università di Padova | Follow-up legale per informazione ambientale, D.Lgs 195/2005 e Convenzione di Aarhus. | 12, 21 | Individuale (email) | `nicola.brutti@unipd.it` | https://unipd.it/en/contatti/nicola.brutti |
| C60 | **Alessandro Mantelero** — professore associato Diritto privato, Politecnico di Torino; Jean Monnet Chair; EDPB Support Pool of Experts | Follow-up legale per privacy, data protection, big data, re-identificazione, impact assessment e rischi di combinazione. | 9, 21 | Individuale (email) | `alessandro.mantelero@polito.it` | https://polito.it/en/staff?p=011814 |

**Nota sui Tier 2.** I giuristi C56–C60 sono candidati per orientamento e
inquadramento; le loro risposte non costituiscono parere legale vincolante né
autorizzano pubblicazione o riuso. C42, C43, C45 e C46 non hanno email ufficiale
verificata nel pacchetto: non contattarli finché il canale non è verificato. Per
ARPA Veneto usare C11 come primo contatto e C12/C13 solo come alternativa; per
ARPA Piemonte/Regione Piemonte usare C30/C31; per Toscana usare C29 (editore
comunale) e C28 (ARPAT) come chiarimento publisher prima dei follow-up
scientifici C47/C48 e legali C57/C58.

## Tier 3 — Collaborazione futura

| ID | Contatto e ruolo | Perché contattare / cosa può ragionevolmente rispondere | Q# | Canale preferito | Email/PEC pubblici | Profilo / URL di verifica |
|---|---|---|---|---|---|---|
| C32 | **Regione Liguria** — PEC istituzionale e RPD | Contesto futuro ligure (amianto) e verifica licenze/privacy; non è un contatto corrente. | — | Ufficio (email/PEC), solo fase successiva | `protocollo@pec.regione.liguria.it`; `rpd@regione.liguria.it` | https://allertaliguria.regione.liguria.it/privacy.php ; https://dati.regione.liguria.it/dataset/?resource_license_it=Creative+Commons+Attribuzione+4.0+Internazionale+%28CC+BY+4.0%29 |
| C51 | **Antonio Di Guardo** — professore ordinario Ecologia, Università dell'Insubria (Como) | Collaborazione futura per destino ambientale, contaminanti organici, PFAS LC-HRMS e campionamento passivo. | 6, 10 | Individuale (email), fase successiva | `antonio.diguardo@uninsubria.it` | https://disat.uninsubria.it/~antonio.diguardo/data/group.html ; https://www.uninsubria.it/sites/default/files/2026-05/03_Facility_EMGgroup_Terzaghi.pdf |
| C52 | **Roberta Bettinetti** — professoressa (ruolo da confermare), DISUIT, Università dell'Insubria (Como) | Collaborazione futura per ecologia lacustre, ecotossicologia, PFAS e contaminanti. | 5, 6, 10 | Individuale (email) solo dopo conferma ruolo | `roberta.bettinetti@uninsubria.it` | https://irinsubria.uninsubria.it/cris/rp/rp02531 ; https://cipais.org/web/wp-content/uploads/2026/11/S2-RM-CIPAIS_Rapporto_2025_sostanze_pericolose_Maggiore.pdf |
| C53 | **Sara Villa** — professoressa associata DISAT, Università di Milano-Bicocca | Collaborazione futura per ecotossicologia, PFAS, pesticidi e LIFE CAPTURE. | 6, 10 | Individuale (email), fase successiva | `sara.villa@unimib.it` | https://en.unimib.it/sara-villa ; https://boa.unimib.it/cris/rp/rp02709 |
| C54 | **Andrea Binelli** — professore ordinario Ecologia, Università degli Studi di Milano | Collaborazione futura per ecotossicologia, bioindicatori d'acqua dolce, inquinanti persistenti e Lago Maggiore. | 6, 10 | Individuale (email), fase successiva | `andrea.binelli@unimi.it` | https://ecotox-lab-binelli.unimi.it/profilo/andrea-binelli ; https://www.unimi.it/it/ugov/person/andrea-binelli |
| C55 | **Patrizia Restani** — professore a contratto A.A. 2026/27 (ruolo storico da confermare), Università degli Studi di Milano | Collaborazione futura per contaminanti e residui alimentari, chimica degli alimenti; ruolo attuale da non presentare come ordinario. | 1, 2, 22 | Individuale (email) solo dopo conferma ruolo | `patrizia.restani@unimi.it` | https://www.unimi.it/it/ugov/person/patrizia-restani |
| C61 | **Monica Palmirani** — professoressa ordinaria Informatica giuridica, CIRSFID, Università di Bologna | Collaborazione futura per open government data, PSI, informatica giuridica, GDPR e documentazione normativa. | 8, 12, 19, 22 | Individuale (email), fase successiva | `monica.palmirani@unibo.it` | https://unibo.it/sitoweb/monica.palmirani/cv |
| C62 | **Oreste Pollicino** — professore ordinario Diritto costituzionale e AI Regulation, Università Bocconi; Data Governance and AI Compliance Committee | Collaborazione futura per privacy, diritti digitali, data governance e AI regulation. | 9, 21 | Individuale (email), fase successiva | `oreste.pollicino@unibocconi.it` | https://unibocconi.it/en/faculty/oreste-pollicino |
| C63 | **Massimo Monteduro** — professore ordinario Diritto amministrativo, Università del Salento | Collaborazione futura per diritto ambientale e informazione ambientale. | 12, 21 | Individuale (email), fase successiva | `massimo.monteduro@unisalento.it` | https://scienzegiuridiche.unisalento.it/people/massimo.monteduro |

## Contatti istituzionali per dataset e licenze

Questa tabella collega i produttori/titolari istituzionali e i temi di licenza
ai contatti della shortlist. I nominativi individuali restano nei tier sopra.

| Ambito / dataset o licenza | Contatto/i istituzionale/i | Q# | Tier | Canale preferito | Nota |
|---|---|---|---|---|---|
| WISE WFD 2022, derivazione without-uPBT, v1.7 vs v1.9, hydrography/geopackage, monitoring sites, coverage; dipendenza WISE recuperata | C01 EEA WISE Freshwater / EEA SDI; C10 ISPRA idrografia/RNDT | 5, 9, 22 | C01 T1; C10 T2 | Ufficio (email) | Chiarire prima i metadati WISE; C10 per idrografia nazionale e licenza metadati CC BY 4.0 1:250k |
| EEA air quality E1a, filtri summary/download, copertura, `-9999`, flag, dipendenza sprint EEA air 2023 | C02 EEA Air Quality / Eionet SDI; C37 ISPRA aria | 3, 7, 9 | C02 T1; C37 T2 | Ufficio (email) | Office first; nominativi EEA senza email personale |
| EFSA Data Collection / IDATA, SSD2, qualifier, copertura, licenza MTX | C03 EFSA IDATA; C04–C06 capi unità | 1, 2, 9, 22 | C03 T1; C04–C06 T2 | Ufficio prima; nominativi solo scoped | Non attribuire disponibilità ai nominativi |
| ISPRA Catasto Nazionale Rifiuti: unità di reporting, referral, aggregati, vintage | C07 ISPRA Catasto Rifiuti; C09 ISPRA URP | 15, 16 | C07 T1; C09 T1 | Ufficio (email) | Usare esempi e regole, non righe non autorizzate |
| ISPRA MOSAICO: stati, copertura, date, licenza WFS | C08 ISPRA MOSAICO; C09 ISPRA URP/affari legali | 4, 8, 21 | C08 T1; C09 T1 | Ufficio (email/PEC) | Site notice vs licenza layer da confermare |
| ARPA Veneto acque: LIMeco, qualifier pesticide/PFAS, depuratori CC BY 3.0 | C11 ARPAV DRQA; C12 Monica Cestaro; C13 ARPAV URP/PEC | 5, 10, 12, 22 | C11 T1; C12–C13 T2 | Ufficio (email) | C12 alternativa SIRAV/depuratori; C13 per richieste formali |
| ARPA Lombardia: campi analitici storici, segno/normalizzazione/limiti, duplicati Socrata | C14 ARPA Lombardia URP/PEC; C15 Guido Lanzani (via C14) | 6, 13 | C14 T1; C15 T2 | Ufficio (email/PEC) | Nessun contatto acque dedicato verificato |
| ARPA FVG / Regione FVG: duplicati Socrata, long-format, titolarità | C16 ARPA FVG URP/PEC; C17 Antonella Zanello; C18 Regione FVG | 13 | C16 T1; C17–C18 T2 | Ufficio (email/PEC) | Nessun contatto aria dedicato verificato |
| ARPA Lazio: rete aria, radioattività acque potabili, privacy, geometrie | C19 ARPA Lazio aria/agenti fisici | 5, 11, 21 | C19 T1 | Ufficio tramite contatti CKAN pubblicati | Lab Viterbo senza contatto separato verificato |
| ARPA Puglia / Regione Puglia: duplicati aria 2023, balneazione, privacy | C20 ARPA Puglia sistemi informativi/CR Aria; C21 Centro Regionale Mare; C22 Regione Puglia | 13, 14, 20, 21 | C20–C22 T1 | Ufficio (email) | C21 per balneazione; C22 per metadati/pubblicazione |
| GRINS AQCLIM: release, variabili, LAU, stazioni | C23 GRINS; C24 Fassò; C25 Fusta Moro | 17, 18 | C23–C25 T1 | Ufficio per formale; referenti per tecnico | Ufficio info@grins.it per richiesta formale |
| ISTAT SITUAS: confini, vintage, codici, variazioni | C26 ISTAT SITUAS; C27 ANPR (follow-up) | 15, 18, 9 | C26 T1; C27 T2 | Ufficio (email); portale SITUAS | Tiziana Clary solo via ufficio; ANPR dopo ISTAT/ISPRA |
| Toscana: sensori municipali, serie validate ARPAT, licenza per artefatto | C29 Comune di Monsummano Terme; C28 ARPAT Toscana | 19 | C29–C28 T2 | Ufficio (email/PEC) | Publisher clarification prima dei follow-up C47/C48/C57/C58 |
| ARPA Piemonte / Regione Piemonte: licenza ArcGIS, metadati classificazione | C30 ARPA Piemonte; C31 Regione Piemonte IGR | 5, 8 | C30–C31 T1 | Ufficio (email/PEC) | Conflitto CC BY 4.0 vs CC BY-SA 4.0 da chiarire |
| Regione Liguria: contesto futuro e licenze/privacy | C32 Regione Liguria | — | T3 | Ufficio (email/PEC) | Solo fase successiva; note legali/licenza non verificate |
| ISS: acqua potabile/PFAS, radioattività, disclosure e privacy | C33 ISS CeNSIA; C34 Lucentini; C35 Bochicchio | 5, 10, 11, 21 | C33–C35 T2 | Ufficio (email/PEC) per formale; specialisti per tecnico | DPO ISS per privacy; nessun parere legale dagli agenti |
| CAS RN: visualizzazione/ricerca pubblica e licenza | C36 CAS | 22 | T2 | Ufficio (email) | Contatto licensing, non autorità di identità chimica |
| ISPRA aria: reporting nazionale e distinzione impianti/emissioni | C37 ISPRA aria VAL-CLO/VAL-ATM / emissioni | 3, 7 | T2 | Ufficio (email/pagina contatti) | Silvia Brini/Daniela Romano solo via ufficio |

**Riferimenti istituzionali non contattabili direttamente (nessun contatto
verificato):** Garante Privacy, AgID ed EDPB sono citati solo come riferimento
istituzionale per orientamento normativo; **non sono inclusi come contatti
diretti** né come consulenti legali del progetto, e non è stata indovinata
alcuna email.

## Mappa di copertura delle 22 domande

Le classificazioni seguono il vocabolario controllato di
`docs/consultation/methodology-evidence.yaml` (9 etichette):
`documentary_answer_available`, `documentary_answer_partial`,
`dataset_publisher_clarification_required`, `scientific_expert_required`,
`statistical_expert_required`, `geospatial_expert_required`,
`legal_or_licensing_review_required`, `technical_implementation_only`,
`insufficient_evidence`. La colonna Dossier usa la mappatura canonica
(`dossier` in `expert-question-matrix.yaml`): 01
`dossiers/01-statistica-ambientale-e-osservazioni-censurate.md`, 02
`dossiers/02-monitoraggio-atmosferico.md`, 03
`dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md`, 04
`dossiers/04-chimica-ambientale-pfas-e-pesticidi.md`, 05
`dossiers/05-contaminanti-alimentari-ed-efsa.md`, 06
`dossiers/06-geografia-identita-e-storia-amministrativa.md`, 07
`dossiers/07-siti-contaminati-e-bonifica.md`, 08
`dossiers/08-licenze-privacy-e-pubblicazione.md`.

| # | ID domanda | Dossier | Classificazione | Preferiti (Tier) | Alternative (Tier) |
|---|---|---|---|---|---|
| 1 | `food-pesticides-qualifiers` | 05 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required`; `statistical_expert_required` | C03 EFSA IDATA (T1), C38 Polesello (T1), C39 Valsecchi (T1) | C50 Speltini (T2), C24 Fassò (T1), C04–C06 EFSA capi unità (T2) |
| 2 | `food-pesticides-coverage` | 05 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `statistical_expert_required` | C03 EFSA IDATA (T1), C24 Fassò (T1) | C04–C06 EFSA (T2), C55 Restani (T3) |
| 3 | `air-eea-coverage` | 02 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `statistical_expert_required` | C02 EEA Air Quality (T1) | C47 Lonati (T2), C37 ISPRA aria (T2), C24 Fassò (T1) |
| 4 | `soil-mosaico-status-and-coverage` | 07 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required`; `geospatial_expert_required`; `legal_or_licensing_review_required` | C08 ISPRA MOSAICO (T1) | C09 ISPRA URP/affari legali (T1) |
| 5 | `water-regional-classification-comparability` | 03 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required` | C01 EEA WISE/SDI (T1), C11 ARPAV DRQA (T1), C19 ARPA Lazio (T1) | C10 ISPRA idrografia (T2), C40 Birk (T2), C44 Balestrini (T2), C43 Boggero (T2), C42 Petitta (T2), C41 Botter (T2), C30 ARPA Piemonte (T1), C31 Regione Piemonte (T1), C34 Lucentini (T2), C13 ARPAV URP (T2) |
| 6 | `water-lombardia-qualifiers-units-and-limits` | 03 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required`; `statistical_expert_required` | C14 ARPA Lombardia (T1), C38 Polesello (T1), C39 Valsecchi (T1) | C50 Speltini (T2), C49 Antonelli (T2), C24 Fassò (T1), C44 Balestrini (T2) |
| 7 | `air-national-eea-units-and-sentinels` | 02 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required`; `statistical_expert_required` | C02 EEA Air Quality (T1) | C47 Lonati (T2), C48 Ferrero (T2), C37 ISPRA aria (T2), C24 Fassò (T1) |
| 8 | `mosaic-and-piemonte-licence-scope` | 08 | `legal_or_licensing_review_required`; `documentary_answer_partial`; `dataset_publisher_clarification_required` | C08 ISPRA MOSAICO (T1), C09 ISPRA URP/affari legali (T1), C30 ARPA Piemonte (T1), C31 Regione Piemonte (T1) | C56 Caso (T2), C57 Finocchiaro (T2) |
| 9 | `cross-domain-identifiers-and-comparisons` | 06 | `scientific_expert_required`; `geospatial_expert_required`; `statistical_expert_required`; `documentary_answer_partial` | C01 EEA WISE/SDI (T1), C03 EFSA IDATA (T1), C26 ISTAT SITUAS (T1), C60 Mantelero (T2), C57 Finocchiaro (T2) | C38 Polesello (T1), C40 Birk (T2), C46 Brovelli (T2), C24 Fassò (T1), C10 ISPRA idrografia (T2), C02 EEA Air (T1) |
| 10 | `water-pesticides-and-pfas-qualifiers` | 04 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required`; `statistical_expert_required` | C11 ARPAV DRQA (T1), C38 Polesello (T1), C39 Valsecchi (T1) | C34 Lucentini (T2), C50 Speltini (T2), C49 Antonelli (T2), C24 Fassò (T1), C33 ISS CeNSIA (T2) |
| 11 | `lazio-air-network-and-drinking-water-scope` | 02 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required`; `statistical_expert_required`; `geospatial_expert_required` | C19 ARPA Lazio (T1) | C35 Bochicchio (T2), C34 Lucentini (T2), C57 Finocchiaro (T2), C60 Mantelero (T2), C47 Lonati (T2) |
| 12 | `wastewater-register-scope-and-licence` | 03 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `legal_or_licensing_review_required`; `scientific_expert_required` | C11 ARPAV DRQA (T1), C12 Monica Cestaro (T2) | C45 Collivignarelli (T2), C56 Caso (T2), C57 Finocchiaro (T2), C13 ARPAV URP (T2) |
| 13 | `regional-socrata-duplicates-and-long-format` | 04 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `statistical_expert_required`; `scientific_expert_required` | C14 ARPA Lombardia (T1), C16 ARPA FVG (T1), C20 ARPA Puglia sistemi informativi (T1) | C17 Zanello (T2), C18 Regione FVG (T2), C15 Lanzani via C14 (T2), C24 Fassò (T1), C38 Polesello (T1), C39 Valsecchi (T1) |
| 14 | `puglia-air-duplicate-rows` | 02 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `statistical_expert_required` | C20 ARPA Puglia sistemi informativi (T1) | C24 Fassò (T1), C47 Lonati (T2) |
| 15 | `ws3-municipality-vintage-links` | 06 | `documentary_answer_partial`; `geospatial_expert_required`; `dataset_publisher_clarification_required` | C26 ISTAT SITUAS (T1), C07 ISPRA Catasto Rifiuti (T1), C09 ISPRA URP (T1), C27 ANPR (T2) | C46 Brovelli (T2) |
| 16 | `ws3-municipal-waste-reporting-scope` | 01 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `statistical_expert_required` | C07 ISPRA Catasto Rifiuti (T1) | C24 Fassò (T1), C26 ISTAT SITUAS (T1) |
| 17 | `ws3-grins-variable-support` | 02 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required`; `statistical_expert_required` | C23 GRINS (T1), C24 Fassò (T1), C25 Fusta Moro (T1) | C47 Lonati (T2), C48 Ferrero (T2) |
| 18 | `ws3-grins-station-territory-context` | 06 | `documentary_answer_partial`; `geospatial_expert_required`; `dataset_publisher_clarification_required` | C23 GRINS (T1), C26 ISTAT SITUAS (T1) | C46 Brovelli (T2), C24 Fassò (T1), C25 Fusta Moro (T1), C41 Botter (T2) |
| 19 | `ws3-toscana-sensor-publication-scope` | 02 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required`; `legal_or_licensing_review_required` | C29 Comune di Monsummano Terme (T2), C28 ARPAT Toscana (T2) | C47 Lonati (T2), C48 Ferrero (T2), C58 Calzolaio (T2), C57 Finocchiaro (T2) |
| 20 | `ws3-puglia-bathing-assessment-period` | 03 | `documentary_answer_partial`; `dataset_publisher_clarification_required`; `scientific_expert_required`; `geospatial_expert_required` | C21 ARPA Puglia Centro Regionale Mare (T1), C22 Regione Puglia (T1) | C20 ARPA Puglia sistemi informativi (T1) |
| 21 | `ws3-public-release-disclosure` | 08 | `legal_or_licensing_review_required`; `documentary_answer_partial`; `dataset_publisher_clarification_required` | C09 ISPRA URP/affari legali (T1), C57 Finocchiaro (T2), C60 Mantelero (T2), C59 Brutti (T2), C56 Caso (T2) | C19 ARPA Lazio (T1), C33 ISS CeNSIA (T2), C22 Regione Puglia (T1), C08 ISPRA MOSAICO (T1), C30 ARPA Piemonte (T1), C31 Regione Piemonte (T1), C07 ISPRA Catasto Rifiuti (T1), C23 GRINS (T1) |
| 22 | `ws3-source-term-identity-evidence` | 04 | `documentary_answer_partial`; `scientific_expert_required` | C03 EFSA IDATA (T1), C38 Polesello (T1), C39 Valsecchi (T1), C01 EEA WISE/SDI (T1) | C36 CAS (T2), C56 Caso (T2), C50 Speltini (T2), C24 Fassò (T1), C04–C05 EFSA (T2) |

## Lead non verificati, esclusi e limiti

- **Non contattati / nessuna adesione.** Nessuno è stato contattato; nessuna
  disponibilità, adesione o endorsement è implicita. Nessun compenso, contratto
  o rimborso è stato promesso o concordato. Gli agenti non inviano outreach e
  non approvano nulla.
- **Contatti non disponibili o solo via ufficio.** Tiziana Clary (SITUAS) non ha
  email personale verificata: solo via ufficio ISTAT C26. Ragnhildur G
  Finnbjörnsdóttir, Fernanda Néry e Jorgen Olsen: solo via ufficio EEA
  C01/C02. Silvia Brini (VAL-CLO) e Daniela Romano (VAL-ATM) sono nominativi in
  organigramma ISPRA senza email personale: solo via ufficio C37. Marco Petitta
  (C42), Angela Boggero (C43), Maria Cristina Collivignarelli (C45) e Maria
  Antonia Brovelli (C46) non hanno email ufficiale verificata nel pacchetto.
- **Esclusi dalla shortlist.** Riccardo Fornaroli (ruolo attuale non
  verificato); Pierluigi Viaroli (non più in servizio); Marco Bartoli (lead only,
  nessuna email verificata); Andrea Castelletti (fit limitato alla gestione
  risorse idriche, ruolo attuale da confermare, omesso per selettività).
- **Ruoli da confermare.** Roberta Bettinetti (C52): ruolo attuale non
  completamente verificato; confermare prima di qualsiasi contatto. Patrizia
  Restani (C55): la pagina ufficiale elenca Professore a contratto A.A. 2026/27;
  non presentare come professoressa ordinaria in carica.
- **Contatti di ente non trovati/verificati.** ARPA Lombardia: nessun contatto
  dedicato per le acque superficiali; usare URP/PEC C14. ARPA FVG: nessun
  contatto aria dedicato; usare URP C16. Comune di Monsummano Terme: pagina
  dedicata ai dataset non verificata; usare i contatti ufficiali C29. ARPA Lazio:
  laboratorio radioattività Viterbo senza contatto separato; usare C19. ISPRA
  idrografia: nessuna pagina di ufficio dedicata verificata (rate limit); usare
  il contatto INSPIRE C10.
- **Conflitto di licenza ARPA Piemonte.** Le note legali del sito www indicano
  CC BY 4.0 di default, il sottodominio bandi indica CC BY-SA 4.0 e i metadati
  del layer non dichiarano una licenza esplicita. Serve conferma scritta di
  ARPA Piemonte/Regione Piemonte e valutazione umana; nessuna interpretazione
  legale automatica.
- **Limiti della verifica.** La verifica del 2026-12-31 è stata limitata da rate
  limit web; alcune pagine sono state lette tramite contenuto ufficiale
  indicizzato. Ogni contatto pubblico riporta uno o più URL ufficiali di
  verifica; per alcuni enti l'URL è una pagina istituzionale o di progetto (non
  una pagina di contatto dedicata) o il profilo del ricercatore. Nessun URL è
  stato inventato.
- **Giuristi e privacy.** I giuristi C56–C63 sono candidati per orientamento e
  inquadramento; non sono titolari dei dataset, non forniscono parere legale
  vincolante e non autorizzano pubblicazione, riuso o interpretazioni. Le
  decisioni su privacy, licenze, pubblicazione e metodo restano umane. Garante
  Privacy, AgID ed EDPB sono solo riferimenti istituzionali senza contatto
  verificato e senza email indovinate.
- **Produttore prima.** Dove versione, scope, campo o licenza possono essere
  documentati dal produttore, la chiarificazione del produttore precede
  l'interpretazione scientifica o legale. Le risposte non approvano
  automaticamente regole o pubblicazioni: ogni esito va registrato come
  evidenza e valutato da un revisore umano.
