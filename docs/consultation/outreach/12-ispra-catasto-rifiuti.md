# 12 — Bozza outreach: ISPRA Catasto Nazionale Rifiuti

> **Bozza per revisione del titolare — non inviata.**

## Metadati per il titolare

- **Stato:** bozza non inviata — richiede approvazione del titolare
- **A:** `catasto-rifiuti@isprambiente.it`
- **Cc:** —
- **Tier:** 1
- **Contatto/i shortlist:** C07 (ISPRA Catasto Nazionale Rifiuti / Centro Nazionale dei rifiuti e dell'economia circolare); alternativa formale C09 (ISPRA URP/protocollo/affari legali)
- **Domande coda:** #16 `ws3-municipal-waste-reporting-scope`; #15 `ws3-municipality-vintage-links`
- **Dossier di riferimento:** `docs/consultation/dossiers/01-statistica-ambientale-e-osservazioni-censurate.md`; `docs/consultation/dossiers/06-geografia-identita-e-storia-amministrativa.md`
- **Lingua:** Italian
- **Canale:** email
- **Fonti del contatto:** fonti ufficiali verificate 2026-12-31: https://www.catasto-rifiuti.isprambiente.it/index.php?a=1&advice=si&pg= ; https://www.catasto-rifiuti.isprambiente.it/index.php?pg=metodoru (shortlist C07, verifica 2026-12-31)
- **Allegati suggeriti:** solo dossier 01 e 06 (o estratti pertinenti) su richiesta; nessun dato grezzo, riga o campione

---

**Oggetto:** Chiarimento su ambiti di rendicontazione, token e denominatore del CSV comunale rifiuti 2024

Gentile Ufficio Catasto Nazionale Rifiuti,

CosaCiCirconda.it / Environmental Data Hub è una piattaforma indipendente italiana di trasparenza ambientale in sviluppo. Preserviamo byte e valori grezzi e teniamo distinti mancanti, sotto-LOQ e zero; le decisioni scientifiche e legali non sono approvate e la pubblicazione è attualmente sospesa. Vi contattiamo come produttore del CSV comunale 2024 per un chiarimento documentale su unità di reporting, token, denominatori e vintage territoriale, senza richiesta di parere legale né di endorsement.

Esaminiamo il file `ISPRA_RUComunali_2024.csv` (`aa=2024`, CC BY 4.0): 7.897 record non vuoti = 7.762 diretti + 114 rimandi `Vedi aggregazione` + 20 aggregati `Aggregazione` + 1 footer, più 1 vuoto fisico; 7.384 diretti e tutti i 114 rimandi hanno suffisso compatibile con codici ISTAT 2026, mentre 378 diretti non trovano corrispondenza. La riga 1183 è un aggregato (`Aggregazione: UNITE' DES COMMUNES VALDOOTAINES MONT-EMILIUS`, etichetta ALLEIN, codice 02007001) non attribuibile al comune 007001; la riga 3 (codice 01001001, AGLIE') contiene il lessema grezzo `"  64,79%"`, non parsabile con la grammatica decimale stretta e quindi nullo, non zero. `IstatComune` è a 8 cifre (regione+provincia+comune), non `PRO_COM_T` a 6. La metodologia ISPRA (D.M. 26 maggio 2016; Rapporto Rifiuti Urbani 2022 §2.1.2–2.1.3) indica RD(%) = ΣRD_i × 100 / RU e popolazione ISTAT provvisoria al 31 dicembre dell'anno di riferimento, con arrotondamenti/troncamenti; restano da chiarire i token `-`, `inf` e vuoto, il denominatore 2024 e il vintage dei codici.

Vorremmo un chiarimento scritto su:

1. Potete fornire uno schema versionato e il dizionario degli ambiti (`Comune`, `Vedi aggregazione`, `Aggregazione`, footer) e dei token (`-`, `inf`, vuoto, `  64,79%`)?
2. Come va letta la notazione del target di referral e quali esempi ufficiali (diretto, referral, aggregato) possiamo usare per i test? La riga 1183 va esclusa dall'attribuzione comunale e la riga 3 trattata come non parsabile/non zero?
3. Qual è il denominatore esatto di RD(%) (RU comunale o altro), la data/data di riferimento della popolazione usata per il 2024 e la regola di arrotondamento/troncamento?
4. Quale vintage dei codici comunali si applica al file 2024 (ISTAT 2026? fusioni Lirio→Montalto Pavese e Castegnero+Nanto, codice 024129; recoding Sardegna 1 gennaio 2026) e come si trattano i 378 diretti senza match 2026?
5. `IstatComune` a 8 cifre non è `PRO_COM_T` a 6 cifre: potete confermare la corrispondenza e l'eventuale chiave stabile per i collegamenti territoriali?

I dossier 01 e 06 sono disponibili su richiesta; non alleghiamo dati grezzi, righe o campioni. La richiesta è volontaria, senza compenso né contratto, non implica partnership, endorsement o validazione scientifica. Decisioni scientifiche, licenze e pubblicazione restano umane e sospese.

Cordiali saluti,
[Nome e cognome del titolare]
CosaCiCirconda.it — Environmental Data Hub

---

## Note per il titolare

- **Perché prioritario:** C07 è il produttore del CSV comunale 2024 e può definire unità di reporting, referral, aggregati, token, denominatore e vintage (Tier 1, #16/#15).
- **Allegato suggerito:** dossier 01 e 06, solo su richiesta o dopo approvazione; nessun dato grezzo o riga.
- **Follow-up:** attendere 2–3 settimane; un solo sollecito approvato; registrare data, destinatario, oggetto, versione del testo e risposta.
- **Caveat:** non inviare righe o estratti non autorizzati; non attribuire l'aggregato 1183 né trattare `  64,79%` come zero; la popolazione/arrotondamento 2024 e i token non sono risolti; il vintage ISTAT 2026 è distinto dai confini 1-1-2026 (7.896) e dalla lista 21-02-2026 (7.894); eventuale risposta = evidenza documentale, non approvazione.
- **Ufficio vs persona:** usare l'ufficio C07; per richieste formali o chiarimenti su notice/legali coinvolgere C09 (URP/PEC) solo con approvazione del titolare.
