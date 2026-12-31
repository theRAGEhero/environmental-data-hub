# 16 — Bozza outreach: ARPA Piemonte Geoportale e Regione Piemonte IGR/Geoportale

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `webgis@arpa.piemonte.it`; `info-geoportale@regione.piemonte.it`
- **Cc:** `tutela.acque@regione.piemonte.it`
- **Tier:** 1
- **Contatto/i shortlist:** C30 (ARPA Piemonte — URP, PEC e Geoportale); C31 (Regione Piemonte — IGR/Geoportale e tutela acque)
- **Domande coda:** #8 `mosaic-and-piemonte-licence-scope`; #5 `water-regional-classification-comparability`
- **Dossier di riferimento:** `docs/consultation/dossiers/08-licenze-privacy-e-pubblicazione.md`; `docs/consultation/dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md`
- **Lingua:** Italian
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: C30 https://www.arpa.piemonte.it/note-legali ; https://arpa.piemonte.gov.it/arpa-comunica ; https://webgis.arpa.piemonte.it/w-metadoc/_Licenze/licenzaCCBY4.0_Geoportale_Arpa_Piemonte.pdf ; C31 https://igr.piemonte.it/copyright_crediti (shortlist C30/C31, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 08 e 03 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga, geometria o campione

---

**Oggetto:** Richiesta di conferma licenza e ambito del layer di classificazione acque PdGPO 2021 (ARPA Piemonte / Regione Piemonte)

Gentili ARPA Piemonte — Geoportale e Regione Piemonte — IGR/Geoportale,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti periodi e licenze; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi contattiamo come produttori/titolari del dataset di classificazione delle acque per una conferma scritta circoscritta su licenza, attribuzione e ambito, senza richiesta di parere legale vincolante né di endorsement.

Esaminiamo il servizio ArcGIS `https://webgis.arpa.piemonte.it/ags/rest/services/acqua/Classificazione_ambientale_CI_PdGPO/MapServer/2`, che restituisce 596 feature con classificazioni 2014–2019 riferite al Piano di Gestione del Distretto Idrografico del Fiume Po 2021 (non stato corrente). Il metadata del servizio non dichiara una licenza esplicita; le note legali del sito www.arpa.piemonte.it indicano CC BY 4.0 di default (con eccezione mappe/cartografia), il sottodominio bandi.arpa.piemonte.it indica CC BY-SA 4.0, e alcuni metadati Piemonte riportano `useLimitation`/`useConstraints` CC BY 4.0, mentre il record del servizio non dichiara vincoli applicabili espliciti. Il riuso commerciale, i derivati e la ridistribuzione del layer non sono quindi stabiliti.

Vorremmo una conferma scritta su:

1. Qual è la licenza esatta (nome/versione) e l'obbligo di attribuzione per il layer `Classificazione_ambientale_CI_PdGPO/MapServer/2` e per il servizio MapServer? Si applica CC BY 4.0, CC BY-SA 4.0 o altra licenza?
2. Quale nota legale prevale tra www.arpa.piemonte.it (CC BY 4.0 default, eccezione mappe/cartografia) e bandi.arpa.piemonte.it (CC BY-SA 4.0)? La limitazione d'uso CC BY 4.0 nei metadati è confermata?
3. Il riuso è consentito per derivati, uso commerciale e ridistribuzione? Con quali condizioni di attribuzione e, se CC BY-SA, di share-alike?
4. Potete confermare che il layer copre il bacino Po, classificazioni 2014–2019, Piano di Gestione del Distretto Idrografico del Fiume Po 2021, 596 feature, e che non rappresenta lo stato corrente?
5. Chi è il titolare/competente per la conferma scritta (ARPA Piemonte o Regione Piemonte) e possiamo ricevere una breve risposta da archiviare come evidenza?

I dossier 08 e 03 sono disponibili su richiesta; non alleghiamo dati grezzi, righe o geometrie. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni su licenze, privacy e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C30/C31 sono i titolari/produttori del servizio ArcGIS e del dataset; il conflitto CC BY 4.0 vs CC BY-SA 4.0 e l'assenza di licenza esplicita nel servizio bloccano il riuso (Tier 1, #8/#5).
- **Allegato suggerito:** dossier 08 e 03, solo su richiesta o dopo approvazione; nessun dato grezzo o geometria.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta. Le PEC `protocollo@pec.arpa.piemonte.it` e `urp@arpa.piemonte.it` sono pubblicate in shortlist ma non usate in questa bozza senza approvazione del titolare.
- **Caveat:** conflitto di licenza non risolto; il site notice non va promosso automaticamente a licenza del layer; il servizio restituisce 596 feature ma non è stato acquisito; il periodo 2014–2019 non è stato corrente; nessuna interpretazione legale automatica.
- **Ufficio vs persona:** entrambi uffici (ARPA Piemonte Geoportale, Regione Piemonte IGR/Geoportale); Cc a tutela.acque; nessun nominativo personale.
