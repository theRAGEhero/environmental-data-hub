# 06 — Bozza outreach: Monica Cestaro (ARPA Veneto, GeoPortale acque/reflue)

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `monica.cestaro@arpa.veneto.it`
- **Cc:** —
- **Tier:** 2
- **Contatto/i shortlist:** C12 (Monica Cestaro, referente GeoPortale acque/reflue/SIRAV); alternative C11 (ufficio acque DRQA) e C13 (URP `urp@arpa.veneto.it` / PEC)
- **Domande coda:** #12 `wastewater-register-scope-and-licence`
- **Dossier di riferimento:** `docs/consultation/dossiers/03-acque-fiumi-e-classificazioni-ecologiche.md`; `docs/consultation/dossiers/08-licenze-privacy-e-pubblicazione.md`
- **Lingua:** Italian
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: https://gaia.arpa.veneto.it/layers/sirav:geonode:v_depuratori ; https://www.arpa.veneto.it/dati-ambientali/open-data/idrosfera/elenco-depuratori-pubblici (shortlist C12, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 03 e 08 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga, indirizzo, geometria o campione

---

**Oggetto:** Chiarimento sul registro pubblico depuratori gennaio 2024 e sui campi del layer GeoPortale `v_depuratori`

Gentile Monica Cestaro,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti mancanti, sotto-LOQ e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi contattiamo come referente del GeoPortale acque/reflue (SIRAV) per un chiarimento circoscritto sul registro pubblico dei depuratori, senza richiesta di parere legale né di endorsement.

Esaminiamo il CSV del registro depuratori di gennaio 2024 (454 righe, 17 colonne, CC BY 3.0 Unported; campi `SIT_ID`, `AE`, `stato`, `classificazione` e corpo ricevente; nessuna misura di performance) e il layer GeoPortale `v_depuratori` (`gaia.arpa.veneto.it/layers/sirav:geonode:v_depuratori`), che espone tra gli altri `sit_id`, x/y WGS, `gbo`, denominazione, indirizzo, comune, provincia, `dep_classificaz_dp`, `classe`, `abitan_equiv`, `trattliqautor`, `trattliqcomun`, `stato`, `sit_georef` ed `erroregeo_*`. La relazione CSV–layer non è documentata; il nome della risorsa cita "anno 2023" mentre la pagina parla di gennaio 2024 e risulta modificata il 4 marzo 2024. La UWWTD 91/271/EEC definisce 1 p.e. = 60 g BOD5/giorno e il dizionario Art. 15 distingue capacità di progetto (`uwwCapacity`), carico entrante (`uwwLoadEntering`) e tassi di collettamento; il recast 2024/3019 non è retroattivo al gennaio 2024.

Vorremmo un chiarimento scritto su:

1. Potete definire `SIT_ID` e chiarire se `AE`/`abitan_equiv` indicano capacità di progetto o autorizzata, carico in ingresso o popolazione servita?
2. Cosa significano `trattliqautor`, `trattliqcomun`, `dep_classificaz_dp`, `classe` e `stato` (riferiti all'impianto o allo scarico)?
3. Qual è la relazione tra CSV (454×17) e layer `v_depuratori`, e qual è il periodo di riferimento effettivo tra "anno 2023" e gennaio 2024?
4. Potete confermare che il registro non contiene misure di performance o conformità e che `AE`/`abitan_equiv` non bastano per indicatori di prestazione o copertura del servizio?
5. Qual è l'attribuzione esatta richiesta per CC BY 3.0 Unported e quali condizioni si applicano a metadati ed eventuali diritti sulla banca dati?

I dossier 03 e 08 sono disponibili su richiesta; non alleghiamo righe, indirizzi, coordinate, geometrie o campioni. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni su licenze, privacy e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C12 è il contatto di ufficio alternativo per il registro depuratori e SIRAV (Tier 2, #12); C11 resta il primo contatto formale e C13 il canale URP/PEC.
- **Allegato suggerito:** dossier 03 e 08, solo su richiesta o dopo approvazione; nessun dato grezzo, indirizzo o geometria.
- **Follow-up:** attendere il primo riscontro del publisher/owner (C11/C12); un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta.
- **Caveat:** il layer contiene indirizzi e coordinate: non inviare/richiedere dati personali o geometrie; `abitan_equiv` non è automaticamente capacità o carico; la licenza CC BY 3.0 va distinta da CC BY 4.0 e i diritti sulla banca dati non sono risolti; la relazione CSV–layer e il periodo 2023/gennaio 2024 sono da confermare.
- **Ufficio vs persona:** contatto di ufficio pubblicato; preferire C11 per richiesta formale; usare URP C13 (`urp@arpa.veneto.it` / PEC) per protocollo solo con approvazione del titolare.
